"""Intraday spot data and daily India VIX, stored as CSV in naive IST time.

  data/NIFTY_<interval>.csv  columns: datetime, open, high, low, close
  data/INDIAVIX.csv          columns: date, close

`fetch_yahoo` downloads free data from Yahoo Finance. Yahoo only keeps about
60 days of 5-minute bars, so each fetch is MERGED into the existing file:
running it every few weeks slowly builds a longer history.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

REQUIRED = ["open", "high", "low", "close"]
SESSION_START = dt.time(9, 15)
SESSION_END = dt.time(15, 30)
IST = "Asia/Kolkata"


def _naive_ist(values) -> pd.DatetimeIndex:
    """Timestamps as naive IST. Accepts naive (assumed IST), tz-aware, or a mix of both."""
    out = []
    for v in values:
        t = pd.Timestamp(v)
        if t.tzinfo is not None:
            t = t.tz_convert(IST).tz_localize(None)
        out.append(t)
    return pd.DatetimeIndex(out)


def clean_intraday(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df.index = _naive_ist(df.index)
    df.index.name = "datetime"
    df = df[REQUIRED].astype(float).dropna()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    t = df.index.time
    df = df[(t >= SESSION_START) & (t < SESSION_END)]
    bad = (df["high"] < df[["open", "close"]].max(axis=1)) | (df["low"] > df[["open", "close"]].min(axis=1))
    return df[~bad]


def load_intraday(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, index_col="datetime", parse_dates=["datetime"])
    return clean_intraday(df)


def load_vix(path: str | Path) -> pd.Series:
    df = pd.read_csv(path, parse_dates=["date"])
    return df.set_index("date")["close"].astype(float).sort_index()


def save_intraday(df: pd.DataFrame, path: str | Path, merge: bool = True) -> pd.DataFrame:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if merge and path.exists():
        df = pd.concat([load_intraday(path), df])
    df = clean_intraday(df)
    df.to_csv(path)
    return df


def save_vix(s: pd.Series, path: str | Path, merge: bool = True) -> pd.Series:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    s = s.copy()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize() if getattr(s.index, "tz", None) else pd.to_datetime(s.index).normalize()
    if merge and path.exists():
        s = pd.concat([load_vix(path), s])
    s = s[~s.index.duplicated(keep="last")].sort_index().dropna()
    s.rename("close").rename_axis("date").to_frame().to_csv(path)
    return s


def fetch_yahoo(interval: str = "5m", period: str = "60d") -> tuple[pd.DataFrame, pd.Series]:
    """Nifty 50 spot (^NSEI) intraday bars and India VIX (^INDIAVIX) daily closes."""
    try:
        import yfinance as yf
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit('Install the data extra first: pip install -e ".[data]"') from exc
    spot = yf.Ticker("^NSEI").history(interval=interval, period=period, auto_adjust=False)
    if spot.empty:
        raise SystemExit("Yahoo returned no Nifty data; try again later.")
    vix = yf.Ticker("^INDIAVIX").history(interval="1d", period="2y", auto_adjust=False)["Close"]
    return clean_intraday(spot), vix
