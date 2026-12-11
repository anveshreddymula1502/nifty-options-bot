"""Intraday backtester for buying ATM Nifty weekly options on spot breakouts.

Bars are intraday spot OHLC (5-minute by default) with timestamps at the bar
start, in IST. For each bar, in order:
  1. If a position is open: check the premium stop against the bar's adverse
     extreme (a gap through the stop fills at the open), then the fixed target
     against the favourable extreme, then the opening-range re-entry exit and
     the square-off time on the close. If stop and target are both touched in
     one bar, the stop is assumed to come first. The trailing stop is raised
     only after these checks, from the bar's best premium.
  2. If no position is open and the previous bar signalled, buy the ATM option
     at this bar's open, sized by the risk manager.

The option premium is modelled with Black-Scholes from spot, time to the
weekly expiry and the previous day's India VIX (see pricing.py). It is NOT a
real traded price. Results are a rough screen of the idea, not proof of edge.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import pandas as pd

from .costs import OptionCostModel
from .pricing import atm_strike, bs_price, next_expiry, years_to_expiry
from .risk import DayRiskManager, RiskParams
from .strategy import StrategyParams, ema, prepare_day

DEFAULT_IV = 0.14


@dataclass(frozen=True)
class Instrument:
    lot_size: int = 65
    strike_step: int = 50
    expiry_weekday: int | None = None   # None = NSE history (Thu, then Tue from Sep 2025)


@dataclass
class Position:
    kind: str            # "CE" or "PE"
    strike: int
    expiry: dt.date
    lots: int
    qty: int
    entry_time: pd.Timestamp
    entry_spot: float
    entry_premium: float
    stop: float
    target: float | None
    best: float
    iv: float


@dataclass
class Trade:
    date: dt.date
    kind: str
    strike: int
    expiry: dt.date
    lots: int
    entry_time: pd.Timestamp
    entry_spot: float
    entry_premium: float
    exit_time: pd.Timestamp
    exit_premium: float
    best_premium: float
    gross_pnl: float
    costs: float
    exit_reason: str

    @property
    def net_pnl(self) -> float:
        return self.gross_pnl - self.costs

    @property
    def premium_return_pct(self) -> float:
        return (self.exit_premium / self.entry_premium - 1) * 100


@dataclass
class BacktestResult:
    equity: pd.Series                      # end-of-day equity
    trades: list[Trade]
    day_stops: dict[dt.date, str]          # why a day stopped early, if it did
    skipped: list[dict]
    halted_on: dt.date | None
    params: dict = field(default_factory=dict)
    withdrawals: list[dict] = field(default_factory=list)  # suggested withdrawals, assumed taken

    @property
    def total_withdrawn(self) -> float:
        return sum(w["amount"] for w in self.withdrawals)

    def trades_frame(self) -> pd.DataFrame:
        rows = [
            {**t.__dict__, "net_pnl": t.net_pnl, "premium_return_pct": t.premium_return_pct}
            for t in self.trades
        ]
        return pd.DataFrame(rows)


def run_backtest(
    spot: pd.DataFrame,
    vix: pd.Series | None,
    strategy: StrategyParams,
    risk: RiskParams,
    instrument: Instrument = Instrument(),
    costs: OptionCostModel | None = None,
    slippage_points: float = 0.5,
    iv_multiplier: float = 1.0,
    bar_minutes: int | None = None,
) -> BacktestResult:
    costs = costs or OptionCostModel()
    rm = DayRiskManager(risk)
    spot = spot.sort_index()
    if bar_minutes is None:
        bar_minutes = int(pd.Series(spot.index).diff().dropna().dt.total_seconds().div(60).mode().iloc[0])
    bar_len = pd.Timedelta(minutes=bar_minutes)
    ema_all = ema(spot["close"], strategy.ema_n)
    vix_by_day = _vix_lookup(vix)

    cash = risk.starting_capital
    trades: list[Trade] = []
    skipped: list[dict] = []
    day_stops: dict[dt.date, str] = {}
    equity_curve: dict[pd.Timestamp, float] = {}
    halted_on = None
    withdrawals: list[dict] = []

    prev_close = None
    for day, bars in spot.groupby(spot.index.date):
        if rm.halted:
            break
        rm.new_day(cash)
        df = prepare_day(bars, ema_all, strategy, prev_close)
        prev_close = float(bars["close"].iloc[-1])
        sides_taken: set[int] = set()
        iv = vix_by_day(day) * iv_multiplier
        expiry = next_expiry(day, instrument.expiry_weekday)
        pos: Position | None = None
        pending = 0

        def premium(kind: str, strike: int, s: float, when: pd.Timestamp) -> float:
            return bs_price(s, strike, years_to_expiry(when.to_pydatetime(), expiry), iv, kind)

        def close(p: Position, when: pd.Timestamp, px: float, reason: str) -> None:
            nonlocal cash
            px = max(px - slippage_points, 0.05)
            cost = costs.round_trip(p.entry_premium, px, p.qty)
            gross = (px - p.entry_premium) * p.qty
            cash += gross - cost
            t = Trade(day, p.kind, p.strike, p.expiry, p.lots, p.entry_time, p.entry_spot,
                      p.entry_premium, when, px, p.best, gross, cost, reason)
            trades.append(t)
            rm.record_trade(t.net_pnl)

        rows = list(df.itertuples())
        for i, bar in enumerate(rows):
            t0 = bar.Index
            t1 = t0 + bar_len
            # 1. Manage the open position.
            if pos is not None:
                adverse = bar.low if pos.kind == "CE" else bar.high
                favour = bar.high if pos.kind == "CE" else bar.low
                p_open = premium(pos.kind, pos.strike, bar.open, t0)
                p_worst = premium(pos.kind, pos.strike, adverse, t1)
                p_best = premium(pos.kind, pos.strike, favour, t0)
                p_close = premium(pos.kind, pos.strike, bar.close, t1)
                inside = (bar.close < bar.or_high) if pos.kind == "CE" else (bar.close > bar.or_low)
                exit_px, reason = None, ""
                if p_open <= pos.stop:
                    exit_px, reason = p_open, "stop (gap)"
                elif p_worst <= pos.stop:
                    exit_px, reason = pos.stop, "stop"
                elif pos.target is not None and p_best >= pos.target:
                    exit_px, reason = pos.target, "target"
                elif t1.time() >= strategy.square_off_time:
                    exit_px, reason = p_close, "square off"
                elif strategy.exit_on_range_reentry and inside:
                    exit_px, reason = p_close, "back inside range"
                if exit_px is not None:
                    pos.best = max(pos.best, min(p_best, exit_px) if reason == "target" else p_best)
                    close(pos, t1 if reason not in ("stop (gap)",) else t0, exit_px, reason)
                    pos = None
                    if rm.check_kill_switch(cash):
                        halted_on = day
                        break
                else:
                    pos.best = max(pos.best, p_best)
                    if pos.best >= pos.entry_premium * (1 + strategy.trail_after_pct):
                        pos.stop = max(pos.stop, pos.best * (1 - strategy.trail_pct))

            # 2. Enter on the previous bar's signal.
            elif pending != 0:
                kind = "CE" if pending > 0 else "PE"
                pending = 0
                if t0.time() > strategy.last_entry_time:
                    continue
                strike = atm_strike(bar.open, instrument.strike_step)
                fill = premium(kind, strike, bar.open, t0) + slippage_points
                stop = fill * (1 - strategy.stop_pct)
                decision = rm.size_entry(
                    equity=cash, premium=fill, stop_premium=stop, lot_size=instrument.lot_size,
                    round_trip_cost_per_lot=costs.round_trip(fill, stop, instrument.lot_size),
                )
                if decision.lots == 0:
                    skipped.append({"time": t0, "kind": kind, "reason": decision.reason})
                    continue
                target = fill * (1 + strategy.target_pct) if strategy.target_pct > 0 else None
                pos = Position(kind, strike, expiry, decision.lots, decision.lots * instrument.lot_size,
                               t0, bar.open, fill, stop, target, fill, iv)
                # The entry bar itself can hit the stop or target; re-check it next bar
                # from the close so the fill bar is not double counted.

            # 3. Read this bar's signal for the next bar.
            if pos is None and pending == 0 and bar.signal != 0:
                stop_reason = rm.day_stop_reason()
                if stop_reason:
                    day_stops.setdefault(day, stop_reason)
                elif not (strategy.one_trade_per_side and int(bar.signal) in sides_taken):
                    pending = int(bar.signal)
                    sides_taken.add(pending)

        if pos is not None:  # data ended before square-off
            last = rows[-1]
            close(pos, last.Index + bar_len, premium(pos.kind, pos.strike, last.close, last.Index + bar_len), "end of day data")
            pos = None
            if rm.check_kill_switch(cash):
                halted_on = day
        reason = rm.day_stop_reason()
        if reason and reason != "kill switch active":
            day_stops.setdefault(day, reason)
        # End-of-day balance check: suggest a withdrawal once the balance has grown
        # enough. The backtest assumes the suggestion is followed before the next day.
        amount = rm.withdrawal_suggestion(cash)
        if amount > 0 and not rm.halted:
            cash -= amount
            rm.record_withdrawal(cash)
            withdrawals.append({"date": day, "balance_before": cash + amount, "amount": amount,
                                "balance_after": cash})
        equity_curve[pd.Timestamp(day)] = cash

    return BacktestResult(
        equity=pd.Series(equity_curve, name="equity").sort_index(),
        trades=trades,
        day_stops=day_stops,
        skipped=skipped,
        halted_on=halted_on,
        withdrawals=withdrawals,
        params={"strategy": strategy.__dict__, "risk": risk.__dict__,
                "instrument": instrument.__dict__, "slippage_points": slippage_points,
                "iv_multiplier": iv_multiplier},
    )


def _vix_lookup(vix: pd.Series | None):
    """Return f(day) -> previous trading day's VIX as a decimal (no look-ahead)."""
    if vix is None or len(vix) == 0:
        return lambda day: DEFAULT_IV
    s = vix.copy()
    s.index = pd.to_datetime(s.index).date
    s = s.sort_index()

    def f(day: dt.date) -> float:
        prior = s[s.index < day]
        return float(prior.iloc[-1]) / 100.0 if len(prior) else float(s.iloc[0]) / 100.0

    return f
