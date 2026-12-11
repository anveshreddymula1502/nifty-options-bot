"""Zerodha Kite Connect helpers: daily login and Nifty 50 index minute history.

Needs the `kiteconnect` package and a Kite Connect app (₹500/month for data).
Credentials come from environment variables, never from files in the repo:
  KITE_API_KEY, KITE_API_SECRET  -- from https://developers.kite.trade
  KITE_ACCESS_TOKEN              -- produced each trading day by `niftybot kite-login`

`kite-login --request-token ...` also saves the day's access token to the
`.kite_token` file in the project folder (git-ignored), so it does not have to be
set by hand. The token expires every morning; log in again each trading day.

Kite serves years of minute candles for the Nifty 50 index, which is far more
than Yahoo's 60 days. It does NOT serve history for expired option contracts,
so the backtest still models option premiums from the index.
"""
from __future__ import annotations

import datetime as dt
import os

import pandas as pd
from pathlib import Path

TOKEN_FILE = Path(__file__).resolve().parents[2] / ".kite_token"
INDIA_VIX_TOKEN = 264969   # NSE:INDIA VIX index instrument token
INDEX_TOKENS = {"NIFTY": 256265, "BANKNIFTY": 260105, "SENSEX": 265}

NIFTY50_TOKEN = 256265     # NSE:NIFTY 50 index instrument token
MAX_DAYS_PER_CALL = 60     # Kite allows 60 days of minute candles per request


def _client(with_token: bool = True):
    try:
        from kiteconnect import KiteConnect
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Install the Kite client first: pip install kiteconnect") from exc
    api_key = os.environ.get("KITE_API_KEY")
    if not api_key:
        raise SystemExit("Set KITE_API_KEY in your environment.")
    kite = KiteConnect(api_key=api_key)
    if with_token:
        token = os.environ.get("KITE_ACCESS_TOKEN")
        if not token and TOKEN_FILE.exists():
            token = TOKEN_FILE.read_text().strip()
        if not token:
            raise SystemExit("Set KITE_ACCESS_TOKEN (run `niftybot kite-login` first).")
        kite.set_access_token(token)
    return kite


def login_url() -> str:
    return _client(with_token=False).login_url()


def exchange_request_token(request_token: str) -> str:
    secret = os.environ.get("KITE_API_SECRET")
    if not secret:
        raise SystemExit("Set KITE_API_SECRET in your environment.")
    token = _client(with_token=False).generate_session(request_token, api_secret=secret)["access_token"]
    TOKEN_FILE.write_text(token)
    return token


def fetch_index_intraday(start: dt.date, end: dt.date, interval: str = "5minute", kite=None, index: str = "NIFTY") -> pd.DataFrame:
    kite = kite or _client()
    chunks, cursor = [], start
    while cursor <= end:
        stop = min(end, cursor + dt.timedelta(days=MAX_DAYS_PER_CALL - 1))
        rows = kite.historical_data(INDEX_TOKENS[index], cursor, stop, interval)
        if rows:
            chunks.append(pd.DataFrame(rows))
        cursor = stop + dt.timedelta(days=1)
    if not chunks:
        raise ValueError(f"Kite returned no {index} history")
    df = pd.concat(chunks, ignore_index=True)
    # Kite returns IST-aware timestamps; store naive IST like the rest of the data.
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    return df.set_index("date")[["open", "high", "low", "close"]]


def fetch_vix_daily(start: dt.date, end: dt.date, kite=None) -> pd.Series:
    """India VIX daily closes (Kite serves up to 2000 days of daily candles per call)."""
    kite = kite or _client()
    chunks, cursor = [], start
    while cursor <= end:
        stop = min(end, cursor + dt.timedelta(days=1900))
        rows = kite.historical_data(INDIA_VIX_TOKEN, cursor, stop, "day")
        if rows:
            chunks.append(pd.DataFrame(rows))
        cursor = stop + dt.timedelta(days=1)
    if not chunks:
        raise ValueError("Kite returned no India VIX history")
    df = pd.concat(chunks, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None).dt.normalize()
    return df.drop_duplicates("date").set_index("date")["close"].sort_index()
