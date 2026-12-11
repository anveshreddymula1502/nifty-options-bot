import datetime as dt
import math

import pandas as pd
import pytest

from niftybot.backtest import Instrument, run_backtest
from niftybot.config import load_settings
from niftybot.costs import OptionCostModel
from niftybot.pricing import atm_strike, bs_price, next_expiry, years_to_expiry
from niftybot.risk import DayRiskManager, RiskParams
from niftybot.sample_data import synthetic_intraday
from niftybot.strategy import StrategyParams, ema, prepare_day


# ---------- costs ----------

def test_option_costs_one_lot_round_trip():
    c = OptionCostModel()
    buy = c.order_cost(100, 65, "BUY")
    sell = c.order_cost(110, 65, "SELL")
    # buy: 20 brokerage + 0.03553% txn + stamp 0.003% + GST on (20 + txn + sebi)
    txn_b = 6500 * 0.0003553
    assert buy == pytest.approx(20 + txn_b + 6500 * 1e-6 + 6500 * 0.00003 + 0.18 * (20 + txn_b + 6500 * 1e-6))
    txn_s = 7150 * 0.0003553
    assert sell == pytest.approx(20 + txn_s + 7150 * 1e-6 + 7150 * 0.0015 + 0.18 * (20 + txn_s + 7150 * 1e-6))
    assert 50 < buy + sell < 70  # roughly ₹60 a round trip for one lot of a ₹100 option


def test_cost_rejects_bad_side():
    with pytest.raises(ValueError):
        OptionCostModel().order_cost(100, 65, "HOLD")


# ---------- pricing ----------

def test_put_call_parity():
    s, k, t, iv, r = 25_000, 25_050, 3 / 365, 0.13, 0.065
    ce, pe = bs_price(s, k, t, iv, "CE", r), bs_price(s, k, t, iv, "PE", r)
    assert ce - pe == pytest.approx(s - k * math.exp(-r * t), abs=0.01)


def test_expired_option_is_intrinsic():
    assert bs_price(25_100, 25_000, 0, 0.13, "CE") == 100
    assert bs_price(25_100, 25_000, 0, 0.13, "PE") == 0.05  # floored at one tick


def test_atm_weekly_premium_is_realistic():
    # ATM Nifty with ~3 days left and VIX 13 trades roughly ₹120-180
    p = bs_price(25_000, 25_000, 3 / 365, 0.13, "CE")
    assert 100 < p < 200


def test_next_expiry_is_tuesday():
    assert next_expiry(dt.date(2026, 12, 11)) == dt.date(2026, 12, 15)  # Friday -> Tuesday
    assert next_expiry(dt.date(2026, 12, 15)) == dt.date(2026, 12, 15)  # expiry day itself
    assert years_to_expiry(dt.datetime(2026, 12, 15, 15, 30), dt.date(2026, 12, 15)) == 0
    assert atm_strike(25_024) == 25_000 and atm_strike(25_026) == 25_050


# ---------- risk ----------

def _rm(**kw):
    return DayRiskManager(RiskParams(**kw))


def test_sizing_respects_per_trade_risk():
    rm = _rm(risk_per_trade=1500, max_lots=10, max_premium_pct=1.0)
    # premium 100, stop 75 -> 25 x 65 = 1625 per lot + costs > 1500 -> refused
    assert rm.size_entry(equity=150_000, premium=100, stop_premium=75, lot_size=65,
                         round_trip_cost_per_lot=60).lots == 0
    # premium 40, stop 30 -> 650 + 60 = 710 per lot -> 2 lots
    assert rm.size_entry(equity=150_000, premium=40, stop_premium=30, lot_size=65,
                         round_trip_cost_per_lot=60).lots == 2


def test_daily_loss_cap_shrinks_and_stops_sizing():
    rm = _rm(risk_per_trade=1500, daily_loss_cap=2000, max_lots=10, max_premium_pct=1.0)
    rm.record_trade(-1400)  # 600 left today
    d = rm.size_entry(equity=150_000, premium=40, stop_premium=30, lot_size=65, round_trip_cost_per_lot=60)
    assert d.lots == 0  # 710 per lot > 600 left
    rm.record_trade(-700)
    assert rm.day_stop_reason() == "daily loss cap reached"
    rm.new_day()
    assert rm.day_stop_reason() is None


def test_daily_profit_target_stops_new_trades():
    rm = _rm(daily_profit_target=3000)
    rm.record_trade(3100)
    d = rm.size_entry(equity=150_000, premium=40, stop_premium=30, lot_size=65, round_trip_cost_per_lot=60)
    assert d.lots == 0 and d.reason == "daily profit target reached"


