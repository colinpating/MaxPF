# What rookie picks returned, 2010–2025

December 25, 2026 · Research only. Colin asked whether our higher pick prices are a view or a model flaw, then for older classes, rankings from after the NFL draft, real superflex orders, and hit rate apart from the value of a hit. No price changed.

**It's a view, and for firsts two drafts away a cautious one.** They beat players drafted near their KTC rank by 69% in Super Dynasty and 93% in Die Nasty, ahead in all 13 summers. Our prices say 49% and 60%. KTC marks a first down 16–19% for each extra year. Our 8% discount takes 7%.

Firsts hit 67% of the time in Super Dynasty and 61% in Die Nasty, and paid off 47% and 39%. The price of a pick holds both parts, because it averages what every past player at that spot returned (2028–29) or what we forecast for each prospect (2027). It has no separate hit chance and no charge for risk.

Dollars are replayed winnings discounted 8% a year to the rookie season and divided by 1.19 (SF) or 1.18 (1QB) to match the site's five-season scale. What's left of a career counts half at our price and half at KTC $, as in [how an idea is judged](../../SCORING.md). A hit returned at least $50. A line at $0 would pass about half the busts, including Kevin White ($0) and Josh Doctson ($1). It paid off at $250, about what KTC charges for a first. "Ours" is our price for a generic class in its draft year.

| Classes 2010–21 | SF hit | Paid off | When it hits | Average | Ours | 1QB hit | Paid off | When it hits | Average | Ours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Early 1st | 75% | 58% | $824 | $618 | $618 | 75% | 58% | $823 | $618 | $617 |
| Mid 1st | 71% | 46% | $508 | $364 | $378 | 69% | 38% | $522 | $363 | $332 |
| Late 1st | 56% | 35% | $594 | $335 | $282 | 40% | 21% | $515 | $205 | $213 |
| Early 2nd | 58% | 23% | $336 | $200 | $217 | 44% | 21% | $289 | $127 | $173 |
| Mid 2nd | 44% | 21% | $412 | $181 | $160 | 35% | 15% | $419 | $152 | $145 |
| Late 2nd | 38% | 23% | $390 | $151 | $124 | 42% | 13% | $286 | $121 | $111 |
| All firsts | 67% | 47% | $649 | $439 | $426 | 61% | 39% | $644 | $395 | $387 |
| All seconds | 47% | 22% | $374 | $177 | $167 | 40% | 16% | $326 | $133 | $143 |

| Firsts by position | Picks | Hit | Paid off | When it hits | Average |
|---|---:|---:|---:|---:|---:|
| Super Dynasty, 1.01–1.04 QB | 10 | 70% | 60% | $613 | $431 |
| Super Dynasty, 1.01–1.04 RB | 24 | 88% | 67% | $877 | $767 |
| Super Dynasty, 1.01–1.04 WR | 14 | 57% | 43% | $870 | $497 |
| Super Dynasty, 1.05–1.12 QB | 22 | 68% | 55% | $558 | $381 |
| Super Dynasty, 1.05–1.12 RB | 32 | 50% | 28% | $588 | $300 |
| Super Dynasty, 1.05–1.12 WR | 36 | 69% | 44% | $555 | $386 |
| Die Nasty, 1.01–1.04 RB | 30 | 87% | 63% | $835 | $723 |
| Die Nasty, 1.01–1.04 WR | 16 | 50% | 44% | $905 | $455 |
| Die Nasty, 1.05–1.12 RB | 36 | 47% | 25% | $591 | $281 |
| Die Nasty, 1.05–1.12 WR | 48 | 52% | 35% | $597 | $312 |

| A first against players drafted near its KTC rank | Hit | Paid off | When it hits | Average | KTC rank | Hit | Paid off | When it hits | Average | Edge | Without its best three | Ours | Summers ahead |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Super Dynasty, next draft | 71% | 50% | $724 | $518 | #41 | 78% | 51% | $490 | $384 | +35% | +19% | +10% | 5 of 7 |
| Super Dynasty, two drafts away | 70% | 55% | $701 | $494 | #59 | 72% | 37% | $405 | $291 | +69% | +50% | +49% | 7 of 7 |
| Die Nasty, next draft | 67% | 39% | $681 | $452 | #28 | 78% | 50% | $581 | $457 | −1% | −20% | −8% | 3 of 6 |
| Die Nasty, two drafts away | 69% | 44% | $632 | $439 | #50 | 60% | 26% | $383 | $228 | +93% | +61% | +60% | 6 of 6 |

