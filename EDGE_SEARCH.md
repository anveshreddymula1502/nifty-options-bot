# Option-buying edge search: every strategy tried

Nifty 5-minute data from Kite, Dec 2023 to Dec 2026 (740 full days). Each trade buys 1 lot (65) of the at-the-money weekly option in the signal's direction, all Zerodha charges included. Option prices are estimated from Nifty and India VIX.

## How it was tested

- **168 entry rules** (listed below) × **144 exit settings** × **3 day filters** = **68,544 strategies**, each run with normal (0.5 point) and worse (1 point) fills.
- **Exit settings:** stop-loss 20%, 30%, 50% or none; profit target +50%, +100% or none; trailing stop none, (after +20%, trail 15%) or (after +50%, trail 25%); time exit after 30 min, 1 hour, 2 hours or at 15:15.
- **Day filters:** all days, expiry days excluded, expiry days only.
- **Two ways of estimating time decay.** "Calendar": options lose value evenly through day and night, so a trade held 09:30–15:15 pays only a quarter of a day's decay (kind to buyers). "Trading hours": a day's decay happens during market hours (harsh to buyers). Reality is in between.
- **Pass test:** profitable in 2024, 2025 and 2026 separately, with worse fills, at least 50 trades.
- **Luck test:** the same rules and exits, but with the direction (call or put) chosen by a coin flip, repeated 3 times. A real edge must clearly beat the coin.

## Results

| Time-decay estimate | Strategies passing (real) | Passing with coin-flip directions | Real strategies profitable overall | Coin-flip profitable overall |
| --- | --- | --- | --- | --- |
| Calendar (kind to buyers) | 3,446 of 68,544 (5.0%) | 3.4% on average | 21.6% | 17.0% |
| Trading hours (harsh) | 0 of 68,544 (0.0%) | 0.0% on average | 0.5% | 0.6% |

