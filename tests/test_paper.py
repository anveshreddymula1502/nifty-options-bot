import datetime as dt

import pandas as pd
import pytest

from niftybot.condor import CondorParams, pick_strikes, run_condor_backtest
from niftybot.paper import PaperBook, fill_price, report, step
from niftybot.pricing import bs_price, years_to_expiry

EXP = dt.date(2026, 12, 15)      # Tuesday
NEXT = dt.date(2026, 12, 22)


class FakeKite:
    """Price-only fake. It has no order methods, so any attempt to trade would crash."""

    def __init__(self, spot=26000.0, vix=13.0):
        self.spot, self.vix, self.now = spot, vix, dt.datetime(2026, 12, 9, 9, 40)
        self.calls = []
        strikes = range(23000, 29001, 50)
        self.inst = [{"name": "NIFTY", "instrument_type": k, "strike": float(s), "expiry": e,
                      "tradingsymbol": f"NIFTY{e:%y%m%d}{s}{k}"}
                     for e in (EXP, NEXT) for s in strikes for k in ("CE", "PE")]
        self.inst.append({"name": "BANKNIFTY", "instrument_type": "CE", "strike": 50000.0, "expiry": EXP,
                          "tradingsymbol": "BN"})

    def instruments(self, exch):
        self.calls.append("instruments")
        return self.inst

    def ltp(self, keys):
        return {k: {"last_price": self.spot if "NIFTY" in k else self.vix} for k in keys}

    def _price(self, sym):
        i = next(x for x in self.inst if "NFO:" + x["tradingsymbol"] == sym)
        t = years_to_expiry(self.now, i["expiry"])
        return bs_price(self.spot, i["strike"], t, self.vix / 100, i["instrument_type"])

    def quote(self, syms):
        out = {}
        for s in syms:
            p = round(self._price(s), 2)
            out[s] = {"last_price": p, "depth": {"buy": [{"price": max(p - 0.5, 0.05), "quantity": 650}],
                                                 "sell": [{"price": p + 0.5, "quantity": 650}]}}
        return out

    def historical_data(self, token, a, b, interval):
        return [{"close": self.spot}]


def _book(tmp_path):
    return PaperBook(tmp_path / "paper")


def test_pick_strikes_one_expected_move_with_400_wings():
    legs = pick_strikes(26000, 0.13, 6 / 365, CondorParams())
    move = 26000 * 0.13 * (6 / 365) ** 0.5          # about 433 points
    assert legs.short_call >= 26000 + move and legs.short_call - (26000 + move) < 50
    assert legs.short_put <= 26000 - move and (26000 - move) - legs.short_put < 50
    assert legs.long_call == legs.short_call + 400 and legs.long_put == legs.short_put - 400


def test_fill_price_uses_bid_for_sells_and_ask_for_buys():
    q = {"last_price": 10, "depth": {"buy": [{"price": 9.5, "quantity": 100}], "sell": [{"price": 10.5, "quantity": 100}]}}
    assert fill_price(q, "SELL") == 9.5 and fill_price(q, "BUY") == 10.5
    empty = {"last_price": 10, "depth": {"buy": [], "sell": []}}
    assert fill_price(empty, "SELL") == 9.0 and fill_price(empty, "BUY") == 11.0


def test_opens_the_day_after_expiry_and_never_twice(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 9, 9, 40)        # Wednesday after the 8 Dec expiry
    msgs = step(k, k.now, book)
    pos = book.load()["open"]
    assert pos and pos["expiry"] == "2026-12-15" and "Opened" in msgs[0]
    assert pos["credit"] > 0 and 0 < pos["max_loss"] < 400 * 65
    sides = sorted((l["kind"], l["side"]) for l in pos["legs"])
    assert sides == [("CE", -1), ("CE", 1), ("PE", -1), ("PE", 1)]
    step(k, dt.datetime(2026, 12, 9, 10, 0), book)    # second check: just tracks it
    assert book.load()["traded_expiries"] == ["2026-12-15"]
    assert book.checks_file.exists()


