# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Most of the edge is in running backs the NFL drafted in the first two rounds. Trust us on those to buy and on receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. Send a receiver we'd sell for one of those backs at the same KTC price and the back returned $254 more on about $245 in Super Dynasty and $249 more on about $265 in Die Nasty, ahead every year. Backs drafted later aren't proven.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). What is left counts every NFL player, whether or not someone in the league holds him today. It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only, with the [starters corrected](../download.py) where the schedule file is wrong. Backs split after the NFL draft's second round (pick 64). On the data behind the December 27 prices, the same code gives the published price for every quarterback, receiver and tight end within 10 cents.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB, rounds 1–2 | $237 → $447 | 4 | +56% | $253 → $411 | 5 | +48% |
| Sell WR | $204 → $128 | 5 | −20% | $202 → $113 | 5 | −29% |
| Sell veteran QB | $502 → $307 | 5 | −21% | $270 → $211, 14 players | 2 | −7% |
| Buy RB, drafted later | $95 → $118 | 4 | +48% | $96 → $114 | 3 | +64% |
| Sell RB, rounds 1–2 | $403 → $509 | 0 | +20% | $423 → $480 | 1 | +29% |
| Sell RB, drafted later | $147 → $138 | 3 | +1% | $173 → $111 | 5 | −12% |
| Buy veteran QB | $141 → $113 | 1 | −13% | $103 → $151 | 5 | +34% |
| Sell QB, years 1–3 | $426 → $389 | 4 | −23% | $207 → $81, 14 players | 5 | +11% |
| Buy QB, years 1–3 | $134 → $135, 14 players | 2 | −36% | $153 → $229 | 3 | +51% |
| Buy WR | $285 → $284 | 1 | −36% | $363 → $388 | 3 | −9% |
| Buy TE | $109 → $116 | 4 | +27% | $92 → $98 | 4 | +33% |
| Sell TE | $189 → $217 | 3 | +6% | $206 → $244 | 0 | −6% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10% and we won two seasons at most.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB, rounds 1–2 | +33% to +147%, +31% to +121% | +9% to +121%, +26% to +100% |
| Sell WR | −52% to −24%, −40% to −35% | −58% to −31%, −49% to −37% |
| Sell veteran QB | −56% to −21%, −59% to −27% | too few |

Without their three best (Gibbs, McCaffrey and Robinson) the early-round backs still made 52% / 22%. Only 43% / 38% of them beat their KTC price. The quarterback call is the thinnest. From August it is down to −4% without Mahomes, Jackson and Murray.

**KTC's wins rest on a few stars.** Of the early-round backs we'd have sold, 70% / 62% did lose value. The misses were Henry, Taylor and McCaffrey, and they outweighed the rest. Without those three the sells return 36% / 34% less than KTC's price. The same goes for tight ends in Die Nasty (Kittle, Likely, McBride) and veteran quarterbacks to buy in Super Dynasty (Tannehill, Hurts, Rodgers). Nobody could have named the stars in advance, so the lesson is to hold an early-round back even when KTC pays more than we would.

Don't sell a rookie quarterback on our price either. In Super Dynasty the 19 we had well below KTC returned $356 on $366: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance. All 28 rookies at $50 or more returned $330. KTC had them at $372 and we had them at $251, the shortfall the job forecast's own check left.

## Two backs at the same KTC price

Every back KTC had at $50 or more, whatever we thought: one drafted in rounds 1–2 against those drafted later within 15% of his KTC price.

| Early minus later | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $157 (21 to 297) | 5 | $143 (3 to 302) | 5 |
| Career, August | $155 (14 to 307) | 5 | $157 (29 to 291) | 5 |
| Career, without the three best | $55 | 4 | $23 | 4 |
| One season, KTC resale | $43 (−15 to 102) | 4 | $28 (−24 to 81) | 4 |
| Same test, receivers | −$3 | 4 | −$6 | 3 |
| Same test, tight ends | $41 (−66 to 180) | 3 | $10 (−61 to 85) | 3 |

The gain comes from longer careers more than from next season. Teams keep feeding backs they spent a high pick on, and managers mark those backs down for age. Henry, Cook and McCaffrey are the three best in both leagues.

**Our own price misses some of it too.** At the same price of ours, early-round backs returned $83 / $97 more every December since 2012 (−21 to 205 and −17 to 226), ahead in 9 / 10 of 13. But the gap is new: −$11 / −$7 in 2012–15, +$43 / +$98 in 2016–19, +$189 / +$180 in 2020–24, and $3 / $13 without the three best. A heavier draft pick for backs was tried in the live price on December 26 and helped little, so no change is proposed. Retest it after January's locked scoring.

## The trade

Each early-round back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $254 (136 to 386) | 5 | $249 (114 to 405) | 5 |
| Career, August | $218 (76 to 360) | 5 | $226 (82 to 385) | 5 |
| One season, KTC resale | $115 (47 to 185) | 4 | $112 (51 to 188) | 4 |
| One season, plain points | $107 (37 to 179) | 4 | $111 (39 to 201) | 4 |
| Any early-round back, any receiver | $237 (80 to 415) | 5 | $225 (75 to 395) | 5 |
| Any later back, any receiver | $62 (7 to 123) | 5 | $73 (14 to 144) | 5 |

