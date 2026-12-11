"""Zerodha Kite Connect helpers: daily login and Nifty 50 index minute history.

Needs the `kiteconnect` package and a Kite Connect app (₹500/month for data).
Credentials come from environment variables, never from files in the repo:
  KITE_API_KEY, KITE_API_SECRET  -- from https://developers.kite.trade
  KITE_ACCESS_TOKEN              -- produced each trading day by `niftybot kite-login`

Kite serves years of minute candles for the Nifty 50 index, which is far more
than Yahoo's 60 days. It does NOT serve history for expired option contracts,
so the backtest still models option premiums from the index.
"""
from __future__ import annotations

import datetime as dt
import os

import pandas as pd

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
    return _client(with_token=False).generate_session(request_token, api_secret=secret)["access_token"]


def fetch_index_intraday(start: dt.date, end: dt.date, interval: str = "5minute", kite=None) -> pd.DataFrame:
    kite = kite or _client()
    chunks, cursor = [], start
    while cursor <= end:
        stop = min(end, cursor + dt.timedelta(days=MAX_DAYS_PER_CALL - 1))
        rows = kite.historical_data(NIFTY50_TOKEN, cursor, stop, interval)
        if rows:
            chunks.append(pd.DataFrame(rows))
        cursor = stop + dt.timedelta(days=1)
    if not chunks:
        raise ValueError("Kite returned no Nifty history")
    df = pd.concat(chunks, ignore_index=True).set_index("date")
    return df[["open", "high", "low", "close"]]
