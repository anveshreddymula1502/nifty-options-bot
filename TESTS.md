# Tests and backtest trades

Two kinds of tests check this bot:

1. **Code tests** check that each part of the bot does what it should, such as sizing a trade, stopping at the daily loss cap, or pricing an option. They use small made-up price series, so they prove the code is correct, not that the strategy makes money.
2. **The backtest** replays the strategy on real past Nifty prices to see how it would have traded.

## 1. Code tests: 19 of 19 pass

Run them with `.venv\Scripts\python -m pytest -v`. All 19 passed on 11 Dec 2026.

**Charges**

| Test | What it checks |
| --- | --- |
| Option costs, one lot | Zerodha charges for buying and selling one lot match the published rates. A round trip on a ₹100 option costs about ₹60. |
| Rejects a bad order side | An order that is neither BUY nor SELL is refused. |

**Option pricing**

| Test | What it checks |
| --- | --- |
| Put-call parity | Call and put prices agree with each other, a standard textbook check on the pricing formula. |
| Expired option = intrinsic value | At expiry, an option is worth only how far it is in the money, and never less than ₹0.05. |
| Realistic ATM premium | An at-the-money Nifty option with 3 days left and VIX at 13 prices between ₹100 and ₹200, as in real markets. |
| Weekly expiry is Tuesday | The bot finds the right expiry date and the at-the-money strike, which is the nearest multiple of 50. |

**Risk limits**

| Test | What it checks |
| --- | --- |
| Per-trade risk limit | A trade that could lose more than ₹1,500 at its stop is refused, and smaller trades get the right number of lots. |
| Daily loss cap | After a ₹1,400 loss, the next trade must fit in the ₹600 left. At -₹2,000 the day stops, and the next day starts fresh. |
| Daily profit target | Once the day is up ₹3,000, no new trades are taken. |
| 15% kill switch | At ₹1,27,500 equity the bot stops, and it stays stopped on later days until a person restarts it. |
| Cash limit | No trade puts more than 30% of equity into option premium. |

**Strategy and backtest**

| Test | What it checks |
| --- | --- |
| No signal during the opening range | No trade between 9:15 and 9:30. A breakout after that gives a buy-call signal. |
| Wide opening range skipped | If Nifty has already moved a lot by 9:30, the day is skipped. |
| Yesterday's-close filter | Calls are bought only when Nifty is above yesterday's close. |
| One try per side | After one call trade, the bot doesn't buy a second call that day. |
| Every trade closes the same day | No position is held overnight, and everything is closed by 15:20. |
| Daily limits hold in a full backtest | Over 80 made-up days: never more than 2 trades a day, and no trade starts after the day hit +₹3,000 or -₹2,000. |
| A trend day makes money | On a steady up-move, the bot buys calls and ends in profit. |
| Settings load correctly | Lot size 65, daily loss cap ₹2,000, kill switch at ₹1,27,500. |

## 2. Backtest: every trade of the default strategy

- **Data:** 59 trading days of real Nifty 5-minute prices, 15 Sep to 10 Dec 2026.
- **Option prices:** estimated from Nifty and India VIX, because real prices for expired options aren't freely available.
- **Included:** all Zerodha charges, plus 0.5 points of slippage on each buy and sell.
- **Trade types:** CE = call, which profits if Nifty rises. PE = put, which profits if Nifty falls.

