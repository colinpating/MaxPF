# What an August refresh buys KTC Redux

December 18, 2026. Local study on `codex/role-retention` from `023c1a0`. [Plan](design.md) · [Pooled estimates, uncertainty and checks](results.md) · [Annual scores and bias](annual.md)

**Keep production unchanged.** Validate an update with completed season results first. Save dated offseason snapshots and run the role models alongside it. The recent Week 14 RB result merits a prospective check. There is little support for a December QB change. This study covers the veteran formula including eligible young NFL players. Pick values, prospect overrides, lineup simulation, the December 17 lock and January 6 scoring are untouched.

## What moved

Each cell below is RMSE in trade value points (forecast minus actual bias). Compare within a row. The last two columns change more than just the games forecast.

| Bases and format | Week 14 | Week 14 with roles | Completed season | With August team and draft | With August roles |
|---|---|---|---|---|---|
| 2016–20 SF | 4.609 (−.011) | 4.611 (−.020) | 4.592 (−.035) | 4.580 (−.063) | 4.581 (−.067) |
| 2016–20 1QB | 4.239 (+.178) | 4.239 (+.170) | 4.247 (+.159) | 4.256 (+.134) | 4.257 (+.131) |
| 2021–24 SF | 3.114 (+.003) | 3.103 (+.002) | 3.065 (+.040) | 3.061 (+.037) | 3.057 (+.035) |
| 2021–24 1QB | 2.998 (+.073) | 2.976 (+.073) | 2.965 (+.108) | 2.966 (+.108) | 2.957 (+.107) |

The full refresh beats December in all four recent bases. The RMSE gains are 1.85% SF and 1.36% 1QB. Paired year ranges for the changes exclude zero. The player range reaches +.004 in 1QB. Bias gets worse. In the earlier five bases the update wins four in SF and one in 1QB. Truncating the earlier panel at the 2021 outcome gives 3.436 → 3.427 SF and 3.279 → 3.312 1QB.

- **Timing.** The completed-season refit accounts for 85% / 79% of recent RMSE improvement in this sequence. The remaining gain from context and roles combined is .009 / .008. Both year and player ranges for that increment cross zero in both leagues. Isolating role at fixed context penalty gives .002 / .008 recent improvement and about zero earlier. The recent 1QB increment over context alone does clear both ranges.
- **Games versus level.** Switch games and PAR per appearance in both orders through the entire value mapping. The average contribution of games is 29% / 21% of the recent MSE reduction. For next-season PAR the split is 35% / 31% games. Most of the observed improvement comes through the per-appearance forecast. The timing and factor breakdowns answer different questions and cannot be added.
- **Availability.** On the same 1,095 early and 909 recent RB/QB rows the games RMSE goes 4.601 → 4.589 → 4.509 early and 4.698 → 4.643 → 4.426 late for December, December roles and August roles. The August model improves games for both positions in both eras. The Week 14 model helps recent RB trade forecasts in all four bases (4.215 → 4.180 SF and 4.605 → 4.550 1QB), with no clear improvement earlier. It slightly hurts recent QB games and trade error. Among 121 recent QBs with at least half the Week 14 schedule started, games go 4.394 → 4.404 → 3.899. This subgroup check was added after scoring.
- **Opportunity.** On WR/RB/TE the early trade comparison live → added → single xFP input is 4.368 → 4.403 → 4.385 SF and 4.327 → 4.440 → 4.346 1QB. Recently it is 3.034 → 3.063 → 3.019 and 3.105 → 3.125 → 3.086. xFP wins all four recent bases with gains concentrated at RB and TE. Early RB chooses essentially zero adjustment and early added RB loses every year. WR changes little. The recent small xFP gain is worth tracking but fails the two-era check.

## Replay definitions

