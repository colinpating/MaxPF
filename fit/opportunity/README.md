# Do opportunity forecasts improve the December 17 veteran model?

December 18, 2026 · Local branch `codex/opportunity-components` · baseline `366438d`

**Keep the live model.** The small RB trade gain occurred in two of four years in both leagues, with greater underprediction. Adding components left WR scoring practically tied and hurt TE scoring. The component model alone lost on PAR per appearance in all three positions. Next investigate how much of an RB's workload survives into the next season. No live output, scheduled scoring, simulator or lock changed.

[Year-by-year errors and signed bias](results.md) · [Selection plan and scoring correction](design.md)

## What changed

The earlier [snap, expected-point, usage, tree and PPG-first tests](../ktc/README.md) either supplied inputs to a final prediction or projected points per game from the existing inputs before applying a residual spread. Here each quantity has its own future label, sample weights, fitted persistence and shrinkage. All components are trained directly for each lead in a pooled horizon regression with horizon features. The experiment measures the joint package. It does not identify the separate marginal effect of a new stat.

1. [Build](build.py) reconstructs opportunity profiles through Week 14, Weeks 9–14 and the complete counted season. Only the first two windows enter the current year. Up to two earlier full seasons supply history.
2. [Component fits](components.py) predict team dropbacks (attempts plus sacks) and team rushes per player appearance, participation on passing plays, targets per proxy route, carry share, catches and yards per target, rushing yards per carry, and receiving and rushing TDs per opportunity. Examples count in proportion to exposure, games for team volume, team chances for shares, proxy routes for earning, targets or carries for efficiency. Divide by the number of forecasts of that player-outcome. Each position learns from its own players, with dates restricted to finished outcomes before the base. When measuring persistence, a future team change is part of the outcome. No future team assignment enters a prediction.
3. Multiply team dropbacks by participation and earning to get targets, and rushes by carry share to get carries. Multiply each by its predicted yields and scoring weights. [Calibration](model.py) uses earlier walk-forward predictions to learn expected positive PAR per game directly, including the chance of clearing replacement. It starts from a smooth positive part of projected scoring minus the league bar and fits a weighted residual correction. This handles the difference between expected excess and excess of the mean. C uses components with no live rate. A can either adjust live residuals or combine the two rates. Each has independent tuning. Both use the exact live probability of playing times conditional games. No QB changes.
4. [Live](live.py) requires agreement with one_method.project for every lead and the 2024 discount with one_method.discounts. The historical title conversion and low-value function are identical across arms within each base. The scoring change enters only through PAR per game. Apply each year's fixed discount function to its new annual value before time discounting.

### Data and limitations

