# Which NFL adjustments deserve a fresh check?

December 21, 2026 · [Plan](PLAN.md) · [Medical results](medical.csv) · [Lineup results](displaced.csv) · [Annual check](annual.csv)

**Adopt provisionally in a parallel forecast only, each on its own.** No production change. Both small adjustments lower lifetime error in both formats and clear the previously specified $1 loss allowance. They are too small to turn into player recommendations. The medical result depends on very few decisions and the specific advantage of measuring the displaced starter is much stronger in Super Dynasty. Keep the current quote on the site. Score the two frozen rules and their combination separately with fresh seasons before using either live.

## Which evidence counts

The baseline is 0351d69, including provisional jobs and TE evidence, the prospect blend and the career adjustment. Use today's half PPR with SF TE at 1.00. QB/RB/WR/TE levels are 15.31/8.44/9.08/8.22 SF and 17.64/9.11/9.87/7.54 1QB. Keep the two conversions. Historical replay payouts already use exclusive claims. [Freezing historic display ownership](../../tools/REPLAY_HISTORY.md) did not change fitting labels. Use the [corrected training intersection](../par_floor/pricing.py), including actual absences but never treating a season outside the replay window as zero.

Lifetime here means following completed seasons through 2025 at $3,700/$1,250/$500 and $40 for regular season highs, plus the same discounted model close before 2026 play. Discount 8% per year. Both sides of every match receive their applicable adjustment. Keep the live peer set within the greater of $37 and 25% of the anchor price. Average signed gains over peers including unchanged calls, then anchors and forecast years. A tie splits the difference. Rows and formats repeat players. These are reused folds, seven-digit pair counts do not imply seven-digit samples.

| Rule | Format | Gain per decision | 95% by year | 95% by player | Detectable | Changed / total pairs |
|---|---|---:|---:|---:|---:|---:|
| Medical | SF | +$0.260 | −0.002 to +0.630 | −0.002 to +0.723 | $0.45 | 32 / 46,377 |
| Medical | 1QB | +$0.078 | −0.006 to +0.242 | −0.008 to +0.266 | $0.18 | 29 / 49,266 |
| Displacement | SF | +$0.224 | −0.121 to +0.491 | +0.062 to +0.389 | $0.44 | 1,145 / 695,967 |
| Displacement | 1QB | +$0.247 | +0.068 to +0.482 | −0.037 to +0.551 | $0.30 | 1,268 / 773,838 |

Year blocks govern. Detectable effects approximate two-sided 5% tests at 80% power using interval width divided by 1.4. Four years for displacement and rare flips for medical make these rough planning numbers. Clearing −$1 across all calls says little about the next individual changed recommendation.

| Rule | Format | Lifetime RMSE | Signed forecast error | Calibration slope | Annual RMSE |
|---|---|---:|---:|---:|---:|
| Medical | SF | 235.04 → 234.92 | −28.42 → −28.24 | 1.532 → 1.531 | 89.473 → 89.464 |
| Medical | 1QB | 232.04 → 231.94 | −23.01 → −22.83 | 1.440 → 1.439 | 95.398 → 95.393 |
| Displacement | SF | 165.62 → 165.47 | −12.07 → −11.79 | 1.179 → 1.177 | 63.029 → 63.011 |
| Displacement | 1QB | 152.55 → 152.33 | −10.89 → −10.33 | 1.217 → 1.208 | 60.053 → 60.026 |

Error is quote less settlement in dollars. Slope 1 is calibrated. The supplementary annual check compares each available year of the five price contributions, including allocated career credit, with that year's prize contribution. It covers 692 and 5,637 forecasts respectively. It cannot replace a lifetime test.

## Medical return

A proven back missing games for documented medical reasons may regain his role more readily than a healthy back losing snaps. Week 14 cannot tell us the surgery outcome or who wins next camp.

[Medical](medical.py) repeats the [original book](../sf_qb/RESULTS.md) on 2009–14 development and 2016–24 evaluation with seed 191219 and 10,000 draws. Require an Out or Doubtful report in the last two weeks or reserve status RES/PUP/RSR this week, with three appearances this season or last. Count medically listed weeks without a statistical appearance. Healthy demotions get nothing. This is a checkpoint test. The medical eligibility switch itself would need an opening and clearance path before weekly use.

Early pooled relative MSE chose the smallest positive size. Add (quote + $37) / 32 times all four factors, each clipped to [0,1].

- Last year's games divided by 13
- This year's games divided by 8
- (29 minus age) divided by 5
- Missed weeks divided by (8 + missed weeks + games), with missed weeks capped at 14 minus games

Allocate in proportion to the existing annual values. There is no three-missed-week jump. Restricting misses to weeks with a scheduled team game gave the same decision results. This is modest credit for observed workload, with no recommendation to buy every injured back. The old three-week 1/16 rule on these same RBs gives +$0.17 / +$0.50 with wider year ranges [−0.63,+0.84] / [−0.24,+1.43]. It does better on later RMSE but changing selection now would use the evaluation years.

