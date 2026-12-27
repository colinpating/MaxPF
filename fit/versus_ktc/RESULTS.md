# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Most of the edge is in running backs the NFL drafted in the first two rounds. Trust us on those to buy and on receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. Send a receiver we'd sell for one of those backs at the same KTC price and the back returned $256 more on about $240 in Super Dynasty and $285 more on about $265 in Die Nasty, ahead every year. Backs drafted later aren't proven.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only. Backs split after the NFL draft's second round (pick 64). The same code gives today's published price for every quarterback, receiver and tight end within 10 cents.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB, rounds 1–2 | $239 → $463 | 4 | +59% | $248 → $411 | 5 | +51% |
| Sell WR | $202 → $127 | 5 | −18% | $200 → $111 | 5 | −28% |
| Sell veteran QB | $493 → $307 | 5 | −20% | $264 → $209, 14 players | 2 | −5% |
| Buy RB, drafted later | $94 → $116 | 3 | +47% | $95 → $113 | 3 | +64% |
| Sell RB, rounds 1–2 | $399 → $509 | 0 | +21% | $418 → $480 | 1 | +30% |
| Sell RB, drafted later | $145 → $137 | 2 | −3% | $170 → $109 | 5 | −12% |
| Buy veteran QB | $140 → $113 | 1 | −12% | $104 → $153 | 5 | +34% |
| Sell QB, years 1–3 | $426 → $388 | 4 | −22% | $203 → $78, 14 players | 5 | +12% |
| Buy QB, years 1–3 | $137 → $129, 14 players | 2 | −44% | $150 → $226 | 3 | +47% |
| Buy WR | $280 → $283 | 2 | −36% | $355 → $387 | 3 | −8% |
| Buy TE | $108 → $111 | 3 | +20% | $91 → $95 | 4 | +30% |
| Sell TE | $187 → $213 | 3 | +6% | $202 → $241 | 0 | −5% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10% and we won two seasons at most.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB, rounds 1–2 | +36% to +153%, +33% to +125% | +12% to +125%, +27% to +104% |
| Sell WR | −52% to −23%, −40% to −34% | −58% to −31%, −50% to −37% |
| Sell veteran QB | −56% to −19%, −58% to −25% | too few |

Without their three best (Gibbs, McCaffrey and Robinson) the early-round backs still made 55% / 24%. Only 44% / 38% of them beat their KTC price. The quarterback call is the thinnest. From August it is down to −2% without Mahomes, Jackson and Murray.

**KTC's wins rest on a few stars.** Of the early-round backs we'd have sold, 65% / 62% did lose value. The misses were Henry, Taylor and McCaffrey, and they outweighed the rest. Without those three the sells return 35% / 33% less than KTC's price. The same goes for tight ends in Die Nasty (Kittle, Likely, McBride) and veteran quarterbacks to buy in Super Dynasty (Tannehill, Hurts, Rodgers). Nobody could have named the stars in advance, so the lesson is to hold an early-round back even when KTC pays more than we would.

Don't sell a rookie quarterback on our price either. In Super Dynasty the 19 we had well below KTC returned $355 on $361: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance. All 28 rookies at $50 or more returned $330. KTC had them at $366 and we had them at $247, the shortfall the job forecast's own check left.

## Two backs at the same KTC price

Every back KTC had at $50 or more, whatever we thought: one drafted in rounds 1–2 against those drafted later within 15% of his KTC price.

| Early minus later | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $161 (23 to 307) | 5 | $150 (13 to 317) | 5 |
| Career, August | $158 (17 to 310) | 5 | $158 (34 to 292) | 5 |
| Career, without the three best | $58 | 4 | $30 | 4 |
| One season, KTC resale | $42 (−14 to 103) | 4 | $28 (−24 to 80) | 4 |
| Same test, receivers | −$2 | 4 | −$4 | 4 |
| Same test, tight ends | $35 (−75 to 177) | 3 | $8 (−64 to 97) | 3 |

The gain comes from longer careers more than from next season. Teams keep feeding backs they spent a high pick on, and managers mark those backs down for age. Henry, Cook and McCaffrey are the three best in both leagues.

**Our own price misses some of it too.** At the same price of ours, early-round backs returned $86 / $98 more every December since 2012 (−21 to 208 and −21 to 224), ahead in 9 / 10 of 13. But the gap is new: −$11 / −$7 in 2012–15, +$44 / +$98 in 2016–19, +$196 / +$181 in 2020–24, and $5 / $14 without the three best. A heavier draft pick for backs was tried in the live price on December 26 and helped little, so no change is proposed. Retest it after January's locked scoring.

## The trade

