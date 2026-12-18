# Why the old veteran prices ran high

For the decision on horizon length see [the scaled ten-season comparison](horizon.md). The horizon sums below use the original price scale.

December 18, 2026. Keep the merged five-season annual PAR prices. The large historical premium depends on which training years are available. A correction that helps in the long archive hurts superflex under the actual weekly training window. The ten-season version still loses on complete careers.

## What changed between studies

[The original 1.42 versus 1.29 comparison](../ktc/README.md) used one conversion rate fitted through 2025 and preceded the cheap-season adjustment. Reproducing the same 2,387 Week 14 forecasts from bases 2021–24 gives 1.4253 with that rate, 1.3940 with a rate fitted on prior seasons only, then 1.2961 with the current adjustment. Actual discounted additions averaged 1.2927. For 1QB these numbers are 1.1744, 1.1814, 1.0838 and 1.0109. The eligible NFL cohort includes recent entrants with at least four games. Every exit counts. These are four, three, two and one observed seasons respectively.

The 2013–15 result requires a different window. Production starts base training in 2010 and replay conversion in 2015. For older tests we extended them to 2001 and 2005, respectively, still fitting before each forecast. The SF rate was .0669 in 2013 versus .05914 today. Even on the *same* 2016–20 players the long archive predicts 2.461 SF against 1.973 actual, while the production window predicts 1.962. A forecast through five compared to ten real seasons has bias +.895 on 2013–15. Against its own five seasons the gap is +1.153.

On matched 2016–20 forecasts switching to the production PAR history alone subtracts .129 SF. Substituting the production rate then subtracts .358 and the change in the small-season adjustment subtracts .013. In 1QB these contributions are −.161, +.041 and −.044. The corresponding 2021–24 changes are −.073, −.095, +.007 SF and −.081, +.021, −.014 1QB. These comparisons isolate the change in predicted PAR at the old rate, the rate change at the new PAR and the net change in the small-season adjustment, in that order.

[Error accounting](cause.py) uses all eligible players and the scoring calendar of each forecast. Within each position, base and horizon write PAR per eligible player as survival × games per survivor × fraction of games in above-replacement seasons × conditional excess per game. Replace forecasts with actuals in all 24 possible orders and average the contributions. Multiply by the dated conversion and time weight. The last two columns add the small-season correction and the gap between straight-line value of earned PAR and replay value. These are accounting contributions in discounted value points. They do not identify independent causal effects. The conversion residual also includes differences between the forecast TE calendar and historical scoring.

|Window and league|Net bias|Survival|Games|Above level|Margin|Small seasons|Conversion residual|
|---|---:|---:|---:|---:|---:|---:|---:|
|2013–15 extended SF|1.153|.137|.140|−.135|.306|−.072|.777|
|2013–15 extended 1QB|.688|.119|.084|.037|.230|−.073|.291|
|2016–20 production SF|−.011|−.209|.086|.211|.032|−.176|.044|
|2016–20 production 1QB|.178|−.209|.070|.254|−.054|−.171|.290|
|2021–24 production SF|.003|−.131|−.006|.163|.014|−.098|.061|
|2021–24 production 1QB|.073|−.113|−.006|.131|.024|−.084|.136|

The old SF miss declines from +.326 in year one to +.124 in year five. The top 300 projected players per base account for most of it (+2.113 apiece versus +.061 elsewhere). In 2016–20 production SF, the same split is −.027 versus +.005. This is a roster-size proxy. We do not have frozen historical fantasy rosters for all these years.

## Calibration

The [plan](calibration-plan.md) fixes error in discounted title points and reports forecast minus realized bias. Both methods use identical forecasts before conversion. Train on earlier Week 14 predictions recomputed with the rate and small-season rule available at that base. Only outcomes through the preceding year enter. [Select](vet_cal.py) on base years 2009–11 using only outcomes through 2012. Evaluate all four positions and both leagues together. The candidates in [reprice.py](reprice.py) include no change, total balance, a slope through zero, horizon, position, position by horizon, position by size, recent form and pooled combinations. The first five years enter with weights 1/1.08^j starting at j = 0. Sparse cells shrink toward the pooled rate, with 100 price points for ratios of totals or 500 squared points for slopes. Ratios stay between .35 and 1.4. Later horizons reuse the year-five cell.

Balancing by position won development (RMSE 3.003 → 2.911), then raised 2016–20 extended RMSE 4.624 → 4.764 SF and 4.213 → 4.299 1QB. Bias fell +.488 → +.238 and +.342 → +.043, but QB bias rose +1.64 → +2.98 and +.71 → +1.56. We then added one-sided variants at quarter, half and full strength and froze the early winner before [replicating with production history](production_check.py). This is a second analysis sharing outcomes with the first. It is not a new independent sample. Development selected half the downward adjustment from the average of the position slope and position total ratio (RMSE 2.945). It never increases a price.

