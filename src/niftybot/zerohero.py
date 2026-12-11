"""Zero-to-hero: a tiny, separate side bet on cheap expiry-day options.

On each weekly expiry day, at the first breakout signal of the main strategy
(before `entry_before`), buy a cheap out-of-the-money option in the signal's
direction: the strike whose premium is closest to `target_premium`, never
below `min_premium`. At most `budget_per_expiry` rupees and `max_lots` lots.

There is no stop-loss: the most a trade can lose is what was paid. Once the
premium reaches `trail_mult` x the entry price, a trailing stop keeps at least
`trail_keep` of the best price seen. Anything still open is sold at 15:15.

It has its own budget and does not touch the main strategy's balance or limits.

WARNING: the backtest prices these options with Black-Scholes at the ATM India
VIX. Real far-OTM expiry-day options usually trade above that (volatility skew),
which makes this backtest optimistic. With prices 30% higher, the 59-day test
turned from +₹2,613 to -₹167. Judge this only on real prices in paper trading.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field

import pandas as pd

from .costs import OptionCostModel
from .pricing import bs_price, next_expiry, years_to_expiry
from .strategy import StrategyParams, ema, prepare_day


@dataclass(frozen=True)
class ZeroHeroParams:
    enabled: bool = False
    budget_per_expiry: float = 500
    max_lots: int = 1
    target_premium: float = 5.0
    min_premium: float = 2.0
    entry_before: str = "13:00"
    trail_mult: float = 3.0
    trail_keep: float = 0.5
    square_off: str = "15:15"


@dataclass
class ZeroHeroResult:
    days: list[dict] = field(default_factory=list)   # one row per expiry day

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.days)

    def summary(self) -> dict:
        df = self.frame()
        t = df[df["traded"]] if len(df) else df
        n = len(t)
        return {
            "expiry_days": int(len(df)),
            "trades": int(n),
            "paid": round(float(t["paid"].sum()), 0) if n else 0.0,
            "net_pnl": round(float(t["net_pnl"].sum()), 0) if n else 0.0,
            "wins": int((t["net_pnl"] > 0).sum()) if n else 0,
            "expired_near_zero": int((t["multiple"] < 0.1).sum()) if n else 0,
            "best_multiple": round(float(t["multiple"].max()), 1) if n else None,
            "costs": round(float(t["costs"].sum()), 0) if n else 0.0,
        }


def _pick_strike(spot: float, kind: str, t_years: float, iv: float, p: ZeroHeroParams, step: int):
    atm = int(round(spot / step) * step)
    best = None
    for k in range(0, 60):
        strike = atm + step * k if kind == "CE" else atm - step * k
        prem = bs_price(spot, strike, t_years, iv, kind)
        if prem < p.min_premium:
            break
        if best is None or abs(prem - p.target_premium) < abs(best[1] - p.target_premium):
            best = (strike, prem)
    return best


def run_zero_hero(
    spot: pd.DataFrame,
    vix: pd.Series | None,
    strategy: StrategyParams,
    params: ZeroHeroParams,
    lot_size: int = 65,
    strike_step: int = 50,
    expiry_weekday: int | None = None,
    costs: OptionCostModel | None = None,
    slippage_points: float = 0.5,
    iv_multiplier: float = 1.0,
) -> ZeroHeroResult:
    from .backtest import _vix_lookup

    costs = costs or OptionCostModel()
    spot = spot.sort_index()
    bar = pd.Timedelta(minutes=int(pd.Series(spot.index).diff().dropna().dt.total_seconds().div(60).mode().iloc[0]))
    ema_all = ema(spot["close"], strategy.ema_n)
    vix_for = _vix_lookup(vix)
    last_entry = dt.time.fromisoformat(params.entry_before)
    square_off = dt.time.fromisoformat(params.square_off)
    out = ZeroHeroResult()
    prev_close = None

    for day, bars in spot.groupby(spot.index.date):
        df = prepare_day(bars, ema_all, strategy, prev_close)
        prev_close = float(bars["close"].iloc[-1])
        expiry = next_expiry(day, expiry_weekday)
        if expiry != day:
            continue
        row = {"date": day, "traded": False, "note": "no signal"}
        iv = vix_for(day) * iv_multiplier
        sigs = [i for i, (t, s) in enumerate(zip(df.index, df["signal"])) if s != 0 and t.time() <= last_entry]
        if not sigs or sigs[0] + 1 >= len(df):
            out.days.append(row)
            continue
        i = sigs[0] + 1
        kind = "CE" if df["signal"].iloc[sigs[0]] > 0 else "PE"
        t0 = df.index[i]
        open_px = float(df["open"].iloc[i])
        yte = lambda t: years_to_expiry(t.to_pydatetime(), expiry)
        picked = _pick_strike(open_px, kind, yte(t0), iv, params, strike_step)
        if picked is None:
            row["note"] = "no option above the minimum premium"
            out.days.append(row)
            continue
        strike, prem = picked
        fill = prem + slippage_points
        lots = min(params.max_lots, math.floor(params.budget_per_expiry / (fill * lot_size)))
        if lots < 1:
            row["note"] = "option too expensive for the budget"
            out.days.append(row)
            continue
        qty = lots * lot_size
        peak, stop, exit_px, reason, exit_t = fill, None, None, "15:15 close", None
        for t, b in df.iloc[i:].iterrows():
            t1 = t + bar
            fav = b["high"] if kind == "CE" else b["low"]
            adv = b["low"] if kind == "CE" else b["high"]
            worst = bs_price(adv, strike, yte(t1), iv, kind)
            if stop is not None and worst <= stop:
                exit_px, reason, exit_t = stop, "trailing stop", t1
                break
            if t1.time() >= square_off:
                exit_px, exit_t = bs_price(b["close"], strike, yte(t1), iv, kind), t1
                break
            peak = max(peak, bs_price(fav, strike, yte(t), iv, kind))
            if peak >= fill * params.trail_mult:
                stop = max(stop or 0.0, peak * params.trail_keep)
        if exit_px is None:  # data ended early
            last = df.iloc[-1]
            exit_t = df.index[-1] + bar
            exit_px = bs_price(last["close"], strike, yte(exit_t), iv, kind)
        exit_px = max(exit_px - slippage_points, 0.05)
        cost = costs.round_trip(fill, exit_px, qty)
        row.update({
            "traded": True, "note": "", "kind": kind, "strike": strike, "spot": round(open_px),
            "lots": lots, "entry_time": t0, "entry": round(fill, 2), "exit_time": exit_t,
            "exit": round(exit_px, 2), "best": round(peak, 2), "multiple": round(exit_px / fill, 2),
            "paid": round(fill * qty, 0), "costs": round(cost, 0),
            "net_pnl": round((exit_px - fill) * qty - cost, 0), "exit_reason": reason,
        })
        out.days.append(row)
    return out
