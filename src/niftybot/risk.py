"""Risk manager: position sizing, daily profit/loss caps and account stops.

Every entry, in backtest, paper or live mode, must be approved and sized by
`DayRiskManager.size_entry`. Nothing else in the code decides position size.

Two sizing modes:
  * "fixed" (default): limits are fixed rupee amounts (risk_per_trade,
    daily_loss_cap, daily_profit_target), and at most max_premium_pct of equity
    goes into one trade.
  * "balance": limits are fractions of the CURRENT balance, so profits are
    reinvested (versions 3 and 4 of the ₹10K account). Optional protections:
      - derisk: [[drawdown, size factor], ...], e.g. [[0.15, 0.5], [0.30, 0.25]]
        halves the risk once the balance is 15% below its peak.
      - lock_from / lock_frac: once the peak reaches lock_from x starting
        capital, stop for good if the balance gives back lock_frac of the gains.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RiskParams:
    starting_capital: float = 150_000
    max_loss_pct: float = 0.15
    risk_per_trade: float = 1_500
    daily_loss_cap: float = 2_000
    daily_profit_target: float = 3_000
    max_trades_per_day: int = 2
    max_lots: int = 4
    max_premium_pct: float = 0.30
    # "balance" mode only
    sizing_mode: str = "fixed"
    risk_frac: float = 0.25
    daily_loss_frac: float = 0.25
    daily_profit_frac: float = 0.50
    derisk: tuple = field(default_factory=tuple)
    lock_from: float = 0.0          # 0 = off; 2.0 = active once the peak is 2x starting capital
    lock_frac: float = 0.5
    # Daily withdrawal suggestion (any mode). 0 = off.
    # When the end-of-day balance reaches withdraw_trigger x starting capital,
    # suggest withdrawing withdraw_frac of the gains above starting capital.
    withdraw_trigger: float = 0.0
    withdraw_frac: float = 0.5

    def __post_init__(self):
        if self.sizing_mode not in ("fixed", "balance"):
            raise ValueError(f"sizing_mode must be fixed or balance, got {self.sizing_mode!r}")
        object.__setattr__(self, "derisk", tuple(tuple(x) for x in self.derisk))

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
        self.halted = False          # account stop, latches until a human restarts
        self.day_pnl = 0.0
        self.day_trades = 0
        self.equity = params.starting_capital
        self.peak = params.starting_capital
        self.day_start = params.starting_capital

    @property
    def balance_mode(self) -> bool:
        return self.p.sizing_mode == "balance"

    def new_day(self, equity: float | None = None) -> None:
        self.day_pnl = 0.0
        self.day_trades = 0
        if equity is not None:
            self._update_equity(equity)
        self.day_start = self.equity

    def record_trade(self, net_pnl: float) -> None:
        self.day_pnl += net_pnl
        self.day_trades += 1

    def _update_equity(self, equity: float) -> None:
        self.equity = equity
        self.peak = max(self.peak, equity)

    def withdrawal_suggestion(self, balance: float) -> float:
        """Amount to suggest withdrawing at the end of the day (0 = none)."""
        if self.p.withdraw_trigger <= 0 or balance < self.p.withdraw_trigger * self.p.starting_capital:
            return 0.0
        return round(self.p.withdraw_frac * (balance - self.p.starting_capital), -2)  # nearest ₹100

    def record_withdrawal(self, balance_after: float) -> None:
        """Money taken out is not a loss: restart the peak from the new balance."""
        self.equity = balance_after
        self.peak = balance_after

    def lock_floor(self) -> float:
        """Balance below which the profit lock stops trading (0 when not active)."""
        if not self.balance_mode or self.p.lock_from <= 0:
            return 0.0
        if self.peak < self.p.lock_from * self.p.starting_capital:
            return 0.0
        return self.p.starting_capital + (1 - self.p.lock_frac) * (self.peak - self.p.starting_capital)

    def check_kill_switch(self, equity: float) -> bool:
        self._update_equity(equity)
        if equity <= self.p.kill_level or (self.lock_floor() and equity <= self.lock_floor()):
            self.halted = True
        return self.halted

    def _limits(self) -> tuple[float, float]:
        if self.balance_mode:
            return self.p.daily_profit_frac * self.day_start, self.p.daily_loss_frac * self.day_start
        return self.p.daily_profit_target, self.p.daily_loss_cap

    def day_stop_reason(self) -> str | None:
        if self.halted:
            return "kill switch active"
        profit_target, loss_cap = self._limits()
        if self.day_pnl >= profit_target:
            return "daily profit target reached"
        if self.day_pnl <= -loss_cap:
            return "daily loss cap reached"
        if self.day_trades >= self.p.max_trades_per_day:
            return "max trades for the day"
        return None

    def _risk_frac(self) -> float:
        drawdown = 1 - self.equity / self.peak if self.peak > 0 else 0.0
        frac = self.p.risk_frac
        for level, factor in self.p.derisk:
            if drawdown >= level:
                frac = self.p.risk_frac * factor
        return frac

    def size_entry(
        self, *, equity: float, premium: float, stop_premium: float, lot_size: int,
        round_trip_cost_per_lot: float,
    ) -> SizingDecision:
        self._update_equity(equity)
        reason = self.day_stop_reason()
        if reason:
            return SizingDecision(0, reason)
        if premium <= 0 or stop_premium >= premium:
            return SizingDecision(0, "invalid premium or stop")

        risk_per_lot = (premium - stop_premium) * lot_size + round_trip_cost_per_lot
        _, loss_cap = self._limits()
        per_trade = self._risk_frac() * equity if self.balance_mode else self.p.risk_per_trade
        floor = max(self.p.kill_level, self.lock_floor())
        # The trade may not risk more than the per-trade limit, nor more than what is
        # left of today's loss cap, nor push equity through the account stop.
        budget = min(per_trade, loss_cap + min(self.day_pnl, 0.0), equity - floor)
        lots = math.floor(budget / risk_per_lot) if budget > 0 else 0
        if lots < 1:
            return SizingDecision(0, "one lot risks more than the allowed loss")
        cash_lots = math.floor(self.p.max_premium_pct * equity / (premium * lot_size))
        lots = min(lots, cash_lots, self.p.max_lots)
        if lots < 1:
            return SizingDecision(0, "premium too expensive for the cash limit")
        return SizingDecision(lots, "ok")
