# What rookie picks returned, 2010–2025

December 25, 2026 · Research only. Colin asked whether our higher pick prices are a view or a model flaw, then for older classes, rankings from after the NFL draft, real superflex orders, and hit rate apart from the value of a hit. No price changed.

**It's a view, and for firsts two drafts away a cautious one.** They beat players at the same KTC price by 70% in Super Dynasty and 93% in Die Nasty, ahead in all 13 summers. Our prices say 41% and 70%. KTC marks a first down 16–19% for each extra year. Waiting costs 7%.

Firsts hit 67% of the time in Super Dynasty and 62% in Die Nasty, and paid off 47% and 39%. The price of a pick holds both parts, because it averages what every past player at that spot returned (2028–29) or what we forecast for each prospect (2027). It has no separate hit chance and no charge for risk.

Dollars use the site's five-season scale and count each season after the first 8% less, back to the rookie season. A hit returned at least $50. It paid off at $250, about what KTC charges for a first. "Ours" is our price for a typical class.

| Classes 2010–21 | SF hit | Paid off | When it hits | Average | Ours | 1QB hit | Paid off | When it hits | Average | Ours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Early 1st | 77% | 60% | 826 | 637 | 618 | 77% | 58% | 793 | 611 | 617 |
| Mid 1st | 71% | 46% | 524 | 374 | 378 | 65% | 35% | 517 | 337 | 332 |
| Late 1st | 54% | 33% | 557 | 303 | 282 | 44% | 23% | 466 | 206 | 213 |
| Early 2nd | 58% | 23% | 334 | 197 | 217 | 42% | 19% | 351 | 148 | 173 |
| Mid 2nd | 44% | 21% | 408 | 179 | 160 | 44% | 21% | 392 | 173 | 145 |
| Late 2nd | 40% | 23% | 388 | 157 | 124 | 42% | 19% | 433 | 184 | 111 |
| All firsts | 67% | 47% | 648 | 438 | 426 | 62% | 39% | 620 | 384 | 387 |
| All seconds | 47% | 22% | 372 | 178 | 167 | 42% | 19% | 392 | 168 | 143 |

| Firsts by position | Picks | Hit | Paid off | When it hits | Average |
|---|---:|---:|---:|---:|---:|
| Super Dynasty, 1.01–1.04 QB | 11 | 73% | 55% | 537 | 393 |
| Super Dynasty, 1.01–1.04 RB | 23 | 91% | 74% | 920 | 840 |
| Super Dynasty, 1.01–1.04 WR | 14 | 57% | 43% | 866 | 495 |
| Super Dynasty, 1.05–1.12 QB | 21 | 67% | 57% | 583 | 390 |
| Super Dynasty, 1.05–1.12 RB | 33 | 48% | 24% | 547 | 271 |
| Super Dynasty, 1.05–1.12 WR | 36 | 69% | 44% | 548 | 380 |
| Die Nasty, 1.01–1.04 RB | 29 | 86% | 62% | 788 | 679 |
| Die Nasty, 1.01–1.04 WR | 16 | 56% | 50% | 981 | 551 |
| Die Nasty, 1.05–1.12 RB | 34 | 44% | 24% | 691 | 307 |
| Die Nasty, 1.05–1.12 WR | 47 | 51% | 34% | 513 | 264 |

| A first against players at the same KTC price | Hit | Paid off | When it hits | Average | KTC rank | Hit | Paid off | When it hits | Average | Edge | Ours | Summers ahead |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Super Dynasty, next draft | 70% | 50% | 732 | 514 | #39 | 81% | 50% | 498 | 404 | +27% | +19% | 4 of 7 |
| Super Dynasty, two drafts away | 70% | 55% | 697 | 491 | #56 | 71% | 40% | 405 | 289 | +70% | +41% | 7 of 7 |
| Die Nasty, next draft | 65% | 40% | 691 | 450 | #28 | 79% | 47% | 527 | 415 | +8% | +2% | 3 of 6 |
| Die Nasty, two drafts away | 68% | 46% | 640 | 436 | #50 | 58% | 26% | 390 | 226 | +93% | +70% | 6 of 6 |

