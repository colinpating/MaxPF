# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Trust us on backs to buy and receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. The trade that joins two of those calls has paid every year: send a receiver we'd sell, get a back we'd buy at the same KTC price. The back returned $155 more on about $200 in Super Dynasty and $192 more in Die Nasty.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price on the same day comes from [boards.py](boards.py). KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks count from their fourth season. In years one to three the live price adds a [job forecast](../young_qb/PROVISIONAL.md) that these old boards can't rebuild. Without it we had 22 rookie quarterbacks well below KTC in Super Dynasty, and they returned exactly KTC's price: Burrow, Hurts, Purdy and Maye paid for Lance, Wilson and Levis. So nothing here says to sell a rookie quarterback.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB | $148 → $240 | 5 | +52% | $156 → $234 | 5 | +51% |
| Sell WR | $190 → $118 | 5 | −21% | $198 → $111 | 5 | −27% |
| Sell veteran QB | $424 → $263 | 5 | −21% | $274 → $204, 13 players | 2 | −5% |
| Buy veteran QB | $142 → $116 | 1 | −11% | $106 → $151 | 4 | +33% |
| Sell RB | $238 → $275 | 1 | +14% | $271 → $249 | 3 | +12% |
| Buy WR | $277 → $275 | 2 | −37% | $380 → $408 | 3 | −5% |
| Buy TE | $107 → $105 | 3 | +8% | $90 → $94 | 4 | +1% |
| Sell TE | $209 → $288 | 2 | +8% | $197 → $260 | 0 | −5% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10%: quarterbacks we liked more, backs and tight ends we liked less in Super Dynasty, and tight ends we liked less in Die Nasty. Die Nasty's veteran quarterbacks to buy look good but rest on Goff, Prescott and Allen.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB | +18% to +108%, +33% to +81% | +9% to +100%, +32% to +77% |
| Sell WR | −53% to −23%, −40% to −34% | −58% to −30%, −50% to −37% |
| Sell veteran QB | −58% to −21%, −63% to −25% | too few |

Only 35% / 32% of the backs beat their KTC price. Hubbard, Gibbs and McCaffrey or Robinson do a lot of the work. Without the best three the buys still made 32% / 18%. The quarterback call is the thinnest. From August it is down to −2% without Mahomes, Jackson and Murray.

## The trade

Each back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $155 (86 to 247) | 5 | $192 (97 to 310) | 5 |
| Career, August | $134 (54 to 211) | 5 | $135 (64 to 261) | 5 |
| One season, KTC resale | $64 (33 to 113) | 5 | $80 (37 to 113) | 5 |
| One season, plain points | $50 (21 to 101) | 4 | $72 (28 to 111) | 4 |
| Any back for any receiver | $129 (56 to 214) | 5 | $130 (54 to 216) | 5 |
| Any back for any receiver, one season | $30 | 3 | $19 | 3 |

Ranges resample the backs. Sending a veteran quarterback we'd sell in Super Dynasty made $215 (89 to 371) on about $180, and $98 (33 to 179) after one season, ahead in all five years each time. From August it made $140 (8 to 234).

Most of the career gain is the position. KTC gives backs 25% of its player dollars in Super Dynasty and 32% in Die Nasty. They returned 34% and 40%. Receivers got 38% and 45% and returned 30% and 32%. Our prices matter more over one season, where any back for any receiver made little.

Waiting costs. The same players' trade was 5% / 6% dearer by January 12 and 10% / 14% by August 28, in at least four of five years each. The 2021 offseason drives the size.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Backs we'd buy beat the average player by 26% / 23% and receivers we'd sell trailed by 16% / 17%, both in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Backs +20% / +24%, receivers −14% / −13%, five of five. In Super Dynasty the backs' gain comes mostly from the 2023 and 2024 boards (+49% and +21%, against 0 to +4% before).
- **A back-friendly stretch.** Backs took 37% / 42% of replayed prizes in 2015–20 and 38% / 43% in 2021–25.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 leave every trusted call at five of five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy RB +55% / +46%, sell WR −41% / −44%, the trade $157 / $213, ahead every year.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $15 / $11 a close trade in December and $26 / $21 in August, five of five years each, with a smaller typical miss. KTC orders players inside a position at least as well as we do, and much better by August, after trades, injuries and the draft. Its totals by position lost $10 to $12, zero of five.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $64 / $78 more, five of five.

## Limits

- The rule for trusting a call was set after seeing these results.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out too. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) has every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
