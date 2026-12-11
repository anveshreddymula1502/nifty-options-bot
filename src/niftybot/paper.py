"""Paper trading for the weekly Nifty iron condor on live Kite prices.

NO ORDERS ARE EVER PLACED. This module only reads prices (instruments, quotes,
last prices, daily candles) and writes a log in data/paper/:
  condor_state.json   the open paper position, if any
  condor_trades.csv   one row per finished week
  condor_checks.csv   every price check (time, Nifty, profit/loss so far)

Fills are realistic: sold options fill at the best buyer's price (bid) and
bought options at the best seller's price (ask), plus all Zerodha charges.

Each check (`step`) does, in order:
  1. If a paper position is open and its expiry has passed (laptop was off),
     settle it at expiry value using Nifty's close on expiry day.
  2. If it is expiry day and 15:15 or later, close it at live prices.
  3. Otherwise record its current value.
  4. With nothing open, and it is the first trading days after an expiry
     (or --force-entry), between 09:35 and 15:00, open a new paper condor.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from dataclasses import asdict
from pathlib import Path

from .condor import CondorParams, Legs, credit_per_unit, leg_costs, max_loss, pick_strikes
from .costs import OptionCostModel
from .pricing import years_to_expiry

NIFTY = "NSE:NIFTY 50"
VIX = "NSE:INDIA VIX"
NIFTY_TOKEN = 256265
MARKET_OPEN, MARKET_CLOSE = dt.time(9, 15), dt.time(15, 30)
LAST_ENTRY = dt.time(15, 0)


class PaperBook:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.state_file = self.folder / "condor_state.json"
        self.trades_file = self.folder / "condor_trades.csv"
        self.checks_file = self.folder / "condor_checks.csv"

    def load(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text())
        return {"open": None, "traded_expiries": []}

    def save(self, state: dict) -> None:
        self.state_file.write_text(json.dumps(state, indent=2, default=str))

    def _append(self, path: Path, row: dict) -> None:
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)

    def log_check(self, row: dict) -> None:
        self._append(self.checks_file, row)

    def log_trade(self, row: dict) -> None:
        self._append(self.trades_file, row)


# ---------- Kite helpers ----------

def nifty_options(kite) -> list[dict]:
    return [i for i in kite.instruments("NFO")
            if i.get("name") == "NIFTY" and i.get("instrument_type") in ("CE", "PE")]


def _as_date(x) -> dt.date:
    return x.date() if isinstance(x, dt.datetime) else (x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)))


def nearest_expiry(options: list[dict], today: dt.date) -> dt.date:
    return min(e for e in {_as_date(i["expiry"]) for i in options} if e >= today)


def symbol_for(options: list[dict], expiry: dt.date, kind: str, strike: int) -> str | None:
    for i in options:
        if _as_date(i["expiry"]) == expiry and i["instrument_type"] == kind and int(i["strike"]) == strike:
            return "NFO:" + i["tradingsymbol"]
    return None


def snap_to_listed(options: list[dict], expiry: dt.date, kind: str, strike: int, outward: int) -> int:
    """Nearest listed strike at or beyond `strike` (outward=+1 up, -1 down)."""
    listed = sorted({int(i["strike"]) for i in options
                     if _as_date(i["expiry"]) == expiry and i["instrument_type"] == kind})
    beyond = [s for s in listed if (s - strike) * outward >= 0]
    if not beyond:
        raise ValueError(f"No listed {kind} strike beyond {strike} for {expiry}")
    return min(beyond, key=lambda s: abs(s - strike))


def fill_price(quote: dict, side: str, fallback_slip: float = 1.0) -> float:
    """SELL fills at best bid, BUY at best ask; last price +/- slip if the book is empty."""
    depth = quote.get("depth", {})
    book = depth.get("buy" if side == "SELL" else "sell", [])
    prices = [lvl["price"] for lvl in book if lvl.get("price", 0) > 0 and lvl.get("quantity", 0) > 0]
    if prices:
        return float(prices[0])
    last = float(quote.get("last_price", 0.05))
    return max(last - fallback_slip, 0.05) if side == "SELL" else last + fallback_slip


def _leg_symbols(pos: dict) -> list[tuple[str, int, int, str]]:
    return [(l["kind"], l["strike"], l["side"], l["symbol"]) for l in pos["legs"]]


def _legs_obj(pos: dict) -> Legs:
    by = {(l["kind"], l["side"]): l["strike"] for l in pos["legs"]}
    return Legs(by[("CE", -1)], by[("PE", -1)], by[("CE", 1)], by[("PE", 1)])


def close_value(kite, pos: dict) -> tuple[float, dict]:
    """Per-unit cost to close now (positive = we pay) and the fills used."""
    quotes = kite.quote([l["symbol"] for l in pos["legs"]])
    fills = {}
    for kind, strike, side, sym in _leg_symbols(pos):
        fills[(kind, strike)] = fill_price(quotes[sym], "BUY" if side < 0 else "SELL")
    return credit_per_unit(fills, _legs_obj(pos)), fills


# ---------- one check ----------

def pot_balance(book: PaperBook, risk_pot: float) -> float:
    """What is left of the risk pot: starting pot plus every finished week's net P&L."""
    if not book.trades_file.exists():
        return risk_pot
    import pandas as pd
    return risk_pot + float(pd.read_csv(book.trades_file)["net_pnl"].sum())


