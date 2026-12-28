# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Most of the edge is in running backs the NFL drafted in the first two rounds. Trust us on those to buy and on receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. Send a receiver we'd sell for one of those backs at the same KTC price and the back returned $356 more on about $275 in Super Dynasty and $382 more on about $293 in Die Nasty, ahead every year. Backs drafted later aren't proven.

Rerun December 28 on the schedule-adjusted prices, with the [two team signs](#his-own-team-moved-on) in. They took KTC's better record away on early-round backs we'd sell and on tight ends we'd sell in Die Nasty. Only veteran quarterbacks we'd buy in Super Dynasty still go KTC's way.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). What is left counts every NFL player, whether or not someone in the league holds him today. It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only, with the [starters corrected](../download.py) where the schedule file is wrong. Backs split after the NFL draft's second round (pick 64). [own_team.py](own_team.py) then adds the team signs, each board with the cut fitted on the seasons finished by then.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB, rounds 1–2 | $256 → $479 | 5 | +77% | $274 → $492 | 5 | +52% |
| Sell WR | $206 → $122 | 5 | −25% | $202 → $101 | 5 | −32% |
| Sell veteran QB | $377 → $254 | 5 | −21% | $254 → $200, 12 players | 2 | +2% |
| Buy RB, drafted later | $105 → $129 | 4 | +44% | $109 → $140 | 4 | +38% |
| Sell RB, rounds 1–2 | $373 → $322 | 3 | +42% | $361 → $373 | 2 | +35% |
| Sell RB, drafted later | $136 → $104 | 4 | +3% | $163 → $115 | 5 | −10% |
| Buy veteran QB | $155 → $119 | 1 | −45% | $139 → $193 | 3 | +23% |
| Sell QB, years 1–3 | $424 → $393 | 4 | −23% | $196 → $70, 13 players | 5 | +3% |
| Buy QB, years 1–3 | $140 → $150, 14 players | 2 | −15% | $164 → $239 | 4 | +47% |
| Buy WR | $275 → $269 | 3 | −15% | $385 → $437 | 4 | −7% |
| Buy TE | $119 → $124 | 3 | +36% | $106 → $108 | 3 | +17% |
| Sell TE | $183 → $162 | 4 | −2% | $209 → $193 | 2 | −13% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10% and we won two seasons at most.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB, rounds 1–2 | +32% to +142%, +43% to +123% | +26% to +132%, +41% to +111% |
| Sell WR | −54% to −28%, −44% to −36% | −61% to −40%, −53% to −47% |
| Sell veteran QB | −54% to −9%, −45% to −25% | too few |

Without their three best (Gibbs, Robinson, and Cook or Henry) the early-round backs still made 53% / 43%. Only 46% / 47% of them beat their KTC price. The quarterback call is the thinnest. From August it is down to −11% without Mahomes, Jackson and Murray. Die Nasty's young quarterbacks to buy now pass the same line, on 35 players. Treat that one as new.

**The misses are a few stars.** Of the early-round backs we'd have sold, 80% / 71% did lose value. Taylor, McCaffrey and Henry took back most of the gain in Super Dynasty and all of it in Die Nasty. Without those three the sells return 54% / 53% less than KTC's price. Nobody could have named the stars in advance, so hold an early-round back even when KTC pays a little more than we would.

Don't sell a rookie quarterback on our price either. In the December 26 run the 19 we had well below KTC in Super Dynasty returned $356 on $366: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance.

## Two backs at the same KTC price

Every back KTC had at $50 or more, whatever we thought: one drafted in rounds 1–2 against those drafted later within 15% of his KTC price.

| Early minus later | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $152 (17 to 298) | 5 | $137 (0 to 294) | 5 |
| Career, August | $150 (5 to 299) | 5 | $151 (22 to 288) | 5 |
| Career, without the three best | $49 | 4 | $17 | 4 |
| One season, KTC resale | $42 (−15 to 101) | 4 | $28 (−25 to 81) | 4 |
| Same test, receivers | −$4 | 4 | −$7 | 3 |

The gain comes from longer careers more than from next season. Teams keep feeding backs they spent a high pick on, and managers mark those backs down for age. Henry, Cook and McCaffrey are the three best in both leagues.

**Our own price misses some of it too.** At the same price of ours, early-round backs returned $83 / $109 more every December since 2012 (−31 to 211 and −7 to 238), ahead in 10 of 13. But the gap is new. It averages $216 / $223 in 2020–24 against −$27 / −$7 in 2012–15. A heavier draft pick for backs was tried in the live price on December 26 and helped little, so no change is proposed. Retest it after January's locked scoring.

## The trade

Each early-round back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $356 (177 to 564) | 5 | $382 (199 to 602) | 5 |
| Career, August | $300 (138 to 458) | 5 | $285 (119 to 470) | 5 |
| One season, KTC resale | $181 (87 to 296) | 5 | $136 (70 to 209) | 4 |
| One season, plain points | $166 (74 to 280) | 4 | $135 (62 to 224) | 4 |
| Any early-round back, any receiver | $231 (75 to 406) | 4 | $218 (68 to 386) | 5 |
| Any later back, any receiver | $62 (6 to 123) | 5 | $73 (15 to 142) | 5 |

Ranges resample the backs. The back won 75% / 74% of these. The gain was $254 / $249 before the team signs. Sending a veteran quarterback we'd sell in Super Dynasty made $220 (72 to 386) on about $232, and $101 (20 to 189) after one season, ahead in four of five years each time.

Most of it is still the kind of player. Our prices matter more over one season, where any early-round back for any receiver made $55 / $30.

Waiting costs. The same players' trade was 8% / 9% dearer by January 12 and 20% / 19% by August 28, in all five years each time. [Timing](#when-ktc-moves) has the rest of the offseason.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Early-round backs we'd buy beat the average player by 44% / 34%, ahead in four of five, and receivers we'd sell trailed by 18%, five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Those backs +37% / +37%, receivers −16% / −13%.
- **The league shifting toward backs.** With every season's split between positions held at 2015–19, the trade makes $298 / $340 instead of $356 / $382, five of five, and two backs $130 / $124. Any receiver for any back, a pure bet on the position, leans on the shift more: $125 / $126 falls to $85 / $99. At the 2015–16 split, receivers' best years, the trade still makes $169 / $201 and that bet makes nothing.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 keep the backs and receivers at five of five years, the trade at $243 to $395 and the two-backs edge at $127 to $152.
- **Our own cutoffs.** Put the 20% line anywhere from 15% to 25% and the price match anywhere from 10% to 25%, and the trade makes $254 to $363 in Super Dynasty and $281 to $405 in Die Nasty, ahead in all five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy early-round RB +64% / +69%, sell WR −40% / −51%, the trade $251 / $343, two backs $99 / $132, each ahead in at least four of five.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $11 / $6 a close trade in December, five and four of five years. That was $13 / $10 before the team signs. KTC orders players inside a position at least as well as we do. Its totals by position lost $11 / $10, zero of five.

By late August the gain is $19 / $17 with our price brought through Week 17, or $24 / $20 with our price left at Week 15. The signs in this test come from the season before, not from that spring's moves. Quarterbacks gain most ($33 / $21) and receivers least ($13 / $12).

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $73 / $88 more, five of five.

## Two fixes without KTC

The players KTC read better were often quarterbacks whose job was changing (Watson, Love, Fields) and early-round backs after a hurt or down year (McCaffrey, Taylor, Barkley, Henry). [fixes.py](fixes.py) tests whether our own price can learn either one, on boards since 2012.

**Quarterback jobs. Worth adding before next season.** The table shows what each group returned per $1 of our December price, once the next season's Week 1 starters were known.

| | Super Dynasty | Die Nasty |
|---|---|---|
| Kept the job | $1.08 | $1.06 |
| Got it back after losing it or getting hurt | $1.51 | $1.43 |
| Won a job | $1.28 | $1.46 |
| Still the starter but hurt or suspended for the opener | $0.54 | $0.59 |
| Lost the job | $0.24 | $0.24 |
| Wasn't starting and still isn't | $0.59 | $0.45 |

So cut the ones who won't start and leave everyone else alone. The list goes in after the season, so the cut is fitted on end-of-season prices, with the team signs already in. They keep about 30% of their price for next season and 40% of it after that. With each year's cut learned only from what earlier prices had returned by then, close quarterback trades came out $7 / $4 better, ahead in eight of nine seasons in both leagues and still $4 / $2 without the two quarterbacks who helped most. That's a best case, because the test knows who started each team's first game. On December prices it made $8 / $5. Only 10% of the ones cut beat our price.

Three changes to that cut, each tested against it:

- **Raise the ones who won a job or got it back.** $1.60 / $1.60 more, but worse without the two who helped most, Joe Burrow and Dak Prescott, who came back from injuries.
- **Go easier on quarterbacks in years one to three.** $0.60 / $0 more, and worse without the best two.
- **Go easier only on first-rounders among them.** $1.50 / $0.90 worse.

Starters who missed the opener hurt or suspended are left alone, because the list says yes for them. The first version of this test cut them too (Andrew Luck, Kyler Murray and twelve others), which put the gain at $11 / $7 and kept half of the later seasons. The labels are by hand, in `HURT`. Cutting the four who were out for the whole season, or Deshaun Watson during his 11-game suspension, moves the gain by $0.60 or less.

[next_starters.py](../ktc/next_starters.py) applies the cut once the list is filled in.

**Hurt or down backs. No change.** Only 21% / 19% of early-round backs coming off one beat our price. They returned 52¢ / 57¢ per $1 before 2020 and $1.71 / $1.68 since, or 91¢ / 87¢ without McCaffrey, Taylor and Barkley. Counting the draft pick for more, or leaning on a back's best recent season or the games he missed, moved close trades by −$3 to $0. None of them helped at another position either.

## His own team moved on

Two signs our forecast can't see, at every position and with nothing to keep up by hand. [own_team.py](own_team.py) tests them on every end-of-season board since 2012.

- **He isn't with the team he started with.** These players returned less than our price at all four positions, at every stage of a career, and in 12 of 13 seasons in both leagues.
- **His team has drafted his position early since.** In rounds 1–2, after he came into the league, and that player is still there. The cut is full on draft day and fades evenly over the new player's first four seasons, so it never ends on a date.

Returned per $1 of our price, players at $20 or more, with teams as of the end of the season:

| | Not with his first team | Everyone else | Early pick since | Everyone else |
|---|---|---|---|---|
| QB | $0.68 / $0.62 | $1.10 / $1.10 | $0.59 / $0.56 | $1.06 / $1.05 |
| RB | $0.68 / $0.66 | $1.03 / $1.01 | $0.59 / $0.55 | $1.03 / $1.01 |
| WR | $0.59 / $0.60 | $1.09 / $1.10 | $0.83 / $0.85 | $1.10 / $1.12 |
| TE | $0.69 / $0.72 | $1.06 / $1.13 | $1.11 / $1.11 | $0.99 / $1.06 |

One cut serves all four positions. A player off his first team keeps 86% / 85% of next season and 63% / 61% of the four after it. With a new early pick he keeps 84% / 82% and 69% / 67%, fitted on what the first cut left. Each season below is graded with cuts learned from earlier prices only.

| Gain per close trade, 2016–24 | Super Dynasty | Ahead | Without the best two | Die Nasty | Ahead | Without the best two |
|---|---|---|---|---|---|---|
| Teams at the end of the season: first sign | $3.30 | 9 of 9 | $2.70 | $4.00 | 9 of 9 | $3.30 |
| second sign on top | $1.30 | 7 | $0.60 | $1.30 | 6 | $0.50 |
| both | $4.30 | 9 | $3.60 | $5.10 | 9 | $4.10 |
| Teams known in Week 1: first sign | $6.40 | 9 | $5.60 | $6.20 | 9 | $5.20 |
| second sign on top | $3.50 | 9 | $2.50 | $4.30 | 9 | $3.20 |
| both | $8.90 | 9 | $7.70 | $9.40 | 9 | $8.00 |

The Week 1 rows are a best case, because they know that spring's moves on the day of the trade. The first sign does most of the work. The second one matters mostly between the draft and Week 1. During the season, on 2020–24 boards at Weeks 2 to 12, both made $5 to $8 / $4 to $7 and were ahead in at least four of five years. Newer boards show smaller gains. More of their return is still an estimate, and the estimate uses today's price, which had no signs in it.

**What it gets wrong.** McCaffrey in 2023 ($807 → $538, returned $1,728), Davante Adams in 2022 ($537 → $361, $674), Tyreek Hill in 2022 ($448 → $262, $625) and Amari Cooper in 2020 ($361 → $199, $477). **What it gets right.** Fournette in 2020 ($743 → $460, returned $348), Kareem Hunt in 2019 ($680 → $426, $314), Hill in 2023 ($628 → $371, $360) and Barkley in 2025 ($654 → $453, $348).

**Tried and dropped.** A cut for each position (worse in both leagues). Sparing players who got paid or were traded for. Years since the move and contract years left. Any younger early pick on the roster, including castoffs, which blamed Jonathan Mingo for CeeDee Lamb. Only the picks made that spring (smaller gain). A flat three-year window, which fit about as well but needs an end date. A cut for players on no roster in Week 1 adds $1.50 to $1.80 in eight of nine seasons. It would need someone to say who is still a real free agent in May, so it isn't in.

**KTC misses the first sign too, except at quarterback.** Bought at KTC's December price, held for one season and sold a year later at KTC's price, 2020–24, with no say for our price:

| Worth a year later per $1 | Left first team | Everyone else | Years behind |
|---|---|---|---|
| WR | $0.71 / $0.69 | $1.00 / $0.98 | 5 of 5 |
| TE | $0.82 / $0.85 | $1.07 / $1.06 | 4 |
| RB | $0.92 / $0.83 | $1.11 / $1.04 | 4 |
| QB | $0.96 / $1.21 | $0.96 / $1.10 | 3 / 1 |

Plain fantasy points in place of replayed prizes say the same. Followed for the rest of their careers from January 5, receivers returned 47¢ / 42¢ and tight ends 55¢ / 50¢, about the same under 27, at 27 to 29 and past 30.

## When KTC moves

[timing.py](timing.py) follows the 250 most expensive players from January 5 to August 28, 2021–26, in KTC $, and keeps the ones who washed out. No games are played in between, so a change is only timing. Change since January 5, with how many of the six offseasons were up:

| | Late March | Before the draft | After the draft | Late August |
|---|---|---|---|---|
| RB | −6% (1) / −2% (2) | −8% (1) / −4% (1) | −12% (0) / −9% (0) | −14% (0) / −9% (0) |
| WR | −2% (3) / 0% (4) | −3% (1) / −1% (2) | −7% (0) / −5% (0) | −10% (0) / −8% (0) |
| TE | +5% (5) / +6% (6) | +3% (5) / +5% (5) | −3% (2) / 0% (4) | −10% (1) / −6% (0) |
| QB | +3% (6) / +5% (6) | +2% (5) / +6% (6) | −2% (3) / +6% (6) | −9% (1) / +2% (3) |

The players we'd sell fall fastest. By late August receivers we'd sell in December had lost 19% / 12% since January 12, down in all five years. Early-round backs we'd buy had lost 5% / 2%, so waiting for one of them to get cheaper gains little.

During the season rookies gained, from late August to January 5 of 2021–25: backs 14% / 17%, receivers 19% / 18%, tight ends 50% / 52% and quarterbacks 14% / 13%. Players in year seven or later lost 14% to 28%. That part isn't free. A season of points went with it.

Rookies join KTC's fixed scale each spring, which pushes every veteran down a little, so compare the two sides of a swap. Rookie firsts have three years of history and no steady pattern (up 5% and 4%, then down 13%, by just after the draft in Super Dynasty). The dates were picked after seeing the prices.

## Limits

- The rule for trusting a call was set after seeing these results. So was the draft-round split, one of seven tried on the backs. It holds on both boards, in both leagues and when our price is left out.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json), [fixes.json](fixes.json), [own_team.json](own_team.json) and [timing.json](timing.json) have every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`. To rerun: `prices.py` for weeks 2 4 6 8 10 12 15 17, `own_team.py`, then `timing.py`, `versus.py` and `fixes.py` on its `signed` folder.
