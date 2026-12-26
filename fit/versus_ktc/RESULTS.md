# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Trust us on backs to buy and receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. The trade that joins two of those calls has paid every year: send a receiver we'd sell, get a back we'd buy at the same KTC price. The back returned $156 more on about $200 in Super Dynasty and $185 more in Die Nasty.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only. The same code gives today's published price for every quarterback, receiver and tight end to the cent.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB | $146 → $239 | 5 | +53% | $155 → $232 | 5 | +51% |
| Sell WR | $194 → $123 | 5 | −21% | $197 → $108 | 5 | −27% |
| Sell veteran QB | $493 → $307 | 5 | −20% | $273 → $204, 13 players | 2 | −5% |
| Buy veteran QB | $138 → $110 | 1 | −11% | $103 → $151 | 5 | +33% |
| Sell QB, years 1–3 | $426 → $388 | 4 | −22% | $203 → $78, 14 players | 5 | +12% |
| Buy QB, years 1–3 | $130 → $124, 15 players | 2 | −42% | $153 → $220 | 3 | +43% |
| Sell RB | $234 → $271 | 1 | +13% | $253 → $233 | 2 | +15% |
| Buy WR | $288 → $288 | 2 | −36% | $392 → $447 | 4 | +1% |
| Buy TE | $109 → $108 | 3 | +4% | $90 → $94 | 4 | +2% |
| Sell TE | $201 → $275 | 2 | +7% | $200 → $261 | 0 | −5% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10%: veteran quarterbacks we liked more, backs and tight ends we liked less in Super Dynasty, and tight ends we liked less in Die Nasty. Die Nasty's quarterbacks and receivers to buy look good but rest on three players each.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB | +17% to +113%, +35% to +85% | +7% to +98%, +31% to +78% |
| Sell WR | −51% to −22%, −40% to −33% | −59% to −32%, −51% to −38% |
| Sell veteran QB | −56% to −19%, −58% to −25% | too few |

Only 35% / 31% of the backs beat their KTC price. Hubbard, Gibbs and McCaffrey or Robinson do a lot of the work. Without the best three the buys still made 33% / 18%. The quarterback call is the thinnest. From August it is down to −2% without Mahomes, Jackson and Murray.

Don't sell a rookie quarterback on our price. In Super Dynasty the 19 we had well below KTC returned $355 on $361: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance. All 28 rookies at $50 or more returned $330. KTC had them at $366 and we had them at $249, the shortfall the job forecast's own check left. The years 1–3 sells only look right because of Herbert, Stroud and Lance.

## The trade

Each back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $156 (75 to 244) | 5 | $185 (96 to 284) | 5 |
| Career, August | $136 (52 to 225) | 5 | $135 (53 to 229) | 5 |
| One season, KTC resale | $66 (29 to 103) | 5 | $78 (41 to 119) | 5 |
| One season, plain points | $52 (13 to 94) | 4 | $73 (33 to 120) | 4 |
| Any back for any receiver | $127 (51 to 208) | 5 | $126 (54 to 209) | 5 |
| Any back for any receiver, one season | $28 (4 to 54) | 3 | $19 (−3 to 42) | 3 |

Ranges resample the backs. Sending a veteran quarterback we'd sell in Super Dynasty made $223 (109 to 357) on about $180, and $120 (54 to 194) after one season, ahead in all five years each time. From August it made $146 (−30 to 318).

Most of the career gain is the position. KTC gives backs 25% of its player dollars in Super Dynasty and 32% in Die Nasty. They returned 35% and 40%. Receivers got 38% and 45% and returned 30% and 32%. Our prices matter more over one season, where any back for any receiver made little.

Waiting costs. The same players' trade was 5% / 6% dearer by January 12 and 11% / 16% by August 28, in four of five years each. The 2021 offseason drives the size.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Backs we'd buy beat the average player by 26% / 22% and receivers we'd sell trailed by 15% / 18%, both in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Backs +20% / +24%, receivers −13% / −14%. In Super Dynasty the backs' gain is the 2023 and 2024 boards (+47% and +22%, against +2% to +8% before).
- **A back-friendly stretch.** Backs took 37% / 42% of replayed prizes in 2015–20 and 38% / 43% in 2021–25.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 leave every trusted call at five of five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy RB +68% / +49%, sell WR −39% / −48%, the trade $160 / $213, ahead every year. Without its three best players Die Nasty's back call is down to +6%.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $13 / $11 a close trade in December and $25 / $21 in August, five of five years each, with a smaller typical miss. KTC orders players inside a position at least as well as we do, and much better by August, after trades, injuries and the draft. Its totals by position lost $9 to $12, zero of five.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $60 / $78 more, five of five.

## Limits

- The rule for trusting a call was set after seeing these results.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) has every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
