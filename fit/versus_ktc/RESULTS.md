# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Trust us on backs to buy and receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. The trade that joins two of those calls has paid every year: send a receiver we'd sell, get a back we'd buy at the same KTC price. The back returned $153 more on about $200 in Super Dynasty and $183 more in Die Nasty.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks count from their fourth season. In years one to three the live price adds a [job forecast](../young_qb/PROVISIONAL.md) that these old boards can't rebuild. Without it we had 22 rookie quarterbacks well below KTC in Super Dynasty, and they returned KTC's price: Burrow, Hurts, Purdy and Maye paid for Lance, Wilson and Levis. So nothing here says to sell a rookie quarterback.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB | $148 → $240 | 5 | +52% | $155 → $231 | 5 | +51% |
| Sell WR | $194 → $124 | 5 | −21% | $198 → $108 | 5 | −27% |
| Sell veteran QB | $481 → $300 | 5 | −23% | $273 → $204, 13 players | 2 | −5% |
| Buy veteran QB | $138 → $110 | 1 | −11% | $108 → $151 | 4 | +33% |
| Sell RB | $232 → $266 | 1 | +13% | $252 → $229 | 3 | +11% |
| Buy WR | $282 → $282 | 2 | −38% | $401 → $462 | 4 | −5% |
| Buy TE | $107 → $105 | 3 | +7% | $89 → $93 | 4 | +2% |
| Sell TE | $204 → $278 | 2 | +8% | $195 → $260 | 0 | −5% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10%: quarterbacks we liked more, backs and tight ends we liked less in Super Dynasty, and tight ends we liked less in Die Nasty. Die Nasty's veteran quarterbacks and receivers to buy look good but rest on three players each.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB | +20% to +111%, +32% to +80% | +8% to +97%, +31% to +77% |
| Sell WR | −51% to −22%, −40% to −32% | −59% to −31%, −52% to −38% |
| Sell veteran QB | −57% to −22%, −61% to −24% | too few |

Only 35% / 31% of the backs beat their KTC price. Hubbard, Gibbs and McCaffrey or Robinson do a lot of the work. Without the best three the buys still made 32% / 17%. The quarterback call is the thinnest. From August it is down to −4% without Mahomes, Jackson and Murray.

## The trade

Each back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $153 (78 to 237) | 5 | $183 (100 to 279) | 5 |
| Career, August | $134 (49 to 221) | 5 | $135 (52 to 225) | 5 |
| One season, KTC resale | $64 (27 to 100) | 5 | $80 (43 to 119) | 5 |
| One season, plain points | $50 (12 to 91) | 4 | $73 (35 to 117) | 4 |
| Any back for any receiver | $127 (53 to 211) | 5 | $126 (51 to 210) | 5 |
| Any back for any receiver, one season | $28 (4 to 53) | 3 | $19 (−3 to 42) | 3 |

Ranges resample the backs. Sending a veteran quarterback we'd sell in Super Dynasty made $214 (107 to 339) on about $180, and $110 (41 to 189) after one season, ahead in all five years each time. From August it made $138 (−27 to 311).

Most of the career gain is the position. KTC gives backs 25% of its player dollars in Super Dynasty and 32% in Die Nasty. They returned 34% and 40%. Receivers got 38% and 45% and returned 30% and 32%. Our prices matter more over one season, where any back for any receiver made little.

Waiting costs. The same players' trade was 4% / 6% dearer by January 12 and 10% / 16% by August 28, in four of five years each. The 2021 offseason drives the size.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Backs we'd buy beat the average player by 26% / 23% and receivers we'd sell trailed by 15% / 18%, both in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Backs +20% / +24%, receivers −13% / −14%. In Super Dynasty the backs' gain is the 2023 and 2024 boards (+49% and +21%, against 0 to +3% before).
- **A back-friendly stretch.** Backs took 37% / 42% of replayed prizes in 2015–20 and 38% / 43% in 2021–25.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 leave every trusted call at five of five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy RB +58% / +49%, sell WR −39% / −48%, the trade $146 / $213, ahead every year. Without its three best players Die Nasty's back call is down to +6%.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $15 / $11 a close trade in December and $26 / $21 in August, five of five years each, with a smaller typical miss. KTC orders players inside a position at least as well as we do, and much better by August, after trades, injuries and the draft. Its totals by position lost $10 to $12, zero of five.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $61 / $79 more, five of five.

## Limits

- The rule for trusting a call was set after seeing these results.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out too. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) has every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
