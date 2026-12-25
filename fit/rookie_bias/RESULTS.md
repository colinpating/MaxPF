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

Next: refit the shape of the pick curve for backs, steeper after round 3 and higher in rounds 2–3, with no step.
