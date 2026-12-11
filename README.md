# Nifty intraday options bot

An intraday bot that buys at-the-money Nifty weekly options on strong breakouts, with hard daily profit and loss caps. Built for ₹1.5 lakh of capital with a 15% account loss limit. Sister project of `mcx-trend-bot`, and uses the same structure.

**Status: phase 1 (backtesting only).** Nothing here places orders.

## How it trades

| Part | Rule |
| --- | --- |
| Market | Nifty 50 weekly options (lot size 65, expiry Tuesday), ATM strike |
| Setup | Opening range = high and low of 09:15 to 09:30. Skip the day if that range is wider than 1.2% of spot. |
| Entry | A 5-minute close above the range high (by 0.05%) and above the 20-bar EMA: buy a call (CE). Mirror image: buy a put (PE). Filled at the next bar's open. No entries after 14:30. |
| Stop | Exit if the premium falls 25% below entry |
| Exit | Once the premium is up 20%, trail 15% below the best premium. Also exit if spot closes back inside the opening range. Square off everything at 15:15. |
| Size | At most ₹1,500 lost at the stop per trade (incl. costs), at most 30% of equity in premium, at most 4 lots |
| Daily caps | Stop for the day at +₹3,000 realized profit, at -₹2,000 realized loss, or after 3 trades. A trade is also sized so it can't take the day past the loss cap. |
| Kill switch | If equity falls to ₹1,27,500 (15% loss), stop trading until a human restarts it |

All of these are in `config/config.toml`.

## Costs modelled

Zerodha options charges ([source](https://zerodha.com/charges), Dec 2026): ₹20 per order, STT 0.15% of premium on sells (raised from 0.1% on 1 Apr 2026), NSE transaction 0.03553%, SEBI ₹10 per crore, stamp duty 0.003% on buys, 18% GST. About ₹60 per round trip for one lot of a ₹100 option. Plus 0.5 premium points of slippage on every fill.

## First backtest (free data, read the limits below)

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

59 days is far too few to trust any of this. It is a first screen of the idea, not evidence of an edge.

## Known limitations

- **Premiums are modelled, not real.** Historical prices of expired Nifty options are not freely available (Kite doesn't serve them either). The backtest prices the option with Black-Scholes from spot, time to expiry and the previous day's India VIX. It misses the volatility skew, intraday IV changes (such as the IV crush after events) and the real bid-ask spread.
- **Short history.** Yahoo only keeps 60 days of 5-minute bars. `fetch-yahoo` merges into the stored file, so running it every few weeks builds a longer history. Kite Connect serves years of Nifty index minute data (`fetch-kite`), which is the proper fix.
- Exchange holidays are ignored when finding the weekly expiry.
- Nifty spot from Yahoo has no volume, so volume and VWAP filters are not used.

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
- [ ] Phase 1b: 3+ years of Kite index data, walk-forward tests, parameter robustness, check results against real option prices for recent live contracts
- [ ] Phase 2: paper broker on live Kite quotes, scheduler on a static-IP VM, Telegram alerts
- [ ] Phase 3: 3 months of paper trading
- [ ] Phase 4: live with 1 lot, only if paper results hold up
