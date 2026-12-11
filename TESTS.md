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

| # | Date | Type | Strike | Lots | Bought at | Premium in | Sold at | Premium out | Premium change | Net P&L | Why it exited |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

**Summary**

| | |
| --- | --- |
| Trades | 18 in 59 days: no trade on 42 of the days |
| Winners / losers | 10 / 8 |
| Average win / average loss | +₹1,166 / -₹952 |
| Biggest win | +₹4,671 on 13 Oct (call premium +111%) |
| Biggest loss | -₹1,478 on 12 Oct |
| Charges paid | ₹1,043 |
| Net result | +₹4,039 (+2.7% on ₹1.5 lakh) |
| Worst drawdown | -2.3% |

**How to read it**

- More than all of the profit comes from one trade, the 13 Oct call. Without it, the other 17 trades lose about ₹630 in total. This is how a let-winners-run strategy is meant to work, but 18 trades are far too few to show it works reliably.
- Most trades last 10 to 25 minutes. The daily loss cap was never reached, and the worst day was -₹1,478.
- Trade 5 (29 Sep, a Tuesday expiry day) lost 45%, even though the stop was at 25%. On expiry day, premiums move so fast that the price can jump past the stop within one 5-minute bar. Real trading would show the same risk.
