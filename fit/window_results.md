# Does the five-season simulator improve decisions?

**Version of the comparison.** “Redux” throughout this report means the pre-December 17 blend in [window_inputs.py](window_inputs.py). The hybrid uses the same estimates. Neither comparison measures the newer veteran fits or their low-value adjustment. Preserve these results as a baseline.

**Keep Redux for player decisions.** On 1,152 hypothetical one-for-one choices, the existing dashboard method earned 770 correct decisions including half credit on 22 ties. The unweighted simulator got 696 and the hybrid 767. The hybrid gained two in superflex and lost five in one-QB. Redux also left the fewest discounted points on the table in both formats. Even on the two complete five-year windows, the unweighted simulator lagged by 8.5 percentage points.

These are same-position, similar-depth offers with a fixed supporting roster. The winner is the side that would have added more best-lineup points. The result says little about a veteran for picks, price, or trade acceptance. Forecast dates share players and seasons, so treating all 1,152 choices as independent would overstate precision.

**The hybrid has a narrower use worth testing.** In reconstructed leagues, it correctly ranked 62.1% of team pairs on winning at least once in five years, versus 60.2% for summed Redux lineup scores and 57.0% for unweighted career paths. Its five-year Brier score improved from 0.2068 for unweighted paths to 0.1947. Redux has no directly comparable team probability here. The two complete windows share four years. In superflex the ordering advantage over Redux was 3.4 percentage points at the first cutoff and less than 0.1 at the second.

The case for annual title predictions is weaker. Across reconstructed leagues the hybrid ranked 60.3% of team pairs correctly against 61.1% for Redux. On the four real league-seasons, annual title Brier scores averaged 0.0770 for the hybrid and 0.0803 for paths, versus 0.0764 for equal odds. The hybrid underpredicted actual MaxPF by 369 points per team, compared with 40 in fixed-roster replays. The real rosters omit unscored players from projections while the final standings count their points. Avoid using this comparison to adjust the live projections.

**Next check.** Keep the annual dashboard and standalone first-season model. At the transition, measure the change from swapping the weekly scoring engine alone, then add career attrition and rookie production separately on the same rosters. Keep picks fixed until the transition is understood. Test a new held-out season before publishing trade deltas or five-year odds.

## Which side of a swap produced more lineup points?

| Sample | Decisions | Redux | Paths | Hybrid |
| --- | ---: | ---: | ---: | ---: |
| Superflex | 576 | 67.0% | 60.8% | 67.4% |
| One QB | 576 | 66.7% | 60.1% | 65.8% |
| Both | 1152 | 66.8% | 60.4% | 66.6% |
| Full five seasons | 384 | 69.9% | 61.5% | 68.5% |
| Shorter windows | 768 | 65.3% | 59.9% | 65.6% |

## How expensive were the misses?

| Measure | Redux | Paths | Hybrid |
| --- | ---: | ---: | ---: |
| Superflex · weighted accuracy | 73.9% | 66.3% | 74.4% |
| One QB · weighted accuracy | 73.3% | 66.6% | 72.3% |
| Both · weighted accuracy | 73.6% | 66.4% | 73.3% |
| Superflex · points missed per offer | 39.7 | 51.1 | 40.1 |
| One QB · points missed per offer | 29.5 | 39.4 | 31.2 |
| Both · points missed per offer | 34.6 | 45.2 | 35.6 |

## Player and team ordering

| Correctly ordered pairs | Redux | Paths | Hybrid |
| --- | ---: | ---: | ---: |
| Superflex · returning players | 69.7% | 67.3% | 69.2% |
| Superflex · team MaxPF | 60.6% | 59.2% | 61.9% |
| Superflex · playoff qualification | 61.9% | 59.6% | 62.4% |
| Superflex · annual champion | 61.6% | 58.9% | 62.2% |
| Superflex · at least one title in five years | 61.9% | 58.5% | 63.7% |
| One QB · returning players | 67.9% | 65.0% | 67.4% |
| One QB · team MaxPF | 59.1% | 58.9% | 59.5% |
| One QB · playoff qualification | 60.0% | 57.8% | 59.3% |
| One QB · annual champion | 60.5% | 57.0% | 58.4% |
| One QB · at least one title in five years | 58.4% | 55.4% | 60.6% |

