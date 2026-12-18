# Do two good seasons out of three predict a rebound?

Week 14 study from MaxPF `2409f32`, December 18, 2026. See the [decision rule and group definitions](design.md). The unit is one eligible player at one forecast date. Errors are in discounted lineup value points, based on the saved replay title contributions. Positive bias means too high.

## What changes

101 recipes use the current season through Week 14 and the previous two complete fantasy seasons (through Week 16 before 2021 and Week 17 since). No future games enter a base. For each league use the scoring and replacement line for the projected season, including SF's changing TE premium. In each fit, rate refers to points per game less replacement. Rank below-replacement seasons by their signed margins to break ties at zero PAR.

- **Rate** selects the two highest rates among seasons with at least 3, 6, 8, 10 or 12 games. Average equally or by games.
- **Total** ranks the two largest season totals above replacement with a 1, 6 or 10 game floor. Try raw totals in 16-game units, totals per possible week (including the shorter current window) and reading out the rates from the two seasons with the highest totals.
- **Gap** is the positive difference between the best qualifying prior PAR/game and current PAR/game. Use the rate grid of minimums on prior seasons. A player must have played this year to supply a gap.

As an **addition**, fit the positive PAR feature and its horizon interaction inside all four regressions. Use the live skill units and cap with predictor scales 0.25, 1 and 3 to tune shrinkage. As a **replacement**, change the level, its two hinges and horizon interaction. Re-center signed margins on replacement to retain information on weaker players. For the gap restore half or all of the gap to current PPG. Keep the four-game prior and its exposure. Fall back to live history for insufficient seasons or no positive gap. A fallback player's prediction can still move when the fitted coefficients change.

The old-star experiment multiplied prices for a specific age and production group after forecasting. The big-season curve changed the conversion of forecast seasons into value points. Here every position gets the same input construction and its own fits for play, games, finishing above replacement and winning margin. There is no age override or nonlinear price bonus. The age coefficients still cannot increase projections.

## Replay details

[Training](study.py) caches fold inputs and calls the production constrained fits. Each player's realized season has unit total weight across forecast origins. The annual PAR slope uses only earlier completed replay years. Each recipe refits the low-value correction on its own past walk-forward misses. Common inputs, including historical replacement constants and the published MaxPF decay schedule, stay at their master settings. These are comparisons against today's method applied to past bases. Its fixed settings were not themselves estimated anew as of those dates.

The development archive uses the older simulator at `e3a55e4`, 150 roster draws and 40 schedules per draw. The overlap check matches all 547 archived 2015 player returns per league. Confirmation uses the checked-in replay files. There are no new draws across model variants. [Verification](verify.py) reruns the selected design and control directly in one_method.project for complete, shortened and current windows, including today's full discounts and a check of the 620 production rows in each format.

[Reporting](report.py) enumerates all ordered whole-base resamples within each era and uses the inverse empirical CDF. Pooling keeps the era sizes fixed. Empty subgroup resamples with undefined RMSE are omitted. The few years, repeat players and overlapping outcome seasons limit precision. These are paired stability ranges, not independent career trials.

## Reproduce

Use the same December 18 Week 14 nflverse cache as the current snapshot and a checkout containing `e3a55e4`. Use Python 3.13, numpy 2.5.3, pandas 3.0.5, SciPy 1.18.1, LightGBM 4.7.0 and pyarrow. Set RAW to the absolute cache path (including injury reports) and WORK to a fresh absolute scratch directory. The preparation script can reuse existing earlier weekly stats and vintage replays.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
P=fit/best2
bash "$P/prepare.sh" "$WORK"
python "$P/study.py" tune "$WORK" "$WORK/out"
python "$P/study.py" confirm "$WORK" "$WORK/out"
python "$P/report.py" "$WORK/out"
python "$P/verify.py" "$WORK/out"
python fit/check_age_form.py "$WORK/rows" "$RAW"
python "$P/maxpf_form.py" "$WORK/rows" "$WORK/out"
python -m pytest tests fit/best2
python -I tests/test_lineup.py
```

The tuning command writes `selected.json` in score order. Confirmation reads only that shortlist. The MaxPF form check follows [the earlier test](../gains/README.md), fitting the two neighboring cuts with Week 14 inputs, then interpolating. The published blend weights are a sensitivity since they saw the evaluation seasons.