[Every class](classes.csv) · [summary](summary.json) · [study](study.py) · [draft orders](mfl_orders.csv) and [superflex start-ups](superflex_boards.csv) from [this script](mfl_orders.py). Dynasty Desk shows the result under Draft / Pick values from `returns-sf.json` and `returns-1qb.json`.

## Withdrawn

- **"2028–29 picks look 15–20% too high against players."** That used the four or five newest classes, where about half the value is our own estimate. On settled classes two rounds of a class two drafts away returned 22.6% (SF) and 22.8% (1QB) of what the best 100 players did, medians 19.2% and 20.1%. We price them at 20.1% and 21.6%. No trim.
- **"Firsts two drafts away bust less often," in Super Dynasty.** An estimate of what's left passes for a hit before a young player has had time to miss: 34 of 36 firsts from 2023–25 counted. Hit rates now stop at 2021. There, far-off firsts missed 30% of the time against 28% for the players and won on bigger hits. In Die Nasty they do miss less, 31% against 40%.
- The first version ranked superflex classes before 2021 by moving quarterbacks up a one-quarterback list. Real drafts put Mahomes, Watson and Herbert in the first round, where that estimate had left them out.

## Where the orders come from

- Through 2020: public rookie drafts on MyFantasyLeague held between the NFL draft and July 15, sorted by lineup. Superflex: 2010 (8), 2012 (13), 2013 (13), 2014 (10), 2015 (13), 2016 (32), 2017 (39), 2018 (45), 2019 (48), 2020 (58). 2011 had too few by then, so it takes the quarterbacks' places from 12 drafts before the season and the rest from one-quarterback drafts. One quarterback: 2010 (90), 2011 (81), 2012 (90), 2013 (128), 2014 (63), 2015 (59), 2016 (46), 2017 (35), 2018 (38), 2019 (36), 2020 (35).
- From 2021: FantasyPros in late May or early June, from the DynastyProcess archive. Its superflex list starts in October 2020.
- Players: superflex dynasty start-ups on MyFantasyLeague (2014 (8), 2015 (24), 2016 (28), 2017 (10), 2018 (23), 2019 (16), 2020 (40)) and August start-ups on Fantasy Football Calculator for one quarterback, without that summer's rookies. Start-ups held after teams kept their stars are screened out. The KTC archive drops names KTC no longer lists, so its old boards are missing the busts.

## Checks

- Two independent reviews. The first found the kept-star leagues, asked for the $250 line, split positions by slot and spotted the KTC markdown. The second rebuilt every figure with its own code and compared the method with the rest of the site.
- Published one-quarterback lists agree with the real drafts on 10 to 12 of 12 firsts a year ([NBC Sports](https://www.nbcsports.com/fantasy/football/news/article-numbers-dynasty-rookie-pick-hit-rates) 2010–16, Footballguys [2017](https://forums.footballguys.com/threads/dynasty-2017-draft-prospects.740897/latest), [2018](https://forums.footballguys.com/threads/dynasty-2018-draft-class.753698/page-51) and [2019](https://forums.footballguys.com/threads/dynasty-2019-nfl-draft-class.764771/page-58), FantasyPros 2020).
- Two drafts away, windows of 10 to 20 spots and ranks up to four places either side give +57% to +96% (SF) and +64% to +149% (1QB). Counting only money already won it is +61% and +83%. Without the 2017 class it is +53% and +76%.
- The next draft's first is less certain: +17% to +58% (SF) and −11% to +13% (1QB) over the same choices.
- Our generic price comes partly from the same classes (2013–21), so the match by tier is a consistency check.

## Limits

- The comparison uses KTC ranks from December 24, 2026. Nobody recorded what far-off firsts cost in those summers. The superflex start-ups took 3–5 tight ends in the first 60 picks, and KTC's setting for Super Dynasty has 7.
- Quarterbacks are valued for an average roster. A team short at the position gains more. Too few tight ends went in round one to judge.
- About 6% of the settled classes' value is still an estimate. The 2026 season and those before 2015 are converted from fantasy points, because the replays cover 2015–25.
- Insights tests firsts bought each April at dated prices and adds past winnings without the five-season scaling. Its Die Nasty edge for 2019–21 ($194 a pick) isn't comparable with these figures.
- The book has no price for Travis Hunter, listed at cornerback.
- `returns-*.json` carries prices from the day it was built. Rerun `study.py` and copy both files to the hub's `dynasty/` after the season or when those prices move. The weekly job doesn't do it.