## Probability errors in simulated leagues

| Brier score, lower is better | Uniform | Paths | Hybrid |
| --- | ---: | ---: | ---: |
| Superflex · playoffs | 0.25000 | 0.24205 | 0.23383 |
| Superflex · annual title | 0.07639 | 0.07595 | 0.07492 |
| Superflex · any title in five years | 0.21279 | 0.20320 | 0.18834 |
| One QB · playoffs | 0.25000 | 0.24486 | 0.24473 |
| One QB · annual title | 0.07639 | 0.07638 | 0.07619 |
| One QB · any title in five years | 0.21386 | 0.21040 | 0.20098 |

## Where did the actual champion rank?

| League and season | Returning players scored | Redux | Paths | Hybrid |
| --- | ---: | ---: | ---: | ---: |
| Superflex 2025 | 225 | 5 | 9 | 7 |
| One QB 2023 | 205 | 11 | 7 | 8 |
| One QB 2024 | 219 | 7 | 4 | 6 |
| One QB 2025 | 214 | 2 | 4 | 1 |

Read accuracy as the share of decisions correct, with half credit on predicted ties. Each starting date and format has 96 offers with nonzero realized differences. Weighted accuracy gives each choice weight equal to the absolute points difference within that date and format. Points missed counts the opportunity cost of a wrong choice, averaged over all offers including correct calls. Longer windows have more points at stake.

For team and player results each date and format has equal weight. Ranks exclude pairs with equal outcomes. For the five-year test only the two complete windows qualify. The simulation uses the same schedules for both predictions and the replay. The probability results are conditional on that setup. The uniform benchmark assumes each team is equally likely to win each year with independent seasons.

