# Can dropping weak seasons recover former stars?

[Decision rule](design.md) · [Paired results](results.md) · [Features](features.py) · [Replay](study.py)

**Keep the live level.** Ignoring the current rate after one to ten games won development. It meets the overall condition in both leagues and both eras as a tie. Three of the four point estimates worsen. The small improvement for short-season star backs depends on two careers. The pooled error rises for receivers in both leagues and SF quarterbacks. The [paired tables](results.md) include all twelve comparisons and the injury checks. Revisit with independent evidence of temporary loss of role or injury, especially for backs.

This extends the Week 14 replay from the best-two experiment in `625d13e`. It estimates the same five annual PAR forecasts, prices them on the existing scale, then discounts by 8% a year. There is no bonus based on a player's name, age or selection in a subgroup. Each of four fits learns its own coefficients at each position. All other inputs stay in place, including the availability and recent change terms, with nonpositive coefficients on the age knots.

## Inputs

One row represents a player and a forecast origin. The current season stops after Week 14. Each previous season ends at fantasy Week 16 through 2020 and 17 thereafter. Use the scoring and replacement of the target league and horizon, including the SF tight end premium change. A week without a scoring row supplies no rate. A zero-game year cannot qualify as a star year. The cohort still includes players with zero games this year if they meet the live eligibility rule.

* **Three or four of five.** Rank qualifying seasons by average points above replacement per game or by total above replacement. Signed margins break ties among seasons with zero positive PAR. When tied, take the more recent year. Require the full three or four qualifying seasons, even for young players. For the per-game feature, try minimum games of 3, 6, 8, 10 and 12, then average rates equally or by games. For totals, try cutoffs of 1, 6 and 10. Compare the total divided by 16 (`raw`), total divided by available weeks (`pace`, also used for ranking), and rates averaged after ranking by total (`rate`).
* **Added.** Add the average positive margin and its interaction with forecast horizon to all four regressions. Scale like live skill, cap at two and multiply by 0.25, 1 or 3 to vary the effective ridge penalty. With too little history the new inputs are zero.
* **Substituted.** Replace the weighted points per game with the alternative, preserving signed margins to distinguish below-replacement players. Apply the same four-game prior using live exposure and update skill, both hinges and the horizon interaction. When ineligible retain the live inputs. The fitted predictions can still change because coefficients and the cheap-season adjustment are re-estimated.
* **Drop the worst.** Among the last four or five seasons, ignore the worst played season by rate or total. Preserve games times the live decay raised to each remaining season's original lag. Do not close gaps in the calendar. At Week 14 those decay rates are .502 QB, .355 RB, .520 WR and .330 TE. Try a full replacement and a halfway move from the live level.
* **Short seasons only.** Same weighting and strengths, removing seasons strictly below 3, 5, 7, 9 or 11 games. Compare removing just the season with the fewest games, every qualifying season and only the current season if short. Zero games imply no rate. If no season can be removed or no other season remains, retain the live level. This is a games proxy. The injury and reserve records in the diagnostics never enter training.

## Backtest

Run the 220 alternatives plus live on 2009–14 forecasts. Use weekly histories starting in 1999 and training bases starting in 2001. The earliest training observations have partial histories. The historical title replay starts in 2005. The overlap year 2015 is checked against the committed title data. Each forecast uses training outcomes strictly before its base. The same live decay and replacement constants apply throughout, including to the control. These are retrospective comparisons of features within the live system. The dated sensitivity refits decay with prior seasons from 2018 on and uses .5 before that.

For confirmation use the production panel with training bases from 2010 and replay conversion from 2015. Add 2006 and 2007 only for the extra lags of the first training rows. For each forecast origin and feature, refit the annual low-value adjustment using only completed outcomes from earlier forecasts. Score on identical player-bases and draws in both arms, counting missing future title contributions as zero. The 2016–20 sums include all five seasons. For 2021–24 score only the four, three, two or one seasons completed through 2025. Errors are in discounted value points. Positive bias means too expensive.

Use [paired resampling](report.py) by whole base. The era ranges enumerate all 3,125 and 256 ordered resamples respectively. Combined subgroup ranges preserve era sizes across 800,000 draws and omit draws with no eligible players. Take the inverse empirical CDF at 2.5% and 97.5%. Overlapping outcome windows, repeated careers and previously inspected holdouts limit generalization. A range covering zero is inconclusive. Only the early winner is eligible for the decision.

## Reproduction

From the MaxPF root, use the December 18 Week 14 nflverse cache including injuries and weekly rosters. RAW is its absolute path and WORK is an absolute scratch directory. The archived replay engine needs commit `e3a55e4`. Reuse cached vintage replays when available. Keep generated files outside the checkout.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
P=fit/bestk
bash "$P/prepare.sh" "$WORK"
python "$P/study.py" tune "$WORK" "$WORK/out"
cmp "$P/selected.json" "$WORK/out/selected.json"
python "$P/study.py" confirm "$WORK" "$WORK/out"
python "$P/report.py" "$WORK/out"
python "$P/verify.py" "$WORK" "$WORK/out"
python "$P/diagnose.py" "$WORK/out"
python fit/check_age_form.py "$WORK/rows" "$RAW"
python "$P/stress.py" "$WORK" "$WORK/out" "$WORK/rows"
python -m pytest -q tests fit/bestk
python -I tests/test_lineup.py
```

The [independent check](verify.py) plugs only the selected design into one_method.project and compares annual outputs at bases 2016, 2021, 2024 and 2026. It redoes today's low-value adjustment using the production function and compares the control to the actual current CSVs. Its scenario CSVs are for scratch inspection only. The [diagnostics](diagnose.py) check direct eligibility and injury evidence. The [sensitivity analysis](stress.py) isolates the availability and conditional scoring fits, floors weak seasons at replacement, and substitutes the historical decay rates.
