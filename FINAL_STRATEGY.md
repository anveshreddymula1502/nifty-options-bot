# Final strategy for a ₹10,000 risk budget (11 Dec 2026)

**Weekly Nifty iron condor, narrow protection, with a ₹10,000 risk pot.**

- **When:** the first trading day after each weekly expiry, from 09:35.
- **What:** sell a call and a put about 0.75 of the expected weekly move away from Nifty (from India VIX), and buy a call and a put 150 points further out as protection. 1 lot (65).
- **Exit:** hold to expiry. No target, no stop: the protection caps the loss.
- **Worst week:** about ₹7,000–7,600 per lot, charges included. Typical credit about ₹3,000.
- **Risk pot:** you accept to lose at most ₹10,000 in total. Before each week, if that week's worst case is more than what's left of the pot, trading stops for good.
- **Money needed in the account:** about ₹35,000–40,000 is blocked as margin while a position is open (Zerodha blocks margin even for protected spreads). Only the ₹10,000 pot is at risk; the rest is margin, not a loss.

## 3-year test (Dec 2023 to Dec 2026, 158 weeks, 1 lot)

Prices are estimates, so each result is shown with a cautious and an optimistic estimate of time decay, and with normal (0.5 point) and worse (1 point) slippage per order.

| Estimate | Fills | 2024 | 2025 | 2026 | 3-year net | Win rate | Worst week | Worst losing run | ₹10K pot ends at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cautious | normal | +₹7,259 | +₹30,008 | +₹10,583 | +₹47,968 | 73% | -₹7,290 | -₹25,611 | ₹57,968 |
| Cautious | worse | -₹3,001 | +₹19,488 | +₹583 | +₹16,408 | 72% | -₹7,485 | -₹37,105 | ₹3,621 (stopped after 20 weeks, early 2024) |
| Optimistic | normal | +₹26,209 | +₹42,844 | +₹22,956 | +₹93,395 | 74% | -₹7,090 | -₹20,333 | ₹1,03,395 |
| Optimistic | worse | +₹15,949 | +₹32,324 | +₹12,955 | +₹61,835 | 74% | -₹7,285 | -₹21,982 | ₹71,835 |

## Honest caveats

- **This variant was picked from 36 tested** (short strikes 0.75 / 1.0 / 1.25 moves away × protection 100 / 150 / 200 points × two decay estimates × two fill levels), so some luck is included. The wider 400-point version from the earlier test was positive under every estimate but its worst week (₹22,700) doesn't fit a ₹10K budget.
- **The pot can run out early.** A losing run of ₹20,000–37,000 per lot happened in every scenario. Whether the pot survives depends on whether the bad run comes before or after the pot has grown. In 3 of 4 scenarios it survived and grew; in 1 it stopped after 20 weeks, in early 2024, with ₹3,621 left.
- **Option prices are estimates.** Only paper trading on live prices can confirm it.

## Next step

Paper trade it from Wednesday 16 Dec 2026 for about 3 months (`paper-condor`, which now uses these settings and the ₹10K pot by default). Use real money only if paper trading is clearly positive.
