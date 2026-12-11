"""Synthetic intraday Nifty data for tests. It says nothing about real markets."""
from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_intraday(days: int = 60, start: str = "2026-01-05", seed: int = 7,
                       start_price: float = 25_000, bar_minutes: int = 5) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, periods=days)
    rows = []
    price = start_price
    per_bar_vol = 0.0010
    for d in dates:
        price *= 1 + rng.normal(0, 0.004)  # overnight gap
        drift = rng.normal(0, 0.00025)     # some days trend
        times = pd.date_range(d + pd.Timedelta(hours=9, minutes=15), d + pd.Timedelta(hours=15, minutes=25),
                              freq=f"{bar_minutes}min")
        for t in times:
            o = price
            c = o * (1 + drift + rng.normal(0, per_bar_vol))
            h = max(o, c) * (1 + abs(rng.normal(0, per_bar_vol / 3)))
            lo = min(o, c) * (1 - abs(rng.normal(0, per_bar_vol / 3)))
            rows.append((t, o, h, lo, c))
            price = c
    spot = pd.DataFrame(rows, columns=["datetime", "open", "high", "low", "close"]).set_index("datetime")
    vix = pd.Series(13 + rng.normal(0, 1, len(dates)).cumsum() * 0.2, index=dates, name="close").clip(9, 30)
    return spot, vix