Each early-round back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $256 (135 to 386) | 5 | $285 (129 to 476) | 5 |
| Career, August | $220 (80 to 361) | 5 | $228 (87 to 384) | 5 |
| One season, KTC resale | $113 (46 to 181) | 4 | $120 (55 to 200) | 5 |
| One season, plain points | $105 (36 to 173) | 4 | $120 (46 to 221) | 4 |
| Any early-round back, any receiver | $238 (81 to 413) | 5 | $226 (79 to 398) | 5 |
| Any later back, any receiver | $61 (7 to 120) | 5 | $67 (14 to 129) | 5 |

Ranges resample the backs. The back won 72% / 68% of these. Sending a veteran quarterback we'd sell in Super Dynasty made $280 (107 to 507) on about $220, and $134 (36 to 240) after one season, ahead in all five years each time. From August it made $226 (−16 to 447).

Most of it is the kind of player. Our prices matter more over one season, where any early-round back for any receiver made $54 / $29.

Waiting costs. The same players' trade was 9% / 10% dearer by January 12 and 15% / 21% by August 28, in at least four of five years each time.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Early-round backs we'd buy beat the average player by 42% / 34% and receivers we'd sell trailed by 15% / 18%, all in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Those backs +37% / +36%, receivers −12% / −14%.
- **The league shifting toward backs.** Backs took 36% / 41% of replayed prizes in 2015–19 and 39% / 43% in 2023–25. Receivers slipped from 31% / 32% to 30% / 31%. With every season's split between positions held at 2015–19, the trade makes $206 / $250 instead of $256 / $285, five of five, and two backs $138 / $131. Any receiver for any back, a pure bet on the position, leans on the shift more: $127 / $126 falls to $88 / $102. At the 2015–16 split, receivers' best years, the trade still makes $96 / $132 and that bet makes nothing. The bigger change is KTC's. It cut backs from 28% / 36% of its player dollars in December 2020 to 22% / 29% in 2024.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 keep every trusted call at four or five of five years, the trade at $233 to $287 and the two-backs edge at $136 to $163.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy early-round RB +85% / +54%, sell WR −39% / −50%, the trade $232 / $290, two backs $107 / $139, each ahead in at least four of five. Without its three best players Die Nasty's back call turns to −9%.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $13 / $10 a close trade in December, five of five years, with a smaller typical miss. KTC orders players inside a position at least as well as we do. Its totals by position lost $9 to $13, zero of five.

By late August the gain is $20 / $18 with our price brought through Week 17, or $25 / $21 with our price left at Week 15. Quarterbacks gain most ($34 / $24) and receivers least ($14 / $12). It isn't only offseason news. Players with a new team, a Week 1 reserve spot, a changed quarterback job or a top-100 rookie at their position gained $18 / $16, and everyone else $22 / $20.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $61 / $79 more, five of five.

## Two fixes without KTC

The players KTC read better were often quarterbacks whose job was changing (Watson, Love, Fields) and early-round backs after a hurt or down year (McCaffrey, Taylor, Barkley, Henry). [fixes.py](fixes.py) tests whether our own price can learn either one, on December boards since 2012.

**Quarterback jobs. Worth adding before next season.** The table shows what each group returned per $1 of our December price, once the next season's Week 1 starter was known.

| | Super Dynasty | Die Nasty |
|---|---|---|
| Kept the job | $1.10 | $1.08 |
| Got it back after losing it or getting hurt | $1.55 | $1.54 |
| Won a job | $1.92 | $2.16 |
| Lost the job | $0.38 | $0.42 |

Halve the ones who lost it, raise the ones who won it or got it back by half and leave everyone else alone. With those factors learned from earlier seasons only, close quarterback trades came out $12 / $7 better, ahead in 9 / 8 of nine seasons and still $8 / $4 without the two quarterbacks who helped most. Moving every group by its own record did worse. No price moves unless a job does.

The starters list built for this on December 4 no longer works. It scales season values that the December 17 method replaces, and cutting every quarterback there by 60% moved only 15 fringe players. [HANDOFF.md](../../HANDOFF.md) has the steps to reconnect it.

**Hurt or down backs. No change.** Only 21% / 19% of early-round backs coming off one beat our price. They returned 52¢ / 57¢ per $1 before 2020 and $1.76 / $1.75 since, or 90¢ / 88¢ without McCaffrey, Taylor and Barkley. Counting the draft pick for more, or leaning on a back's best recent season or the games he missed, moved close trades by −$3 to +$1 and lost money without the two backs who helped most. None of them helped at another position.

## Limits

- The rule for trusting a call was set after seeing these results. So was the draft-round split, one of seven tried on the backs. It holds on both boards, in both leagues and when our price is left out.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) and [fixes.json](fixes.json) have every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