def step(kite, now: dt.datetime, book: PaperBook, p: CondorParams = CondorParams(),
         costs: OptionCostModel | None = None, force_entry: bool = False, risk_pot: float = 0.0) -> list[str]:
    """risk_pot > 0: never open a week whose worst case is more than what is left of the pot."""
    costs = costs or OptionCostModel()
    state = book.load()
    msgs: list[str] = []
    today = now.date()
    pos = state.get("open")

    if pos:
        expiry = dt.date.fromisoformat(pos["expiry"])
        legs = _legs_obj(pos)
        if today > expiry:
            candles = kite.historical_data(NIFTY_TOKEN, expiry, expiry, "day")
            settle = float(candles[-1]["close"]) if candles else float(kite.ltp([NIFTY])[NIFTY]["last_price"])
            fills = {(k, s): max(settle - s, 0.0) if k == "CE" else max(s - settle, 0.0)
                     for k, s, _ in legs.as_list()}
            msgs.append(_finish(book, state, pos, credit_per_unit(fills, legs), fills, settle, now,
                                "settled at expiry (laptop was off at 15:15)", p, costs, exercise=True))
            pos = None
        elif today == expiry and now.time() >= dt.time.fromisoformat(p.exit_time):
            spot = float(kite.ltp([NIFTY])[NIFTY]["last_price"])
            cost, fills = close_value(kite, pos)
            msgs.append(_finish(book, state, pos, cost, fills, spot, now, "closed on expiry day", p, costs))
            pos = None
        elif MARKET_OPEN <= now.time() <= MARKET_CLOSE:
            spot = float(kite.ltp([NIFTY])[NIFTY]["last_price"])
            cost, _ = close_value(kite, pos)
            pnl = (pos["credit"] - cost) * pos["qty"] - pos["entry_costs"]
            book.log_check({"time": now.isoformat(timespec="minutes"), "expiry": pos["expiry"],
                            "nifty": round(spot, 2), "pnl_if_closed_now": round(pnl)})
            msgs.append(f"Open paper condor {legs.short_put}/{legs.short_call}: Nifty {spot:,.0f}, "
                        f"P&L if closed now ₹{pnl:,.0f} (before closing charges).")

    if not pos:
        msg = _maybe_enter(kite, now, book, state, p, costs, force_entry, risk_pot)
        if msg:
            msgs.append(msg)
    book.save(state)
    return msgs


