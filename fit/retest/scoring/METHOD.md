# Reading and reproducing the rescore

[Interpretation](RESULTS.md) · [Original protocol](PLAN.md) · [Aggregate rows](scores.csv)

## Accounting

Keep the same ordered alternatives. Most were within the greater of $37 and 25% of the incumbent quote. The August offers used a 1.05 market ratio. No offer entered because a policy liked it. Include a change into or out of a tie. The stake is half the new sign minus half the old sign. Multiply by the difference between the two discounted settlements. Positive dollars mean the challenger did better. If A and B both appreciate the loser still earns less. No transaction fee.

'Mean' divides the sum of gains by the count of changed offers. 'Win' divides correct calls plus half of settled ties by that same count. The latter ignores severity. 'Unique' counts unordered pairs of final player identities within an origin. A pick becomes the historical selection. A purchase in another year counts again. 'Blocks' counts origins with at least one change. 'Years' includes eligible years with no changes. We do not give the reverse direction an independent statistical vote.

For the balanced calculation each offer gets weight 1 / matches for its anchor / matched anchors that year. Divide the weighted sum of gains by the number of eligible years for 'book' or by the sum of changed weights for 'weighted'. The latter times 'rate' equals 'book'. Dense groups of cheap peers can dominate a simple count. Example R14 SF at the market close pays $9.47 per raw change versus $216.65 per balanced change with 0.547% weighted frequency and $1.18 per eligible offer. Report the denominator every time. Dividing a statistic and its standard error by a fixed fraction cannot itself fix power. Changing the weights can even reverse the sign. This happens in 24 original idea-format rows between raw flip and balanced market dollars.

## Balances

* Live preserves replay prizes through 2025 plus the historical incumbent mark for the remaining career. Market substitutes DynastyProcess's August 28, 2026 format-specific price for that mark. The locked [trade conversion](../../market/v2/trade_lifetime.py) normalizes the top 180 to $46,260 SF and $41,251 1QB using the opening overlap. Market prices are independent of the challenged model rule but the dollar scale has a model anchor. The six positive unresolved market names per format were outside the purchased cohorts. Unquoted assets settle at zero on that board. Preserve the original 8% clock on each side and check the undisplaced live balance against the final player to $0.0001. No 2026 on-field outcomes enter.
* Half splits the **closing** quote. Replace the remaining value by live plus half the changed price of the same player at the common close. This is a reconstruction. The archive contains no parallel challenger forecasts at liquidation. Keep the precise old mark and add only the delta on the same closing inputs. Compute the delta on both sides including drafted counterparts. Do not average the opening and closing prices. Do not treat already earned dollars as changing between policies.
* For the 58 original persistent policies and eight refinements, recover the missing closing adjustments with the archived 2025 closed-season cut (Week 17 as in the lifetime panel), frozen rule and existing training window, plus the dated preseason board where relevant. An unpriced exit cannot be revived by applying a dollar intercept. Missing component legs for the 682 returning players per format reproduce the archived total to within two cents. Use only the stored selections. No fit or rule selection on the rescored decisions. The age and job inputs are the last archived NFL state. A70 and A72 condition on whether the player still qualifies in the closing board's matched set. R08 uses actual end-of-year status, starts, prospect protection and performance rather than a new counterfactual grid of every possible start. R13 uses the short-appearance scoring change conditional on retaining the job. These are sensitivities, not evidence a second forecaster actually held those positions in August.
* For 23 draft-only entry rules the acquisition changes but continuation follows live after entry. A05, in contrast, changes both conversion rates at the close. Temporary absence, lost teammate work and injury discounts expire (A02, A56, A85, R02). A31 and R31 already start from a completed season at this date. A71 never changes a call. These rows use 'lapse'. Applying a second season-close bonus would mechanically benefit the challenger.
* Carry is an additional stress. Assume half the opening dollar change as a fraction of the old quote plus $37 persists on that player's remaining value. This lets even an entry adjustment continue, damped for penny quotes. It is not a forecast. It can mechanically favor a ranking change.
* Earned drops the residual everywhere. Mature keeps only starting seasons through 2022. NFL Week 14 and season close thus end at base 2021, draft and August at 2022. Four equal discounted annual flows are 82.95% of the five-flow sum (82.95435%, correcting a rounding slip in the plan). This convention does not guarantee 80% of an individual's career. 'Cash_fraction' reports the sum of absolute already-discounted player earnings divided by that sum plus absolute live balances across both sides of changed offers. Absolute values avoid nonsensical shares for negative contributions. The [extra checks](horizons.csv) use five or six complete seasons and separately first outcomes from 2022 onward. They use all available earnings within those cohorts. 'Mature' has no separate raw offer denominator saved for the unchanged pairs, so pairs is blank and the weighted rate uses the original matching counts.

## Uncertainty

The 95% percentile ranges resample whole calendar origins or draft classes with replacement, numerator and denominator together. Use the previous 10,000 draws with seed 191219, except 5,000 at 210126 for A03, A58–61, R03 and R60. A01 and A04 reproduce the prior explicit class draws. Empty flip draws count as zero in the matched book and are omitted for ratios. 'Empty' shows their fraction. Suppress intervals and MDE below two changing blocks. Two or three blocks can yield misleadingly tight bounds. The private entry checks also resample all matching players within draft class and draft round group, including those with no changes, with the same peers. Use whole-class ranges for conclusions.

Lo and hi apply to the raw per-change mean, winlo and winhi to the right fraction, wlo and whi to the balanced flip mean, blo and bhi to the eligible book. Plo and phi are secondary player bounds for the draft studies. MDE is approximate two-sided 5% size and 80% power, 2.8 times the standard deviation of the whole-block per-flip replicates. It is descriptive with so few distinct years. The exact two-sided binomial p uses one sign per nonzero **total gain for the year**. That tests how consistently years favor the rule, not the magnitude of lifetime gains. The smallest two-sided p with five unanimous years is .0625. Repeated players, overlapping payout seasons and exploring 86 ideas limit all of these comparisons. No original market sign test survives a Holm correction over 172 tests. Drop_low and drop_high remove one player across every year and both sides of the changed offers and recompute the simple average. No new matches are created. Max_exposure counts the most recurring identity. These deletions are different from dropping players and reweighting the entire book.

## Reproduction

Run with a low-priority shell and one numerical thread in fit/retest. Use the [prior retest environment](../RESULTS.md#reproduction) and [ten cached panels](../ten/RESULTS.md). M points to MaxPF, PROS to the companion project, O to a fresh private directory outside Git. The historical raw stats root is RAW, CLASS_RAW is the 2008+ college evaluation cache. MARK is the trade study week-17.parquet file. Use the original verified lifetime panel root for POSDIR, the DP release cache for DP, MARKETS and D as in the real-trade reconstruction. Only use trusted local panel files. Do not publish the scratch files. The recovery adapters bind to the source at 1ef6421 and companion 8fb1ad0. They reuse saved panels and recover missing player-level predictions with the original routines. They assert against the frozen tables before emitting aggregates. The research harness is not a scheduled job.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for tag in nfl late previous starts market p_previous p_rates p_vintage
do
    nice -n 10 python scoring/recover.py "$tag" || exit 1
done
RAW="$CLASS_RAW" nice -n 10 python scoring/recover.py p_class_test
nice -n 10 python scoring/follow.py normal
nice -n 10 python scoring/follow.py qb
nice -n 10 python scoring/marks.py
nice -n 10 python "$PROS/explore/retest/close_state.py"
for job in closing check rescore horizons guard tables
do
    nice -n 10 python "scoring/$job.py" || exit 1
done
```
