"""Weekly Nifty iron condor: sell options about one expected weekly move away,
buy protection further out, hold to expiry.

Rules (tested on Dec 2023 - Dec 2026, see results/strategy_design_3yr.md):
  * Enter on the first trading day after each weekly expiry, at 09:35.
  * Expected move = spot x IV x sqrt(time to expiry), IV from India VIX.
  * Sell the call at the first strike at or above spot + k x expected move,
    and the put at the first strike at or below spot - k x expected move.
  * Buy a call `wing` points above the short call and a put `wing` points below
    the short put. The protection caps the worst loss at about wing x lot size.
  * No profit target, no stop: hold to expiry (both made results worse in tests).

This module only does the maths and the backtest. It never places orders.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass

import pandas as pd

from .costs import OptionCostModel
from .pricing import bs_price, next_expiry, years_to_expiry


@dataclass(frozen=True)
class CondorParams:
    k_moves: float = 1.0          # short strikes this many expected moves away
    wing: int = 400               # protection this many points beyond each short strike
    lots: int = 1
    lot_size: int = 65
    strike_step: int = 50
    entry_time: str = "09:35"
    exit_time: str = "15:15"      # on expiry day
    max_days_after_expiry: int = 3   # only enter this soon after the previous expiry

    @property
    def qty(self) -> int:
        return self.lots * self.lot_size


@dataclass(frozen=True)
class Legs:
    short_call: int
    short_put: int
    long_call: int
    long_put: int

    def as_list(self):
        """(kind, strike, +1 bought / -1 sold)"""
        return [("CE", self.short_call, -1), ("PE", self.short_put, -1),
                ("CE", self.long_call, 1), ("PE", self.long_put, 1)]


def expected_move(spot: float, iv: float, t_years: float) -> float:
    return spot * iv * math.sqrt(max(t_years, 0.0))


def pick_strikes(spot: float, iv: float, t_years: float, p: CondorParams) -> Legs:
    dist = p.k_moves * expected_move(spot, iv, t_years)
    step = p.strike_step
    sc = int(math.ceil((spot + dist) / step) * step)
    sp = int(math.floor((spot - dist) / step) * step)
    return Legs(sc, sp, sc + p.wing, sp - p.wing)


def credit_per_unit(prices: dict, legs: Legs) -> float:
    """prices maps (kind, strike) -> price. Positive = money received."""
    return sum(-q * prices[(k, s)] for k, s, q in legs.as_list())


def max_loss(credit: float, p: CondorParams) -> float:
    return (p.wing - credit) * p.qty


def leg_costs(fills: dict, legs: Legs, qty: int, opening: bool, costs: OptionCostModel) -> float:
    total = 0.0
    for k, s, q in legs.as_list():
        side = ("SELL" if q < 0 else "BUY") if opening else ("BUY" if q < 0 else "SELL")
        total += costs.order_cost(fills[(k, s)], qty, side)
    return total


def run_condor_backtest(spot: pd.DataFrame, vix: pd.Series | None, p: CondorParams = CondorParams(),
                        slippage_points: float = 0.5, expiry_weekday: int | None = None,
                        costs: OptionCostModel | None = None) -> pd.DataFrame:
    """One row per weekly cycle. Prices are Black-Scholes estimates at the
    previous day's India VIX (the cautious, calendar-time version)."""
    from .backtest import _vix_lookup

    costs = costs or OptionCostModel()
    vix_for = _vix_lookup(vix)
    spot = spot.sort_index()
    by_day = {d: g for d, g in spot.groupby(spot.index.date)}
    cycles: dict[dt.date, list[dt.date]] = {}
    for d in sorted(by_day):
        cycles.setdefault(next_expiry(d, expiry_weekday), []).append(d)
    entry_t = dt.time.fromisoformat(p.entry_time)
    rows = []
    for expiry, days in cycles.items():
        d0 = days[0]
        g0 = by_day[d0]
        after = g0[g0.index.time >= entry_t]
        if after.empty or d0 == expiry:
            continue
        t_in = after.index[0]
        s_in = float(after["open"].iloc[0])
        iv = vix_for(d0)
        legs = pick_strikes(s_in, iv, years_to_expiry(t_in.to_pydatetime(), expiry), p)
        t_years = years_to_expiry(t_in.to_pydatetime(), expiry)
        mid = {(k, s): bs_price(s_in, s, t_years, iv, k) for k, s, _ in legs.as_list()}
        fills = {(k, s): max(mid[(k, s)] - slippage_points if q < 0 else mid[(k, s)] + slippage_points, 0.05)
                 for k, s, q in legs.as_list()}
        credit = credit_per_unit(fills, legs)
        # Settle at the expiry-day 15:15 price, or the last day in the data on/before expiry.
        last_day = max(d for d in days if d <= expiry)
        g = by_day[last_day]
        exit_t = dt.time.fromisoformat(p.exit_time)
        bar = g[g.index.time >= exit_t]
        s_out = float(bar["open"].iloc[0]) if (last_day == expiry and not bar.empty) else float(g["close"].iloc[-1])
        t_out = years_to_expiry(dt.datetime.combine(last_day, exit_t if last_day == expiry else dt.time(15, 30)), expiry)
        out = {(k, s): bs_price(s_out, s, t_out, vix_for(last_day), k) for k, s, _ in legs.as_list()}
        out_fills = {(k, s): max(out[(k, s)] + slippage_points if q < 0 else out[(k, s)] - slippage_points, 0.05)
                     for k, s, q in legs.as_list()}
        close_cost = credit_per_unit(out_fills, legs)   # paid to buy back shorts minus received for longs
        fees = leg_costs(fills, legs, p.qty, True, costs) + leg_costs(out_fills, legs, p.qty, False, costs)
        pnl = (credit - close_cost) * p.qty - fees
        rows.append({
            "entry_date": d0, "expiry": expiry, "spot_in": round(s_in), "spot_out": round(s_out),
            "short_put": legs.short_put, "short_call": legs.short_call,
            "credit": round(credit * p.qty), "max_loss": round(max_loss(credit, p)),
            "costs": round(fees), "net_pnl": round(pnl),
        })
    return pd.DataFrame(rows)
