# Do seasons six through ten improve a trade price?

See the [follow-up calibration, three- and four-season comparisons](calibration.md).

December 18 research on annual PAR at `6d232f1`. The [pre-fit plan](plan.md) fixes the target, cohorts, holdouts and decision tests. No changes to the refresh, December 17 lock, January 6 evaluation or published assets.

## Measurement

The outcome is title percentage points added over the next ten NFL seasons, discounted by 1/1.08 per year after the first. The point of comparison is **the same ten seasons** even when the forecast stops after five. Retain negative replay contributions. A season with no games has no return. Bias means forecast minus replay. A higher relative RB bias means a higher average forecast error on RBs than on the comparison position. It can come from missing the other position's tail or from missing the first five seasons.

The saved title replays cover 2015–25. Extend them back to 2005 with the archived league configurations, weekly pickups, 150 roster draws and 40 schedules per draw. The current engine did not reproduce historical player results exactly. The version at `e3a55e4` reproduces **all 547** archived 2015 player returns in each format. The extension uses that version with three preceding seasons for form. No Sleeper input was used before 2020. All outcomes here are simulated marginal title contributions using actual NFL games. Their historical format includes the full SF TE premium. Scoring assumptions, rookie order kernels, earlier replacement estimates and engine settings are frozen research inputs. This limits claims about what could actually have been published in those years.

A strict ten-year veteran test needs earlier training data. Use nflverse weekly stats back to 1999 and base states from 2001. Reuse the Week 14 features, the positional play/games/above-replacement/margin chain, age knots constrained downward, ridge and weighting from `one_method`. The training outcome must precede the base. Each player-season contributes unit weight within a fit. Apply the same single slope and small-season formula, fitted from past replay seasons only. The first five years always come from the original five-horizon fit. Append six through ten from a joint one-through-ten fit. The league scoring rules follow the December study with SF TE receptions at 1.25 for the first projected season, 1.00 thereafter. A secondary check refits all ten together including their low-season corrections. Age restrictions apply to the age coefficients, not other attributes correlated with age.

For an unfinished window, keep every complete season through 2025. Forecast the remainder from the actual end of 2025 with outcomes through that season, SF premium through 2027. The model predicts each remaining horizon from the same last state. This avoids recursively treating a fractional season as observed games. Players below the four-game eligibility rule in the last two years get zero continuation. No part of the ongoing 2026 season is a complete outcome. Test that convention by artificially ending observed data after year five of real careers. Give both methods all five years, then compare stopping there with the chain projected from that date. These checkpoint forecasts use historical league scoring.

|Horizon|1|2|3|4|5|6|7|8|9|10|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Current base history from 2010|8631|8058|7461|6848|6244|5666|5079|4484|3912|3324|
|Extended from 2001|13356|12783|12186|11573|10969|10391|9804|9209|8637|8049|

Counts are independent of league. The tenth horizon includes 384 QB, 890 RB, 1,339 WR and 711 TE rows in the production window. Only 533 rows reach year 15. The historical fits are smaller. The earliest development bases extrapolate the furthest horizons. All confirmation years have genuine year-ten training rows. The low-season correction is estimated by position. The decay settings come from the engine. Earlier windows overlap one another and the same player can appear repeatedly.

The primary comparisons resample whole bases 10,000 times, paired. With three late bases these intervals are descriptive. They cannot quantify the variation of independent decades. Also cluster by player, keep the 300 highest five-year forecasts per year or require two years of prior experience. Compare an RB with each other position in the same year if the price difference is within one point or 25% of their midpoint. Use the midpoint of each player's two forecasts for eligibility, half credit for predicted ties, omit realized ties, then average within year and across years. The difference RMSE uses all distinct same-year pairs via the variance identity.

## Veteran results

**Keep the five-year price for both uses.** There is real value beyond five, especially at QB. The forecasts give too much of that value to players who are already overpriced. A production change fails the no-loss rule. Retain the longer target as a research yardstick and test calibration of the first five seasons before trying to add the tail again.

