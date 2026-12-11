"""Opening-range breakout on Nifty spot, traded by buying ATM weekly options.

Each day:
  * The opening range is the high and low of the first `opening_range_min`
    minutes (09:15 to 09:30 by default).
  * A long signal (buy a call, CE) is a bar that closes above the range high by
    at least `min_break_pct`, with the close above its EMA. A short signal (buy
    a put, PE) is the mirror image.
  * Days whose opening range is already wider than `max_range_pct` are skipped:
    the big move has happened and option premiums are already pumped.
  * Optional filters for the strongest setups only: a strong breakout bar
    (`min_body_pct`), direction agreeing with yesterday's close
    (`prior_close_filter`), and one try per side per day (`one_trade_per_side`).
  * No new entries after `last_entry`. Everything is squared off at `square_off`.

Signals are read on a bar's close and filled at the next bar's open.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import pandas as pd

MARKET_OPEN = dt.time(9, 15)


@dataclass(frozen=True)
class StrategyParams:
    opening_range_min: int = 15
    ema_n: int = 20
    min_break_pct: float = 0.0005
    max_range_pct: float = 0.012
    last_entry: str = "14:30"
    square_off: str = "15:15"
    stop_pct: float = 0.25
    target_pct: float = 0.0
    trail_after_pct: float = 0.20
    trail_pct: float = 0.15
    exit_on_range_reentry: bool = True
    # "Strongest setups only" filters
    one_trade_per_side: bool = True     # after a CE (or PE) trade, no second CE (or PE) that day
    min_body_pct: float = 0.0           # breakout bar body must be at least this share of spot
    prior_close_filter: bool = True     # CE only above yesterday's close, PE only below

    @property
    def last_entry_time(self) -> dt.time:
        return dt.time.fromisoformat(self.last_entry)

    @property
    def square_off_time(self) -> dt.time:
        return dt.time.fromisoformat(self.square_off)


def prepare_day(day: pd.DataFrame, ema: pd.Series, p: StrategyParams,
                prev_close: float | None = None) -> pd.DataFrame:
    """Add opening range, EMA and a `signal` column (+1 CE, -1 PE, 0 none) to one day's bars.

    `day` has a DatetimeIndex (bar start times) and open/high/low/close columns.
    `ema` is the EMA of close computed over the whole history, so it is warm at the open.
    """
    df = day.copy()
    df["ema"] = ema.reindex(df.index)
    start = dt.datetime.combine(df.index[0].date(), MARKET_OPEN)
    or_end = pd.Timestamp(start + dt.timedelta(minutes=p.opening_range_min))
    if df.index.tz is not None:
        or_end = or_end.tz_localize(df.index.tz)
    in_range = df.index < or_end
    df["signal"] = 0
    if in_range.sum() == 0 or (~in_range).sum() == 0:
        df["or_high"] = float("nan")
        df["or_low"] = float("nan")
        return df
    or_high = df.loc[in_range, "high"].max()
    or_low = df.loc[in_range, "low"].min()
    df["or_high"] = or_high
    df["or_low"] = or_low
    first_open = df["open"].iloc[0]
    if (or_high - or_low) / first_open > p.max_range_pct:
        return df

    times = pd.Series([t.time() for t in df.index], index=df.index)
    can_enter = (~in_range) & (times <= p.last_entry_time)
    up = (df["close"] > or_high * (1 + p.min_break_pct)) & (df["close"] > df["ema"])
    down = (df["close"] < or_low * (1 - p.min_break_pct)) & (df["close"] < df["ema"])
    if p.min_body_pct > 0:
        body = (df["close"] - df["open"]) / df["open"]
        up &= body >= p.min_body_pct
        down &= body <= -p.min_body_pct
    if p.prior_close_filter and prev_close is not None:
        up &= df["close"] > prev_close
        down &= df["close"] < prev_close
    df.loc[can_enter & up, "signal"] = 1
    df.loc[can_enter & down, "signal"] = -1
    return df


def ema(series: pd.Series, n: int) -> pd.Series:
    return series.ewm(span=n, adjust=False).mean()
