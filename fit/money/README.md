# Money-weighted prices · December 18, 2026

**Stage the clean replay prices in both leagues without the tier correction.** This uses Colin’s [decision rule](plan.md), fixed before the run in e84747b. The dollar difference is unresolved. This recommendation relies on the preference for a truer target when the paired interval includes zero. A tight equivalence margin, or a separate veto for WR versus QB2, could give a different answer.

See the [December 19 crossover audit](audit.md) for the WR miss, five attempted fixes and the matching Dynasty Desk builds.

## Dollar decisions

Every close rookie–veteran pair in each draft, with realized dollar stakes and a common five-season start. The control refits the published started levels to the same payout scale so the level comparison includes the change in recalibration. The literal published title conversion is a separate check below. Both methods refit the four position equations, PAR slope, adjustment for small seasons and rookie annual calibration. SF TE catches count 1.00 in all years. Other catches count 0.50.

The price band uses the average of the two uncorrected quotes for each asset. A veteran qualifies within one point or 25% of the rookie price, whichever is larger. Pick the higher forecast. Count the discounted replay dollars of the asset taken minus the dollars taken by the control, splitting forecast ties and retaining zero stakes. Average over a rookie’s alternatives, then over rookies with a match (529 of 531 in each format). These are decisions between individual assets, with an average recipient team. They cannot establish the cash effect of a particular package, bench or manager. KTC plays no part.

Paired whole-class 95% ranges in brackets. Positive means better dollars. The WR and tier rows overlap. QB2 means a veteran QB ranked 13–24 by reference value. Tier refers to the rookie’s reference value.

|League and segment|Pairs|Rookies|Cash minus control, $|With correction minus control, $|
|---|---:|---:|---:|---:|
|SF all|116,509|529|+0.01 [−5.09, +4.86]|−0.29 [−8.57, +6.62]|
|WR vs QB2|198|46|−55.96 [−101.65, −6.42]|−11.23 [−35.20, +7.51]|
|7 to under 15|2,115|63|−10.69 [−32.86, +10.59]|−7.18 [−49.07, +32.76]|
|Both|90|16|−109.60 [−150.97, −55.47]|+4.89 [−8.66, +27.89]|
|Neither|114,286|466|+1.95 [−1.25, +4.78]|+0.89 [−3.25, +4.72]|
|1QB all|130,056|529|+1.24 [−0.59, +3.19]|+0.36 [−2.86, +3.72]|
|WR vs QB2|329|72|+4.53 [−8.85, +21.68]|−1.73 [−23.51, +18.41]|
|7 to under 15|1,150|45|+2.13 [−14.62, +22.81]|−2.35 [−30.93, +22.92]|
|Neither|128,577|484|+1.25 [−0.004, +2.49]|+0.92 [−1.22, +3.08]|

SF changed 7,356 calls. Those calls won less often than they lost, but the money at stake differed. WR–QB2 costs $1.05 of the overall average, including $0.61 in the overlap. The rest of the tier costs another $0.66. Other pairs contribute +$1.71. Equal weight for every pair instead gives −$0.34 SF and −$0.07 1QB. That heavily weights prospects with hundreds of cheap alternatives. No profit claim follows from either weighting.

## Selection and confirmation

Before any later scoring the private branch locked the correction in b028865. On four truncated folds through 2018, refit using only those outcomes. Select the best equal-class dollar change subject to no increase in pooled RMSE. Compare 325 combinations per league. Rookie effects ramp up between 3 and 7, peak at 7–15 and fade to zero at 21. The search also included a wider WR curve, shared and partially pooled effects, and two shapes for QB rank. The tilt is capped at 25% each way. The selected veteran boost follows a bell curve centered on QB rank 18.5 with width seven. SF cuts WR rookies by up to 25% and raises mid QBs by up to 15%. In 1QB those caps are 25% each, with up to 12.5% off other rookies. Incomplete windows scale the band using the sum of observed weights. Early decisions use cash peers since the correction is fitted within that model.

On the 228 later rookies (2019–21), cash and corrected changes were +$1.38 [−9.88, +8.72] and −$1.68 [−20.56, +11.11] SF. For 1QB they were −$0.25 [−2.73, +1.09] and −$0.82 [−3.13, +1.91]. The SF WR vs QB2 loss fell from $42.60 to a gain of $0.83 in 78 pairs. Pricing other trades less accurately offset that. The fix ties on the two required checks but loses the simplicity tiebreak. Later rookie RMSE rises and pick RMSE rises beyond the class ranges with the correction in both leagues.

