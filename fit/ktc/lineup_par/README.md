# Private lineup PAR comparison

Build into a separate folder. The usual Wednesday refresh, live hub, rookie lists, KTC market inputs, existing title values, and MaxPF simulations stay intact. Compare ranks across models because the old and new scores use different units.

## Run

Use a MaxPF checkout with its current trade snapshot, the NFL-prospect-model checkout with explore/lineup_par/export_par.py, the corresponding hub maxpf/data/latest.json and the private annual replay directory. The latter needs annual-50.csv, annual-100.csv and annual-125.csv with pid, season, pos, pts, g and d_title for 2015–25. Superflex files also need d_started. Keep the replay data and drafts private.

From the MaxPF root with Python 3.12, numpy, scipy, pandas, scikit-learn, and Node, set PROS, LATEST, REPLAY and OUT to those locations and a new output directory.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -I fit/ktc/lineup_par/build.py --prospect "$PROS" --latest "$LATEST" --replay "$REPLAY" --out "$OUT"
python -I fit/ktc/lineup_par/check.py "$OUT" "$LATEST" "$PROS"
node fit/ktc/page/test_window.cjs "$OUT/KTC-Redux-PAR.html"
node fit/ktc/lineup_par/test_preview.cjs "$OUT/KTC-Redux-PAR.html"
```

For the full comparison rerun build.py with --full into a different directory on the regular refresh host. Use the checked-out code in the refresh host's normal MaxPF location, with matching nflverse and ffopportunity files in /tmp/nfl/raw, pyarrow and LightGBM. Run the same three checks against that output. This mode is pending an end-to-end test. The default weekly-data model and the full production-feature fit are distinct candidates.

## Interpretation

- A player-season contributes the positive part of total scored points minus positional replacement times games. A weekly stat line is the participation proxy. The exported rules control TE scoring and all cutoffs. The five-year trade window begins in 2027. Annual player and pick estimates are undiscounted until composition, then each is divided by 1.08 to the power of elapsed years.
- The compact veteran model blends age, availability and PPG regressions with gradient boosting on available weekly inputs. It uses historical draft-age approximations and holds out players for age adjustments. The rolling test uses only outcomes available before each forecast season. Review age_check.csv, especially older players. Three overlapping test dates are limited evidence.
- Full mode uses the existing expected touchdowns, usage model, player folds and recalibration, with PAR as the target throughout. It joins the two superflex runs by player and horizon before fitting corrections. The upper tail starts at the 95th percentile of held-out forecasts. Inspect upper-tail fits and age cells before release.
- The rookie module keeps the draft draws and smoothing logic of pick_values.py. The 2027 class takes its direct PAR estimates from the private prospect export. The 2028 class uses historical drafts and four years inside the trade window. Both classes use the applicable scoring path. The ranks and owner weights come from the common snapshot.
- The separate championship estimate is a through-zero slope from annual player additions in simulated leagues. It removes discounting for the illustrative five-season total and never feeds back into PAR. The page preserves the original MaxPF odds and the paired simulation controls. The existing bench heuristic remains, with a 1.5 PAR superflex priority threshold for the comparison.
- This is a 2026-season comparison build. Check new league settings and data coverage before carrying it forward. Keep published assets and scheduled jobs unchanged until the full comparison and a review of outliers are complete.
