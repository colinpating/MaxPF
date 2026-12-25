# Where rookie projections miss · December 25, 2026

No price changes. Points are five discounted seasons above replacement, before the 15.9% / 19.3% rookie raise. Each class is left out of its own fit. Classes from 2022 on were never used in a fit and count seasons through 2025. Order in each cell: SF / 1QB.

## Scored against projected

| Cut | Difference | Classes over |
|---|---:|---:|
| Backs, 2013–21 on earlier classes only | +19% / +17% | 6 / 6 of 9 |
| Backs, 2022–25 | +41% / +42% | 3 / 2 of 4 |
| Quarterbacks, same two periods | +28% then −26% / +47% then −44% | 4 of 9, 1 of 4 |
| Receivers | 0% then −22% / 0% then −25% | 5 of 9, 1 of 4 |
| Tight ends | −27% then +49% / −32% then +41% | 4 / 3 of 9, 3 of 4 |
| Backs, picks 33–64 | +20% / +20% | 10 of 18 |
| Backs, picks 65–105 | +28% / +27% | 8 of 17 |
| **Backs, picks 106–150** | **−52% / −56%** | **1 of 18** |
| Backs, picks 151 on | +38% / +42%, from a few hits | 6 of 18 |
| Rookie draft spots 1–12 | +10% to +18% / +9% to +18% | 8 to 11 of 16 |
| Rookie draft spots 13–24 | −12% / −22% | 6 / 4 of 16 |
| Top 12 in the rankings but not ours | +46% / +64% | 9 of 15 |
| **Top 12 in ours but not the rankings** | **−37% / −49%** | **6 / 4 of 15** |

Only the back miss keeps its direction in both periods. Position fits leave out one class at a time, so their 14-class totals match by construction and the position rows use the two tests that can miss.

## Receiver discount

Each version is recalibrated so the other classes return $1 per $1. Trades compare lifetime dollars with veterans in close calls, age adjustment on both sides, 2014–21.

| Version | Receivers returned 2008–21 | 2022–25 | RMSE | Trades | Trades without 2014 |
|---|---:|---:|---:|---:|---:|
| Today | $1.08 / $1.11 | $0.89 / $0.89 | $276.2 / $257.9 | | |
| Halfway to rookies' own | $1.03 / $1.08 | $0.86 / $0.88 | $276.4 / $257.8 | +$0.21 / +$0.41 | −$0.26 / +$0.24 |
| Rookies' own | $0.97 / $1.01 | $0.83 / $0.84 | $276.4 / $257.6 | −$0.87 / +$2.39 | −$2.51 / +$1.16 |
| None | $0.95 / $0.96 | $0.81 / $0.81 | $276.2 / $257.4 | +$0.45 / +$3.55 | −$1.29 / +$0.99 |

Keep it. Accuracy ties, the trade gain leans on the 2014 class, and every lighter version overprices recent receivers more. None is the closest challenger in 1QB. Retest after 2026.

## Fixes tried

- **Rankings through the whole draft** ([rankings.py](rankings.py)). A 25% pull improved the top-24 miss in 2010–21 ($424.7 → $422.2 / $398.9 → $395.4) and worsened it in 2022–25 ($327.6 → $336.1 / $290.6 → $298.0). It drags down backs both sides loved.
- **Moving only disagreements** ([disagree.py](disagree.py)). Same split, smaller. The points pattern is strong but rests on about 50 players a side, and a price rule doesn't yet beat today's.
- **Marking down fourth-round backs** ([backs.py](backs.py)). They were priced at $119 / $119 after the late-rookie pull and returned $74 / $67 (2022–25: $111 → $69 / $111 → $72). Half the markdown cut their miss from $190 to $185 / $192 to $183, trades −$0.23 / +$0.70, draft return −$0.3 / +$14.3 a pick. Promising, but a step at pick 106 is a cutoff with no football reason, since later backs returned what we charged ($41 → $44 / $38 → $40).

## Redrawing the draft-pick curve

Every position's price falls with the square root of the pick. [curve.py](curve.py) lets each career year bend freely. [curve2.py](curve2.py) uses one smooth bend per position, held toward today's curve, with or without the 1999–2007 classes. The bend is always learned without the class being priced. [curve3.py](curve3.py) scores it in lifetime dollars and [dip.py](dip.py) tests fourth-round backs alone.

Only one bend improved held-out points, backs with the older classes included, and it still lost money. In dollars, best design (one bend, older classes included, middle strength):

