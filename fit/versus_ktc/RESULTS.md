# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Trust us on backs to buy and receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. The trade that joins two of those calls has paid every year: send a receiver we'd sell, get a back we'd buy at the same KTC price. The back returned $174 more on about $200 in Super Dynasty and $201 more in Die Nasty.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only. The same code gives today's published price for every quarterback, receiver and tight end to the cent.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB | $147 → $241 | 5 | +54% | $152 → $224 | 5 | +56% |
| Sell WR | $202 → $127 | 5 | −18% | $200 → $111 | 5 | −28% |
| Sell veteran QB | $493 → $307 | 5 | −20% | $264 → $209, 14 players | 2 | −5% |
| Buy veteran QB | $140 → $113 | 1 | −12% | $104 → $153 | 5 | +34% |
| Sell QB, years 1–3 | $426 → $388 | 4 | −22% | $203 → $78, 14 players | 5 | +12% |
| Buy QB, years 1–3 | $137 → $129, 14 players | 2 | −44% | $150 → $226 | 3 | +47% |
| Sell RB | $234 → $267 | 2 | +11% | $253 → $233 | 2 | +14% |
| Buy WR | $280 → $283 | 2 | −36% | $355 → $387 | 3 | −8% |
| Buy TE | $108 → $111 | 3 | +20% | $91 → $95 | 4 | +30% |
| Sell TE | $187 → $213 | 3 | +6% | $202 → $241 | 0 | −5% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10% and we won two seasons at most: veteran quarterbacks we liked more and backs we liked less in Super Dynasty, and tight ends we liked less in Die Nasty. Die Nasty's quarterbacks to buy look good but rest on three players.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB | +17% to +113%, +35% to +85% | +3% to +99%, +26% to +79% |
| Sell WR | −52% to −24%, −40% to −34% | −58% to −31%, −50% to −38% |
| Sell veteran QB | −56% to −19%, −58% to −25% | too few |

Only 34% / 30% of the backs beat their KTC price. Hubbard, Gibbs and McCaffrey or Robinson do a lot of the work. Without the best three the buys still made 33% / 13%. The quarterback call is the thinnest. From August it is down to −2% without Mahomes, Jackson and Murray.

Don't sell a rookie quarterback on our price. In Super Dynasty the 19 we had well below KTC returned $355 on $361: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance. All 28 rookies at $50 or more returned $330. KTC had them at $366 and we had them at $247, the shortfall the job forecast's own check left. The years 1–3 sells only look right because of Herbert, Stroud and Lance.

## The trade

Each back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $174 (88 to 269) | 5 | $201 (106 to 311) | 5 |
| Career, August | $125 (48 to 211) | 5 | $137 (52 to 234) | 5 |
| One season, KTC resale | $69 (31 to 109) | 5 | $85 (47 to 128) | 5 |
| One season, plain points | $54 (13 to 93) | 4 | $81 (41 to 129) | 5 |
| Any back for any receiver | $127 (52 to 208) | 5 | $126 (53 to 210) | 5 |
| Any back for any receiver, one season | $28 (2 to 53) | 3 | $19 (−3 to 43) | 3 |

Ranges resample the backs. Sending a veteran quarterback we'd sell in Super Dynasty made $224 (110 to 358) on about $180, and $120 (53 to 197) after one season, ahead in all five years each time. From August it made $147 (−24 to 321).

Most of the career gain is the position. KTC gives backs 25% of its player dollars in Super Dynasty and 32% in Die Nasty. They returned 35% and 40%. Receivers got 38% and 45% and returned 30% and 32%. Our prices matter more over one season, where any back for any receiver made little.

Waiting costs. The same players' trade was 5% / 6% dearer by January 12 and 10% / 15% by August 28, in at least four of five years each time. The 2021 offseason drives the size.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Backs we'd buy beat the average player by 26% / 24% and receivers we'd sell trailed by 15% / 18%, both in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Backs +20% / +26%, receivers −12% / −14%. In Super Dynasty the backs' gain is the 2023 and 2024 boards (+47% and +22%, against +2% to +8% before).
- **A back-friendly stretch.** Backs took 37% / 42% of replayed prizes in 2015–20 and 38% / 43% in 2021–25.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 leave every trusted call at five of five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy RB +68% / +49%, sell WR −39% / −50%, the trade $158 / $212, ahead every year. Without its three best players Die Nasty's back call is down to +6%.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $13 / $10 a close trade in December and $25 / $21 in August, five of five years each, with a smaller typical miss. KTC orders players inside a position at least as well as we do, and much better by August, after trades, injuries and the draft. Its totals by position lost $9 to $13, zero of five.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $61 / $79 more, five of five.

## Limits

- The rule for trusting a call was set after seeing these results.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) has every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
