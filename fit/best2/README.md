# Do two good seasons out of three predict a rebound?

Week 14 study from MaxPF `2409f32`, December 18, 2026. See the [decision rule and group definitions](design.md). The unit is one eligible player at one forecast date. Errors are in discounted lineup value points, based on the saved replay title contributions. Positive bias means too high.

## Verdict

**Keep recency weighting for Redux and MaxPF.** The early winner replaced level with the best two season PAR totals, requiring ten games per season. Pooled development RMSE fell from 3.8490 to 3.8368. Error then increased on eight of nine SF bases and seven of nine 1QB bases. In each format and era the paired range excludes zero. The loss also holds among the 3,779 established forecasts and after dropping any one player's entire history.

| Base years | Format | n | RMSE | Paired change [95%] | Bias |
|---|---|---:|---:|---:|---:|
| 2016–20 | SF | 2,920 | 4.609 → 4.669 | +.060 [+.025, +.097] | −.011 → −.001 |
| 2016–20 | 1QB | 2,920 | 4.239 → 4.304 | +.065 [+.026, +.100] | +.178 → +.197 |
| 2021–24 | SF | 2,387 | 3.114 → 3.165 | +.050 [+.004, +.082] | +.003 → +.018 |
| 2021–24 | 1QB | 2,387 | 2.998 → 3.032 | +.034 [+.002, +.058] | +.073 → +.084 |

See [position, year, target group and variant results](results.md) for signed bias and whole-base intervals. We froze the [shortlist](selected.json) in `1898a66` before confirmation. The mild added peak gap tied, up .002 in the older era and down .003 in the newer one in both formats. It slightly increased pooled older-player RMSE. Every other variant increased overall error in both eras and both leagues.

## Does this rescue injured stars?

Price rises can help a particular back and still miss the next rebound. Among 120 down-year RB forecasts, bias improved from −1.80 to −1.60 SF and −1.55 to −1.28 1QB. RMSE worsened from 9.49 to 9.75 and 10.62 to 10.93. The 43 with fewer than nine games still had biases of −4.24 and −4.40. The 77 with more games account for most of the extra squared error.

The narrower 17 forecasts of prior top-12 backs with only one to four games improved from 8.56 to 7.98 SF and 9.36 to 8.70 1QB. Both pooled intervals include zero. Only 11 forecasts had two qualifying seasons. In a [post hoc check](diagnose.py), Christian McCaffrey and Saquon Barkley together explain over 99% of the squared-error reduction. Removing both careers leaves 14 forecasts at 1.824 → 1.808 and 1.901 → 1.896. This is weak evidence for a general return-from-injury effect. The handoff did not specify its exact six-player filter.

The conservative injury group had 291 forecasts. RMSE rose 4.217 → 4.266 SF and 4.134 → 4.193 1QB despite small improvements in the recent era. To include long reserve stints absent from injury reports, count short seasons with two or more weeks on any reserve list or with documented misses (863 forecasts). That also raised RMSE from 3.471 to 3.519 and 3.417 to 3.462. Reserve lists include non-injury absences. These labels are for diagnosis only.

Older RBs worsened while older WRs improved slightly. Combined, the older group fails the staging safeguard, though its paired ranges span zero. For good WRs 28+ in 2021–24 realized values averaged 79% and 78% of live forecasts. Positive bias fell by just .024 and .027 while RMSE increased.

## Why it lost

[Checks after confirmation](stress.py) use the frozen winner. In 2021–24 changing only the scoring fits raised RMSE to 3.151 SF and 3.026 1QB. Changing only the availability fits gave 3.119 and 2.998. Each combination gets its own low-value correction. The two effects need not sum to the joint change. The loss concentrates in the 2,341 cases with two qualifying seasons (4.965 → 5.068 and 4.614 → 4.704 across both eras). The remaining 2,966 forecasts were close to unchanged.

Annualizing the partial current season by possible weeks also lost (recent 3.162 and 3.032). Flooring every season's contribution at zero PAR before substitution gave 3.152 and 3.008. Both variants lost in 2016–20. As a check on the inherited all-years MaxPF decay, use 0.5 until 2018 and then refit it solely on earlier outcomes as in [the prior study](../gains/redux.py). The loss persists on point estimates in both eras, from 4.624 → 4.687 and 4.247 → 4.307 earlier, 3.131 → 3.179 and 3.013 → 3.045 recently. The recent dated 1QB range narrowly spans zero.

## MaxPF and current values

[MaxPF scoring check](maxpf_form.py) substitutes the same season-total signal in the TD-adjusted scoring leg. Refit prior, decay, age and TD coefficient while keeping the tree predictions and availability fixed. Select tree weights independently on 2018–20 targets. They change from .35/.30 to .60/.50 at the two neighboring cuts. On the 1,037 rosterable player-seasons with games in 2022–25, Week 14 half-PPR RMSE weighted by games goes 3.2254 → 3.2356, paired change [−.0013, +.0216], bias +.2165 → +.2928. At the fixed published mix, 3.2170 → 3.2423. Keep the current form.

Week 14 scratch rebuild only. The control reproduced the saved roster data exactly. Both leagues passed refresh summary, Node trade checks and browser checks at 390 and 1280 px. The candidate missed the adoption rule. No hub copy or live change. Dec 17 and Jan 6 files stay intact.

| Player | SF | 1QB |
|---|---:|---:|
| De'Von Achane | 5.6 → 7.2 | 5.9 → 7.7 |
| Brock Purdy | 16.4 → 10.6 | 7.4 → 4.2 |
| Saquon Barkley | 3.0 → 7.1 | 3.2 → 7.6 |
| Justin Jefferson | 7.1 → 10.8 | 7.1 → 11.4 |
| Puka Nacua | 19.4 → 16.1 | 21.5 → 17.7 |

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
python "$P/diagnose.py" "$WORK/out"
python "$P/stress.py" "$WORK/out" "$WORK/rows"
python "$P/maxpf_form.py" "$WORK/rows" "$WORK/out"
python -m pytest tests fit/best2
python -I tests/test_lineup.py
```

The tuning command writes `selected.json` in score order. Confirmation reads only that shortlist. The MaxPF form check follows [the earlier test](../gains/README.md), fitting the two neighboring cuts with Week 14 inputs, then interpolating. The published blend weights are a sensitivity since they saw the evaluation seasons.