def _maybe_enter(kite, now, book, state, p, costs, force, risk_pot=0.0) -> str | None:
    today = now.date()
    if now.weekday() >= 5 or not (dt.time.fromisoformat(p.entry_time) <= now.time() <= LAST_ENTRY):
        return None
    options = nifty_options(kite)
    expiry = nearest_expiry(options, today)
    if expiry == today:
        expiry = nearest_expiry(options, today + dt.timedelta(days=1)) if force else None
        if expiry is None:
            return "Expiry day: the next paper condor opens on the next trading day."
    if expiry.isoformat() in state["traded_expiries"]:
        return None
    if not force and (today - (expiry - dt.timedelta(days=7))).days > p.max_days_after_expiry:
        return (f"Waiting: a new paper condor opens on the first trading day after an expiry "
                f"(next expiry {expiry:%d %b}). Use --force-entry to start this week anyway.")
    ltp = kite.ltp([NIFTY, VIX])
    spot, iv = float(ltp[NIFTY]["last_price"]), float(ltp[VIX]["last_price"]) / 100
    t = years_to_expiry(now, expiry)
    want = pick_strikes(spot, iv, t, p)
    sc = snap_to_listed(options, expiry, "CE", want.short_call, +1)
    sp = snap_to_listed(options, expiry, "PE", want.short_put, -1)
    legs = Legs(sc, sp, snap_to_listed(options, expiry, "CE", sc + p.wing, +1),
                snap_to_listed(options, expiry, "PE", sp - p.wing, -1))
    syms = {(k, s): symbol_for(options, expiry, k, s) for k, s, _ in legs.as_list()}
    quotes = kite.quote(list(syms.values()))
    fills = {(k, s): fill_price(quotes[syms[(k, s)]], "SELL" if q < 0 else "BUY") for k, s, q in legs.as_list()}
    credit = credit_per_unit(fills, legs)
    entry_costs = leg_costs(fills, legs, p.qty, True, costs)
    if risk_pot > 0:
        left = pot_balance(book, risk_pot)
        worst = max_loss(credit, p) + entry_costs
        if worst > left:
            state["traded_expiries"].append(expiry.isoformat())
            return (f"Skipped this week: worst case ₹{worst:,.0f} is more than the ₹{left:,.0f} left in the "
                    f"₹{risk_pot:,.0f} risk pot. Paper trading has stopped for good.")
    pos = {
        "opened": now.isoformat(timespec="minutes"), "expiry": expiry.isoformat(), "spot_in": spot,
        "vix_in": round(iv * 100, 2), "qty": p.qty, "credit": round(credit, 2),
        "entry_costs": round(entry_costs, 2), "max_loss": round(max_loss(credit, p)),
        "legs": [{"kind": k, "strike": s, "side": q, "symbol": syms[(k, s)], "entry": fills[(k, s)]}
                 for k, s, q in legs.as_list()],
    }
    state["open"] = pos
    state["traded_expiries"].append(expiry.isoformat())
    return (f"Opened paper condor for {expiry:%d %b}: sold {legs.short_put} PE and {legs.short_call} CE, "
            f"bought {legs.long_put} PE and {legs.long_call} CE. Collected ₹{credit * p.qty:,.0f}, "
            f"worst case -₹{max_loss(credit, p):,.0f}. Nifty {spot:,.0f}, VIX {iv * 100:.1f}.")


def _finish(book, state, pos, close_cost, fills, spot, now, how, p, costs, exercise=False) -> str:
    legs = _legs_obj(pos)
    exit_costs = 0.0 if exercise else leg_costs(fills, legs, pos["qty"], False, costs)
    if exercise:  # STT on exercised in-the-money options: 0.125% of intrinsic value on the buyer side
        exit_costs = sum(0.00125 * fills[(k, s)] * pos["qty"] for k, s, q in legs.as_list() if q > 0)
    pnl = (pos["credit"] - close_cost) * pos["qty"] - pos["entry_costs"] - exit_costs
    book.log_trade({
        "opened": pos["opened"], "closed": now.isoformat(timespec="minutes"), "expiry": pos["expiry"],
        "short_put": legs.short_put, "short_call": legs.short_call, "spot_in": round(pos["spot_in"]),
        "spot_out": round(spot), "collected": round(pos["credit"] * pos["qty"]),
        "paid_to_close": round(close_cost * pos["qty"]), "charges": round(pos["entry_costs"] + exit_costs),
        "net_pnl": round(pnl), "how": how,
    })
    state["open"] = None
    return f"Paper condor for {pos['expiry']} {how}: net ₹{pnl:,.0f}."


def report(book: PaperBook) -> str:
    import pandas as pd
    lines = []
    if book.trades_file.exists():
        t = pd.read_csv(book.trades_file)
        lines.append(f"Finished weeks: {len(t)}, wins: {(t.net_pnl > 0).sum()}, "
                     f"net ₹{t.net_pnl.sum():,.0f}, worst week ₹{t.net_pnl.min():,.0f}")
        lines.append(t.tail(10).to_string(index=False))
    else:
        lines.append("No finished paper weeks yet.")
    pos = book.load().get("open")
    if pos:
        lines.append(f"Open: expiry {pos['expiry']}, collected ₹{pos['credit'] * pos['qty']:,.0f}, "
                     f"worst case -₹{pos['max_loss']:,.0f}")
    return "\n".join(lines)