def test_kill_switch_latches_across_days():
    rm = _rm()
    assert not rm.check_kill_switch(130_000)
    assert rm.check_kill_switch(127_500)
    rm.new_day()
    assert rm.check_kill_switch(150_000)
    assert rm.day_stop_reason() == "kill switch active"


def test_cash_limit_caps_lots():
    rm = _rm(risk_per_trade=100_000, daily_loss_cap=100_000, max_lots=10, max_premium_pct=0.10)
    d = rm.size_entry(equity=150_000, premium=100, stop_premium=75, lot_size=65, round_trip_cost_per_lot=60)
    assert d.lots == 2  # 15,000 / 6,500


# ---------- strategy ----------

def _day(prices, start="2026-12-14 09:15", minutes=5):
    idx = pd.date_range(start, periods=len(prices), freq=f"{minutes}min")
    df = pd.DataFrame({"open": prices, "close": prices}, index=idx)
    df["high"] = df["close"] + 2
    df["low"] = df["close"] - 2
    return df


def test_breakout_signal_only_after_opening_range():
    prices = [25_000, 25_010, 24_995] + [25_000] * 3 + [25_060, 25_080] + [25_080] * 60
    day = _day(prices)
    out = prepare_day(day, ema(day["close"], 20), StrategyParams())
    assert (out["signal"].iloc[:3] == 0).all()
    assert out["signal"].iloc[6] == 1


def test_wide_opening_range_is_skipped():
    prices = [25_000, 25_400, 25_000] + [25_500] * 60
    day = _day(prices)
    out = prepare_day(day, ema(day["close"], 20), StrategyParams(max_range_pct=0.01))
    assert (out["signal"] == 0).all()


# ---------- backtest ----------

@pytest.fixture(scope="module")
def synth_result():
    spot, vix = synthetic_intraday(days=80, seed=3)
    risk = RiskParams()
    res = run_backtest(spot, vix, StrategyParams(), risk)
    return res, risk


def test_backtest_runs_and_closes_every_trade_intraday(synth_result):
    res, _ = synth_result
    tf = res.trades_frame()
    assert len(tf) > 0
    assert (pd.to_datetime(tf["exit_time"]).dt.date == tf["date"]).all()
    assert (pd.to_datetime(tf["exit_time"]).dt.time <= dt.time(15, 20)).all()


def test_backtest_respects_daily_limits(synth_result):
    res, risk = synth_result
    tf = res.trades_frame()
    per_day = tf.groupby("date")
    assert per_day.size().max() <= risk.max_trades_per_day
    # Losses can exceed the cap only through slippage/gaps on the last trade, by a small amount.
    assert per_day["net_pnl"].sum().min() > -risk.daily_loss_cap * 1.5
    # No trade starts after the day's realized P&L reached the profit target.
    for _, g in per_day:
        g = g.sort_values("entry_time")
        before = g["net_pnl"].cumsum().shift(fill_value=0)
        assert (before < risk.daily_profit_target).all()
        assert (before > -risk.daily_loss_cap).all()


def test_trend_day_makes_money_on_calls():
    prices = [25_000, 25_010, 24_995, 25_000] + [25_000 + 15 * i for i in range(1, 70)]
    spot = _day(prices)
    res = run_backtest(spot, None, StrategyParams(), RiskParams())
    tf = res.trades_frame()
    assert len(tf) >= 1 and tf.iloc[0]["kind"] == "CE"
    assert tf["net_pnl"].sum() > 0


def test_default_config_loads():
    s = load_settings("config/config.toml")
    assert s.instrument.lot_size == 65
    assert s.risk.daily_loss_cap == 2000
    assert s.risk.kill_level == 127_500


def test_prior_close_filter_blocks_calls_below_yesterday():
    prices = [25_000, 25_010, 24_995] + [25_000] * 3 + [25_060, 25_080] + [25_080] * 60
    day = _day(prices)
    p = StrategyParams(prior_close_filter=True)
    assert (prepare_day(day, ema(day["close"], 20), p, prev_close=25_200)["signal"] == 0).all()
    assert (prepare_day(day, ema(day["close"], 20), p, prev_close=24_900)["signal"] == 1).any()


def test_one_trade_per_side_per_day():
    # Breaks out, falls back inside the range (exit), then breaks out again: only one CE trade.
    prices = ([25_000, 25_010, 24_995] + [25_000] * 3 + [25_060, 25_080, 25_000, 24_990]
              + [25_080, 25_100] + [25_100] * 55)
    res = run_backtest(_day(prices), None, StrategyParams(one_trade_per_side=True), RiskParams(daily_loss_cap=10_000))
    assert (res.trades_frame()["kind"] == "CE").sum() <= 1
    res2 = run_backtest(_day(prices), None, StrategyParams(one_trade_per_side=False), RiskParams(daily_loss_cap=10_000))
    assert (res2.trades_frame()["kind"] == "CE").sum() == 2


