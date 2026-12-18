# Does a shorter price predict a ten-season career better?

**Keep five.** The earlier test compared raw three-, four- and five-season totals. It gave a shorter horizon credit for correcting an overall price error. After fitting a multiplier for each horizon on earlier cohorts, five wins in each of the three veteran confirmation bases in both formats. This comparison uses **only ten actual discounted seasons** as its test target. The multipliers are experimental controls, not proposed price changes.

## Paired test

[Plan fixed before fitting](horizon-plan.md) · [code](horizon.py) · [earlier study](calibration.md)

* Use the historical Week 14 chain and dated annual PAR conversion from the lifetime study. Let X be the sum of the first h projected annual title points weighted by 1/1.08^j from j = 0. Y is ten seasons of replay title additions with the same weights. Keep negative replay contributions and count absences as zero. A zero projection remains zero.
* For each league and h fit max(0, sum(XY)/sum(X²)) on 2,168 forecasts from bases 2009–12. This minimizes training squared error over multipliers. Apply to 1,692 forecasts from 2013–15 with first priced years 2014–16. The ten seasons finish in 2023–25. Fit no multiplier on confirmation. The full development factors for 3 / 4 / 5 are 1.0881 / .9097 / .8135 SF and 1.0722 / .9012 / .8101 1QB.
* These are earlier **bases**, with overlapping outcome years. For each test player subtract every development row for that ID from the numerator and denominator to prevent the same player's future entering his multiplier. The common-factor control omits this deletion. Neither retrospective fit was deployable in 2013. See the calendar checks below.
* Pair all three prices and resample whole test bases. Enumerate the 27 ordered draws of three bases with replacement, recompute RMSE on their rows and take the 2.5% and 97.5% inverse empirical quantiles of the paired differences. Positive changes favor five. With only three overlapping bases, these endpoints span the individual base results. They do not estimate the variation across independent decades.

|League and method|3 RMSE|4 RMSE|5 RMSE|3 minus 5, 95%|4 minus 5, 95%|
|---|---:|---:|---:|---:|---:|
|SF raw|5.111|5.178|5.313|−.234 to −.146|−.145 to −.118|
|SF common factor|5.140|5.106|5.082|+.026 to +.087|+.007 to +.040|
|SF exclude own history|5.146|5.112|5.088|+.0259 to +.0861|+.0069 to +.0398|
|1QB raw|4.656|4.667|4.726|−.121 to −.018|−.078 to −.044|
|1QB common factor|4.661|4.633|4.613|+.014 to +.093|+.002 to +.045|
|1QB exclude own history|4.663|4.637|4.617|+.0143 to +.0906|+.0023 to +.0435|

Allow the scales to vary by resampling the earlier bases too, independently, 10,000 times. The paired changes for 3 and 4 versus 5 are +.026 to +.084 and +.007 to +.039 SF, +.014 to +.089 and +.002 to +.043 1QB. Separate unpooled position factors lose accuracy in both formats. Shrinking them toward the overall factor gives 5.113 / 5.100 / 5.095 SF and 4.664 / 4.640 / 4.622 1QB, with no shorter win.

## Signed bias

Forecast minus actual, excluding own history. Shortening from five to three raises RB bias relative to WR by .24 SF / .23 1QB, relative to QB by .62 / .38 and relative to TE by .20 / .22. The aggregate bias hardly changes.

|Group|SF 3|SF 4|SF 5|1QB 3|1QB 4|1QB 5|
|---|---:|---:|---:|---:|---:|---:|
|All|+.379|+.381|+.382|+.131|+.133|+.134|
|QB, 185|−.519|−.313|−.107|−.291|−.189|−.085|
|RB, 460|+.954|+.848|+.748|+.492|+.400|+.314|
|WR, 682|+.419|+.442|+.456|+.050|+.080|+.102|
|TE, 365|+.034|+.029|+.032|+.041|+.060|+.079|

## Could we have fit this at the time?

No 2009–12 base had ten complete outcomes at any test date. Two separate checks address this limitation. They change calibration training only. Both still score the same real ten seasons.

1. At each Week 14 use only development cohorts with at least one completed season. Retain actuals through the preceding year and estimate remaining training outcomes with the then-current end-state chain. RMSE is 5.416 / 5.396 / 5.391 SF and 4.739 / 4.714 / 4.697 1QB. Three versus five has ranges −.004 to +.053 and +.005 to +.085. Four versus five has −.010 to +.022 and −.003 to +.040.
2. [Older complete labels](mature_scale.py) give a contrary result. Extend the verified archived engine to 2002–04. At each test base rebuild historical Week 14 inputs for bases 2001 through test base minus 11, leaving only two, three and four bases, respectively. Reconstruct their predictions by five player folds, using the dated chain as of the test base while excluding the entire fold from the chain fit. These are retrospective cross-fits for learning the scale, not surviving vintage forecasts. Exclude the test player's history from scaling too. All calibration outcomes end before Week 14 of the test year.

|Oldest scales|3 RMSE|4 RMSE|5 RMSE|3 minus 5, 95%|4 minus 5, 95%|
|---|---:|---:|---:|---:|---:|
|SF|6.274|6.319|6.378|−.150 to −.075|−.084 to −.043|
|1QB|5.428|5.457|5.502|−.112 to −.039|−.067 to −.026|

These early multipliers inflate even the five-year price by 35–47% SF and 34–57% 1QB. Bias for 3 / 4 / 5 rises to +1.90 / +1.95 / +1.98 SF and +1.28 / +1.33 / +1.37 1QB. Even the best result here is worse than **every** unscaled horizon. Starting with 2002 instead also yields a relative four-year win, at 5.945 SF / 5.144 1QB. The result depends on the age of the calibration sample. It cannot overturn the planned cohort comparison or establish an improvement over current prices.

Revisit with the 2016 base through 2026 and later complete starts. Require the upper paired bound for a shorter horizon versus five below zero on veterans or on the common trade pool in both formats, without a whole-class rookie loss. Keep monitoring how much calibration years affect the result.

## Reproduction

Use the same private scratch folder and environment as [the lifetime archive](README.md#reproduce). Older results are added only in the second calendar check. The original outcome loader still starts in 2005.

```sh
python fit/lifetime/horizon.py "$D"
for lg in sf 1qb; do
    python "$D/vintage/fit/lifetime/replay.py" "$D/vintage" "$lg" 2002 2003 2004
done
python fit/lifetime/mature_scale.py "$D"
python -m pytest -q tests fit/lifetime
python -I tests/test_lineup.py
```