- Fix Week 14 eligibility for training and evaluation. At least four appearances in the partial current and prior season combined, including inactive players. Keep 2,920 early and 2,387 late forecasts per league. Keep the same outcomes, scoring, replacement levels, historical trade conversion and low-value adjustment across arms. Each earlier outcome for a player and position has unit combined training weight. Both leagues share games projections for RB, QB and WR. The TE premium changes scoring inputs to the games fits as well as the per-game fits. No simulation or random differences between arms.
- `live` is the [original method](../ktc/one_method.py) reconstructed and checked against `project` by [live.py](../opportunity/live.py). The December forecast for base t only uses outcomes before t. `season_end` uses the same equations, final counted-season inputs with the production full-season history weight and labels through t. This is the unmodified August rerun. `news` adds a learned team and draft adjustment because the production equations have no direct input for either. The expert table calls these Dec, End and Aug. All forecast seasons begin at t+1.
- Trade points sum observed years only with 1/1.08 annual discount and title-odds replay targets multiplied by 100. Early bases have five years. Recent bases have 4/3/2/1 through 2025. `short` uses only outcomes through 2021 for the earlier panel to avoid overlapping outcomes with the later panel. No imputation of future results. `PAR` is first-season positive total above replacement including absences. `rate` is PAR per appearance, weighted by realized games. SF TE catches pay 1.25 in year one and 1.00 thereafter. Other receptions pay .50. Games use counted stat weeks through Week 16 before 2021 and Week 17 since. These measures do not reproduce the earlier private lineup diagnostic.
- We keep the fixed live scoring rules for comparability. Production history decays were originally estimated across these seasons. [Dated sensitivity](dated.py) repeats selection and confirmation with historical MaxPF decay fits at both cutoffs, starting from 0.5 until three completed training seasons exist (2018 base for December and 2017 for August). With those weights the recent four-position refresh goes 3.131 → 3.061 SF and 3.013 → 2.962 1QB. Earlier 1QB still worsens. Use the last section of [results](results.md) for the corresponding as-of benchmark. Historical file revisions, scoring bars and prior design work remain retrospective.
- Neither era is a blind discovery sample. Selections use separate development labels ending by 2015 and 2020. Each successive forecast refits coefficients on completed outcomes. Paired 95% percentile ranges enumerate the base-year bootstrap and separately draw 5,000 whole-player samples with seed 216. These are pointwise checks. Four or five bases, overlapping horizons, previous work on the same years and repeated careers limit inference.

## What was fitted

[Added](early.py) repeats the [first study](../opportunity/README.md) for the new earlier split. Only the 2014 forecast of 2015 is common to the early component models. Calibrate out of fold by player within that development panel. Use the 41 component options and 360 added links per option, ranking the mean of the two leagues' relative squared losses, weighted two parts first-season rate to one part first-season PAR. This is a noisy selection. Retain the first study's locked late selection and its trade-inclusive objective. Score each using rolling calibration from completed previous forecasts.

[Light](light.py) adds just one gap to the two per-appearance fits. Subtract realized production from dated expected TD points or expected TDs, yards and catches valued in the league. Use earlier play-by-play cells by opportunity type, field zone and depth or down and distance, as in the [feature builder](../opportunity/build.py). Divide the weighted sum by weighted games plus four. Choose decay 0/.4/.8 for up to three seasons and five input scales .01 to 2 for shrinkage. This directly tests regression to expected performance conditional on the live scoring history. It replaces neither the level nor games. Use the same 2-to-1 rate and PAR objective for both splits. For light and role selection, development bases are 2013–14 or 2016–19.

[Role](roles.py) predicts a continuous season's work. For QB, count starts from the schedule linked to weekly appearances. For RB, sum each week's share of team carries. Divide both by 15 or 16 scheduled appearances, assigning zero work in missed games. This accounts for both retaining the job and being available, unlike predicting a binary starter flag. The December carry-forward comparator uses 13 team games as the Week 14 convention. The workload table compares these shares directly. Live has no explicit workload forecast.

- Use position-specific ridge fits with current, previous and recent roles, involvement, prior availability, last appearance, dated reserve/release status, age, draft capital and teammates' workload. In August also use the verified move indicator, same-position draft investment and changes to competition. Forecast a whole next-season role. Five player-block folds produce training predictions inside each forecast's historical window. The test forecast uses the entire earlier window. Never use actual next roles as regressors.
- Include predicted role, square and change from the latest workload in the play, conditional games, hit and excess fits, attenuated by horizon. Select among three role penalties and four input scales by equal-weight relative games and season PAR MSE across leagues. Fit team/draft-only controls separately. `matched` or `matched_news` uses the role model's direct context scale. `week_only` swaps games into December. `role_games_only` swaps August role games into the completed-season model. `week_role` and `role` update all four fits at the respective cutoff. For the all-position comparison `week_update` leaves WR/TE alone and `update` uses August news on WR/TE and August role on RB/QB. `aug_games` and `aug_rate` change one factor of December to the refresh forecast across all positions.

## August coverage and expert selection

