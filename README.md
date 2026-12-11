# Nifty intraday options bot

An intraday bot that buys at-the-money Nifty weekly options on strong breakouts, with hard daily profit and loss caps. Built for ₹1.5 lakh of capital with a 15% account loss limit. Sister project of `mcx-trend-bot`, and uses the same structure.

**Status: phase 1 (backtesting only).** Nothing here places orders.

## How it trades

| Part | Rule |
| --- | --- |
| Market | Nifty 50 weekly options (lot size 65, expiry Tuesday), ATM strike |
| Setup | Opening range = high and low of 09:15 to 09:30. Skip the day if that range is wider than 1.2% of spot. |
| Entry | A 5-minute close above the range high (by 0.05%), above the 20-bar EMA and above yesterday's close: buy a call (CE). Mirror image: buy a put (PE). Filled at the next bar's open. No entries after 14:30. |
| Selectivity | At most 2 trades a day, and at most one call and one put attempt a day. No fixed profit target. |
| Stop | Exit if the premium falls 25% below entry |
| Exit | Winners run: once the premium is up 20%, trail 15% below the best premium. Also exit if spot closes back inside the opening range. Square off everything at 15:15. |
| Size | At most ₹1,500 lost at the stop per trade (incl. costs), at most 30% of equity in premium, at most 4 lots |
| Daily caps | Stop for the day at +₹3,000 realized profit, at -₹2,000 realized loss, or after 2 trades. A trade is also sized so it can't take the day past the loss cap. |
| Kill switch | If equity falls to ₹1,27,500 (15% loss), stop trading until a human restarts it |

All of these are in `config/config.toml`.

### ₹10,000 learning account (`config/config_10k.toml`)

The same strategy with limits sized for ₹10,000. These were chosen by risk logic, not by the best backtest. The 59-day tests were too small to pick between settings.

| Limit | Value |
| --- | --- |
| Risk per trade | ₹800 (8%), 1 lot only |
| Daily loss cap | ₹1,000 (10%) |
| Daily profit stop | ₹2,000 (20%) |
| Trades per day | at most 2 |
| Account stop | ₹7,500 equity (25% loss). 15% would stop after about two losses. |

On the 59 days it made 9 trades and ended at ₹12,288 (+23%), with a -12% worst drawdown. Without the single best trade it was about flat. Paper trade it first, and if it hits the account stop, review before restarting.

### ₹10,000 versions 3 and 4: reinvesting profits (saved for the Kite data test)

Both size every trade from the **current balance** (`sizing_mode = "balance"`), so profits are reinvested.

| | Version 3 (`config_10k_v3.toml`) | Version 4 (`config_10k_v4.toml`) |
| --- | --- | --- |
| Risk per trade | 25% of the balance | 15% of the balance |
| Cash per trade | up to the whole balance | up to the whole balance |
| Daily loss / profit stop | 25% / 50% of the day's starting balance | 20% / 50% |
| After losses | no change | half size at 15% below the peak, quarter size at 30% below |
| Lock in gains | none | once the balance reaches ₹20,000, stop if half the gains are given back |
| Account stop | ₹7,500 | ₹7,500 |
| Withdrawals | none (a daily withdrawal check was tried and switched off; see below) | none |
| 59-day result | ₹20,647 (+106%), but it peaked at ₹70,778 and then fell 74% | ₹13,599 (+36%), worst drop -26% |
| With worse fills (1 point slippage) | ₹7,861 (-21%) | ₹12,388 (+24%) |

Version 3 is the chosen setting for now. Its result depended on the order of a few big trades. Version 4 is the safer alternative.

### ₹10,000 version 5: fixed base (`config_10k_v5.toml`)

Version 3's sizing and downside limits, but each evening everything above ₹10,000 is withdrawn once the balance reaches ₹11,000. On the 59 days it banked ₹6,400 in two withdrawals, then one losing trade on 29 Sep (-₹2,643) took the balance below the ₹7,500 account stop after 8 trades. Total ₹12,823 (+28%); with worse fills ₹9,676. With 25% of the balance at risk per trade and a fixed ₹10,000 base, roughly one bad trade reaches the account stop.

### Zero-to-hero side bet (`[zero_hero]` in `config_10k_v3.toml`, switched off)

On each Tuesday expiry day, at the first breakout signal before 1 PM, buy 1 lot of the out-of-the-money option priced closest to ₹5, with at most ₹500 per expiry day. There's no stop-loss, because the most it can lose is what was paid. Once the option reaches 3x, a trailing stop keeps at least half of its best price. Everything is sold at 15:15. It has its own budget and doesn't touch the main balance.

