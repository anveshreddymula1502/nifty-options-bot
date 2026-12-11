"""Performance summary for a backtest."""
from __future__ import annotations

import math

import pandas as pd

from .backtest import BacktestResult


def summarize(result: BacktestResult, starting_capital: float) -> dict:
    eq = result.equity
    trades = result.trades_frame()
    final = float(eq.iloc[-1]) if len(eq) else starting_capital
    daily = eq.diff().fillna(eq.iloc[0] - starting_capital) if len(eq) else pd.Series(dtype=float)
    drawdown = eq / eq.cummax().clip(lower=starting_capital) - 1 if len(eq) else pd.Series(dtype=float)
    n = len(trades)
    wins = trades[trades["net_pnl"] > 0] if n else trades
    losses = trades[trades["net_pnl"] <= 0] if n else trades
    gross_win = wins["net_pnl"].sum() if n else 0.0
    gross_loss = -losses["net_pnl"].sum() if n else 0.0
    stops = pd.Series(result.day_stops).value_counts().to_dict() if result.day_stops else {}
    return {
        "period": f"{eq.index[0].date()} to {eq.index[-1].date()}" if len(eq) else "n/a",
        "trading_days": int(len(eq)),
        "final_equity": round(final, 0),
        "total_return_pct": round((final / starting_capital - 1) * 100, 2),
        "max_drawdown_pct": round(float(drawdown.min()) * 100, 2) if len(drawdown) else 0.0,
        "green_days": int((daily > 0).sum()),
        "red_days": int((daily < 0).sum()),
        "flat_days": int((daily == 0).sum()),
        "best_day": round(float(daily.max()), 0) if len(daily) else 0,
        "worst_day": round(float(daily.min()), 0) if len(daily) else 0,
        "sharpe_daily": round(float(daily.mean() / daily.std() * math.sqrt(252)), 2) if len(daily) > 1 and daily.std() > 0 else None,
        "trades": n,
        "win_rate_pct": round(len(wins) / n * 100, 1) if n else None,
        "avg_win": round(float(wins["net_pnl"].mean()), 0) if len(wins) else None,
        "avg_loss": round(float(losses["net_pnl"].mean()), 0) if len(losses) else None,
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss > 0 else None,
        "total_costs": round(float(trades["costs"].sum()), 0) if n else 0.0,
        "trades_premium_up_5pct": int((trades["premium_return_pct"] >= 5).sum()) if n else 0,
        "trades_premium_up_50pct": int((trades["premium_return_pct"] >= 50).sum()) if n else 0,
        "trades_premium_up_100pct": int((trades["premium_return_pct"] >= 100).sum()) if n else 0,
        "best_trade_premium_pct": round(float(trades["premium_return_pct"].max()), 1) if n else None,
        "exit_reasons": trades["exit_reason"].value_counts().to_dict() if n else {},
        "days_stopped_early": stops,
        "withdrawals": len(result.withdrawals),
        "total_withdrawn": round(result.total_withdrawn, 0),
        "balance_plus_withdrawn": round(final + result.total_withdrawn, 0),
        "kill_switch_hit": str(result.halted_on) if result.halted_on is not None else "no",
    }


def format_summary(s: dict) -> str:
    width = max(len(k) for k in s)
    return "\n".join(f"{k.ljust(width)}  {v}" for k, v in s.items())