def test_10k_config_loads():
    s = load_settings("config/config_10k.toml")
    assert s.risk.starting_capital == 10_000
    assert s.risk.kill_level == 7_500
    assert (s.risk.risk_per_trade, s.risk.daily_loss_cap, s.risk.daily_profit_target) == (800, 1000, 2000)
    assert s.risk.max_trades_per_day == 2 and s.risk.max_lots == 1
    assert s.strategy.stop_pct == 0.25


# ---------- balance-based sizing (versions 3 and 4) ----------

def test_balance_mode_risk_follows_balance():
    p = RiskParams(starting_capital=10_000, sizing_mode="balance", risk_frac=0.25, daily_loss_frac=0.25,
                   max_premium_pct=1.0, max_lots=1000, max_loss_pct=0.25)
    rm = DayRiskManager(p)
    rm.new_day(10_000)
    small = rm.size_entry(equity=10_000, premium=30, stop_premium=22.5, lot_size=65, round_trip_cost_per_lot=55)
    rm2 = DayRiskManager(p)
    rm2.new_day(40_000)
    big = rm2.size_entry(equity=40_000, premium=30, stop_premium=22.5, lot_size=65, round_trip_cost_per_lot=55)
    assert big.lots > small.lots >= 1
    assert small.lots * 30 * 65 <= 10_000  # never more premium than the balance


def test_derisk_cuts_size_in_drawdown():
    p = RiskParams(starting_capital=10_000, sizing_mode="balance", risk_frac=0.20, daily_loss_frac=1.0,
                   derisk=[[0.15, 0.5]], max_premium_pct=1.0, max_lots=1000, max_loss_pct=0.9)
    rm = DayRiskManager(p)
    rm.check_kill_switch(20_000)   # peak 20k
    rm.new_day(20_000)
    full = rm.size_entry(equity=20_000, premium=20, stop_premium=15, lot_size=65, round_trip_cost_per_lot=50).lots
    rm.check_kill_switch(16_000)   # 20% below the peak
    rm.new_day(16_000)
    cut = rm.size_entry(equity=16_000, premium=20, stop_premium=15, lot_size=65, round_trip_cost_per_lot=50).lots
    assert cut < full * 16 / 20  # more than the plain balance drop


def test_profit_lock_stops_after_giving_back_half():
    p = RiskParams(starting_capital=10_000, sizing_mode="balance", lock_from=2.0, lock_frac=0.5, max_loss_pct=0.25)
    rm = DayRiskManager(p)
    assert not rm.check_kill_switch(18_000)          # lock not active below 2x
    assert not rm.check_kill_switch(30_000)          # peak 30k -> floor 20k
    assert rm.lock_floor() == 20_000
    assert not rm.check_kill_switch(20_500)
    assert rm.check_kill_switch(19_900)


def test_fixed_mode_unchanged_by_new_fields():
    rm = DayRiskManager(RiskParams())
    rm.new_day(150_000)
    assert rm.size_entry(equity=150_000, premium=40, stop_premium=30, lot_size=65,
                         round_trip_cost_per_lot=60).lots == 2


@pytest.mark.parametrize("name", ["config/config_10k_v3.toml", "config/config_10k_v4.toml", "config/config_10k_v5.toml"])
def test_saved_versions_load(name):
    s = load_settings(name)
    assert s.risk.sizing_mode == "balance" and s.risk.kill_level == 7_500


# ---------- withdrawal suggestions ----------

def test_withdrawal_suggested_only_above_trigger():
    rm = DayRiskManager(RiskParams(starting_capital=10_000, withdraw_trigger=1.5, withdraw_frac=1.0))
    assert rm.withdrawal_suggestion(14_900) == 0
    assert rm.withdrawal_suggestion(15_632) == 5_600   # everything above ₹10,000, to the nearest ₹100
    half = DayRiskManager(RiskParams(starting_capital=10_000, withdraw_trigger=1.5, withdraw_frac=0.5))
    assert half.withdrawal_suggestion(16_000) == 3_000
    off = DayRiskManager(RiskParams(starting_capital=10_000))
    assert off.withdrawal_suggestion(50_000) == 0


