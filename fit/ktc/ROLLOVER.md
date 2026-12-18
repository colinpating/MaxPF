# Season rollover review

Local merge of master `74e46f5` into [draft #27](https://github.com/colinpating/MaxPF/pull/27). Keep the current build live through the January 6 scoring. Wait for Colin’s approval before release.

The December 18 merge includes #31 and keeps the annual values from #28 for both trades and the rookie draft. The first board uses the forecast year's own files. Recent players use the annual forecast at the correct career year, then historical shares after year five. Both formats reject forecasts whose annual values disagree with the total. [The opener test](../../tests/test_rollover.py) verifies synthetic 2026 and 2027 players use career years three and two in 2028. Draft #17 in the hub includes #19. No live page or scoring input changed.

## Two separate events

Both the MaxPF username lookup and Redux use [the nflverse regular-season schedule](../../maxpf/schedule.py). The date on a page is its actual build date in Phoenix. It does not determine the forecast year.

| NFL data available | Fantasy input cut | Last outcome in the fit | Seasons priced | Drafts | Recent classes |
| --- | --- | --- | --- | --- | --- |
| December 18 snapshot | 2026 Week 14 | 2025 | 2027–31 | 2027, 2028 | 2025, 2026 |
| January 4, 2027 after Week 17 | 2026 Week 17 | 2025 | 2027–31 | 2027, 2028 | 2025, 2026 |
| January 10, 2027 after all Week 18 results | 2026 Week 17 | 2026 | 2027–31 | 2027, 2028 | 2025, 2026 |
| September 2027 after half of Week 1 is final | 2027 Week 1 | 2026 | 2028–32 | 2028, 2029 | 2026, 2027 |

The January dates are the last scheduled game days in the December 18 feed. The first possible Wednesday run after completion is January 13. A postponement or late feed can delay it. The schedule must have both scores for every game, the expected number of unique regular games and a complete final week. The 2022 schedule omits the canceled Buffalo–Cincinnati game. If a future cancellation changes the expected count, check the source before admitting that season.

* [The cut](nflweek.py) takes the latest week at least half final. The fantasy finale is Week 16 through 2020 and Week 17 since 2021. The last NFL week signals completion. Its player lines never enter [the veteran model](one_method.py). A partial team box score feed stops publication.
* The first eight finals of Week 1 activate the next base. This retains the in-season threshold and avoids advancing on January 1, a new Sleeper league, a schedule release, preseason or a lone opener. An explicit league ID or configured season still selects that league. If MaxPF and Redux see different schedule snapshots, Redux rejects a mismatched season or draft window.
* The five seasons start at base + 1. Year j, starting at zero, has weight `1 / 1.08**j`. The second draft contributes zero in the first year and has four discounted seasons in the window. Its fifth is shown separately for the pick comparison. Each recent prospect starts at the right career year. The next-season tank join sums only years after the season being sold. An old second draft cannot supply a new first draft. Rerun the publisher after Redux catches up if stale prices prevented a tank simulation.
* Super Dynasty TE receptions count 1.00 in all seasons. The conversion uses the 1.00 replay and only seasons present in the replay files. The low-value adjustment also skips missing replays. Finished-season NFL outcomes can enter the veteran fit even before that year has a title replay. The retained comparison columns, prospect values and draft calibration keep their existing scoring.
* The prospect export must include drafted players from each of the two recent classes. If both files for the upcoming board are missing, Redux explicitly labels a historical slot estimate for each draft. A half-installed board stops the refresh. MaxPF separately reports when its next simulation has no rookie board. No new boards or post-draft data are created by a rollover.
* Before publishing, verify MaxPF ran for both leagues and the prospective years and class files are correct. The weekly job’s existing January 20 stop date is unchanged. A later restart requires the applicable rosters, boards and schedule. Between seasons automatic discovery uses the completed Sleeper league, whose roster may differ from a newly renewed league.

The December 17 **locked**, pre-low-value-adjustment predictions live in the originating chat with the January 6 scorer. That job must use its sealed input. Neither `current/` nor the `old_t*` columns are a copy of the lock. No scorer or schedule was changed. No fixture goes to the hub.

## Historical check

Run from the repository root with nflverse weekly data from 2008, player metadata and schedules.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RAW=/tmp/nfl/raw python fit/ktc/rollover_replay.py
```

[Replay code](rollover_replay.py) truncates the schedule at each base year and checks coverage against the player stats. It scores the [retention study](../retention/README.md) cohort using only subsequent title outcomes available through 2025. The recent bases therefore have four, three, two and one observed seasons respectively. Earlier bases have five. The unit is discounted veteran trade value points per forecast. Bias is prediction minus replay.

The first pair reproduces the research comparison with the original Week 14 eligibility, player metadata and conversion including low-value factors. The second pair reconstructs the page’s position, experience and pick from the dated weekly history for both cuts. For instance, a player's rookie year may precede his first recorded fantasy appearance. Those fields matched the actual baseline CSV for all 741 player rows in the current Week 14 and synthetic Week 16 builds. The second pair also allows the year-end pool to grow for fitting and refits the low-value adjustment. All four columns score the same Week 14 players. This measures the veteran calculation. It uses no new transaction or injury information and does not attempt to recreate historical Sleeper rosters.

| Base years | League | n | Study Week 14 | Matched refit | Page Week 14 | Page refit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2021–24 | SF | 2,387 | 3.04773 (-0.01867) | 3.00318 (+0.01815) | 3.04753 (-0.01988) | 3.00249 (+0.01316) |
| 2021–24 | 1QB | 2,387 | 2.99788 (+0.07293) | 2.96548 (+0.10772) | 2.99781 (+0.07213) | 2.96658 (+0.10401) |
| 2016–20 | SF | 2,920 | 4.56911 (+0.16679) | 4.54983 (+0.13910) | 4.56850 (+0.16402) | 4.54959 (+0.13671) |
| 2016–20 | 1QB | 2,920 | 4.23907 (+0.17849) | 4.24732 (+0.15898) | 4.23851 (+0.17623) | 4.24770 (+0.16147) |

| Base | SF study → matched | SF page → refit | 1QB study → matched | 1QB page → refit |
| --- | --- | --- | --- | --- |
| 2021 | 3.81619 → 3.75130 | 3.81596 → 3.75155 | 3.65567 → 3.61331 | 3.65556 → 3.61590 |
| 2022 | 3.20956 → 3.14258 | 3.20943 → 3.14168 | 3.13099 → 3.07819 | 3.13091 → 3.08073 |
| 2023 | 2.84195 → 2.81661 | 2.84159 → 2.81484 | 2.92325 → 2.90539 | 2.92321 → 2.90419 |
| 2024 | 1.97688 → 1.97666 | 1.97685 → 1.97601 | 1.99034 → 1.98504 | 1.99034 → 1.98453 |

Both recent formats improve in four of four bases. The 2024 margin is small. Recent SF bias crosses zero and 1QB overprediction increases. The earlier sample is mixed. These are overlapping windows, with no claim of independent annual trials or better MaxPF playoff odds.

## Reproduce the release checks

Use a separate scratch directory, MaxPF at this branch with its original `current/` files, the sibling prospect clone at `6570bea` and the December 16 hub snapshot from `4c65433`. Keep the nflverse snapshot fixed during comparisons. For December 18 the stats stopped at Week 14 and only one Week 15 game had a result. The experimental data after that point are synthetic. The [fixture maker](../../tests/make_rollover_fixture.py) repeats Week 12 lines by team with each week's actual schedule IDs and artificial final scores. The players, draft slots, simulations and KTC prices stay fixed. Only the fixture's last-scored marker advances. The run dates describe the files and build, not real future observations.

```bash
# From the repository root, with RAW pointing to the frozen Week 14 cache.
set -eu
work=$(mktemp -d)
latest=../vibe-projects-hub/maxpf/data/latest.json
prices=fit/ktc/current/ktc.csv
bash tests/compare_ktc_refresh.sh "$RAW" "$latest" "$prices"
for w in 15 16 17 18; do
  python tests/make_rollover_fixture.py "$RAW" "$latest" "$w" "$work/week$w"
  if [ "$w" -lt 18 ]; then
    bash tests/compare_ktc_refresh.sh "$work/week$w" "$latest" "$prices"
  fi
done
bash fit/ktc/refresh.sh --offline "$work/week18" "$work/week18/latest.json" "$prices" "$work/result"
node fit/ktc/page/test_window.cjs "$work/result/index.html"
python -m pytest tests
python -I tests/test_lineup.py
```

[The comparison](../../tests/compare_ktc_refresh.sh) extracts the scoring control `74e46f5` to temporary storage, relocates the old scripts' absolute paths and runs the original steps from prospect extraction through summary on the same inputs. The candidate uses the usual refresh pipeline with acquisition bypassed. Run on one Phoenix calendar day because the build date is part of the output. The check uses `cmp` on every file under `current/` plus both age tables. The SHA-256 covers the concatenated contents of the 10 files in filename order followed by the SF and 1QB age tables. Later dates or upstream data revisions will change these hashes.

| Frozen input | Files identical to master | Combined SHA-256 |
| --- | ---: | --- |
| Observed Week 14 | 12/12 | `e6a634aabcd9dbbd45cb8a0a1f62b221417d51353fdadf6062a19e6401260a84` |
| Simulated Week 15 | 12/12 | `8989018261cd622960fad034e150a921369d389c8673b83ff64898a43ed24bfb` |
| Simulated Week 16 | 12/12 | `331ab08991aff0f65bdd41b42f353b5110a1632ba5849b23f72ea30cc6d31d2f` |
| Simulated Week 17 | 12/12 | `7abc324ef5ab60bd77e8550574668b0b1db3d689fadc9061c7b59d18a8ce5241` |

### Integration checks after #31

The local branch merges 74e46f5 and uses SF 1.00 throughout, with standard KTC superflex. The published snapshot and grading inputs remain unchanged. The discontinued KTC TE+ file accounts for the change from 13 to 12 outputs. The checks above run both legacy projection fits and both one-method replacements afresh on both sides. The observed Week 14 and synthetic Week 15–17 inputs match byte for byte. The historical table above is the new 1.00 rerun. At completion both leagues show the 2027–31 window and the completed 2026 training cutoff. The completion fixture passed both Node trade checks and Chromium at 390 and 1280 px.

Engine tests passed 71 checks. Adding the opportunity and retention suites gives 86. The reception regression test now expects 1.00 for SF TEs in every year. The standalone lineup check passed. The merged local hub companion at 6515b50 includes #19. Both league views passed the current and simulated opener browser checks. No dashboard or fixture data changed here.

### Earlier integration checks after #28

Both historical replay ranges reproduced the prior #28 scoring study to five decimals. The full offline completion and opener fixtures passed both Node trade checks and Chromium at 390 and 1280. The simulated incoming class used synthetic draft slots with the newly merged annual export. A separate run supplied a copy of the two annual board files under the next year and verified all three 60 by 5 spot matrices and 120 picks per format. No simulated data is for publication.

### Other checks from the original draft

* In both 12-team mock publishers the saved Sleeper state advanced to 2027 while the schedule still showed 2026. Both selected the 2026 leagues. Against master with the original Sleeper state, each league matched in every field except its timestamp (100 common draws, seed 1). Rebuilt MaxPF matched the mock bank in both. These check plumbing, not simulation accuracy.
* In an isolated Week 1 fixture, the schedule and team statistics were copied forward one year. The MaxPF snapshot carried the same rosters and odds with the season, pick years, tank draft and dates advanced. The prospect clone had synthetic draft slots for 2027. Both leagues projected 2028–32, priced the 2028 and 2029 drafts, and used the 2026 and 2027 classes. The summary skipped comparisons with the old window. The build timestamp and archived KTC prices remained real December inputs. These are test-only artifacts.
* The opener used historical prices with no 2028 board. A second check using renamed copies of both 2027 board files recovered all three spot matrices under the new year keys. A single missing board file, the real pre-draft 2027 class and a Week 14 MaxPF snapshot paired with a completed 2026 feed each failed as expected.
* At the previous #28 merge the Redux HTML still matches hub blob `1129c6d`. No Redux copy or simulated data belongs in the hub. Its local `codex/season-rollover` commit `6486f45` updates only the MaxPF tank label and handoff. Land the engine first. Copy the actual refreshed page when approved.
* `refresh.sh --offline` completed through both league builds, comparison tables, page and summary for Week 14, Weeks 15–18 and the opener. The Week 17 and 18 fixtures used identical counted lines. At completion each format went from 38,057 to 41,120 training rows. The 3,063 extra rows are forecasts of 1,021 players’ 2026 outcomes at different horizons, with each player-season weighted once. Removing exactly those rows reproduced the entire previous model panel. The seasonal totals and the KTC, pick and prospect inputs were identical. All 627 veteran projections changed in each league. The summary confirmed a 2026 outcome cutoff and 2027–31 window.
* In each build and league, checked all 120 pick owners and seasonal discounts, both 60-slot price arrays, 12 MaxPF rows and 24 next-season sales plus the cumulative ladder. For the intermediate fixtures the tank rejoin used a copy of the input with the matching last-scored marker. The underlying simulation results were fixed.
* Node trade checks passed in both formats at all six cuts. Chromium at 390 and 1280 pixels passed league switching, lineup and odds navigation, dates, sample values, horizontal fit and console checks on Week 14, Week 17, completion and the opener. Checked the hub MaxPF tank text at both widths in both seasons. Local previews used cached font responses and pinned hub JSON. No deployment was tested.
* After the merge, `python -m pytest tests` passed 67 checks, `python -I tests/test_lineup.py` passed, and `python -m pytest -q tests fit/opportunity fit/retention` passed 82 including the engine checks.