## Forecast checks

One value point is $37. Errors are RMSE and signed bias is forecast minus observed. Brackets give paired 95% **changes** from the control. Lower RMSE is better. The veteran time splits use forecasts made after Week 14 of each base and only completed outcomes through 2025. Short windows do not get five years of credit. Rookie holdouts omit one whole draft and exclude it from the matched veteran calibration, which also excludes the five payout years. The tested level tables are fixed by the prior replay study. These are repeated historical checks. Only the dated sensitivity refits both tables with early outcomes alone.

|Panel|Control → cash [change]|Bias|Corrected RMSE [change]|
|---|---:|---:|---:|
|SF vets 2016–20|4.737 → 4.660 [−.114, −.033]|+.289 → +.143|4.667 [−.101, −.030]|
|SF vets 2021–24|3.050 → 3.031 [−.033, −.007]|+.048 → −.041|3.030 [−.035, −.008]|
|1QB vets 2016–20|4.490 → 4.478 [−.024, −.001]|+.112 → +.051|4.479 [−.028, +.004]|
|1QB vets 2021–24|2.959 → 2.951 [−.012, −.004]|−.019 → −.067|2.951 [−.013, −.003]|
|SF rookie 2015–21|5.839 → 5.819 [−.169, +.122]|+.039 → +.041|5.816 [−.221, +.180]|
|1QB rookie 2015–21|5.640 → 5.617 [−.089, +.038]|+.012 → +.011|5.643 [−.157, +.140]|
|SF rookie 2019–21|5.404 → 5.420 [−.152, +.219]|−.062 → −.103|5.517 [−.114, +.387]|
|1QB rookie 2019–21|5.144 → 5.187 [−.012, +.086]|−.084 → −.110|5.308 [−.015, +.300]|

Seven-class player-within-draft-tier ranges for cash rookie RMSE are [−.137, +.099] SF and [−.085, +.040] 1QB. The corresponding dollar ranges are [−4.47, +4.45] and [−.92, +3.40]. Whole years govern. Overlapping drafts share real seasons and returning veterans. A three-draft circular block check gives [−3.47, +2.69] and [−.36, +2.90] for dollars. Seven drafts are still only seven drafts.

## Sensitivity and audit trail

- Against the literal title conversion the dollar changes are +$0.05 [−5.29, +4.99] and +$2.90 [−1.19, +7.09]. Forward veteran RMSE across both eras goes 4.052 → 4.010 SF and 3.881 → 3.867 1QB. The latter range crosses zero. Veteran pricing gains are clearest in SF.
- Freezing level estimation and rookie training outcomes through 2018 gives +$0.37 SF and +$2.88 1QB for 2019–21. The earlier public rookie features are reused. This checks outcome timing, not a reconstruction of every historical prospect database.
- Including 2022–25 starts at their available windows gives 190,368 SF pairs at +$1.04 [−2.58, +4.42] and 213,772 1QB at +$1.41 [−.09, +3.08]. They train on outcomes through two years before each start and scale the one-point floor to observed weights. External real fixtures cover one complete SF draft (2021, +$2.02) and no complete 1QB draft. Partial 2022–25 decisions on real fixtures give +$1.68 and +$1.34. There is no 2026 full payout.
- Rookie slot against veteran gives +$3.36 and +$2.26. First-round return over 4,000 seats per draft goes 15.21 → 16.14 and 14.96 → 15.14. Both tie by class. The earlier clean SF allocation without the movement correction gives −$3.89 [−9.82, +1.67]. This sensitivity and the few SF crossover players are reasons to retain the group warning and recheck with the 2022 draft.
- [Trades](trades.csv) and [forecast checks](scores.csv) contain only aggregates. Live denotes the started-level control. Title rows use literal title pricing. Joint pools independent redraws, joint19 covers 2019–21, fresh uses the new draws, dated freezes early calibration and extended adds the partial starts. Draft rows are mean returns. All other forecast rows are errors. The player intervals resample within NFL rounds 1, 2–3 and 4–7. Each whole-year draw reweights all observations of its year together. Up to five years use exact bootstrap enumeration, longer panels use 50,000 draws.

