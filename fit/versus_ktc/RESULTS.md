# Us or KTC?

When we and KTC disagree on an NFL player, who has been right? Research only. No price changes.

**Answer.** Most of the edge is in running backs the NFL drafted in the first two rounds. Trust us on those to buy and on receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. Send a receiver we'd sell for one of those backs at the same KTC price and the back returned $372 more on about $288 in Super Dynasty and $406 more on about $313 in Die Nasty, ahead every year. Backs drafted later aren't proven.

Rerun December 28 on the schedule-adjusted prices, with the [two team signs](#his-own-team-moved-on) in. KTC has the better record on one call, early-round backs we'd sell in Die Nasty.

The answer, the table of calls and the team-sign sections use the narrower second sign from later that day. The ranges, the two tables of trades, the tries to break it and the two fixes below are from the run just before it. The rerun is in `results.json` and `fixes.json`. It moved most of those by a few dollars and turned none of the three calls above.

## How it works

Our price at the time comes from [prices.py](prices.py), today's method fitted only on earlier seasons. KTC's price comes from [boards.py](boards.py), the last board out by that date. KTC's archive leaves out players who later dropped off its list (36 of its top 150 in December 2020), which flatters every buy. We fill them in from FantasyPros' full weekly rankings.

A call is a player we price 20% or more away from KTC, with $50 or more at stake. Returned is replayed prize money from the next season on, discounted 8% a year, plus what is left at half our price and half KTC $ ([the agreed scoring](../SCORING.md)). What is left counts every NFL player, whether or not someone in the league holds him today. It counts 2026 through Week 15. Five December boards, 2020–24, with August as a second look.

Quarterbacks split at their fourth season. In years one to three the live December price uses a [job forecast](../young_qb/PROVISIONAL.md), refitted here on earlier seasons only, with the [starters corrected](../download.py) where the schedule file is wrong. Backs split after the NFL draft's second round (pick 64). [own_team.py](own_team.py) then adds the team signs, each board with the cut fitted on the seasons finished by then.

## The calls

KTC $ → returned, December boards. Years is how many of the five we were right. August is the change from KTC $ on August boards.

| | Super Dynasty | Years | August | Die Nasty | Years | August |
|---|---|---|---|---|---|---|
| Buy RB, rounds 1–2 | $263 → $501 | 5 | +80% | $283 → $508 | 5 | +53% |
| Sell WR | $202 → $117 | 5 | −28% | $194 → $94 | 5 | −34% |
| Sell veteran QB | $341 → $227 | 5 | −23% | $233 → $204, 15 players | 3 | +3% |
| Buy RB, drafted later | $108 → $137 | 4 | +44% | $110 → $145 | 4 | +45% |
| Sell RB, rounds 1–2 | $338 → $371 | 3 | +52% | $343 → $417 | 2 | +48% |
| Sell RB, drafted later | $147 → $108 | 4 | +4% | $163 → $103 | 5 | −15% |
| Buy veteran QB | $159 → $120, 18 players | 1 | −35% | $140 → $195 | 3 | +24% |
| Sell QB, years 1–3 | $416 → $379 | 4 | −23% | $198 → $71, 13 players | 5 | +2% |
| Buy QB, years 1–3 | $141 → $152, 14 players | 2 | −16% | $164 → $238 | 3 | +23% |
| Buy WR | $262 → $268 | 2 | −29% | $402 → $450 | 4 | −15% |
| Buy TE | $118 → $125 | 3 | +37% | $102 → $104 | 3 | +14% |
| Sell TE | $184 → $169 | 4 | +1% | $211 → $197 | 2 | −12% |

We trust a call that moved our way by 10% or more in at least three seasons and still did without its three best players, from both December and August. KTC gets the credit when it was right by the same 10% and we won two seasons at most.

95% ranges, players resampled then whole seasons:

| | Super Dynasty | Die Nasty |
|---|---|---|
| Buy RB, rounds 1–2 | +31% to +140%, +43% to +122% | +27% to +133%, +41% to +111% |
| Sell WR | −55% to −30%, −49% to −36% | −63% to −38%, −54% to −46% |
| Sell veteran QB | −54% to −10%, −47% to −24% | too few |

Without their three best (Gibbs, Robinson, and Cook or Henry) the early-round backs still made 54% / 44%. Only 46% / 47% of them beat their KTC price. The quarterback call is the thinnest. From August it is down to −10% without Mahomes, Jackson and Murray. One call in Die Nasty also passes: later-round backs to sell. Young quarterbacks to buy passed before the second sign was narrowed and no longer do.

**The misses are a few stars.** Of the early-round backs we'd have sold, 86% / 71% did lose value. Taylor, McCaffrey and Henry took back most of the gain in Super Dynasty and all of it in Die Nasty. Without those three the sells return 53% / 51% less than KTC's price. Nobody could have named the stars in advance, so hold an early-round back even when KTC pays a little more than we would.

Don't sell a rookie quarterback on our price either. In the December 26 run the 19 we had well below KTC in Super Dynasty returned $356 on $366: Purdy, Burrow and Hurts paid for Stroud, Richardson and Lance.

## Two backs at the same KTC price

Every back KTC had at $50 or more, whatever we thought: one drafted in rounds 1–2 against those drafted later within 15% of his KTC price.

| Early minus later | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $154 (24 to 301) | 5 | $143 (2 to 298) | 5 |
| Career, August | $156 (18 to 307) | 5 | $157 (32 to 297) | 5 |
| Career, without the three best | $53 | 4 | $23 | 4 |
| One season, KTC resale | $40 (−15 to 100) | 4 | $28 (−24 to 81) | 4 |
| Same test, receivers | $0 | 4 | −$6 | 3 |

The gain comes from longer careers more than from next season. Teams keep feeding backs they spent a high pick on, and managers mark those backs down for age. Henry, Cook and McCaffrey are the three best in both leagues.

**Our own price misses some of it too.** At the same price of ours, early-round backs returned $90 / $113 more every December since 2012 (−28 to 221 and −10 to 248), ahead in 10 of 13. But the gap is new. It averages $236 / $239 in 2020–24 against −$29 / −$15 in 2012–15. A heavier draft pick for backs was tried in the live price on December 26 and helped little, so no change is proposed. Retest it after January's locked scoring.

## The trade

Each early-round back we'd buy against the receivers we'd sell within 15% of his KTC price.

| Back minus receiver | Super Dynasty | Years | Die Nasty | Years |
|---|---|---|---|---|
| Career, December | $359 (180 to 567) | 5 | $383 (195 to 602) | 5 |
| Career, August | $302 (133 to 476) | 5 | $286 (118 to 468) | 5 |
| One season, KTC resale | $183 (87 to 299) | 5 | $140 (74 to 216) | 4 |
| One season, plain points | $168 (73 to 286) | 4 | $140 (64 to 228) | 4 |
| Any early-round back, any receiver | $237 (86 to 402) | 5 | $225 (82 to 392) | 5 |
| Any later back, any receiver | $63 (10 to 121) | 5 | $73 (12 to 143) | 5 |

Ranges resample the backs. The back won 73% / 74% of these. The gain was $254 / $249 before the team signs. Sending a veteran quarterback we'd sell in Super Dynasty made $217 (77 to 385) on about $233, and $102 (21 to 189) after one season, ahead in four of five years each time.

Most of it is still the kind of player. Our prices matter more over one season, where any early-round back for any receiver made $56 / $30.

Waiting costs. The same players' trade was 8% / 9% dearer by January 12 and 20% by August 28, in all five years each time. [Timing](#when-ktc-moves) has the rest of the offseason.

## Tries to break it

- **Our own closing price.** Buy at KTC $, keep a player one season, sell at KTC $. Each season counts once and our price has no say. Early-round backs we'd buy beat the average player by 44% / 34%, ahead in four of five, and receivers we'd sell trailed by 20% / 19%, five of five.
- **Our replayed prizes.** Swap them for fantasy points above one bar shared by backs, receivers and tight ends. Those backs +37% / +37%, receivers −18% / −14%.
- **The league shifting toward backs.** With every season's split between positions held at 2015–19, the trade makes $300 / $341 instead of $359 / $383, five of five, and two backs $131 / $130. Any receiver for any back, a pure bet on the position, leans on the shift more: $128 / $129 falls to $88 / $102. At the 2015–16 split, receivers' best years, the trade still makes $170 / $201 and that bet loses a little.
- **The KTC dollar curve.** Powers of 1.6 and 2.2 in place of 1.9 keep the backs and receivers at five of five years, the trade at $243 to $396 and the two-backs edge at $133 to $158.
- **Our own cutoffs.** Put the 20% line anywhere from 15% to 25% and the price match anywhere from 10% to 25%, and the trade makes $337 to $363 in Super Dynasty and $283 to $403 in Die Nasty, ahead in all five years.
- **Another market.** FantasyPros rankings for everyone, on KTC's scale: buy early-round RB +63% / +60%, sell WR −39% / −51%, the trade $249 / $325, two backs $105 / $139, each ahead in at least four of five.

## What KTC knows that we don't

Keeping our total for each position and splitting half of it the way KTC does would have gained $11 / $6 a close trade in December, five and three of five years. That was $13 / $10 before the team signs. KTC orders players inside a position at least as well as we do. Its totals by position lost $12 / $10, zero of five.

By late August the gain is $20 / $17 with our price brought through Week 17, or $25 / $20 with our price left at Week 15. The signs in this test come from the season before, not from that spring's moves. Quarterbacks gain $32 / $21, backs $23, receivers $15 / $14 and tight ends $14 / $11.

Colin decided on December 17 that our price stays independent of the market, so nothing here feeds a price. This is the evidence if he wants to reopen it. Between two players KTC prices within 15%, the one we liked more still returned $72 / $89 more, five of five.

## Two fixes without KTC

The players KTC read better were often quarterbacks whose job was changing (Watson, Love, Fields) and early-round backs after a hurt or down year (McCaffrey, Taylor, Barkley, Henry). [fixes.py](fixes.py) tests whether our own price can learn either one, on boards since 2012.

**Quarterback jobs. Worth adding before next season.** The table shows what each group returned per $1 of our December price, once the next season's Week 1 starters were known.

| | Super Dynasty | Die Nasty |
|---|---|---|
| Kept the job | $1.08 | $1.06 |
| Got it back after losing it or getting hurt | $1.50 | $1.42 |
| Won a job | $1.28 | $1.45 |
| Still the starter but hurt or suspended for the opener | $0.54 | $0.59 |
| Lost the job | $0.24 | $0.25 |
| Wasn't starting and still isn't | $0.60 | $0.45 |

So cut the ones who won't start and leave everyone else alone. The list goes in after the season, so the cut is fitted on end-of-season prices, with the team signs already in. They keep about 30% of their price for next season and 40% of it after that. With each year's cut learned only from what earlier prices had returned by then, close quarterback trades came out $7 / $4 better, ahead in eight of nine seasons in both leagues and still $4.10 / $2.50 without the two quarterbacks who helped most. That's a best case, because the test knows who started each team's first game. On December prices it made $8 / $5. Only 10% of the ones cut beat our price.

Three changes to that cut, each tested against it:

- **Raise the ones who won a job or got it back.** $1.60 / $1.60 more, but worse without the two who helped most, Joe Burrow and Dak Prescott, who came back from injuries.
- **Go easier on quarterbacks in years one to three.** $0.80 / $0 more, and worse without the best two.
- **Go easier only on first-rounders among them.** $1.40 / $1 worse.

Starters who missed the opener hurt or suspended are left alone, because the list says yes for them. The first version of this test cut them too (Andrew Luck, Kyler Murray and twelve others), which put the gain at $11 / $7 and kept half of the later seasons. The labels are by hand, in `HURT`. Cutting the four who were out for the whole season, or Deshaun Watson during his 11-game suspension, moves the gain by $0.60 or less.

[next_starters.py](../ktc/next_starters.py) applies the cut once the list is filled in.

**Hurt or down backs. No change.** Only 21% / 19% of early-round backs coming off one beat our price. They returned 52¢ / 57¢ per $1 before 2020 and $1.72 / $1.70 since, or 92¢ / 89¢ without McCaffrey, Taylor and Barkley. Counting the draft pick for more, or leaning on a back's best recent season or the games he missed, moved close trades by −$4 to $0. None of them helped at another position either.

## His own team moved on

Two signs our forecast can't see, with nothing to keep up by hand. [own_team.py](own_team.py) tests them on every end-of-season board since 2012.

- **He isn't with the team he started with.** These players returned less than our price at all four positions, at every stage of a career, and in 12 of 13 seasons in both leagues. Against players of the same position, stage and price still on their first team they returned $0.67 / $0.66 per $1, about the same without the two best or the two worst.
- **His team has drafted another back or quarterback early since**, after he came into the league, and that player is still there. Full for a first-rounder, half at pick 64, nothing from pick 96. It holds for two seasons and is gone by the end of the fourth. It doesn't count once the team has extended the older player, in the year of the pick or later.

A player off his first team keeps 86% / 85% of next season and 63% / 61% of the four after it. Behind a new first-rounder he keeps 69% / 58% and 41% / 38%, fitted on what the first cut left. Each season below is graded with cuts learned from earlier prices only.

| Gain per close trade, 2016–24 | Super Dynasty | Ahead of 9 | Without the best two | Die Nasty | Ahead of 9 | Without the best two |
|---|---|---|---|---|---|---|
| Teams at the end of the season: first sign | $3.20 | 9 | $2.50 | $3.90 | 9 | $3.20 |
| second sign on top | $2.00 | 7 | $1.30 | $1.80 | 7 | $1.30 |
| both | $5.20 | 9 | $4.40 | $5.50 | 9 | $4.70 |
| Teams known in Week 1: first sign | $6.20 | 9 | $5.40 | $6.00 | 9 | $5.00 |
| second sign on top | $3.20 | 6 | $2.30 | $3.80 | 6 | $2.80 |
| both | $8.10 | 8 | $7.10 | $8.10 | 7 | $6.70 |

The Week 1 rows are a best case, because they know that spring's moves on the day of the trade. During the season, on 2020–24 boards at Weeks 2 to 12, both made $5 to $7 / $3 to $6 and were ahead in at least three of five years. Contracts give a year and no date, so the eleven extensions that matter and came during a season are dated by hand (`DURING`). Newer boards show smaller gains, and the second sign lost money on the last two. More of their return is still an estimate. The estimate uses today's price with both signs taken out, so the rule isn't graded with its own prices.

**Why receivers and tight ends don't get the second sign.** For a few hours on December 28 it covered all four positions at full size to pick 64. Colin pointed out that some of the picks were late and that many teams draft a receiver every year. Three in four teams have spent a top-64 pick on one in their last four drafts, against 45% for backs. Returned per $1 of what similar players without a new pick returned, players still on their first team:

| New player's pick | WR | RB |
|---|---|---|
| 1–16 | $1.21 / $1.26 | $0.24 / $0.19 |
| 17–32 | $1.01 / $0.93 | $0.51 / $0.46 |
| 33–48 | $0.51 / $0.50 | $0.15 / $0.16 |
| 49–64 | $0.48 / $0.45 | $0.80 / $0.76 |
| 65–105 | $0.99 / $1.03 | $0.71 / $0.74 |

First-rounders should hurt a receiver most and did nothing. A receiver cut on its own made money only with the line at exactly pick 64: at 32, 48 and 105 it was $0 or worse. At tight end it added $0, and it would have marked down Colston Loveland for a third-round pick. The old version made $9.20 / $10.30 on Week 1 teams, more than this one, and that extra came from the line at 64.

**Is it counted twice once they've shared a season?** No sign of it. Backs returned $0.53 / $0.47 of what similar ones did after one season with the new back and $0.62 / $0.58 after two. Players on a new team returned $0.62 / $0.61 after one season there and $0.60 / $0.57 after two. A cut for the first season only gave up half the gain or more. An even four-year fade scored the same as holding for two and cut much deeper on draft day.

**The shape.** Seven ways to shrink the cut with the pick were tried against a flat one to pick 64. This one and three others beat it in both leagues at both dates, with tight ends still in. All of them were tried on the same history, so expect less than the table says.

**An extension settles it.** Colin asked on December 28 why Chris Olave went down when he hadn't changed teams. The Saints took Jordyn Tyson eighth in April 2026 and gave Olave four more years in July. When a team drafts a position early and extends the older player anyway, he has done better than the ones it didn't extend. This and the six tries below used the first version, all four positions to pick 64:

| Returned per $1, early pick since he arrived | Super Dynasty | Die Nasty |
|---|---|---|
| End of the season, extended since | $0.86, 78 players | $0.86, 74 |
| not extended | $0.75, 565 | $0.74, 484 |
| Week 1 teams, extended since | $0.98, 103 | $0.96, 99 |
| not extended | $0.71, 928 | $0.70, 808 |
| Olave's spot: the season of the pick, extended that year | $1.14, 19 | $1.22, 18 |
| not extended | $0.73, 319 | $0.73, 263 |
| Receivers only, extended that year | $1.08, 15 | $1.15, 14 |
| not extended | $0.80, 176 | $0.81, 146 |

Without the exemption both signs made $4.20 / $5.00 at the end of a season and $8.60 / $9.20 in Week 1. Head to head it adds $0.20 a close trade in both leagues, then $0.90 / $1.80. A year after the extension the few players we have were back to 65¢ / 68¢, so check it again as more come in. It came from one question after about ten versions of the second sign, and six more were tried with it:

- **Sparing whoever still outscored the pick.** $1.20 worse in both leagues, and $1.20 / $2.10 worse in Week 1. They returned 73¢ / 71¢. Keeping the job isn't enough.
- **Other new deals**, such as a raise or a new contract at free agency. $0 / $0.50 and $0.60 / $1.20 worse. They returned 67¢ / 69¢. So Nico Collins's raise in May 2026, with no new years, doesn't count.
- **An extension from a new team canceling the first sign.** $0.90 / $1.40 worse, then $0.90 better and $0.40 worse in Week 1. McCaffrey stays marked down.
- **Raising everyone who was extended.** $4.80 / $2.90 and $1.70 / $1.20 worse.
- **Only extensions above 3% of the cap a year.** $0.30 to $0.40 better, but a 4% floor was worse than none, so there isn't one.
- **A cut of its own for the extended.** It came out above our price for the next season and 8% / 14% under it after that, on few players, so they get none.

**What it gets wrong.** McCaffrey in 2023 ($812 → $527, returned $1,766), Kenneth Walker III in 2023 ($464 → $266, $947), Aaron Jones in 2020 ($488 → $307, $863), Davante Adams in 2022 ($539 → $362, $676). **What it gets right.** Todd Gurley in 2019 ($970 → $679, returned $276), James Robinson in 2021 ($675 → $211, $59), Aaron Rodgers in 2022 ($472 → $167, $90) and, in Die Nasty, Kareem Hunt in 2019 ($762 → $135, $236).

**Tried and dropped with the first version.** A cut for each position (worse in both leagues). Sparing players off their first team who got paid or were traded for. Years since the move and contract years left. Any younger early pick on the roster, including castoffs, which blamed Jonathan Mingo for CeeDee Lamb. Only the picks made that spring (smaller gain). A flat three-year window, which fit about as well but needs an end date. A cut for players on no roster in Week 1 adds $1.50 to $1.80 in eight of nine seasons. It would need someone to say who is still a real free agent in May, so it isn't in.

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

The players we'd sell fall fastest. By late August receivers we'd sell in December had lost 19% / 13% since January 12, down in all five years. Early-round backs we'd buy had lost 5% / 2%, so waiting for one of them to get cheaper gains little.

During the season rookies gained, from late August to January 5 of 2021–25: backs 14% / 17%, receivers 19% / 18%, tight ends 50% / 52% and quarterbacks 14% / 13%. Players in year seven or later lost 14% to 28%. That part isn't free. A season of points went with it.

Rookies join KTC's fixed scale each spring, which pushes every veteran down a little, so compare the two sides of a swap. Rookie firsts have three years of history and no steady pattern (up 5% and 4%, then down 13%, by just after the draft in Super Dynasty). The dates were picked after seeing the prices.

## Limits

- The rule for trusting a call was set after seeing these results. So was the draft-round split, one of seven tried on the backs. It holds on both boards, in both leagues and when our price is left out.
- The career look counts the same seasons for several boards. The one-season look doesn't.
- Main fits saw only earlier seasons. The small-season discount, draft mixing weights and dollar rates were tuned on all of them.
- A young back's rushing profile is left out. It moves today's young backs by 8% at the median.
- The one-season look stops at 2025. Calls from the December 2025 board are ungraded. Grade them after January's locked scoring.

[results.json](results.json), [fixes.json](fixes.json), [own_team.json](own_team.json) and [timing.json](timing.json) have every number. `site-sf.json` and `site-1qb.json` are copied to Dynasty Desk as `dynasty/versus-*.json`. To rerun: `prices.py` for weeks 2 4 6 8 10 12 15 17, `own_team.py`, then `timing.py`, `versus.py` and `fixes.py` on its `signed` folder.