Use August 31 of the next calendar year. The [context builder](moves.py) reads [nflverse draft picks](https://nflreadr.nflverse.com/reference/load_draft_picks.html), [trades](https://nflreadr.nflverse.com/reference/load_trades.html) dated January through August without pick transactions, and eight [NFL free-agent trackers](sources.txt) for 2018–25. Require unique normalized player names within position and year for the latter. The [2025 depth chart](https://nflreadr.nflverse.com/reference/load_depth_charts.html) supplies only team from the last snapshot on August 31. Earlier regular Week 1 charts are too late. Where no change is verified, use the last observed team. Team and position determine highest draft capital and indicators for a top-ten or first-32 selection. Roster competitors are the same eligible universe.

No reliable August injury or suspension history was available in these [nflverse files](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html). The earliest dated injury reports in 2017–24 are in September. The 2025 file starts in regular Week 1 without a modification date. Use only previous counted-week roster status. The August simulation misses moves and camp information. In a separate post-scoring check against unambiguous Week 1 roster entries for 2022–25, 393 of 682 changed teams were correctly identified and 393 of 412 flagged moves had the right destination. The earlier 2017 forecast has trades only. These later checks supply no model inputs.

[Benchmark](benchmark.py) uses only the [previously documented private-use public tables](../opportunity/README.md) and keeps all expert forecasts outside git. No expert information feeds selection or forecasts.

- [FF Today](https://www.fftoday.com/rankings/playerproj.php) covers 2022–25, updated September 5, September 7, September 2 and August 31 respectively. Of 1,187 published RB, WR and TE rows, 994 match. The August context model scores 29.94 / 26.32 against 29.03 / 25.73. The career ranges for both differences include zero. Ranking by prior PAR first gives 119 of 120 matches and 51.73 / 45.18 → 49.30 / 44.57.
- [FantasyPros draft consensus](https://www.fantasypros.com/nfl/projections/rb.php?week=draft&year=2024) reports September 8, 2022, September 4, 2024 and September 3, 2025. The 2023 vintage is post-season. Each of the nine eligible public tables contains ten rows ordered by its own projected fantasy points descending. Three new rookies have no forecast. That selection favors consensus. Its 87 matches give 61.85 / 56.02 → 53.82 / 48.48.
- Independently rank the eligible universe per year, position and league by realized prior counted-season PAR and take ten before joining. No replenishment for missing expert forecasts. Only 62 / 61 of 90 overlap FantasyPros. The apparent lead drops to 55.35 / 48.25 → 53.92 / 48.40. Both paired ranges include zero. The missing projections prevent an unbiased full-cohort comparison. Week 14 live rank is a second check. The expert dates still confer up to eight extra days of information.

**The games split is unidentified.** Neither archive supplies projected games. For comparability with the original benchmark, convert published scoring totals to points per game using 17, subtract replacement, floor at zero, and multiply by 16. FF Today omits lost fumbles and TE rushing. FantasyPros supplies lost fumbles. Neither supports the weekly floor exactly. At shared December appearances FF Today scores 30.51 / 27.03, losing its edge. FantasyPros still scores 58.57 / 53.40 on its own list. This convention can double count absences already embedded in totals.

Under that convention allocate MSE saved by averaging both orders of switching games and rate. Against December, games account for 35% / 55% of FF Today's edge and 64% / 68% of FantasyPros'. Against August with team and draft inputs, the shares are 34% / 67% and 59% / 66%. At 15 assumed games with the same prorated fantasy points, the December shares fall to 9% / 17% and 46% / 47%. The numbers depend on assumptions about latent rates and absences. Across observed games, both experts lose to August for players with 12 or fewer appearances. Players with 16 or more account for more than the net gain. This outcome-based grouping cannot identify advance injury knowledge.

## Reproduction

Use the [opportunity instructions](../opportunity/README.md#reproduce) through `python model.py --confirm` including the rolling and dated variants. Use a clean production panel, never a scratch panel overwritten by another decay experiment. A mismatch was detected before final scoring. The baseline guard now checks production inputs and the entire selection and confirmation were repeated. Preserve RAW, OUT, ROWS and the thread and seed settings. Include schedules and weekly rosters through 2025 in RAW. Install Beautiful Soup 4 in the research environment. Use the earlier archive naming convention for permitted private copies outside git. Skip the benchmark and combined report if those files are unavailable.

From this directory run the following with two new scratch directories. Selection writes scratch JSON. Confirmation checks against committed choices. The historical directory name selects the corresponding frozen settings.

```sh
export ARCHIVE=/path/to/private/benchmark/files
export PYTHONPATH=../opportunity
export ROLES=/tmp/maxpf-retention DATED=/tmp/maxpf-retention-dated
mkdir -p "$ROLES" "$DATED"
python moves.py
python dated.py
for stage in data early light roles; do python "$stage.py" || exit 1; done
for stage in early light roles score benchmark; do python "$stage.py" --confirm || exit 1; done
python audit.py
(
  ln -s "$ROLES/moves.parquet" "$ROLES/draft.parquet" "$DATED"
  export OUT="$OUT/historical" ROLES="$DATED"
  for stage in data early light roles; do python "$stage.py" || exit 1; done
  for stage in early light roles score benchmark; do python "$stage.py" --confirm || exit 1; done
)
python report.py
```

Run `python -m pytest -q tests fit/opportunity fit/retention` and `python -I tests/test_lineup.py` from the repo root. Only aggregate scores, method code and selected settings belong in git. No raw data or copies of the expert projections are included.
