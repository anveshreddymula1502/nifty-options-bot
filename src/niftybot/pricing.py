"""Black-Scholes option prices and weekly-expiry helpers.

The backtest has no real historical option prices (they are not freely
available for expired contracts), so it models the premium of the option the
bot would buy from the Nifty spot price, time to expiry and India VIX. This
ignores the bid-ask spread (charged separately as slippage), the volatility
skew, and intraday IV changes such as the IV crush after big events.
"""
from __future__ import annotations

import datetime as dt
import math

MINUTES_PER_YEAR = 365.0 * 24 * 60
EXPIRY_TIME = dt.time(15, 30)
RISK_FREE = 0.065


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_price(spot: float, strike: float, t_years: float, iv: float, kind: str, r: float = RISK_FREE) -> float:
    """European option price. kind is "CE" (call) or "PE" (put)."""
    kind = kind.upper()
    if kind not in ("CE", "PE"):
        raise ValueError(f"kind must be CE or PE, got {kind!r}")
    intrinsic = max(0.0, spot - strike) if kind == "CE" else max(0.0, strike - spot)
    if t_years <= 0 or iv <= 0:
        return max(intrinsic, 0.05)
    sd = iv * math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (r + 0.5 * iv * iv) * t_years) / sd
    d2 = d1 - sd
    disc = math.exp(-r * t_years)
    if kind == "CE":
        price = spot * _norm_cdf(d1) - strike * disc * _norm_cdf(d2)
    else:
        price = strike * disc * _norm_cdf(-d2) - spot * _norm_cdf(-d1)
    return max(price, intrinsic * disc, 0.05)  # NSE tick is ₹0.05


# Nifty weekly options expired on Thursdays until 28 Aug 2025 and on Tuesdays from
# 2 Sep 2025 (NSE moved its weekly expiry day). Used when expiry_weekday is None.
TUESDAY_EXPIRY_FROM = dt.date(2025, 8, 29)


def nifty_expiry_weekday(day: dt.date) -> int:
    return 3 if day < TUESDAY_EXPIRY_FROM else 1


def next_expiry(day: dt.date, expiry_weekday: int | None = None) -> dt.date:
    """The weekly expiry on or after `day`. None = follow NSE's history (Thursday,
    then Tuesday from Sep 2025). Exchange holidays are ignored."""
    wd = nifty_expiry_weekday(day) if expiry_weekday is None else expiry_weekday
    return day + dt.timedelta(days=(wd - day.weekday()) % 7)


def years_to_expiry(now: dt.datetime, expiry: dt.date) -> float:
    end = dt.datetime.combine(expiry, EXPIRY_TIME)
    minutes = (end - now.replace(tzinfo=None)).total_seconds() / 60.0
    return max(minutes, 0.0) / MINUTES_PER_YEAR


def atm_strike(spot: float, step: int = 50) -> int:
    return int(round(spot / step) * step)