Use the [active replay](../active/README.md) and [SF correction](../ktc/SF_100.md) with distinct private cache and output folders. Freeze the prior 150-deal calibration. Run the corrected SF script with arguments `precision 54000 1200` and the 1QB colin script with `1qb 54000 1200`. Each of 11 seasons gets 1,200 fresh deals and 40 schedules per deal. The fresh effects alone give +$0.23 and +$1.21. Pool by deal count with two older 600-deal SF samples, and 600 and 150 for 1QB, excluding the calibration sample. Extra draws reduce replay noise. Enumerating the full trade universe removes sampling noise conditional on that panel. Neither narrows the whole-class uncertainty to a proof of equivalence.

Run `python fit/money/export.py CALIBRATION_DIR fit/ktc` locally on the **calibration** pair of base CSVs. Only NFL player ID, year and incremental payout enter the two response files. The independent test checks the level fits against the matching historical fantasy points and games. No league or manager data from validation belongs in this repo.

## Week 14 change if approved

Use the December 18 rosters and December 18 standard SF and 1QB KTC feeds. Both sides use the same Dynasty Desk snapshot. In order QB, RB, WR, TE, replacement levels are 15.305 / 8.438 / 9.081 / 8.222 SF and 17.644 / 9.113 / 9.870 / 7.541 1QB. These are the 1.00 SF TE rerun, superseding the approximate 1.25 estimates. Each PAR point is worth $2.83 SF or $3.20 1QB for veterans before adjustment. Per 100 PAR the rates in value points are 7.638 and 8.652 for veterans, 8.852 and 10.322 for rookies. Small seasons receive the same adjustment across both groups. At this cut WR coefficients are −.468 / −.559 and the 1QB QB coefficient is +.519. The other coefficients are zero.

|Five discounted seasons|1.01|1.06|1.12|2.06|
|---|---:|---:|---:|---:|
|SF|17.59 → 18.61|7.43 → 7.45|5.39 → 5.62|3.88 → 4.22|
|1QB|17.49 → 17.65|5.87 → 6.45|3.56 → 4.22|2.49 → 3.14|

These use the post-NFL-draft order model, averaging 4,000 draws. Apply the five weights to the annual spot rows exactly once. The page’s owned picks also average over draft-slot probabilities.

|Largest absolute moves|QB|RB|WR|TE|
|---|---|---|---|---|
|SF roster|Jared Goff 11.5 → 8.8|Jahmyr Gibbs 23.4 → 27.3|Jaxon Smith-Njigba 24.6 → 27.8|Brock Bowers 19.1 → 23.0|
|1QB roster|Josh Allen 10.4 → 12.5|Jahmyr Gibbs 25.7 → 28.2|Puka Nacua 21.5 → 23.0|Brock Bowers 13.9 → 16.2|
|SF board|Drew Mestemaker 10.23 → 8.32|Jadan Baugh 10.63 → 12.12|Jeremiah Smith 20.09 → 21.30|Jamari Johnson 4.89 → 6.00|
|1QB board|Drew Mestemaker 3.51 → 5.33|Jadan Baugh 10.98 → 12.06|Amare Thomas 1.74 → 2.36|Trey’Dez Green 3.42 → 4.98|

Mean absolute KTC gap on identically matched rostered players falls 686 → 646 (304 SF), 750 → 686 (289 1QB). Mean signed KTC minus the refitted curve falls 202 → 110 and 286 → 200. This is a pricing comparison only.

After approval, land prospect exports first, then MaxPF, then the hub. Refresh the generated files if newer inputs land. The saved December 18 simulation keeps its original forecast and board units. Only later-season sell annotations are rejoined. The next simulation uses the payout-ranked board. Its tank tradeoff still charges only the lost title chance, at $37 per percentage point, while pick value includes ancillary prizes. The page’s optional contender weighting remains the separate historical title sensitivity. Neither is a fresh payout simulation.

The branch reuses the published legacy comparison columns to isolate the pricing change. A full rerun from weekly data produced the same active annual forecasts, prices, roster JSON, summary and page. Legacy columns in the independent 1QB rebuild differ, including a position change for a three-game player who cannot qualify for the veteran fit. Keep historical title responses, the December 17 locked forecasts and January 6 scoring separate.