| Redrawn | Miss 2010–21 (RMSE) | Close trades | Classes ahead on trades |
|---|---:|---:|---:|
| Backs | $312 → $317 / $326 → $330 | −$2.34 / −$0.46 | 2 / 3 of 8 |
| Receivers | $261 → $267 / $252 → $259 | −$2.72 / −$3.36 | 2 / 1 of 8 |
| Quarterbacks | $302 → $314 / $207 → $218 | −$3.96 / −$4.38 | 0 / 0 of 8 |
| Tight ends | $265 → $270 / $217 → $221 | −$0.39 / −$0.27 | 2 / 2 of 8 |
| All four | $283 → $289 / $263 → $268 | −$9.41 / −$8.46 | 2 / 2 of 8 |

**Fourth-round backs hold up on classes the model never used.** From 1999–2007, on the pick curve alone, they scored 46% / 49% below projection and beat it in 1 of 9 classes. Rounds 2 and 3 were 16% / 19% and 4% / 3% below, so their 2008–25 surplus didn't repeat. Receivers in round 4 ran 19% / 20% below.

A smooth cut for backs (starts at pick 98, full from 112 to 132, gone by 160):

| Keep | Miss on those backs, 2010–21 | 2022–25 | Returned per $1 | Close trades | Draft return per pick |
|---|---:|---:|---:|---:|---:|
| 100% (today) | $212.0 / $212.7 | $155.2 / $150.2 | $0.78 / $0.72 | | |
| 80% | $207.8 / $207.0 | $153.5 / $148.1 | $0.91 / $0.85 | +$0.07 / +$0.36 | −$0.2 / +$3.6 |
| **70%** | **$206.5 / $205.0** | **$153.6 / $148.1** | **$1.00 / $0.93** | **−$0.35 / +$0.80** | **−$0.7 / +$15.7** |
| 60% | $205.6 / $203.5 | $154.3 / $148.8 | $1.11 / $1.03 | −$1.12 / +$0.23 | −$1.4 / +$14.6 |

At 70%, 13 of 16 classes get closer in both leagues. The trade loss is the 2021 class. The cut and its range were chosen after seeing 2008–25, so 1999–2007 is the only clean check of the pattern and there is none of the size. Before the NFL draft, average the cut over where a back might be picked.

## The 10% raise

Colin asked why every rookie was raised 16% when forecasts run only 10% short. The other 6% refilled what the receiver discount took out, so backs, quarterbacks and tight ends were raised for a receiver correction. [clean.py](clean.py) drops both. Prices before the late-rookie pull, 2008–21 classes, today → 10% raise with no receiver discount and the fourth-round cut:

| | SF | 1QB |
|---|---:|---:|
| All rookies, returned per $1 | $1.01 → $1.01 | $0.99 → $1.01 |
| Backs | $0.88 → $0.96 | $0.85 → $0.96 |
| Receivers | $1.10 → $0.94 | $1.14 → $0.95 |
| Quarterbacks | $1.17 → $1.23 | $1.12 → $1.21 |
| Tight ends | $1.05 → $1.10 | $1.13 → $1.23 |
| RMSE | $275.5 → $274.8 | $257.2 → $255.9 |
| Close trades (without the 2014 class) | +$1.00 (−$0.64) | +$2.80 (+$0.14) |
| 2022–25, five seasons so far: backs | $1.35 → $1.48 | $1.30 → $1.47 |
| 2022–25: receivers | $0.89 → $0.81 | $0.89 → $0.80 |

Close to a tie on results. The reason to switch is that each number now measures one thing. The weak spot is the top three rookies in each draft. They already returned more than their price and now look cheaper still: $1.21 → $1.25 / $1.10 → $1.18 in 2010–21 and $1.08 → $1.13 / $1.11 → $1.19 in 2022–25. The late-rookie pull still helps with the new prices (past the 24th rookie, RMSE $185.2 → $183.5 / $167.6 → $166.7 and $115 → $121 / $158 → $172 a pick).

### Players already in the NFL

[young.py](young.py) rebuilds the prices of 1,110 player-seasons in years 1–3 after the 2014–20 seasons, mixing draft and NFL forecasts as we do now.

| | Today | Full new formula | Only the fourth-round cut |
|---|---:|---:|---:|
| All young players, RMSE | $287.9 / $268.2 | $288.3 / $268.9 | $287.8 / $268.1 |
| Backs, returned per $1 | $1.10 / $1.09 | $1.14 / $1.13 | $1.12 / $1.10 |
| Fourth-round backs, returned per $1 | $0.53 / $0.50 | $0.61 / $0.58 | $0.60 / $0.56 |
| Close trades with veterans | | −$0.44 / −$1.57 | −$0.22 / +$0.17 |

Young backs were already priced below what they returned, so the smaller raise moves them the wrong way. The mixing weights were fitted on the old draft prices. Current players therefore keep those, with the cut. Refit the weights with the new prices in January.