| # | Date | Type | Strike | Lots | Bought at | Premium in | Amount in play | Sold at | Premium out | Premium change | Net P&L | Why it exited |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 15 Sep | PE | 23400 | 3 | 09:50 | ₹21.3 | ₹4,160 | 10:00 | ₹30.5 | +43% | +₹1,721 | Trailing stop, profit kept |
| 2 | 21 Sep | CE | 23400 | 1 | 11:55 | ₹71.3 | ₹4,634 | 13:10 | ₹60.7 | -15% | -₹745 | Nifty fell back into the opening range |
| 3 | 22 Sep | PE | 23400 | 3 | 10:40 | ₹24.7 | ₹4,812 | 10:55 | ₹37.1 | +50% | +₹2,366 | Trailing stop, profit kept |
| 4 | 28 Sep | PE | 22900 | 1 | 09:35 | ₹66.2 | ₹4,306 | 09:50 | ₹72.9 | +10% | +₹378 | Trailing stop, profit kept |
| 5 | 29 Sep | PE | 22600 | 1 | 09:40 | ₹44.3 | ₹2,877 | 09:45 | ₹24.4 | -45% | -₹1,345 | Stop-loss (price jumped past it) |
| 6 | 05 Oct | CE | 22600 | 1 | 09:35 | ₹73.8 | ₹4,797 | 10:00 | ₹76.0 | +3% | +₹86 | Trailing stop, profit kept |
| 7 | 05 Oct | PE | 22400 | 1 | 12:10 | ₹63.3 | ₹4,113 | 12:25 | ₹47.0 | -26% | -₹1,116 | Stop-loss |
| 8 | 06 Oct | CE | 22650 | 2 | 09:55 | ₹31.0 | ₹4,034 | 10:05 | ₹34.0 | +10% | +₹329 | Trailing stop, profit kept |
| 9 | 12 Oct | PE | 22500 | 1 | 09:55 | ₹85.4 | ₹5,553 | 10:05 | ₹63.6 | -26% | -₹1,478 | Stop-loss |
| 10 | 13 Oct | CE | 22500 | 2 | 09:35 | ₹32.8 | ₹4,266 | 09:55 | ₹69.3 | +111% | +₹4,671 | Trailing stop, profit kept |
| 11 | 19 Oct | PE | 22950 | 1 | 12:05 | ₹68.2 | ₹4,431 | 12:30 | ₹70.4 | +3% | +₹85 | Trailing stop, profit kept |
| 12 | 26 Oct | CE | 22650 | 1 | 10:00 | ₹84.6 | ₹5,502 | 10:15 | ₹103.3 | +22% | +₹1,148 | Trailing stop, profit kept |
| 13 | 27 Oct | CE | 22750 | 1 | 09:45 | ₹46.1 | ₹2,997 | 09:55 | ₹34.1 | -26% | -₹835 | Stop-loss |
| 14 | 03 Nov | CE | 23650 | 2 | 10:20 | ₹32.5 | ₹4,223 | 10:40 | ₹38.1 | +17% | +₹674 | Trailing stop, profit kept |
| 15 | 16 Nov | CE | 25350 | 1 | 09:55 | ₹83.0 | ₹5,393 | 10:05 | ₹69.5 | -16% | -₹931 | Nifty fell back into the opening range |
| 16 | 17 Nov | CE | 25400 | 2 | 09:55 | ₹31.5 | ₹4,089 | 10:10 | ₹23.1 | -27% | -₹1,142 | Stop-loss |
| 17 | 01 Dec | PE | 25900 | 2 | 10:50 | ₹34.2 | ₹4,441 | 11:05 | ₹34.4 | +1% | -₹26 | Trailing stop, profit kept |
| 18 | 08 Dec | CE | 25950 | 1 | 09:35 | ₹45.8 | ₹2,976 | 09:55 | ₹49.7 | +9% | +₹198 | Trailing stop, profit kept |

**Amount in play** is the money paid to buy the options: premium × lots × 65 units per lot. Option buyers can never lose more than this. In practice the stop-loss closes the trade long before that.

**Summary**

| | |
| --- | --- |
| Trades | 18 in 59 days: no trade on 42 of the days |
| Amount in play per trade | ₹2,877 to ₹5,553, about ₹4,311 on average, which is 2 to 4% of ₹1.5 lakh |
| Winners / losers | 10 / 8 |
| Average win / average loss | +₹1,166 / -₹952 |
| Biggest win | +₹4,671 on 13 Oct (call premium +111%) |
| Biggest loss | -₹1,478 on 12 Oct |
| Charges paid | ₹1,043 |
| Net result | +₹4,039 (+2.7% on ₹1.5 lakh) |
| Worst drawdown | -2.3% |

**How to read it**

- More than all of the profit comes from one trade, the 13 Oct call. Without it, the other 17 trades lose about ₹630 in total. This is how a let-winners-run strategy is meant to work. That trade was also on a Tuesday expiry day, when cheap options can double in minutes. Still, but 18 trades are far too few to show it works reliably.
- Most trades last 10 to 25 minutes. The daily loss cap was never reached, and the worst day was -₹1,478.
- Trade 5 (29 Sep, a Tuesday expiry day) lost 45%, even though the stop was at 25%. On expiry day, premiums move so fast that the price can jump past the stop within one 5-minute bar. Real trading would show the same risk.