Ranges resample the backs. The back won 72% / 65% of these. Sending a veteran quarterback we'd sell in Super Dynasty made $279 (113 to 505) on about $230, and $136 (36 to 243) after one season, ahead in all five years each time. From August it made $226 (−18 to 442).

Most of it is the kind of player. Our prices matter more over one season, where any early-round back for any receiver made $55 / $30.

Waiting costs. The same players' trade was 8% / 11% dearer by January 12 and 15% / 22% by August 28, in at least four of five years each time.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Early-round backs we'd buy beat the average player by 42% / 34% and receivers we'd sell trailed by 15% / 18%, all in five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Those backs +36% / +37%, receivers −12% / −14%.
- **The league shifting toward backs.** Backs took 36% / 41% of replayed prizes in 2015–19 and 39% / 43% in 2023–25. Receivers slipped from 31% / 32% to 30% / 31%. With every season's split between positions held at 2015–19, the trade makes $198 / $215 instead of $254 / $249, ahead in five / four of five, and two backs $131 / $130. Any receiver for any back, a pure bet on the position, leans on the shift more: $127 / $129 falls to $88 / $102. At the 2015–16 split, receivers' best years, the trade still makes $95 / $103 and that bet makes nothing. The bigger change is KTC's. It cut backs from 28% / 36% of its player dollars in December 2020 to 22% / 29% in 2024.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 keep every trusted call at four or five of five years, the trade at $227 to $288 and the two-backs edge at $132 to $158.
- **Our own cutoffs.** Put the 20% line anywhere from 15% to 25% and the price match anywhere from 10% to 25%, and the trade makes $206 to $297 in Super Dynasty and $222 to $335 in Die Nasty, ahead in at least four / five of five. One player can still matter. DK Metcalf sat right on the line in Die Nasty in December 2022 and was the only match for McCaffrey. Counting him, the trade makes $284.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy early-round RB +81% / +51%, sell WR −40% / −49%, the trade $231 / $289, two backs $104 / $138, each ahead in at least four of five. Without its three best players Die Nasty's back call turns to −11%.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $13 / $10 a close trade in December, five of five years, with a smaller typical miss. KTC orders players inside a position at least as well as we do. Its totals by position lost $9 to $13, zero of five.

By late August the gain is $20 / $18 with our price brought through Week 17, or $25 / $21 with our price left at Week 15. Quarterbacks gain most ($34 / $23) and receivers least ($14 / $12). It isn't only offseason news. Players with a new team, a Week 1 reserve spot, a changed quarterback job or a top-100 rookie at their position gained $18 / $16, and everyone else $22 / $20.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $62 / $81 more, five of five.

## Two fixes without KTC

The players KTC read better were often quarterbacks whose job was changing (Watson, Love, Fields) and early-round backs after a hurt or down year (McCaffrey, Taylor, Barkley, Henry). [fixes.py](fixes.py) tests whether our own price can learn either one, on boards since 2012.

**Quarterback jobs. Worth adding before next season.** The table shows what each group returned per $1 of our December price, once the next season's Week 1 starters were known.

| | Super Dynasty | Die Nasty |
|---|---|---|
| Kept the job | $1.09 | $1.07 |
| Got it back after losing it or getting hurt | $1.51 | $1.41 |
| Won a job | $1.31 | $1.52 |
| Still the starter but hurt or suspended for the opener | $0.55 | $0.60 |
| Lost the job | $0.24 | $0.29 |
| Wasn't starting and still isn't | $0.59 | $0.42 |

So cut the ones who won't start and leave everyone else alone. The list goes in after the season, so the cut is fitted on end-of-season prices. They keep about 30% of their price for next season and 37% of it after that. With each year's cut learned only from what earlier prices had returned by then, close quarterback trades came out $7 / $4 better, ahead in eight of nine seasons in both leagues and still $5 / $3 without the two quarterbacks who helped most. That's a best case, because the test knows who started each team's first game. On December prices it made $8 / $5. Only 13% / 11% of the ones cut beat our price.

Three changes to that cut, each tested against it:

- **Raise the ones who won a job or got it back.** $1.50 / $1.20 more, but $1 worse without Joe Burrow and Dak Prescott, who came back from injuries.
- **Go easier on quarterbacks in years one to three.** $0.30 / $0 more, and worse without the best two.
- **Go easier only on first-rounders among them.** $1.50 / $0.90 worse.

Starters who missed the opener hurt or suspended are left alone, because the list says yes for them. The first version of this test cut them too (Andrew Luck, Kyler Murray and twelve others), which put the gain at $11 / $7 and kept half of the later seasons. The labels are by hand, in `HURT`. Cutting the four who were out for the whole season, or Deshaun Watson during his 11-game suspension, moves the gain by $0.60 or less.

[next_starters.py](../ktc/next_starters.py) applies the cut once the list is filled in.

**Hurt or down backs. No change.** Only 21% / 18% of early-round backs coming off one beat our price. They returned 52¢ / 57¢ per $1 before 2020 and $1.74 / $1.72 since, or 90¢ / 86¢ without McCaffrey, Taylor and Barkley. Counting the draft pick for more, or leaning on a back's best recent season or the games he missed, moved close trades by −$3 to $0. None of them helped at another position either.

## Limits

- The rule for trusting a call was set after seeing these results. So was the draft-round split, one of seven tried on the backs. It holds on both boards, in both leagues and when our price is left out.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json) and [fixes.json](fixes.json) have every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`.