[Every class](classes.csv) · [summary](summary.json) · [study](study.py) · [superflex orders](superflex_orders.csv) and [start-up boards](superflex_boards.csv) from [this script](superflex.py). Dynasty Desk shows the result under Draft / Pick values from `returns-sf.json` and `returns-1qb.json`.

## Withdrawn

- **"2028–29 picks look 15–20% too high against players."** That used the four or five newest classes, where about half the value is our own estimate. On settled classes two rounds of a class two drafts away returned 22.5% (SF) and 23.1% (1QB) of what the best 100 players did, medians 19.4% and 20.4%. We price them at 20.1% and 21.6%. No trim.
- **"Firsts two drafts away bust less often," in Super Dynasty.** An estimate of what's left passes for a hit before a young player has had time to miss: 34 of 36 firsts from 2023–25 counted. Hit rates now stop at 2021. There, far-off firsts missed 30% of the time against 29% for same-price players and won on bigger hits. In Die Nasty they do miss less, 32% against 42%.
- The first version ranked superflex classes before 2021 by moving quarterbacks up a one-quarterback list. Real drafts put Mahomes, Watson and Herbert in the first round, where that estimate had left them out.

## Where the orders come from

- Superflex 2010–20: rookie drafts on MyFantasyLeague in leagues that can start two quarterbacks, held between the NFL draft and July 15. Drafts per class: 2010 (8), 2012 (13), 2013 (13), 2014 (7), 2015 (9), 2016 (27), 2017 (33), 2018 (33), 2019 (32), 2020 (30). 2011 had only four by then, so it takes the quarterbacks' places from 12 drafts before the season and the rest from the one-quarterback list.
- Superflex 2021–25: FantasyPros in late May or early June, from the DynastyProcess archive. Its superflex list starts in October 2020.
- One quarterback 2010–16: average draft position on MyFantasyLeague, two rounds, [as listed by NBC Sports](https://www.nbcsports.com/fantasy/football/news/article-numbers-dynasty-rookie-pick-hit-rates). 2017–19: averages of 42–45 published post-draft rankings on the Footballguys forum ([2017](https://forums.footballguys.com/threads/dynasty-2017-draft-prospects.740897/latest), [2018](https://forums.footballguys.com/threads/dynasty-2018-draft-class.753698/page-51), [2019](https://forums.footballguys.com/threads/dynasty-2019-nfl-draft-class.764771/page-58)). 2020–25: FantasyPros.
- Players at the same price: superflex dynasty start-ups on MyFantasyLeague (2014 (4), 2015 (21), 2016 (23), 2017 (9), 2018 (18), 2019 (6), 2020 (19)) and August start-ups on Fantasy Football Calculator for one quarterback, without that summer's rookies. Start-ups held after teams kept their stars are screened out. The KTC archive drops names KTC no longer lists, so its old boards are missing the busts.

The copied one-quarterback orders stay outside Git.

## Checks

- An independent football review found the kept-star leagues, asked for the $250 line, split positions by slot and spotted the KTC markdown. Its other points are in the limits.
- 80 to 89 real one-quarterback drafts a year share 10 to 12 of the 12 firsts with the 2010–12 lists.
- The edge two drafts away stays at +37% or more in Super Dynasty for any band or rank within 15 places, and at +54% without the 2017 class. Counting only money already won it is +60% (SF) and +83% (1QB). In Die Nasty it's gone by the 35th player, so that is about where a far-off first belongs.
- From December boards the 2022–25 classes were ahead in three of four years in each league. The 2025 class trails in Super Dynasty and 2024 in Die Nasty.
- Our prices come partly from the same classes (2013–21), so the match by tier is a consistency check. The comparison with players is the independent one.

## Limits

- The comparison uses today's KTC ranks. Nobody recorded what far-off firsts cost in 2014.
- A first in the next draft is close to even money. It was ahead in 4 of 7 summers (SF) and 3 of 6 (1QB), with more misses.
- Quarterbacks are valued for an average roster. A team short at the position gains more. Too few tight ends went in round one to judge.
- 6% of the settled classes' value is still our estimate. The book has no price for Travis Hunter, listed at cornerback.
- `returns-*.json` carries prices from the day it was built. Rerun `study.py` and copy both files to the hub's `dynasty/` after the season or when those prices move. The weekly job doesn't do it.
