# Season rollover review

The local merge for [draft #27](https://github.com/colinpating/MaxPF/pull/27) includes master d818715 and follows the published prospect #17 and hub #23. Release after the January 6 scoring and Colin’s approval. Pair with hub #17. Keep the published Week 14 files untouched. The separately tested early-season checkpoints use the same annual interface.

## Two separate events

Both the MaxPF username lookup and Redux use [the nflverse regular-season schedule](../../maxpf/schedule.py). The date on a page is its actual build date in Phoenix. It does not determine the forecast year.

| NFL data available | Fantasy input cut | Last outcome in the fit | Seasons priced | Drafts | Recent classes |
| --- | --- | --- | --- | --- | --- |
| December 18 snapshot | 2026 Week 14 | 2025 | 2027–31 | 2027, 2028 | 2023–26 |
| January 4, 2027 after Week 17 | 2026 Week 17 | 2025 | 2027–31 | 2027, 2028 | 2023–26 |
| January 10, 2027 after all Week 18 results | 2026 Week 17 | 2026 | 2027–31 | 2027, 2028 | 2023–26 |
| September 2027 after half of Week 1 is final | 2027 Week 1 | 2026 | 2028–32 | 2028, 2029 | 2024–27 |

The January dates are the last scheduled game days in the December 18 feed. The first possible Wednesday run after completion is January 13. A postponement or late feed can delay it. The schedule must have both scores for every game, the expected number of unique regular games and a complete final week. The 2022 schedule omits the canceled Buffalo–Cincinnati game. If a future cancellation changes the expected count, check the source before admitting that season.

* [The cut](nflweek.py) takes the latest week at least half final. The fantasy finale is Week 16 through 2020 and Week 17 since 2021. The last NFL week signals completion. Its player lines never enter [the veteran model](one_method.py). A partial team box score feed stops publication.
* The first eight finals of Week 1 activate the next base. This retains the in-season threshold and avoids advancing on January 1, a new Sleeper league, a schedule release, preseason or a lone opener. An explicit league ID or configured season still selects that league. If MaxPF and Redux see different schedule snapshots, Redux rejects a mismatched season or draft window.
* The five seasons start at base + 1. Year j, starting at zero, has weight `1 / 1.08**j`. The second draft contributes zero in the first year and has four discounted seasons in the window. Its fifth is shown separately for the pick comparison. Each recent prospect starts at the right career year. The next-season tank join sums only years after the season being sold. An old second draft cannot supply a new first draft. Rerun the publisher after Redux catches up if stale prices prevented a tank simulation.
* Super Dynasty TE receptions count 1.00 in all seasons. The conversion uses the 1.00 replay and only seasons present in the replay files. The low-value adjustment also skips missing replays. Finished-season NFL outcomes can enter the veteran fit even before that year has a payout replay. The retained comparison columns, prospect values and draft calibration keep their existing scoring.
* The prospect export must include drafted players from each of the four recent classes, with actual NFL slots and player IDs. If both files for the upcoming board are missing, Redux explicitly labels a historical slot estimate for each draft. A half-installed board stops the refresh. MaxPF separately reports when its next simulation has no rookie board. No new boards or post-draft data are created by a rollover.
* Before publishing, verify MaxPF ran for both leagues and the prospective years and class files are correct. The weekly job’s existing January 20 stop date is unchanged. A later restart requires the applicable rosters, boards and schedule. Between seasons automatic discovery uses the completed Sleeper league, whose roster may differ from a newly renewed league.

The December 17 **locked**, pre-low-value-adjustment predictions live in the originating chat with the January 6 scorer. That job must use its sealed input. Neither `current/` nor the `old_t*` columns are a copy of the lock. No scorer or schedule was changed. No fixture goes to the hub.

## Release sequence

* The Tuesday hub job supplies the dated simulation, history and both season reports. The approved IDs in the Desk companion override username discovery. The publisher checks their NFL season against the schedule. At renewal, review the two new league IDs together in the hub companion, both allowlists and the Redux exporter. Never discover or publish unrelated leagues. If the old spot file has the wrong window, the sell simulation stays pending. Re-run MaxPF after the first Redux prices, then rebuild Redux against that run for simultaneous results.
* The first Wednesday flow builds the prospect outputs, verifies the MaxPF draft board, builds the dashboard and two Desk practice boards and runs the hub’s prospects-only check. See the prospect repository’s PUBLISHING.md. The current source covers 2027. A real September release requires drafted 2027 values and nflverse slot mappings. Missing slots stop the import. When a 2028 board exists, advance the prospect source and consensus together. Until then the hub explicitly withholds the older practice board, Redux labels both draft prices as historical, and MaxPF omits rookies if the new board is missing.
* The second Wednesday flow runs refresh.sh, then tools/copy_redux.py with the hub checkout. Use the six generated reports with the exact simulation they reference. This copies the page and six reports and refreshes the two tank joins without changing simulation results. A report for a different price window, week or roster fails before the copy. Run tools/check_desk.py in the hub. No fixture or projected player ID goes to Pages.
* The fantasy league schedule and NFL completion clock differ. Week 18 ends the wait for NFL outcomes. The Desk can count an extra playoff leg while the fantasy input remains Week 17. Compare against the same simulation and banked regular-season week. At the opener the summary deliberately skips comparisons against the previous five-year window.

## Replay

Match the Week 14 player pool. The first pair holds metadata and small-season corrections fixed. The second reconstructs the two sets of dated page inputs, allowing more training players and re-estimating the small-season adjustment. Cut historical weekly data to each forecast and require each new outcome to be complete. Use signed incremental replay dollars divided by $37, the published TE rules and 8% discount. The four recent bases have four down to one observed outcomes through 2025. This isolates the veteran fit before the career scale and prospect blend. These overlapping windows measure the effect of rollover, without estimating the accuracy of a 2027 board.

| Bases | Format | n | Matched Week 14 → full | Reconstructed Week 14 → full | Reconstructed bias |
|---|---|---:|---:|---:|---:|
| 2021–24 | SF | 2387 | 3.14435 → 3.09289 | 3.14414 → 3.09289 | −.09777 → −.05847 |
| 2021–24 | 1QB | 2387 | 2.96271 → 2.91766 | 2.96259 → 2.91771 | −.09192 → −.05408 |
| 2016–20 | SF | 2920 | 4.74951 → 4.73743 | 4.74869 → 4.73720 | +.11643 → +.08055 |
| 2016–20 | 1QB | 2920 | 4.49093 → 4.50493 | 4.49026 → 4.50337 | +.03102 → +.01539 |

Every recent base improves in both formats. As a separate control the original c91d4a5 title replay reproduced 3.04773 → 3.00318 SF and 2.99788 → 2.96548 1QB on recent bases and 4.56911 → 4.54983 and 4.23907 → 4.24732 on earlier bases.

## Repeat in a private scratch directory

Use the frozen Week 14 inputs in RAW, a checkout containing d818715, sibling prospect #17 and hub #23. Use the same Phoenix calendar day for each pair. The archived control only redirects file paths. Use the complete refresh after downloads with the pinned NFL, KTC, roster and board inputs. The test compares ten records, two age corrections and six Desk files.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
tmp=$(mktemp -d)
prices=$PWD/fit/ktc/current/ktc.csv
latest=../vibe-projects-hub/maxpf/data/latest.json
python fit/ktc/rollover_replay.py
bash tests/compare_ktc_refresh.sh "$RAW" "$latest" "$prices"
for w in 15 16 18; do
  python tests/make_rollover_fixture.py "$RAW" "$latest" "$w" "$tmp/w$w"
  if [ "$w" -lt 18 ]; then
    bash tests/compare_ktc_refresh.sh "$tmp/w$w" "$tmp/w$w/latest.json" "$prices"
  fi
done
python tests/make_opener_fixture.py "$tmp/w18" ../nfl-prospect-model "$tmp/open"
for d in "$tmp/w18" "$tmp/open/raw"; do
  engine=$PWD
  if [ "$d" = "$tmp/open/raw" ]; then engine=$tmp/open/maxpf; fi
  bash "$engine/fit/ktc/refresh.sh" --offline "$d" "$d/latest.json" "$prices" "$d/result"
  python tests/check_rollover_build.py "$d" "$d/latest.json" "$d/result"
  node fit/ktc/page/test_window.cjs "$d/result/index.html"
done
python -m pytest tests
python -I tests/test_lineup.py
```

Keep the two test directories separate from real releases. The end fixture copies team lines from Week 12. The opener advances the schedule, the Week 1 rows and the pick years with artificial draft slots. Both preserve the original simulated teams and timestamp. They test the refresh plumbing only. For a private full copy check put each result into a disposable engine’s current/ and its matching latest.json into a disposable hub. Rebuild the two MaxPF Desk files with tools/desk.py before the Redux copy.

## December 19 checks

Tested locally without publishing. These checks replay the commands available in the repositories. They cannot attest to the configuration of an external task or verify later-season feeds before they exist.

* The first Wednesday rehearsal used prospect 3d0cf24 with its checked-in inputs and update.sh --offline. The four player files matched on all 1,559 rows and all metadata except the build timestamps. The MaxPF import agreed on 81 SF and 80 1QB entries. The public builder produced 22 datasets and both practice boards. The latest hub check passed in prospects-only mode. The two practice boards differed only in their snapshot date. The importer using a completed schedule still returned the same 316 recent draft forecasts.
* The paired Week 14 rehearsal copied seven files byte for byte and rejoined both MaxPF reports without changing any simulation. Tested both leagues on Chromium at 390 and 1280 pixels with current prices and in a separate missing-board and missing-price exercise. The latter leaves the forecast dated and labels the exclusion of rookies. The first Tuesday can still show pick ownership and odds while the Desk withholds old comparisons.
* The engine and companion checks passed 105 tests and the standalone lineup check. The separate early-season branch and this draft have no conflicting code. They passed 34 combined rollover and blend tests in an isolated tree. Keep the Week 14 reference data when reproducing older experiments that use this fixed cut.
* Week 14 used 37,242 training rows through 2025. With the synthetic finale, 41,120 rows through 2026 fed the fit. Both formats kept 316 recent draft forecasts. At the synthetic opener, 31,707 training rows reached 2026, with 325 draft forecasts. The payout conversions were .07638 SF and .08652 1QB throughout. Repricing that opener in the combined checkout changed the weights for all 87 artificial 2027 entries as expected and left all 668 other rows' weights and five annual prices unchanged in each format.
* The second Wednesday rehearsal ran refresh.sh offline for each event. Validated all annual weights and career factors, two draft years, 8% timing, explicit historical-board labels and all six Desk reports. Verified the new-window summary skips old-window movers. Node trade checks and 390/1280 px Chromium tests passed for both leagues on the January and opening-week copies. Repeated the opening handoff without tank prices or an incoming simulation board. The practice board, prices and projections are dated independently. No external task was invoked.

Each in-season pair compared all 18 files byte for byte against d818715 on the same Phoenix day. These SHA-256 digests cover their concatenation in compare_ktc_refresh.sh order.

* Week 14 (frozen inputs) gave `3558e8262c34c97bd86305f33f7fc016eb6474c5157bbba9480677a058df0a92`.
* Week 15 (fixture) gave `ac2bbb20c02285c28856dd70869f5807f359e8618df6e9c3c5bd5fa03bd7cc6e`.
* Week 16 (fixture) gave `552fe74e2630b081d62fe35316d63871d354981edb3c66e02b9099d2f8794d65`.