def test_withdrawal_resets_peak_so_it_is_not_a_drawdown():
    rm = DayRiskManager(RiskParams(starting_capital=10_000, sizing_mode="balance", derisk=[[0.15, 0.5]],
                                   withdraw_trigger=1.5, withdraw_frac=1.0))
    rm.check_kill_switch(16_000)
    rm.record_withdrawal(10_000)
    assert rm.peak == 10_000 and rm._risk_frac() == rm.p.risk_frac


def test_backtest_takes_withdrawals_out_of_the_balance():
    prices = [25_000, 25_010, 24_995, 25_000] + [25_000 + 15 * i for i in range(1, 70)]
    risk = RiskParams(starting_capital=10_000, sizing_mode="balance", max_premium_pct=1.0, max_lots=1000,
                      max_loss_pct=0.25, withdraw_trigger=1.05, withdraw_frac=1.0)
    res = run_backtest(_day(prices), None, StrategyParams(), risk)
    assert len(res.withdrawals) == 1
    w = res.withdrawals[0]
    assert res.equity.iloc[-1] == pytest.approx(w["balance_after"])
    assert w["balance_before"] - w["amount"] == pytest.approx(w["balance_after"])


def test_v5_withdraws_above_11k():
    s = load_settings("config/config_10k_v5.toml")
    rm = DayRiskManager(s.risk)
    assert rm.withdrawal_suggestion(10_900) == 0
    assert rm.withdrawal_suggestion(13_488) == 3_500


# ---------- zero-to-hero side bet ----------

from niftybot.zerohero import ZeroHeroParams, run_zero_hero


def test_zero_hero_off_by_default_and_in_v3():
    assert ZeroHeroParams().enabled is False
    s = load_settings("config/config_10k_v3.toml")
    assert s.zero_hero.enabled is False and s.zero_hero.budget_per_expiry == 500
    assert load_settings("config/config.toml").zero_hero.enabled is False


def test_zero_hero_trades_only_on_expiry_day_within_budget():
    prices = [25_000, 25_010, 24_995, 25_000] + [25_000 + 15 * i for i in range(1, 70)]
    expiry = _day(prices, start="2026-12-15 09:15")      # Tuesday
    other = _day(prices, start="2026-12-14 09:15")       # Monday
    res = run_zero_hero(pd.concat([other, expiry]), None, StrategyParams(prior_close_filter=False), ZeroHeroParams())
    df = res.frame()
    assert list(df["date"]) == [dt.date(2026, 12, 15)]
    row = df.iloc[0]
    assert row["traded"] and row["kind"] == "CE" and row["strike"] > row["spot"]   # out of the money
    assert row["paid"] <= 500 and row["lots"] == 1
    assert row["net_pnl"] > 0                                                     # strong trend day pays off


def test_zero_hero_loss_is_limited_to_premium_paid():
    # Breaks out then reverses all day: the option dies, loss = premium + costs.
    prices = [25_000, 25_010, 24_995, 25_000, 25_050, 25_060] + [25_060 - 20 * i for i in range(1, 70)]
    res = run_zero_hero(_day(prices, start="2026-12-15 09:15"), None, StrategyParams(prior_close_filter=False),
                        ZeroHeroParams())
    row = res.frame().iloc[0]
    assert row["traded"] and row["net_pnl"] < 0
    assert -row["net_pnl"] <= row["paid"] + row["costs"] + 1


def test_clean_intraday_handles_kite_tz_aware_and_mixed_timestamps():
    import datetime as _dt
    from niftybot.data import clean_intraday
    ist = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
    aware = [_dt.datetime(2026, 12, 10, 9, 15, tzinfo=ist), _dt.datetime(2026, 12, 10, 9, 20, tzinfo=ist)]
    naive = [pd.Timestamp("2026-12-09 09:15")]
    rows = {"open": [1.0] * 3, "high": [2.0] * 3, "low": [0.5] * 3, "close": [1.5] * 3}
    df = pd.DataFrame(rows, index=naive + aware)
    out = clean_intraday(df)
    assert out.index.tz is None
    assert list(out.index.strftime("%Y-%m-%d %H:%M")) == ["2026-12-09 09:15", "2026-12-10 09:15", "2026-12-10 09:20"]


def test_expiry_day_follows_nse_history():
    assert next_expiry(dt.date(2024, 6, 10)) == dt.date(2024, 6, 13)    # Monday -> Thursday (old rule)
    assert next_expiry(dt.date(2025, 8, 28)) == dt.date(2025, 8, 28)    # last Thursday expiry
    assert next_expiry(dt.date(2025, 8, 29)) == dt.date(2025, 9, 2)     # first Tuesday expiry
    assert next_expiry(dt.date(2024, 6, 10), 1) == dt.date(2024, 6, 11)  # explicit weekday still works
    assert load_settings("config/config.toml").instrument.expiry_weekday is None