On the 10 expiry days in our data: ₹3,863 paid, net +₹2,613, 7 wins, best 6x. **Don't trust this number.** The backtest estimates prices from India VIX, which suits options near the current Nifty level. Real far-out-of-the-money options on expiry day usually cost more. With prices 30% higher (`zero-hero --force --iv-bump 1.3`), the result is -₹167. It stays off until paper trading on real Kite prices shows it's positive.

```powershell
.venv\Scripts\python -m niftybot.cli --config config/config_10k_v3.toml zero-hero --force
```

**Optional withdrawal check (off).** Any setting can add `withdraw_trigger` and `withdraw_frac` to its `[risk]` section. Each evening the bot then suggests withdrawing part of the gains once the balance reaches the trigger. For version 3, a trigger of 1.5 with frac 1.0 (at ₹15,000, take everything above ₹10,000) gave ₹11,000 withdrawn + ₹7,745 left = ₹18,745, or ₹13,795 with worse fills. It also cut trades from 56 to 19, because the smaller balance couldn't afford many signals and ended up too close to the account stop. It was switched off on 11 Dec 2026. Neither is proven: both are waiting for the 3-year test on Kite data.

## Costs modelled

Zerodha options charges ([source](https://zerodha.com/charges), Dec 2026): ₹20 per order, STT 0.15% of premium on sells (raised from 0.1% on 1 Apr 2026), NSE transaction 0.03553%, SEBI ₹10 per crore, stamp duty 0.003% on buys, 18% GST. About ₹60 per round trip for one lot of a ₹100 option. Plus 0.5 premium points of slippage on every fill.

## Backtests (free data, read the limits below)

### Round 1: exit styles

59 trading days of Nifty 5-minute spot data from Yahoo Finance, 15 Sep to 10 Dec 2026. Option premiums are modelled, not real (see limits).

| Variant | Return | Max drawdown | Trades | Win rate | Profit factor | Return without the best day |
| --- | --- | --- | --- | --- | --- | --- |
| A. Runner: 25% stop, trailing exit (default) | +8.6% | -6.0% | 47 | 55% | 1.61 | +2.3% |
| B. Fixed 5% premium target, 25% stop | -10.6% | -10.8% | 51 | 65% | 0.19 | -11.0% |
| C. Fixed 5% premium target, 10% stop | -15.1% | -15.1% | 47 | 60% | 0.26 | -15.9% |
| D. Fixed 20% target, 15% stop | -4.6% | -6.7% | 72 | 47% | 0.86 | -7.1% |
| A with 1.0 point slippage | +4.6% | -5.5% | 48 | 56% | 1.31 | -1.6% |
| A on 15-minute bars | +5.0% | -3.7% | 41 | 54% | 1.36 | +0.8% |

What this says:

- **Fixed 5% scalps on the premium lose money.** Each win is small (about ₹300 a lot) while each stop is much bigger, and costs and slippage eat into every trade. It would need a win rate near 90% to break even.
- **The runner version made money, but most of it came from one day** (₹9,452 on a single big trend day). Without that day it is roughly flat, and doubling the slippage assumption makes it slightly negative.
- 2 trades in 47 more than doubled their premium (best +195%). Those are the rare 100% trades, and they are what pays for the many small losses.

### Round 2: let winners run, trade less (current default)

The fixed target was dropped. Then trades were cut to the strongest setups. "First half" and "second half" split the 59 days in two, to see whether a result holds over time.

| Variant | Return | Max drawdown | Trades | Profit factor | Without best day | First half | Second half | Slippage 1.0 | 15-min bars | Costs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Round 1 default (3 a day, no filters) | +8.6% | -6.0% | 47 | 1.61 | +2.3% | +4.5% | +4.1% | +4.6% | +5.0% | ₹2,712 |
| 2 a day, no filters | +0.3% | -4.7% | 35 | 1.02 | -2.9% | +2.6% | -2.4% | +0.1% | +8.4% | ₹2,009 |
| 2 a day + one try per side | +2.0% | -2.3% | 17 | 1.39 | -1.2% | +2.8% | -0.8% | +0.1% | +7.2% | ₹981 |
| **+ yesterday's-close filter (default)** | **+2.7%** | **-2.3%** | **18** | **1.53** | **-0.4%** | **+3.5%** | **-0.8%** | **+0.8%** | **+7.2%** | **₹1,043** |
| + strong breakout bar (0.1%) | +1.0% | -3.1% | 12 | 1.23 | -1.4% | -1.6% | +2.6% | +0.3% | +1.4% | ₹691 |
| + wider break (0.1%) | -2.5% | -5.6% | 15 | 0.64 | -4.1% | -0.2% | -2.3% | -3.4% | +4.8% | ₹854 |

What this says:

- **Trading less did what it should for risk.** Trades fell from 47 to 18, costs from ₹2,712 to ₹1,043, and the worst drawdown from -6% to -2.3%.
- **It did not reveal an edge.** Returns are now close to zero, and they change sign between the two halves and when slippage is doubled. The 3-a-day version only looked better because its third trade on one day was the big winner.
- The default was picked for its lower drawdown and simple logic, not its return. On 59 days, choosing filters by return would just fit noise.

59 days is far too few to trust any of this. It is a first screen of the idea, not evidence of an edge. The real test is 3+ years of Kite data, with the filters fixed before looking at the results.

## Known limitations

- **Premiums are modelled, not real.** Historical prices of expired Nifty options are not freely available (Kite doesn't serve them either). The backtest prices the option with Black-Scholes from spot, time to expiry and the previous day's India VIX. It misses the volatility skew, intraday IV changes (such as the IV crush after events) and the real bid-ask spread.
- **Short history.** Yahoo only keeps 60 days of 5-minute bars. `fetch-yahoo` merges into the stored file, so running it every few weeks builds a longer history. Kite Connect serves years of Nifty index minute data (`fetch-kite`), which is the proper fix.
- Exchange holidays are ignored when finding the weekly expiry.
- Nifty spot from Yahoo has no volume, so volume and VWAP filters are not used.

## Weekly Nifty iron condor (paper trading)

The only idea that held up in the 3-year test (see `results/` and `3YR_RESULTS.md`). The option-buying settings above are all kept unchanged.

- **Rules:** on the first trading day after each weekly expiry, at 09:35, sell a call and a put about one expected weekly move away from Nifty (from India VIX), and buy a call and a put 400 points further out as protection. Hold to expiry. Worst case is about ₹20,000–23,000 per lot per week.
- **Backtest** (estimated prices, Dec 2023 to Dec 2026, 1 lot): about +₹56,000 with 0.5-point slippage and +₹25,000 with 1 point; 2024 was flat or negative. Margin for 1 lot is roughly ₹40,000+.
- **Paper trading never places orders.** It reads live Kite prices, fills sells at the best bid and buys at the best ask, adds all charges, and logs to `data/paper/`.

```powershell
.venv\Scripts\python -m niftybot.cli condor-backtest
.venv\Scripts\python -m niftybot.cli paper-condor            # checks every 5 minutes until 15:35
.venv\Scripts\python -m niftybot.cli paper-condor --report   # results so far
```

**Final settings for a ₹10K risk budget** (see `FINAL_STRATEGY.md`): short strikes 0.75 expected moves away, 150-point protection, 1 lot, and a ₹10,000 risk pot. These are the `paper-condor` defaults; the original 1-move, 400-point version is `--k 1 --wing 400 --risk-pot 0`.

Daily: log in (`kite-login`), then start `paper-condor` and leave it running. It must be running on the day after expiry (after 09:35) to open the week, and ideally on expiry day at 15:15 to close it. If the laptop was off at expiry, the next run settles the week at expiry value from Nifty's closing price.

## SEBI retail algo rules (from 1 April 2026)

Check these with Zerodha before going live; they are still changing.

- Orders from an API must come from a static IP registered with the broker (one primary, one backup). A small cloud VM with a fixed IP is the usual way.
- Kite requires a fresh login (2FA) every trading day; the access token expires daily. The `kite-login` command handles the token exchange, but you log in yourself.
- Algos that send more than about 10 orders per second must be registered with the exchange through the broker. This bot sends a few orders a day, far below that.
- In November 2026 NSE restricted static-IP API access to clients who qualify as "tech-savvy" investors. Confirm with Zerodha that your account qualifies.

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev,data]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m niftybot.cli fetch-yahoo                 # free Nifty 5m + India VIX
.venv\Scripts\python -m niftybot.cli backtest --out results
.venv\Scripts\python -m niftybot.cli backtest --target 0.05      # try a fixed 5% target
```

With Kite Connect (₹500/month): set `KITE_API_KEY`, `KITE_API_SECRET`, run `kite-login`, set `KITE_ACCESS_TOKEN`, then `fetch-kite --years 3`.

## Roadmap

- [x] Phase 1: strategy, cost model, risk manager with daily caps, modelled-premium backtester, free data
- [ ] Phase 1b: 3+ years of Kite index data for all four settings (₹1.5L, ₹10K, ₹10K v3, ₹10K v4), walk-forward tests, parameter robustness, check results against real option prices for recent live contracts
- [ ] Phase 2: paper broker on live Kite quotes, scheduler on a static-IP VM, Telegram alerts
- [ ] Phase 3: 3 months of paper trading
- [ ] Phase 4: live with 1 lot, only if paper results hold up
