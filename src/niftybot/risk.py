"""Risk manager: position sizing, daily profit/loss caps and the 15% kill switch.

Every entry, in backtest, paper or live mode, must be approved and sized by
`DayRiskManager.size_entry`. Nothing else in the code decides position size.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskParams:
    starting_capital: float = 150_000
    max_loss_pct: float = 0.15
    risk_per_trade: float = 1_500
    daily_loss_cap: float = 2_000
    daily_profit_target: float = 3_000
    max_trades_per_day: int = 3
    max_lots: int = 4
    max_premium_pct: float = 0.30

    @property
    def kill_level(self) -> float:
        return self.starting_capital * (1 - self.max_loss_pct)


@dataclass(frozen=True)
class SizingDecision:
    lots: int
    reason: str  # "ok" or why the trade was refused


class DayRiskManager:
    def __init__(self, params: RiskParams):
        self.p = params
        self.halted = False          # account kill switch, latches until a human restarts
        self.day_pnl = 0.0
        self.day_trades = 0

    def new_day(self) -> None:
        self.day_pnl = 0.0
        self.day_trades = 0

    def record_trade(self, net_pnl: float) -> None:
        self.day_pnl += net_pnl
        self.day_trades += 1

    def check_kill_switch(self, equity: float) -> bool:
        if equity <= self.p.kill_level:
            self.halted = True
        return self.halted

    def day_stop_reason(self) -> str | None:
        if self.halted:
            return "kill switch active"
        if self.day_pnl >= self.p.daily_profit_target:
            return "daily profit target reached"
        if self.day_pnl <= -self.p.daily_loss_cap:
            return "daily loss cap reached"
        if self.day_trades >= self.p.max_trades_per_day:
            return "max trades for the day"
        return None

    def size_entry(
        self, *, equity: float, premium: float, stop_premium: float, lot_size: int,
        round_trip_cost_per_lot: float,
    ) -> SizingDecision:
        reason = self.day_stop_reason()
        if reason:
            return SizingDecision(0, reason)
        if premium <= 0 or stop_premium >= premium:
            return SizingDecision(0, "invalid premium or stop")

        risk_per_lot = (premium - stop_premium) * lot_size + round_trip_cost_per_lot
        # The trade may not risk more than the per-trade limit, nor more than what is
        # left of today's loss cap, nor push equity through the kill level.
        budget = min(
            self.p.risk_per_trade,
            self.p.daily_loss_cap + min(self.day_pnl, 0.0),
            equity - self.p.kill_level,
        )
        lots = math.floor(budget / risk_per_lot) if budget > 0 else 0
        if lots < 1:
            return SizingDecision(0, "one lot risks more than the allowed loss")
        cash_lots = math.floor(self.p.max_premium_pct * equity / (premium * lot_size))
        lots = min(lots, cash_lots, self.p.max_lots)
        if lots < 1:
            return SizingDecision(0, "premium too expensive for the cash limit")
        return SizingDecision(lots, "ok")
