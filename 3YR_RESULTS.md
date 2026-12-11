# 3-year test on real Kite data

Data: Nifty 50 index 5-minute prices from Kite Connect, 12 Dec 2023 to 11 Dec 2026 (740 full trading days), and India VIX daily closes. Option prices are still estimated from Nifty and India VIX, because Kite has no history for expired options. All Zerodha charges are included, with 0.5 points of slippage per fill ("worse fills" = 1 point). Weekly expiry follows NSE's history: Thursday until Aug 2025, Tuesday since Sep 2025. The lot size is today's 65 throughout.

## Summary

| Setting | Start | End | Return | Worst drop | Trades | Last trade | With worse fills |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ₹1.5 lakh (default) | ₹150,000 | ₹135,735 | -10% | -19% | 259 | 08 Dec 2026 | -15% |
| ₹10K (1 lot, fixed limits) | ₹10,000 | ₹7,547 | -25% | -35% | 16 | 14 Mar 2024 | -28% |
| Version 3 | ₹10,000 | ₹7,663 | -23% | -50% | 18 | 11 Jan 2024 | -26% |
| Version 4 | ₹10,000 | ₹11,813 | +18% | -44% | 46 | 08 Sep 2026 | +7% |
| Version 5 | ₹10,000 | ₹10,710 | +7% | -25% | 8 | 04 Jan 2024 | -6% |
| 1 lot every signal (₹30K) | ₹30,000 | ₹35,674 | +19% | -75% | 731 | 11 Dec 2026 | -95% |

Version 5's end figure includes ₹3,200 withdrawn.

## The core signal, 1 lot on every trade

This is the cleanest test of whether the strategy has an edge: every signal over three years, always 1 lot, no money limits.

| Year | Trades | Before charges | Charges | Net |
| --- | --- | --- | --- | --- |
| 2023 | 13 | +₹2,128 | ₹793 | +₹1,335 |
| 2024 | 258 | +₹46,420 | ₹16,332 | +₹30,088 |
| 2025 | 243 | -₹20,519 | ₹15,396 | -₹35,915 |
| 2026 | 217 | +₹24,842 | ₹14,677 | +₹10,165 |
| **Total** | **731** | **+₹52,871** | **₹47,197** | **+₹5,674** |

- **Per trade:** about ₹72 made before charges, ₹65 paid in charges, so **about ₹8 net per trade**.
- **With 1 point of slippage instead of 0.5,** it loses about ₹58 per trade.
- **It swings by year:** a good 2024, a bad 2025, and a recovery in 2026. 2024 and 2026 were profitable, 2025 lost more than 2024 made.

## What happened to each version

- **Version 3** made a little in Dec 2023, then lost about ₹3,200 in early Jan 2024. That left the balance just above the ₹7,500 account stop, too close to size another trade, so it stopped trading on 11 Jan 2024, one month in.
- **Version 5** stopped the same way on 4 Jan 2024, after banking ₹3,200.
- **₹10K with 1 lot** stopped trading in Mar 2024, for the same reason.
- **Version 4** ended +18%, but almost all of that came in Dec 2023. After a 44% drop its size was cut to a quarter, and it could rarely afford a trade afterwards (15 trades in 2025 and 2026).
- **₹1.5 lakh default** lost 9.5% over three years. With worse fills it hit the 15% account stop in Jul 2025.

## Zero-to-hero side bet

On 146 expiry days it traded 116 times and paid ₹36,451 in total. Net **+₹5,162**, with 63 options ending near zero and a best of 9.5x. With far-out-of-the-money options priced 30% dearer (closer to reality), net **-₹4,669**.

## Verdict

- **The strategy has no reliable edge.** Over 731 trades, the signal made about ₹72 a trade before charges, and charges took ₹65 of it. Any slightly worse fill turns it into a loss.
- **The 59-day results were luck.** Sep to Dec 2026 happened to be a good stretch. Over three years, every sizing version either stopped trading early or ended near where it started.
- **Sizing can't fix a missing edge.** Version 3's aggressive sizing just reached the account stop faster.
- **I would not paper trade or go live with this strategy as it stands.**