- **With harsh decay, not one of 68,544 strategies made money in all three years.** Coin-flip directions did slightly better by luck.
- **With kind decay, many pass, but coin flips pass almost as often.** Random directions held to 15:15 made up to ₹1.4 lakh a year, which shows those profits come from the price estimate, not from the signals.
- **Pure direction test (no options):** the best entry rule was late-day momentum (at 14:45, follow the day's direction until 15:15), about +5 Nifty points a trade. That isn't distinguishable from luck: the best of 166 coin-flip rule sets typically scores about as well (t = 3.05 vs coin-flip best 2.6, 95th percentile 3.28). It is also far too small to pay option charges and spreads.

## Verdict

No option-buying strategy in this search has a reliable edge. The best-looking ones depend on how option prices are estimated, and random directions do just as well.

## Every entry rule tried

For each rule: the best and median 3-year net (1 lot, worse fills) across its 432 exit and day-filter settings, under each decay estimate, and how many of its 432 settings passed.

| # | Entry rule | Calendar: best | Calendar: median | Calendar: passed | Trading hours: best | Trading hours: median | Trading hours: passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 11:00, first break only | +₹409,405 | -₹29,746 | 34 | -₹35,574 | -₹173,720 | 0 |
| 2 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 11:00, both sides allowed | +₹456,218 | -₹32,625 | 33 | -₹41,804 | -₹196,147 | 0 |
| 3 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 13:00, first break only | +₹395,338 | -₹37,045 | 41 | -₹35,501 | -₹195,521 | 0 |
| 4 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 13:00, both sides allowed | +₹453,029 | -₹50,725 | 34 | -₹37,904 | -₹245,982 | 0 |
| 5 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 14:30, first break only | +₹390,614 | -₹37,849 | 41 | -₹36,713 | -₹202,978 | 0 |
| 6 | Opening-range breakout: first 15 min range, close beyond it, no filter, entries until 14:30, both sides allowed | +₹470,462 | -₹45,796 | 33 | -₹41,077 | -₹256,957 | 0 |
| 7 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 11:00, first break only | +₹458,625 | -₹18,576 | 37 | -₹36,944 | -₹150,833 | 0 |
| 8 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 11:00, both sides allowed | +₹486,463 | -₹21,792 | 29 | -₹41,881 | -₹169,405 | 0 |
| 9 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 13:00, first break only | +₹456,722 | -₹23,270 | 37 | -₹37,381 | -₹169,004 | 0 |
| 10 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 13:00, both sides allowed | +₹486,636 | -₹25,524 | 29 | -₹38,906 | -₹210,631 | 0 |
| 11 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 14:30, first break only | +₹445,414 | -₹25,968 | 34 | -₹39,644 | -₹180,776 | 0 |
| 12 | Opening-range breakout: first 15 min range, close beyond it, with 20-bar EMA, entries until 14:30, both sides allowed | +₹500,506 | -₹26,060 | 29 | -₹42,604 | -₹227,542 | 0 |
| 13 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, first break only | +₹437,160 | -₹9,806 | 65 | -₹35,276 | -₹132,236 | 0 |
| 14 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, both sides allowed | +₹481,200 | -₹10,267 | 57 | -₹34,204 | -₹137,858 | 0 |
| 15 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, first break only | +₹408,822 | -₹15,506 | 66 | -₹37,307 | -₹147,748 | 0 |
| 16 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, both sides allowed | +₹449,869 | -₹18,590 | 34 | -₹36,407 | -₹177,967 | 0 |
| 17 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, first break only | +₹426,147 | -₹14,528 | 63 | -₹38,029 | -₹152,489 | 0 |
| 18 | Opening-range breakout: first 15 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, both sides allowed | +₹479,168 | -₹18,536 | 32 | -₹41,755 | -₹183,026 | 0 |
| 19 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, first break only | +₹433,763 | -₹11,321 | 55 | -₹36,759 | -₹138,771 | 0 |
| 20 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, both sides allowed | +₹478,895 | -₹11,713 | 48 | -₹36,903 | -₹143,235 | 0 |
| 21 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, first break only | +₹405,425 | -₹16,145 | 53 | -₹39,110 | -₹150,391 | 0 |
| 22 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, both sides allowed | +₹447,564 | -₹20,366 | 33 | -₹38,467 | -₹181,629 | 0 |
| 23 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, first break only | +₹422,751 | -₹15,616 | 56 | -₹40,089 | -₹156,597 | 0 |
| 24 | Opening-range breakout: first 15 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, both sides allowed | +₹476,863 | -₹19,802 | 29 | -₹43,226 | -₹188,645 | 0 |
| 25 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 11:00, first break only | +₹364,943 | -₹23,568 | 34 | -₹43,308 | -₹164,818 | 0 |
| 26 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 11:00, both sides allowed | +₹402,173 | -₹22,432 | 35 | -₹42,651 | -₹164,201 | 0 |
| 27 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 13:00, first break only | +₹417,174 | -₹25,874 | 48 | -₹43,983 | -₹191,000 | 0 |
| 28 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 13:00, both sides allowed | +₹432,076 | -₹23,615 | 26 | -₹43,859 | -₹206,121 | 0 |
| 29 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 14:30, first break only | +₹393,638 | -₹29,090 | 35 | -₹46,659 | -₹208,479 | 0 |
| 30 | Opening-range breakout: first 30 min range, close beyond it, no filter, entries until 14:30, both sides allowed | +₹451,867 | -₹25,723 | 26 | -₹45,796 | -₹223,250 | 0 |
| 31 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 11:00, first break only | +₹355,084 | -₹23,339 | 37 | -₹43,731 | -₹158,003 | 0 |
| 32 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 11:00, both sides allowed | +₹393,622 | -₹21,051 | 36 | -₹43,695 | -₹157,787 | 0 |
| 33 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 13:00, first break only | +₹406,861 | -₹24,310 | 35 | -₹42,514 | -₹185,354 | 0 |
| 34 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 13:00, both sides allowed | +₹428,832 | -₹23,446 | 22 | -₹44,929 | -₹201,218 | 0 |
| 35 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 14:30, first break only | +₹378,655 | -₹28,784 | 28 | -₹45,190 | -₹205,109 | 0 |
| 36 | Opening-range breakout: first 30 min range, close beyond it, with 20-bar EMA, entries until 14:30, both sides allowed | +₹446,368 | -₹24,540 | 21 | -₹46,839 | -₹217,214 | 0 |
| 37 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, first break only | +₹364,384 | -₹14,692 | 61 | -₹38,608 | -₹124,216 | 0 |
| 38 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, both sides allowed | +₹403,238 | -₹11,404 | 62 | -₹36,254 | -₹125,209 | 0 |
| 39 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, first break only | +₹377,292 | -₹14,288 | 64 | -₹40,575 | -₹148,948 | 0 |
| 40 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, both sides allowed | +₹397,693 | -₹15,224 | 32 | -₹39,581 | -₹170,432 | 0 |
| 41 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, first break only | +₹399,389 | -₹15,814 | 65 | -₹36,411 | -₹161,328 | 0 |
| 42 | Opening-range breakout: first 30 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, both sides allowed | +₹428,310 | -₹17,440 | 22 | -₹37,015 | -₹182,866 | 0 |
| 43 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, first break only | +₹364,021 | -₹14,692 | 61 | -₹38,608 | -₹124,134 | 0 |
| 44 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, both sides allowed | +₹402,876 | -₹11,342 | 62 | -₹36,254 | -₹125,204 | 0 |
| 45 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, first break only | +₹376,930 | -₹14,074 | 64 | -₹40,575 | -₹150,109 | 0 |
| 46 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, both sides allowed | +₹397,330 | -₹15,224 | 32 | -₹39,581 | -₹171,751 | 0 |
| 47 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, first break only | +₹399,026 | -₹15,793 | 65 | -₹36,411 | -₹162,616 | 0 |
| 48 | Opening-range breakout: first 30 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, both sides allowed | +₹427,947 | -₹17,206 | 22 | -₹37,015 | -₹184,185 | 0 |
| 49 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 11:00, first break only | +₹173,761 | -₹27,815 | 2 | -₹31,273 | -₹117,297 | 0 |
| 50 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 11:00, both sides allowed | +₹173,761 | -₹27,815 | 2 | -₹31,273 | -₹117,297 | 0 |
| 51 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 13:00, first break only | +₹249,782 | -₹29,407 | 5 | -₹33,725 | -₹169,827 | 0 |
| 52 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 13:00, both sides allowed | +₹276,960 | -₹29,446 | 5 | -₹36,430 | -₹173,358 | 0 |
| 53 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 14:30, first break only | +₹249,579 | -₹34,932 | 5 | -₹33,309 | -₹193,763 | 0 |
| 54 | Opening-range breakout: first 60 min range, close beyond it, no filter, entries until 14:30, both sides allowed | +₹320,801 | -₹32,651 | 4 | -₹26,944 | -₹198,130 | 0 |
| 55 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 11:00, first break only | +₹172,643 | -₹29,105 | 2 | -₹34,141 | -₹123,510 | 0 |
| 56 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 11:00, both sides allowed | +₹172,643 | -₹29,105 | 2 | -₹34,141 | -₹123,510 | 0 |
| 57 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 13:00, first break only | +₹243,608 | -₹31,803 | 3 | -₹36,593 | -₹176,243 | 0 |
| 58 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 13:00, both sides allowed | +₹270,785 | -₹31,649 | 4 | -₹39,298 | -₹180,857 | 0 |
| 59 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 14:30, first break only | +₹243,405 | -₹38,108 | 3 | -₹36,177 | -₹202,285 | 0 |
| 60 | Opening-range breakout: first 60 min range, close beyond it, with 20-bar EMA, entries until 14:30, both sides allowed | +₹314,627 | -₹34,132 | 4 | -₹29,812 | -₹204,602 | 0 |
| 61 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, first break only | +₹201,983 | -₹17,984 | 21 | -₹20,449 | -₹90,045 | 0 |
| 62 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 11:00, both sides allowed | +₹201,983 | -₹17,984 | 21 | -₹20,449 | -₹90,045 | 0 |
| 63 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, first break only | +₹246,671 | -₹21,059 | 10 | -₹21,006 | -₹134,348 | 0 |
| 64 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 13:00, both sides allowed | +₹266,653 | -₹22,814 | 9 | -₹21,983 | -₹145,683 | 0 |
| 65 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, first break only | +₹274,579 | -₹25,209 | 10 | -₹7,123 | -₹156,008 | 0 |
| 66 | Opening-range breakout: first 60 min range, close beyond it, on the right side of yesterday's close, entries until 14:30, both sides allowed | +₹318,562 | -₹27,410 | 8 | -₹15,605 | -₹166,752 | 0 |
| 67 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, first break only | +₹201,983 | -₹17,984 | 21 | -₹20,449 | -₹90,045 | 0 |
| 68 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 11:00, both sides allowed | +₹201,983 | -₹17,984 | 21 | -₹20,449 | -₹90,045 | 0 |
| 69 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, first break only | +₹246,671 | -₹21,059 | 10 | -₹21,006 | -₹134,348 | 0 |
| 70 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 13:00, both sides allowed | +₹266,653 | -₹22,814 | 9 | -₹21,983 | -₹145,683 | 0 |
| 71 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, first break only | +₹274,579 | -₹25,209 | 10 | -₹7,123 | -₹156,008 | 0 |
| 72 | Opening-range breakout: first 60 min range, close beyond it, with EMA and yesterday's close, entries until 14:30, both sides allowed | +₹318,562 | -₹27,410 | 8 | -₹15,605 | -₹166,752 | 0 |
| 73 | Gap and go: open ≥0.2% away from yesterday's close, enter at 09:20 | +₹259,567 | +₹3,057 | 33 | -₹6,211 | -₹65,548 | 0 |
| 74 | Gap and go: open ≥0.2% away from yesterday's close, enter at 09:30 | +₹179,720 | -₹17,890 | 16 | -₹24,021 | -₹109,578 | 0 |
| 75 | Gap fade: open ≥0.2% away from yesterday's close, enter at 09:20 | +₹239,726 | -₹38,997 | 21 | +₹177 | -₹117,665 | 0 |
| 76 | Gap fade: open ≥0.2% away from yesterday's close, enter at 09:30 | +₹200,918 | -₹4,556 | 8 | +₹8,531 | -₹93,609 | 0 |
| 77 | Gap and go: open ≥0.4% away from yesterday's close, enter at 09:20 | +₹153,612 | -₹9,476 | 3 | -₹10,333 | -₹51,731 | 0 |
| 78 | Gap and go: open ≥0.4% away from yesterday's close, enter at 09:30 | +₹111,660 | -₹31,543 | 0 | -₹34,908 | -₹80,089 | 0 |
| 79 | Gap fade: open ≥0.4% away from yesterday's close, enter at 09:20 | +₹194,914 | -₹21,136 | 16 | +₹710 | -₹67,162 | 0 |
| 80 | Gap fade: open ≥0.4% away from yesterday's close, enter at 09:30 | +₹156,979 | -₹6,351 | 23 | +₹27,106 | -₹47,200 | 0 |
| 81 | Gap and go: open ≥0.7% away from yesterday's close, enter at 09:20 | +₹19,330 | -₹5,984 | 12 | -₹561 | -₹27,129 | 0 |
| 82 | Gap and go: open ≥0.7% away from yesterday's close, enter at 09:30 | +₹34,985 | -₹16,312 | 2 | -₹13,654 | -₹36,380 | 0 |
| 83 | Gap fade: open ≥0.7% away from yesterday's close, enter at 09:20 | +₹67,547 | -₹8,615 | 11 | +₹4,275 | -₹29,756 | 0 |
| 84 | Gap fade: open ≥0.7% away from yesterday's close, enter at 09:30 | +₹74,511 | -₹221 | 52 | +₹21,016 | -₹20,150 | 0 |
| 85 | Momentum at 09:45: Nifty move since yesterday close ≥0.0%, same direction | +₹332,672 | -₹32,031 | 17 | -₹23,226 | -₹216,743 | 0 |
| 86 | Reversal at 09:45: Nifty move since yesterday close ≥0.0%, opposite direction | +₹290,487 | -₹26,861 | 2 | -₹38,464 | -₹158,936 | 0 |
| 87 | Momentum at 09:45: Nifty move since yesterday close ≥0.3%, same direction | +₹200,911 | -₹9,235 | 49 | -₹1,013 | -₹72,942 | 0 |
| 88 | Reversal at 09:45: Nifty move since yesterday close ≥0.3%, opposite direction | +₹107,288 | -₹17,534 | 15 | -₹20,050 | -₹108,973 | 0 |
| 89 | Momentum at 09:45: Nifty move since yesterday close ≥0.6%, same direction | +₹64,284 | -₹29,593 | 2 | -₹36,093 | -₹70,567 | 0 |
| 90 | Reversal at 09:45: Nifty move since yesterday close ≥0.6%, opposite direction | +₹115,704 | -₹1,309 | 42 | -₹1,827 | -₹40,032 | 0 |
| 91 | Momentum at 09:45: Nifty move since today open ≥0.0%, same direction | +₹416,721 | -₹18,272 | 83 | -₹8,890 | -₹196,341 | 0 |
| 92 | Reversal at 09:45: Nifty move since today open ≥0.0%, opposite direction | +₹206,438 | -₹37,916 | 4 | -₹53,117 | -₹179,053 | 0 |
| 93 | Momentum at 09:45: Nifty move since today open ≥0.3%, same direction | +₹150,186 | +₹555 | 26 | -₹875 | -₹51,152 | 0 |
| 94 | Reversal at 09:45: Nifty move since today open ≥0.3%, opposite direction | +₹171,329 | -₹10,942 | 6 | -₹8,598 | -₹55,334 | 0 |
| 95 | Momentum at 09:45: Nifty move since today open ≥0.6%, same direction | +₹4,615 | -₹17,773 | 0 | -₹12,161 | -₹31,217 | 0 |
| 96 | Reversal at 09:45: Nifty move since today open ≥0.6%, opposite direction | +₹112,120 | +₹12,760 | 0 | +₹67,203 | +₹8,311 | 0 |
| 97 | Momentum at 10:15: Nifty move since yesterday close ≥0.0%, same direction | +₹313,536 | -₹14,304 | 55 | -₹58,268 | -₹164,494 | 0 |
| 98 | Reversal at 10:15: Nifty move since yesterday close ≥0.0%, opposite direction | +₹178,215 | -₹138,172 | 4 | -₹12,000 | -₹262,426 | 0 |
| 99 | Momentum at 10:15: Nifty move since yesterday close ≥0.3%, same direction | +₹217,112 | -₹7,274 | 8 | -₹16,374 | -₹80,751 | 0 |
| 100 | Reversal at 10:15: Nifty move since yesterday close ≥0.3%, opposite direction | +₹87,055 | -₹55,021 | 0 | -₹10,274 | -₹143,846 | 0 |
| 101 | Momentum at 10:15: Nifty move since yesterday close ≥0.6%, same direction | +₹116,383 | -₹1,732 | 1 | +₹1,082 | -₹53,925 | 0 |
| 102 | Reversal at 10:15: Nifty move since yesterday close ≥0.6%, opposite direction | +₹53,748 | -₹29,245 | 5 | -₹42,990 | -₹86,864 | 0 |
| 103 | Momentum at 10:15: Nifty move since today open ≥0.0%, same direction | +₹338,011 | -₹21,937 | 8 | -₹50,864 | -₹161,056 | 0 |
| 104 | Reversal at 10:15: Nifty move since today open ≥0.0%, opposite direction | +₹175,650 | -₹112,723 | 12 | -₹18,576 | -₹246,757 | 0 |
| 105 | Momentum at 10:15: Nifty move since today open ≥0.3%, same direction | +₹186,295 | -₹8,409 | 32 | -₹12,488 | -₹62,384 | 0 |
| 106 | Reversal at 10:15: Nifty move since today open ≥0.3%, opposite direction | +₹86,671 | -₹45,730 | 6 | -₹2,560 | -₹94,647 | 0 |
| 107 | Momentum at 10:15: Nifty move since today open ≥0.6%, same direction | +₹108,834 | +₹15,321 | 15 | +₹54,905 | -₹8,491 | 0 |
| 108 | Reversal at 10:15: Nifty move since today open ≥0.6%, opposite direction | +₹3,720 | -₹26,724 | 0 | -₹26,874 | -₹40,977 | 0 |
| 109 | Momentum at 11:15: Nifty move since yesterday close ≥0.0%, same direction | +₹208,797 | -₹88,324 | 8 | -₹49,439 | -₹244,816 | 0 |
| 110 | Reversal at 11:15: Nifty move since yesterday close ≥0.0%, opposite direction | +₹173,463 | -₹54,934 | 1 | -₹37,876 | -₹209,756 | 0 |
| 111 | Momentum at 11:15: Nifty move since yesterday close ≥0.3%, same direction | +₹116,782 | -₹61,535 | 6 | -₹27,095 | -₹160,614 | 0 |
| 112 | Reversal at 11:15: Nifty move since yesterday close ≥0.3%, opposite direction | +₹169,554 | -₹12,390 | 0 | -₹15,668 | -₹110,459 | 0 |
| 113 | Momentum at 11:15: Nifty move since yesterday close ≥0.6%, same direction | +₹76,684 | -₹47,393 | 2 | -₹67,258 | -₹110,012 | 0 |
| 114 | Reversal at 11:15: Nifty move since yesterday close ≥0.6%, opposite direction | +₹68,457 | +₹5,911 | 0 | -₹21,527 | -₹54,279 | 0 |
| 115 | Momentum at 11:15: Nifty move since today open ≥0.0%, same direction | +₹187,941 | -₹75,879 | 3 | -₹47,023 | -₹240,553 | 0 |
| 116 | Reversal at 11:15: Nifty move since today open ≥0.0%, opposite direction | +₹194,318 | -₹65,852 | 1 | -₹44,451 | -₹212,460 | 0 |
| 117 | Momentum at 11:15: Nifty move since today open ≥0.3%, same direction | +₹150,207 | -₹29,154 | 4 | -₹26,760 | -₹108,155 | 0 |
| 118 | Reversal at 11:15: Nifty move since today open ≥0.3%, opposite direction | +₹140,390 | -₹10,313 | 3 | -₹12,318 | -₹84,449 | 0 |
| 119 | Momentum at 11:15: Nifty move since today open ≥0.6%, same direction | +₹78,758 | +₹7,563 | 79 | +₹2,975 | -₹21,904 | 0 |
| 120 | Reversal at 11:15: Nifty move since today open ≥0.6%, opposite direction | +₹73,679 | -₹17,429 | 4 | +₹5,467 | -₹46,062 | 0 |
| 121 | Momentum at 12:15: Nifty move since yesterday close ≥0.0%, same direction | +₹216,415 | -₹27,688 | 35 | -₹24,049 | -₹175,883 | 0 |
| 122 | Reversal at 12:15: Nifty move since yesterday close ≥0.0%, opposite direction | +₹51,379 | -₹111,887 | 1 | -₹64,629 | -₹275,896 | 0 |
| 123 | Momentum at 12:15: Nifty move since yesterday close ≥0.3%, same direction | +₹224,025 | -₹5,100 | 46 | +₹3,227 | -₹113,466 | 0 |
| 124 | Reversal at 12:15: Nifty move since yesterday close ≥0.3%, opposite direction | +₹26,223 | -₹55,599 | 0 | -₹37,052 | -₹161,448 | 0 |
| 125 | Momentum at 12:15: Nifty move since yesterday close ≥0.6%, same direction | +₹120,404 | -₹21,817 | 9 | -₹27,132 | -₹70,855 | 0 |
| 126 | Reversal at 12:15: Nifty move since yesterday close ≥0.6%, opposite direction | +₹26,609 | -₹24,948 | 0 | -₹24,203 | -₹94,054 | 0 |
| 127 | Momentum at 12:15: Nifty move since today open ≥0.0%, same direction | +₹255,046 | -₹22,169 | 43 | -₹31,723 | -₹179,312 | 0 |
| 128 | Reversal at 12:15: Nifty move since today open ≥0.0%, opposite direction | +₹105,148 | -₹133,969 | 2 | -₹58,605 | -₹269,983 | 0 |
| 129 | Momentum at 12:15: Nifty move since today open ≥0.3%, same direction | +₹198,990 | -₹1,677 | 63 | +₹2,696 | -₹58,855 | 0 |
| 130 | Reversal at 12:15: Nifty move since today open ≥0.3%, opposite direction | +₹44,939 | -₹65,021 | 1 | -₹24,577 | -₹137,378 | 0 |
| 131 | Momentum at 12:15: Nifty move since today open ≥0.6%, same direction | +₹108,869 | -₹4,087 | 20 | +₹16,316 | -₹36,258 | 0 |
| 132 | Reversal at 12:15: Nifty move since today open ≥0.6%, opposite direction | +₹10,698 | -₹24,368 | 0 | -₹10,502 | -₹65,983 | 0 |
| 133 | Momentum at 13:15: Nifty move since yesterday close ≥0.0%, same direction | +₹110,046 | -₹81,697 | 13 | -₹30,092 | -₹226,411 | 0 |
| 134 | Reversal at 13:15: Nifty move since yesterday close ≥0.0%, opposite direction | +₹14,069 | -₹81,971 | 0 | -₹67,166 | -₹240,898 | 0 |
| 135 | Momentum at 13:15: Nifty move since yesterday close ≥0.3%, same direction | +₹134,909 | -₹17,036 | 16 | -₹11,468 | -₹137,744 | 0 |
| 136 | Reversal at 13:15: Nifty move since yesterday close ≥0.3%, opposite direction | +₹5,596 | -₹62,193 | 0 | -₹43,434 | -₹148,023 | 0 |
| 137 | Momentum at 13:15: Nifty move since yesterday close ≥0.6%, same direction | +₹94,802 | -₹6,316 | 0 | +₹4,583 | -₹86,869 | 0 |
| 138 | Reversal at 13:15: Nifty move since yesterday close ≥0.6%, opposite direction | +₹8,780 | -₹19,316 | 0 | -₹21,596 | -₹65,018 | 0 |
| 139 | Momentum at 13:15: Nifty move since today open ≥0.0%, same direction | +₹127,736 | -₹59,044 | 5 | -₹47,350 | -₹216,114 | 0 |
| 140 | Reversal at 13:15: Nifty move since today open ≥0.0%, opposite direction | +₹47,518 | -₹104,167 | 0 | -₹63,000 | -₹249,047 | 0 |
| 141 | Momentum at 13:15: Nifty move since today open ≥0.3%, same direction | +₹163,591 | -₹12,160 | 16 | -₹9,475 | -₹89,407 | 0 |
| 142 | Reversal at 13:15: Nifty move since today open ≥0.3%, opposite direction | +₹26,958 | -₹54,773 | 0 | -₹31,219 | -₹129,422 | 0 |
| 143 | Momentum at 13:15: Nifty move since today open ≥0.6%, same direction | +₹105,430 | -₹22,679 | 23 | -₹20,249 | -₹52,370 | 0 |
| 144 | Reversal at 13:15: Nifty move since today open ≥0.6%, opposite direction | +₹710 | -₹21,717 | 0 | -₹18,938 | -₹66,542 | 0 |
| 145 | Momentum at 14:15: Nifty move since yesterday close ≥0.0%, same direction | +₹34,761 | -₹55,648 | 0 | -₹49,188 | -₹186,860 | 0 |
| 146 | Reversal at 14:15: Nifty move since yesterday close ≥0.0%, opposite direction | +₹62,790 | -₹96,269 | 6 | -₹44,365 | -₹214,992 | 0 |
| 147 | Momentum at 14:15: Nifty move since yesterday close ≥0.3%, same direction | +₹44,557 | -₹11,359 | 0 | -₹31,468 | -₹81,184 | 0 |
| 148 | Reversal at 14:15: Nifty move since yesterday close ≥0.3%, opposite direction | +₹39,101 | -₹103,271 | 13 | -₹23,183 | -₹181,224 | 0 |
| 149 | Momentum at 14:15: Nifty move since yesterday close ≥0.6%, same direction | +₹81,707 | +₹16,198 | 10 | +₹6,920 | -₹26,307 | 0 |
| 150 | Reversal at 14:15: Nifty move since yesterday close ≥0.6%, opposite direction | +₹17,529 | -₹69,746 | 3 | -₹5,671 | -₹114,394 | 0 |
| 151 | Momentum at 14:15: Nifty move since today open ≥0.0%, same direction | +₹71,207 | -₹29,159 | 19 | -₹49,781 | -₹150,350 | 0 |
| 152 | Reversal at 14:15: Nifty move since today open ≥0.0%, opposite direction | +₹56,595 | -₹118,014 | 9 | -₹41,599 | -₹238,566 | 0 |
| 153 | Momentum at 14:15: Nifty move since today open ≥0.3%, same direction | +₹98,757 | -₹2,096 | 72 | -₹22,195 | -₹59,045 | 0 |
| 154 | Reversal at 14:15: Nifty move since today open ≥0.3%, opposite direction | +₹27,452 | -₹89,589 | 3 | -₹22,204 | -₹154,508 | 0 |
| 155 | Momentum at 14:15: Nifty move since today open ≥0.6%, same direction | +₹75,591 | +₹7,559 | 66 | +₹19,074 | -₹16,608 | 0 |
| 156 | Reversal at 14:15: Nifty move since today open ≥0.6%, opposite direction | +₹28,331 | -₹49,717 | 0 | -₹1,263 | -₹90,125 | 0 |
| 157 | Momentum at 14:45: Nifty move since yesterday close ≥0.0%, same direction | +₹35,257 | -₹52,046 | 12 | -₹33,462 | -₹131,654 | 0 |
| 158 | Reversal at 14:45: Nifty move since yesterday close ≥0.0%, opposite direction | +₹17,893 | -₹114,510 | 0 | -₹37,273 | -₹192,992 | 0 |
| 159 | Momentum at 14:45: Nifty move since yesterday close ≥0.3%, same direction | +₹31,566 | -₹22,061 | 8 | -₹20,391 | -₹77,355 | 0 |
| 160 | Reversal at 14:45: Nifty move since yesterday close ≥0.3%, opposite direction | +₹1,242 | -₹77,172 | 0 | -₹23,640 | -₹129,728 | 0 |
| 161 | Momentum at 14:45: Nifty move since yesterday close ≥0.6%, same direction | +₹41,836 | +₹15,998 | 0 | -₹1,900 | -₹15,566 | 0 |
| 162 | Reversal at 14:45: Nifty move since yesterday close ≥0.6%, opposite direction | +₹6,173 | -₹75,592 | 0 | -₹6,460 | -₹107,342 | 0 |
| 163 | Momentum at 14:45: Nifty move since today open ≥0.0%, same direction | +₹59,324 | -₹1,364 | 20 | -₹30,861 | -₹64,689 | 0 |
| 164 | Reversal at 14:45: Nifty move since today open ≥0.0%, opposite direction | +₹13,846 | -₹182,310 | 0 | -₹39,874 | -₹264,463 | 0 |
| 165 | Momentum at 14:45: Nifty move since today open ≥0.3%, same direction | +₹44,584 | +₹4,481 | 12 | -₹16,819 | -₹33,863 | 0 |
| 166 | Reversal at 14:45: Nifty move since today open ≥0.3%, opposite direction | +₹17,692 | -₹97,555 | 0 | -₹12,619 | -₹147,342 | 0 |
| 167 | Momentum at 14:45: Nifty move since today open ≥0.6%, same direction | +₹31,279 | +₹2,804 | 4 | -₹4,751 | -₹15,903 | 0 |
| 168 | Reversal at 14:45: Nifty move since today open ≥0.6%, opposite direction | +₹13,812 | -₹43,762 | 0 | +₹88 | -₹72,408 | 0 |

The full list of all individual strategies (every entry × exit × day filter, both decay estimates, both fill levels) is in `results/edge_search/all_strategies.csv`.