|Production cohort|SF RMSE|SF bias|1QB RMSE|1QB bias|
|---|---:|---:|---:|---:|
|2016–20, 2,920 full fives|4.609 → 4.638|−.011 → −.173|4.239 → 4.248|+.178 → +.002|
|QB|6.247 → 6.222|+.591 → +.235|3.432 → 3.418|+.159 → +.018|
|RB|5.386 → 5.427|+.008 → −.201|5.899 → 5.899|+.311 → +.054|
|WR|3.289 → 3.329|+.095 → −.048|3.764 → 3.779|+.192 → +.010|
|TE|4.728 → 4.762|−.532 → −.572|2.756 → 2.785|+.001 → −.086|
|2021–24, 2,387 prefixes|3.114 → 3.125|+.003 → −.092|2.998 → 3.003|+.073 → −.013|
|QB|3.656 → 3.633|+.126 → −.158|2.032 → 1.980|+.207 → +.129|
|RB|4.215 → 4.261|−.272 → −.388|4.605 → 4.637|−.129 → −.251|
|WR|2.308 → 2.299|+.137 → +.063|2.480 → 2.472|+.151 → +.058|
|TE|2.456 → 2.459|+.023 → +.016|1.448 → 1.432|+.100 → +.065|

Paired 95% changes from 10,000 whole-base resamples are +.014 to +.052 SF and −.021 to +.041 1QB on complete windows, +.008 to +.014 and −.002 to +.015 on recent prefixes. Overlapping windows and few years limit these ranges. QB alone is interesting but was not selected separately.

Week 14 counterfactual, excluding rookie flags and requiring four games. The 243 SF veterans average 3.920 → 3.715, with QB 5.25 → 4.78, RB 4.32 → 4.21, WR 2.80 → 2.59 and TE 4.18 unchanged. The 234 in 1QB average 3.160 → 3.005, with QB 2.37 → 2.20, RB 4.07 → 3.96, WR 3.01 → 2.80 and TE 2.34 → 2.21. These cuts were rejected.

## How long should the price run?

Each row uses the same players and full target in all columns. Parentheses give signed bias. Shortening the window does not rescale earlier seasons.

|Target and base|Format|3 seasons|4 seasons|5 seasons|
|---|---|---:|---:|---:|
|5 real, 2013–15 extended|SF|4.246 (+.464)|4.432 (+.864)|4.674 (+1.153)|
||1QB|3.992 (+.204)|4.060 (+.488)|4.173 (+.688)|
|10 real, 2013–15 extended|SF|5.111 (+.206)|5.178 (+.606)|5.313 (+.895)|
||1QB|4.656 (+.029)|4.667 (+.314)|4.726 (+.514)|
|5 real, 2016–20 production|SF|4.803 (−.490)|4.654 (−.205)|4.609 (−.011)|
||1QB|4.331 (−.226)|4.245 (+.020)|4.239 (+.178)|
|10 real, 2013–15 after one-sided calibration|SF|5.080 (+.051)|5.095 (+.425)|5.189 (+.697)|
||1QB|4.665 (−.120)|4.632 (+.140)|4.652 (+.324)|

Shortening offsets the early archive's high level. In production the three-season loss has 95% ranges +.142 to +.246 SF and +.026 to +.173 1QB. The four-season loss is +.020 to +.069 and −.029 to +.049. Against ten actual seasons, shortening five to three shifts the calibrated SF QB bias +.93 → −.83, RB +.82 → +.44, WR +.72 → +.13 and TE +.38 → −.13. Relative RB pricing rises.

## When can the remainder be estimated?

[Checkpoint test](checkpoints.py) freezes each player after three, four or five observed years, trains with outcomes through that date, then forecasts only the remaining seasons. The end-of-year model uses complete seasons and historical scoring. Missing years during the observed period count as real absences. Development bases 2009–12 chose five (2.461 / 1.759 / 1.208). On 1,692 forecasts from bases 2013–15 the errors on ten real seasons are as follows.

|Format|3 observed|4 observed|5 observed|
|---|---:|---:|---:|
|SF with zero continuation → chain|3.175 → 2.628|2.361 → 1.858|1.634 → 1.341|
|1QB|2.637 → 2.160|1.972 → 1.516|1.396 → 1.068|

The earlier checkpoints help relative to zero, but lose to waiting for five. The 95% ranges for the extra error from using four are +.327 to +.609 SF and +.282 to +.706 1QB. This comparison includes the cost of losing an observed year.

## Lifetime retest

[Matched ten-year test](targets_check.py) applies the same one-sided annual calibration to both sides. Years six through ten come from the original ten-horizon chain. Forecasts at Week 14 still do not know the future checkpoint state. On 2013–15, five → ten RMSE is 5.189 → 5.719 SF and 4.652 → 4.856 1QB. Bias rises +.697 → +1.228 and +.324 → +.660. Paired 95% ranges are +.498 to +.576 and +.144 to +.236. Even the original unconstrained calibration lost 5.296 → 6.163 and 4.652 → 4.876.

For 2016–19, scoring only six to nine observed years, calibrated RMSE is 5.414 → 5.508 and 4.969 → 4.948. For bases 2016–20 retaining every real season and estimating missing ones from the calibrated end-2025 chain, RMSE is 5.682 → 5.784 and 5.115 → 5.088. Including bases through 2022 with at least three real seasons gives 5.494 → 5.587 and 4.945 → 4.932. Estimated outcomes are sensitivity checks only.

## Reproduction

Run [the original archive preparation](README.md#reproduce) through the roster check. With the same environment and private scratch directory run the following from the repo root. No public exports are written.

```sh
for stage in stages vet_cal production_check cause checkpoints targets_check; do
  python "fit/lifetime/$stage.py" "$D"
done
python -m pytest -q tests fit/lifetime
python -I tests/test_lineup.py
```