|Week 14 base years|Rows|SF RMSE 5 → 10|SF bias|1QB RMSE 5 → 10|1QB bias|
|---|---:|---|---|---|---|
|2009–12 development|2,168|5.706 → 5.972|+.393 → +.851|5.108 → 5.299|+.231 → +.541|
|2013–15 confirmation|1,692|5.313 → 5.908|+.895 → +1.448|4.726 → 5.008|+.514 → +.875|
|All observed ten|3,860|5.537 → 5.944|+.613 → +1.113|4.944 → 5.173|+.355 → +.687|
|2016–24, estimated endings|5,307|5.322 → 5.429|−.069 → +.420|4.829 → 4.847|−.032 → +.279|
|2021–24 subset, estimated endings|2,387|4.855 → 4.907|−.286 → +.164|4.496 → 4.506|−.170 → +.140|

The longer price loses in each of the three confirmation bases, in both formats. Whole-base 95% RMSE changes are +.564 to +.645 and +.232 to +.309. Across 780 unique player clusters the ranges are +.314 to +.906 and +.099 to +.495. Even dropping the three worst contributors per league leaves 5.238 → 5.683 and 4.648 → 4.837. The top 300 per base go 7.229 → 8.050 and 6.450 → 6.838. Players with two prior seasons go 4.611 → 5.178 and 3.777 → 4.064. The longer price also loses on RMSE of differences between same-year assets, 7.409 → 8.103 and 6.646 → 6.977.

|Format and position|n|RMSE 5 → 10|Bias 5 → 10|Real / estimated mean years 6–10|
|---|---:|---|---|---|
|SF QB|185|6.19 → 7.87|+.93 → +3.00|.90 / 2.07|
|SF RB|460|4.89 → 4.95|+1.23 → +1.37|.06 / .14|
|SF WR|682|4.84 → 5.36|+.91 → +1.36|.23 / .45|
|SF TE|365|6.13 → 6.77|+.42 → +.91|.23 / .49|
|1QB QB|185|2.89 → 3.54|+.28 → +1.15|.28 / .87|
|1QB RB|460|5.23 → 5.24|+.78 → +.91|.06 / .13|
|1QB WR|682|5.11 → 5.42|+.52 → +.92|.25 / .40|
|1QB TE|365|4.01 → 4.53|+.29 → +.62|.12 / .32|

RB bias exceeds QB / WR / TE by .29 / .32 / .81 SF and .50 / .26 / .48 1QB under five years. The extension nearly closes the RB–WR gap but reverses the QB comparison. For RB versus QB, close-call accuracy rises 50.81 → 53.73% SF (5,549 pairs) and 48.56 → 51.93% 1QB (8,279). Against WR it moves 48.73 → 48.53% (28,631) and 49.77 → 49.57% (31,473). Against TE it moves 48.77 → 49.12% and 50.26 → 49.93%.

## What failed

* At the original forecast date, years 6–10 alone cost 1.634 → 1.917 SF and 1.396 → 1.542 1QB RMSE versus a zero tail. A constant per position equal to the development forecasts' mean tail scores 1.610 and 1.390. Refitting every horizon and its low-value adjustment jointly still loses versus five, 5.313 → 5.898 and 4.726 → 5.012. A fully observed nine-year comparison adding the 2016 base goes 5.303 → 5.799 and 4.794 → 5.019.
* Let e be the original five-year price minus realized first-five value, x the projected tail, y the actual tail. The change in squared error is (x−y)²−y² + 2ex. The first term averages +1.003 / +.429. The interaction averages +5.669 / +2.317, about 85% of the total increase. High tail projections land on assets already assigned too much first-five value. Even on 2016–20 bases scored only through their last observed season (9 down to 5 years), the tail by itself helps, but this interaction makes total RMSE 5.224 → 5.339 / 4.776 → 4.800.
* With five real years in hand, the end-state continuation improves the confirmation estimate to 1.341 / 1.068, changes [−.551,+.064] / [−.480,+.087]. Across all seven complete bases the improvement is clearer, 1.615 → 1.328 [−.406,−.156] / 1.325 → 1.078 [−.375,−.110]. The confirmation QB component alone rises 2.51 → 2.58 / .95 → 1.10. Avoid treating a continuation as observed truth. Only 26,467 of 53,070 season slots on 2016–24 bases have real outcomes. Their whole-base changes are +.033 to +.201 / −.029 to +.069. The latest four have just 6,022 out of 23,870.
* On bases with a full 12 years (2009–13), stopping at ten omits .123 / .030 per QB on average. On the smaller 15-year set (2009–10) the omission is .257 / .063 per QB and at most .012 for any other position. These samples differ. A decade is a capped approximation.

