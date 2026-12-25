# What rookie picks returned, 2010–2025

December 25, 2026 · Research only. Colin asked whether our higher pick prices are a view or a model flaw, then asked for older classes and rankings taken after the NFL draft. No price changed.

**Mostly a view, with a flaw in 2028–29.** Firsts returned $526 (Super Dynasty) and $471 (Die Nasty) against our $506 and $455. Our balance between the next draft and the player pool matches history. The 2028–29 picks look about 15–20% too high against players.

| Full-career dollars at the draft | SF mean | SF median | Under $50 | Ours | 1QB mean | 1QB median | Under $50 | Ours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Firsts | 526 | 302 | 24% | 506 | 471 | 212 | 31% | 455 |
| Seconds | 244 | 46 | 51% | 198 | 177 | 21 | 57% | 168 |

| Same KTC price, from each December | SF players | SF picks | 1QB players | 1QB picks |
|---|---:|---:|---:|---:|
| Next draft's first, mean (median) | 616 (516) | 591 (475) | 553 (391) | 545 (297) |
| First two drafts out, mean (median) | 393 (193) | 488 (345) | 307 (215) | 446 (268) |

| Three rounds as a share of the top 300 players | SF actual | SF ours | 1QB actual | 1QB ours |
|---|---:|---:|---:|---:|
| Next class | 17.8% | 18.1% | 18.7% | 18.5% |
| Two classes out | 15.8% | 18.3% | 16.7% | 19.8% |

[Every class](classes.csv) · [summary](summary.json) · [script](study.py)

## Where the orders come from

- 2010–16: average draft position in MyFantasyLeague rookie drafts, two rounds, [as listed by NBC Sports](https://www.nbcsports.com/fantasy/football/news/article-numbers-dynasty-rookie-pick-hit-rates).
- 2017–19: averages of 42–45 published post-draft rankings, compiled on the Footballguys forum ([2017](https://forums.footballguys.com/threads/dynasty-2017-draft-prospects.740897/latest), [2018](https://forums.footballguys.com/threads/dynasty-2018-draft-class.753698/page-51), [2019](https://forums.footballguys.com/threads/dynasty-2019-nfl-draft-class.764771/page-58)).
- 2020–25: FantasyPros consensus in late May or early June, from the DynastyProcess archive. 2026: KTC two days after the NFL draft.
- Superflex rankings start in 2021. Before that, quarterbacks move up from the one-quarterback order by the shift seen in 2021–26 (median miss 1.7 places).
- The player side uses FantasyPros dynasty rankings each December (SF 2020–24, 1QB 2019–24). The KTC archive drops names KTC no longer lists, so its old boards are missing the busts.

The copied orders stay outside Git.

## Checks

- Real MyFantasyLeague drafts for 2020–25 give firsts within $3 of the consensus. Late-August drafts for 2014–23 are within $16.
- Without 2023 firsts average $505 and $448. Classes from 2010–15 were weaker ($371 and $355).
- One quarterback, August start-up boards 2015–24: the next class's firsts beat players at KTC's 2028-first price in nine of ten years ($502 against $336).
- Replaying our player forecasts from past Decembers, totals ran about 5% low for the next season and matched over five years. Since 2022 they ran 6–15% low.

## Limits

- About 40% of the value of the 2021–25 classes is our own estimate of what is left. The SF comparison with players has five years, and the 2025 and 2026 classes trailed.
- Prices use a five-season scale. Multiply by 1.189 (SF) or 1.175 (1QB) before comparing with full careers. An earlier chat reply skipped this and used an old points rate.
- Pool totals suggest our prices for players KTC ranks 13–75 run low. Test that before trimming 2028–29 picks, since either change moves the balance.