Public [nflverse releases](https://github.com/nflverse/nflverse-data/releases) supply player IDs, draft and age, weekly stats and play-by-play. See [nflverse update schedule](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html). This is a reconstruction of information from games already played using today's corrected files. Historical raw file vintages are unavailable. No PFF features, private data, market values or expert inputs enter any fit.

- 7,792 RB/WR/TE player-seasons from 2010–25, 7,581 represented by Week 14. The model keeps the live minimum of four games across the current partial season and prior season, including players with no current appearance. Live weekly history extends to 2008. The 2008 file has only 14 recorded targets for 9,242 catches across these positions, so component histories start later. Player targets plus carries and matched plays agree in aggregate within 0.2% each model season. Teams are joined by actual game, including changes of team.
- Team target, air-yard and carry shares, TD opportunities inside the five and the 20 split by rush/target, catch rate, YAC, yards per target and proxy route, and expected versus realized points and TDs are included. Player shares condition on the team's plays in his appearance weeks. QB kneels are excluded from play-based rush chances near the goal line. Overall rush volume uses official carries.
- PFR offensive snap share via nflverse from 2013 times weekly team dropbacks, floored at targets, estimates pass participation. Blocking counts too. Missing weeks have no route exposure. The 2012 snap file here is empty. Prior years can inform other components. [FTN participation via nflverse](https://nflreadr.nflverse.com/reference/load_participation.html) arrives after the postseason from 2023, so it cannot supply current Week 14 routes. [NFL Next Gen Stats via nflverse](https://nflreadr.nflverse.com/reference/load_nextgen_stats.html) rushing yards over expected appear on qualifying weeks from 2018. Exclude the season aggregate and only use that feature at bases from 2020. Missing attempts provide no RYOE evidence.
- Expected half-PPR scoring per chance comes from historical play cells by rush/target, field zone and either down/short distance or air depth/end-zone status. Start with 2009, estimate catches, yards and TDs from earlier seasons, shrink each cell by 20 chances toward its zone. Exclude two-point tries. Use this dated estimate instead of an externally trained expected-point history whose fit vintage was uncertain. Miscellaneous scoring, turnovers and the weekly zero floor remain in actual points.

### Selection and confirmation

[Design](design.md) committed at 8c7cc76. Selection targets ended in 2020 on 2016–19 bases. Rolling forecasts start in 2014. A base t only trains on seasons ending before t, including in calibration. Both challengers use the same players, games treatment, scoring and replacement levels as live. No simulation draws. Each metric uses the same paired resamples for all three forecasts.

- Try current-year weight 1 and previous-year decays .05, .20, .55, .90 squared for two years back, component ridge penalties .015, .08, .35, 1.5, 6, specialized and broad feature sets, plus a version averaging the five best earlier fits per component. The per-game calibration grid covers five smoothness levels, two feature sets, six penalties and five mixture shares plus direct correction. The wide grid of 17,220 combinations per position raises development overfit risk.
- Score relative squared error on next-season PAR per appearance (50%), season PAR (25%) and discounted trade value (25%), then average the two formats. In confirmation, relative to live 1.000, C and A respectively scored 1.033 and 0.998 RB, 1.056 and 1.003 WR, 1.100 and 1.173 TE. The original three positions' A weights on components were 25%, 25% and 50%. The initial run misapplied TE premium to other positions in the challengers. Discarded it and repeated the identical early grid with the scoring correction at 1de3763. Only one calibration penalty changed. This correction was made after observing first-run outcomes.
- Live decay was previously estimated across these seasons. A sensitivity refits decay on earlier outcomes from 2018 and uses 0.5 before then. Repeating development under that assumption keeps both RB and WR choices and raises TE A to 90% with a different component fit. Conclusions hold. Common historical replacement levels, design choices and data revisions remain retrospective.
- Confirm 2,105 forecasts per league, of which 1,467 have actual games. PAR/g RMSE and bias are game weighted, using positive season points above replacement divided by appearances. Season PAR includes zero-game outcomes. The title target is 100 times replay d_title, absent outcomes zero. SF TE receptions pay 1.25 in year one and 1.00 later in forecasts, using the existing historical SF title labels. All others score half PPR. Discount by 1/1.08 per year. As of Week 14 of 2026, the last complete target is 2025. Thus 2021–24 have 4/3/2/1 observed years. No completed 2025-base test. The separate complete five-year 2016–20 table overlaps development and is descriptive.
- The referenced 648-forecast lineup rows, filter and scoring code were unavailable. The private annual lineup replays are also absent. Total season PAR is a proxy. It cannot reproduce the original 6.9 residual with both factors known, since realized games times realized PAR/g exactly equals season PAR. Among the 1,519 third-season-or-later forecasts, SF RMSE was 21.02 → 21.76 C or 21.05 A, and 1QB 18.38 → 19.07 or 18.42. These figures are on a different sample and target from the quoted 45.5.
- [Evaluation](evaluate.py) enumerates all paired base-year bootstrap draws and separately draws 5,000 whole careers with seed 216. Signed bias is forecast minus actual. Shared outcome years and repeated careers limit inference. These are pointwise ranges. For RB trade points, A minus live was −0.0135 SF and −0.0289 1QB, with year-based 95% ranges [−0.052,+0.031] and [−0.073,+0.021]. The player ranges also include zero. Among established RBs, A went 4.138 → 4.144 SF and 4.415 → 4.411 1QB.

## Where the component forecasts miss

[Error accounting](attribution.py) uses only confirmation observations with games. For the standalone model, replace the forecast factors with realized ones, averaging their contributions across substitution orders within each scoring product. Retain the predicted yield at zero opportunities. Allocate the change through the positive-part function with a common slope between actual and projected scoring. Keep the learned PAR correction and miscellaneous points separate. Project each signed contribution onto the total PAR/g miss with game weights and divide by total squared error. This adds up exactly. Negative shares indicate cancellation. The shares describe this model's error, not the recoverable gain from additional inputs.

| Position | Team volume | Pass participation | Target earning | Carry share | Efficiency | TD | Other | Calibration |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RB SF | 3.9% | 16.6% | −0.9% | 43.3% | 15.8% | 23.0% | −0.4% | −1.4% |
| RB 1QB | 4.1% | 16.5% | −0.9% | 42.5% | 16.5% | 23.6% | −0.4% | −1.9% |
| WR SF | 1.8% | 10.2% | 36.2% | 0.4% | 22.0% | 20.9% | 0.0% | 8.6% |
| WR 1QB | 1.9% | 7.8% | 37.6% | 0.4% | 23.2% | 20.9% | −0.1% | 8.5% |
| TE SF | 4.9% | 35.5% | 41.8% | 0.7% | 16.3% | 4.8% | −0.3% | −3.8% |
| TE 1QB | 5.1% | 32.4% | 31.3% | 2.2% | 17.9% | 14.8% | 0.0% | −3.7% |

## External check

These are separate benchmark cohorts. The [comparison](expert.py) matches by position, season and normalized name, with three verified aliases and unique IDs across seasons. It uses no outside projections during fitting or selection. The preseason forecasters had most of an extra offseason and could exclude players who lost jobs. Especially in the top-ten sample, the benchmark itself selects the cohort.

- [FF Today](https://www.fftoday.com/about/) public [regular-season projection tables](https://www.fftoday.com/rankings/playerproj.php?Season=2023&PosID=20) dated September 5, 2022, September 7, 2023, September 2, 2024 and August 31, 2025. 994 matches from 1,187 listed player-seasons. In SF / 1QB, next-season PAR RMSE was live 30.40 / 26.67, C 31.33 / 27.39, A 30.83 / 26.89, expert 29.03 / 25.73. The expert won four SF and two 1QB years. Bias −4.84 / −4.68 versus live −1.27 / −0.89. Improvement was greatest in 2025. Career-based intervals include zero.
- [FantasyPros draft consensus](https://www.fantasypros.com/nfl/projections/rb.php?week=draft&year=2024), public top ten by position only. Use September 8, 2022, September 4, 2024 and September 3, 2025. The 2023 archive reports February 12, 2024, so exclude it. Three incoming rookies have no eligible forecast. On 87 matches, live 62.50 / 56.62, C 65.36 / 58.94, A 63.87 / 57.39, consensus 53.82 / 48.48. Consensus won all three seasons in aggregate, led by RBs, but lost to live on WRs in the pooled sample. Bias +1.87 / −3.78 against live −24.58 / −23.57. The year-based intervals for the difference were [−14.76,−3.48] / [−14.38,−2.55].
- Both sources give totals without forecast games. Convert rushing and receiving stats to league points, subtract two per projected lost fumble where provided by FantasyPros. FF Today omits fumbles and TE rushing. Neither table supports every miscellaneous play or weekly floor. Divide by 17, subtract the same position bar, floor at zero and multiply by 16 counted games. As a sensitivity multiply instead by each player's live expected appearances. This can count absences twice if they are already in the published totals. FF Today moves to 30.51 / 27.03, FantasyPros to 58.57 / 53.40. Neither is a matched-information estimate of achievable gains at Week 14.
- Private research only. No third-party projections or raw pages are included. Respect each site's terms, including [FantasyPros personal-use restrictions](https://www.fantasypros.com/about/legal/).

## Later rounds

- **2. Job and workload persistence.** Local nflverse schedules give QB starts. Weekly rosters, carries and snaps provide RB competition and outcomes. Future starters are labels only. Compare against the prior [starter model](../ktc/qbstart.py).
- **4. Updating prospects.** Reconstruct draft-time priors from complete prior classes in the private model and join to weekly outcomes via GSIS ID. Historical pre-draft board snapshots are incomplete.
- **5. Contracts and depth.** [OTC via nflverse](https://nflreadr.nflverse.com/reference/load_contracts.html) is local with gaps in older contracts and revisions. [Depth charts](https://nflreadr.nflverse.com/reference/load_depth_charts.html) are public, weekly through 2024 and timestamped from 2025. Audit as-of joins first.
- **6. Distributions.** Local weekly results, rosters and historical forecast residuals support joint scoring and absence paths. Retain nonappearances and whole careers. Tail events are sparse.

## Reproduce

Use the repository root, Python 3.13 and the fit dependencies including pyarrow. Set RAW to a directory populated by fit/download.py starting in 2008 with weekly player stats through 2026 Week 14, players and snap counts. Use a disposable OUT. The extra public downloads are 2009–25 play-by-play and ngs_rushing.parquet from nflverse. ROWS is the unmodified MaxPF fit input directory with rows_w12.parquet and rows_w15.parquet. To rebuild those files use the historical data with the existing check_age_form command below.

```sh
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export RAW=/tmp/nfl/raw OUT=/tmp/opp-rebuild
export ROWS="$OUT/rows"
mkdir -p "$OUT"
python fit/check_age_form.py "$ROWS" "$RAW"
cd fit/opportunity
python build.py
python live.py
python live.py --rolling
python components.py
python model.py
python model.py --dated
python components.py --confirm
python model.py --confirm
python evaluate.py
python attribution.py
cd ../..
python -m pytest -q tests fit/opportunity
python -I tests/test_lineup.py
```

The feature tables, two selections, main and sensitivity reports, horizon results and error accounting matched byte for byte on a second run in a fresh folder with the same raw and MaxPF inputs. 57 tests and the standalone lineup check passed.

For the optional benchmark, use individually permitted local copies. Under OUT, name each FF Today page `fft_YEAR_POS_PAGE` using the Season and PosID parameters at `https://www.fftoday.com/rankings/playerproj.php`. Positions 20/30/40 are RB/WR/TE. Use default descending fantasy points and zero-based cur_page through the last page. For FantasyPros, save the public draft report HTML at `https://www.fantasypros.com/nfl/projections/POS.php?week=draft&year=YEAR` as the lowercase position and two-digit year, such as rb24. Only the nine dated pages listed above enter the benchmark. Run `python fit/opportunity/expert.py` and `python fit/opportunity/tables.py` to regenerate the benchmark and tables. All forecast and raw input files stay outside git.