## Week 14 counterfactual

Keep the production history and exact five-year values. Reprice only the extension. Use December 16 rosters, December 17 market and Week 14 stats. Here veterans exclude first-year players. All 292 / 279 engine-priced roster rows were checked against the page before filtering.

|Format|Veterans|QB|RB|WR|TE|
|---|---:|---|---|---|---|
|SF|243|5.25 → 6.68|4.32 → 4.52|2.80 → 2.94|4.18 → 4.75|
|1QB|234|2.37 → 2.99|4.07 → 4.25|3.01 → 3.16|2.34 → 2.65|

Josh Allen moves 21.52 → 29.40 SF and 10.41 → 13.82 1QB, Brock Purdy 16.40 → 23.39 and 7.36 → 10.25, Brock Bowers 19.37 → 23.72 and 13.91 → 16.71. The current rostered QB means at 10 / 12 / 15 are 6.68 / 6.79 / 6.82 SF and 2.99 / 3.03 / 3.05 1QB. Extending training back to 2001 on the same five-year prices raises those ten-year QB means to 7.03 / 3.23. The longer forecast is sensitive to the chosen era.

Refit the same KTC curve on the same 367 listed veterans per league. Mean absolute KTC gap changes 528 → 539 SF and 603 → 602 1QB. Rank correlation .835 → .831 and .809 → .806. Average KTC minus fitted price for QBs goes −229 → −390 and −194 → −278. RB gaps go −320 → −263 and −460 → −423. Market fit is descriptive. The decision uses real replay outcomes.

The parallel prospect study on the same local branch scores five years versus ten on 366 players held out in 2012–16. RMSE rises 7.700 → 8.169 SF and 7.295 → 7.507 1QB. First-round and four-round draft returns tie on whole classes. With 4,000 matched draws the proposed 2027 picks at 1.01 / 1.06 / 1.12 / 2.06 would move from 17.30 / 7.31 / 5.36 / 3.85 to 24.62 / 10.35 / 7.66 / 5.49 SF and from 17.49 / 5.87 / 3.56 / 2.49 to 24.89 / 7.99 / 4.83 / 3.37 1QB. No board or page was changed.

## Reproduce

The scripts operate in a private scratch directory. Use an absolute directory name. Use the Week 14 archive (2008–26 stats, EP files when available and players) and the repo history containing `e3a55e4`. The first step stages the vintage simulator, obtains missing earlier nflverse stats and runs the league replays. With a fresh scratch directory the steps below do not depend on prior experiments.

```sh
export RAW=/tmp/nfl/raw OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
D=$(mktemp -d)
E=fit/lifetime
bash "$E/prepare.sh" "$D"
python "$E/chain.py" "$D"
python "$E/calendar_end.py" "$D"
python "$E/exclusions.py" "$D"
python "$E/joint.py" "$D" build
for lg in sf 1qb; do
    python "$E/veterans.py" "$D" "$lg"
    python "$E/joint.py" "$D" "$lg"
done
python "$E/prefix.py" "$D"
python "$E/checks.py" "$D"
python "$E/page.py" "$D"
python -m pytest tests "$E/test_chain.py"
python -I tests/test_lineup.py
```

Rollover #27 comparison, on a scratch checkout of that draft. The study needs only the panel, scoring, design and fit helpers. The assertions cover the last completed 2025 window and the current 2026 Week 14 run. Both match (12,080 and 12,400 horizon rows for the two formats together). This check caught a missing 2024 training base in the first research wrapper around the older in-season panel. The completed panel now includes the last known outcomes.

```sh
mkdir "$D/roll"
git archive codex/season-rollover | tar -xf - -C "$D/roll"
cp -r fit/lifetime "$D/roll/fit/"
(cd "$D/roll" && PYTHONPATH=. python fit/lifetime/compat.py "$D")
```