Concentration matters. Derrick Henry in 2021 and Josh Jacobs in 2020 supply most of the SF gain. The worst single year deletion leaves +$0.086. In 1QB the 2022 group led by Javonte Williams supplies the whole gain. Remove that year and +$0.078 becomes −$0.004. Removing one focal player at a time, leaving peer lists fixed, gives +$0.076 to +$0.269 SF and −$0.004 to +$0.086 1QB. A favorable trade can mean the alternative did even worse. This gives no reliable cause to count on an individual return.

There are 169 observations of 134 RBs. Across all 658 medical observations including unchanged positions, gains dilute to +$0.087 / +$0.015. A different payout draw gives +$0.243 / +$0.076 on RBs. Without the closing value they give +$0.233 / **−$0.113** [−0.334,−0.001] in 1QB. The latter is adverse and within the allowance. Check actual return workload and re-injury separately next time.

| 2026 Week 14 inputs only | SF dollars | 1QB dollars |
|---|---:|---:|
| TreVeyon Henderson | 179.73 → 181.23 | 174.60 → 176.05 |
| De'Von Achane | 201.56 → 202.59 | 197.75 → 198.77 |
| Quinshon Judkins | 342.65 → 343.25 | 337.53 → 338.11 |
| Bhayshul Tuten | 225.40 → 226.06 | 214.48 → 215.11 |
| Cam Skattebo | 204.95 → 205.35 | 200.19 → 200.58 |

**Hardest case is Achane.** Ten flagged weeks earn less than Henderson's six because only three appearances demonstrate current role. This formula cannot restore the price of a star after severe injury. Rookie Jeremiyah Love stays at $736 / $759 with no previous NFL season. Neither is evidence of medical clearance. The prices move less than most managers would negotiate over.

## Displaced starter

A manager gets the difference between the lineup he fields and the one he would have fielded without this player, including costly starts below the alternative.

[Displacement](displaced.py) uses the [recipient roster counterfactual](../par_floor/RESULTS.md) with the replay's projection decisions fixed before scores. This is a conditional valuation correction. Nobody gets to choose who started using actual results. Use the 2018–19 annual development folds, then freeze training before 2021 for 2021–24 quotes. Fit the marginal point target converted to payout dollars with the incumbent NFL forecast as offset. Keep the full basis, ridge 500 and one-eighth step. Multiply the change by f/(f+10), where f is projected annual NFL dollars before blending and career credit. Preserve the prospect portion, career adjustment and pick prices. Original untapered decision results reproduce within $0.000001 at +$0.229 / +$0.278. The taper reduces changed calls from 5,755 / 7,735 and gives up a few cents on these folds. Year and player bootstrap seed 210126, 5,000 draws.

Across 2,263 snapshots all four position RMSEs improved in both leagues. The weakest subgroup decisions are SF QB −$0.08 [−0.69,+0.54] and 1QB TE −$0.12 [−0.43,+0.14]. Redraw +$0.228 / +$0.219. Earned-only calls +$0.128 / +$0.118, although earned-only RMSE rises 133.19 → 133.33 / 118.69 → 119.07, the latter by $0.39 [+0.11,+0.73]. Recent cohorts still have substantial unearned value.

A supplemental control runs the same shrinkage and features on seasonal PAR. Its gains are +$0.040 / +$0.385. Switching that target alone to displacement adds +$0.184 [+0.118,+0.270] / −$0.138 [−0.319,+0.044]. In 1QB some of the benefit looks like general recalibration. Keep this distinction in the next test. No subgroup was selected on these results.

| 2026 Week 14 inputs only | SF dollars | 1QB dollars |
|---|---:|---:|
| Jahmyr Gibbs | 899.72 → 908.50 | 938.02 → 944.98 |
| Chuba Hubbard | 503.94 → 511.08 | 502.97 → 508.67 |
| James Cook | 487.16 → 480.65 | 484.15 → 475.20 |
| Drake Maye | 437.71 → 443.60 | 263.58 → 274.58 |
| Cam Ward | 311.84 → 316.76 | 164.90 → 173.47 |

**Hardest case is Cook.** A reliable 18.3 points per game with a weekly SD of 4.3 still loses $6.51 / $8.95. The correction sees fewer ceiling weeks than for Gibbs. It cannot see Colin's actual backup. Check the lineup before moving Cook. Maye and Ward illustrate how this can raise QB prices even in 1QB. Do not read a small uplift as a scarcity finding.

## Reproduction

Use the original external caches for [SF QB](../sf_qb/RESULTS.md) and [PAR floor](../par_floor/RESULTS.md). RAW is the nflverse directory, BOOK the early/later pickles, B the corrected PAR instrument directory. From this directory run medical.py, displaced.py, verify.py and sensitivity.py with Python. The latter two are diagnostic only. At fixed evidence, adding $1 to each NFL component preserves the direction in all 11,315 annual rows per format. A zero NFL forecast attracts no correction. Current examples use inputs through Week 14 only. No completed 2026 outcomes, combined price changes or public rebuild.