[Per-date results](window_metrics.json) preserve all aggregate records from [roster and player checks](https://github.com/colinpating/MaxPF/actions/runs/49374307226) and [paired swap checks](https://github.com/colinpating/MaxPF/actions/runs/49374675706). Array order is Redux, Paths, Hybrid for ranks, player errors and swaps. For Brier scores it is uniform, Paths, Hybrid. Bias is predicted minus observed regular-season MaxPF for Paths and Hybrid. The year is the forecast cutoff except for actual leagues, where it is the outcome season.

## How to read this test

The question is whether the more complex model helps choose between two rostered players and identify stronger teams. Keep future draft classes, picks, trades, cuts and offseason acquisitions out of all three projections. Start with the observed season in place of the simulator's first simulated season. This tests the disputed transition to historical player careers. It does not validate a multi-year draft strategy, a price for a future first or the specific A.J. Brown example.

- **Redux** uses the existing Marcel, boosted and quarterback components, the recalibration by age and draft round and the upper-tail adjustment. The roster calculation uses the dashboard's positional slots, preference for a second starting QB in superflex and the best four reserves at quarter weight. The ranks have meaning without treating the scores as probabilities.
- **Paths** draws complete five-year careers uniformly from the ten closest historical candidates at the same position. The match uses form, games played, and age for veterans or draft capital for rookies. The input is the historical Week 17 estimate, with a shared level estimate for all three methods. An anchor from 2012 or later is eligible only when all five following years had ended by the forecast date. Exclude the subject's own history. At the earliest date, only 2012–14 anchors qualify.
- **Hybrid** draws from those same ten candidates with new probabilities. Fit the weights to approximate each player's five Redux annual estimates in title contribution units. Use the league's points-above-replacement conversion on donor seasons, with a squared penalty of one on deviation from uniform weights. Keep whole paths intact. A player can still have a year out and return. If none of the candidates has a plausible breakout, weighting alone cannot create one.

Both simulation variants share uniforms, weekly noise, schedules and starting information. The replay functions are in [window_eval.py](window_eval.py) and [window_trades.py](window_trades.py). The hybrid is a historical research implementation. It is not enabled in the live site or the 2027–31 runner.

## Timing and samples

Forecast after Week 17 of each season from 2019 through 2024. The subsequent observed period ends in 2025 or after five seasons, whichever is earlier. For the first two forecasts this gives 2020–24 and 2021–25, with four seasons shared. The remaining forecasts have four, three, two and one years of outcomes. Use a yearly discount factor of 1/1.08 for player value and lineup points. Count championships without discounting.

[window_inputs.py](window_inputs.py) refits each horizon with labels ending by that cutoff, including the stacked learner. Ten boosted seeds for the test projections. Refit Redux's calibration with out-of-player-fold predictions and only completed five-season labels. The first calibration period is small. Cap age at 45 for the final calibration band so a September age just above the table's limit stays in that band. Position comes from the latest recorded position at the cutoff. Select active players with four or more appearances across the two most recent years and valid age and level. Exclude newcomers without enough NFL evidence. Current hyperparameters, scoring thresholds, reprocessed NFL data and the historical title-contribution yardstick reflect prior model development. This is retrospective evidence with dated fits.

### Three questions

1. **Player ordering.** For each date choose the most productive returning players by position using current level. Score pairs against the realized discounted contributions in the existing MaxPF replay files, with half credit for tied predictions and no credit at stake on equal outcomes. The same target family was used in developing Redux.
2. **Lineup decisions.** For each of eight 12-team roster draws per date and format, give each manager one hypothetical offer. Exchange the team's top or second option at a position for the corresponding option on another team, chosen before observing results. Compare the sign of the predicted roster change with the realized change in discounted regular-season MaxPF from actual weekly stat lines. Redux predicts via its lineup score. For each simulation arm average the weekly best-lineup difference across 240 paired paths. Equal decisions and points-weighted decisions answer different questions. A tied prediction splits the credit and the cost of a miss. This measures depth and point production. A real manager’s willingness to trade and the effect on championship odds remain open questions.
3. **Team results.** At each date generate eight leagues by distributing one player per team per round of current positional form. Rosters have 3 QB in superflex or 2 QB in one-QB, plus 6 RB, 7 WR and 2 TE. Use 400 paths per roster per simulation arm. The realized fixed-roster replay uses observed NFL performances with 20 schedules, a six-team playoff and the MaxPF bracket. Each week's starters depend on prior weeks and availability. Both sides get a constant waiver option per core position. No K or DEF. Compare predicted team ordering, simulated playoff and title probability error, and the frequency of winning at least once over complete windows. For Brier scores lower is better. The comparison in the first probability column is the uniform league benchmark, never a conversion of Redux points to percentages.

The separate Sleeper check uses real Week 1 rosters and actual team outcomes from [the league archive](https://github.com/colinpating/MaxPF/tree/data-league) and [MaxPF replay](replay/README.md). Use 2,000 paths per arm. Only returning players with a forecast from the previous December and a matching identifier enter the estimate. The Week 1 membership is known at roster evaluation time, so it is not a December forecast of those rosters. Actual outcomes include in-year moves and players outside the scored group. Super Dynasty used a different TE bonus in 2025. These checks have too few champions to establish calibration.

## Reproduce

Use the MaxPF requirements plus LightGBM and scikit-learn, Python 3.12, NumPy 2.2.6 and pandas 2.2.3. Run from the research branch in a clean environment with a writable /tmp/nfl. The history directory must contain leagues.csv and weeks.csv.gz from the data-league branch. Replay source tree at test time was `6ba363a`. The tools download public NFL inputs, write intermediate data under /tmp/nfl and print aggregate METRIC records.

```sh
git worktree add --detach ../history origin/data-league
bash fit/window_backtest.sh sf ../history
bash fit/window_backtest.sh 1qb ../history
python -m pytest -q tests/test_window_eval.py tests/test_five_seasons.py
```

Use the optional third argument `swaps` or `rosters` to run just one part. The checks do not change any production projection or live site.