def test_waits_mid_week_unless_forced(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 12, 10, 0)    # Saturday -> nothing
    assert step(k, k.now, book) == [] and book.load()["open"] is None
    k.now = dt.datetime(2026, 12, 14, 10, 0)    # Monday, 6 days after last expiry
    assert "Waiting" in step(k, k.now, book)[0] and book.load()["open"] is None
    step(k, k.now, book, force_entry=True)
    assert book.load()["open"]["expiry"] == "2026-12-15"


def test_no_entry_before_0935(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 9, 9, 20)
    assert step(k, k.now, book) == [] and book.load()["open"] is None


def test_quiet_week_closes_on_expiry_for_a_profit(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 9, 9, 40)
    step(k, k.now, book)
    k.now = dt.datetime(2026, 12, 15, 15, 16)      # expiry day, Nifty unchanged
    msgs = step(k, k.now, book)
    assert "closed on expiry day" in msgs[0]
    t = pd.read_csv(book.trades_file)
    assert len(t) == 1 and t.net_pnl[0] > 0
    assert book.load()["open"] is None


def test_big_move_loss_is_capped_by_protection(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 9, 9, 40)
    step(k, k.now, book)
    pos = book.load()["open"]
    k.spot = 24000.0                                  # crash far through both put strikes
    k.now = dt.datetime(2026, 12, 15, 15, 16)
    step(k, k.now, book)
    t = pd.read_csv(book.trades_file)
    assert t.net_pnl[0] < 0
    assert -t.net_pnl[0] <= pos["max_loss"] + 1000   # never much worse than the cap (charges + spreads)


def test_missed_expiry_is_settled_at_expiry_value(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    k.now = dt.datetime(2026, 12, 9, 9, 40)
    step(k, k.now, book)
    k.now = dt.datetime(2026, 12, 16, 9, 40)         # laptop was off on expiry day
    msgs = step(k, k.now, book)
    assert "settled at expiry" in msgs[0]
    t = pd.read_csv(book.trades_file)
    assert t.paid_to_close[0] == 0 and t.net_pnl[0] > 0          # all options expired worthless
    assert book.load()["open"]["expiry"] == "2026-12-22"          # and the next week opened


def test_report_and_no_order_methods(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    assert "No finished" in report(book)
    assert not hasattr(k, "place_order")


def test_condor_backtest_quiet_market_wins():
    idx = pd.date_range("2026-12-09 09:15", "2026-12-15 15:25", freq="5min")
    idx = idx[(idx.day_of_week < 5) & (idx.time >= dt.time(9, 15)) & (idx.time <= dt.time(15, 25))]
    df = pd.DataFrame({"open": 26000.0, "high": 26010.0, "low": 25990.0, "close": 26000.0}, index=idx)
    t = run_condor_backtest(df, None)
    assert len(t) == 1 and t.net_pnl[0] > 0 and t.expiry[0] == EXP


def test_risk_pot_blocks_a_week_that_could_lose_more_than_is_left(tmp_path):
    k, book = FakeKite(), _book(tmp_path)
    p = CondorParams(k_moves=0.75, wing=150)
    k.now = dt.datetime(2026, 12, 9, 9, 40)
    step(k, k.now, book, p, risk_pot=10000)
    assert book.load()["open"] is not None                      # worst case ~₹7-8K fits in ₹10K
    k.spot, k.now = 24000.0, dt.datetime(2026, 12, 15, 15, 16)  # big loss week
    step(k, k.now, book, p, risk_pot=10000)
    k.spot, k.now = 24000.0, dt.datetime(2026, 12, 16, 9, 40)
    msgs = step(k, k.now, book, p, risk_pot=10000)
    assert "Skipped" in msgs[0] and book.load()["open"] is None
