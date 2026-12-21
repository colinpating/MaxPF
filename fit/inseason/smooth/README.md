# Reproducing the weekly continuity study

These modules only write research outputs. There is no import from pricing,
the refresh, the hub or the locked scoring jobs. See [results](RESULTS.md)
and the [design and subsequent diagnostic](PLAN.md).

Use the same pinned Python environment, dated replay inputs and scratch
locations as the [job follow-up](../FOLLOWUP.md) and [calendar guard](../CALENDAR.md).
In particular set RAW to the weekly NFL cache, Y to the young QB calibration
directory containing later.pkl, SFQB to the dated later books, T to the weekly
peer boards and WORK to the return0 job cache with its dated folds, predictions,
choices and evidence. SWEEP is the calendar guard cache with the unrounded fits,
historical prior export, role inputs and adjacent and fixed panels. Use only
trusted local inputs. Keep raw panels, pickle files and private rows out of Git.
SM must be a separate writable scratch directory for this study. Run at low
priority and one BLAS thread. From the repository root run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export INSEASON_RETURNS=1
set -e
for part in panel train roster choose kernel; do
    nice -n 10 python -m "fit.inseason.smooth.$part"
done
cmp "$SM/selection.json" fit/inseason/smooth/selection.json
for part in forecast exposure validation decisions news clocks stress diagnose; do
    nice -n 10 python -m "fit.inseason.smooth.$part"
done
SMOOTH_REPLAY=1 nice -n 10 python -m pytest tests/test_inseason_smooth.py
```

The committed selection is the record of choices, including inner scores.
Different numeric libraries may change the last decimals. Check the choices
before using a new cache. Calibration checks the Week 14 rates against the
earlier-only NFL legs, never against test payouts. The calendar run asserts
row parity and unrounded endpoint agreement to half a cent on every adjacent
pair. The decision run checks its original-book control against both archived
job-only gains and directed pair counts.

## Reading the files

* [Annual](annual.csv) reports statistical games and PAR, plus the probability
  of a statistical game in a season. Bias is forecast minus observed. The
  prior affects prices only. The annual metrics for C, ABC and KC are the
  corresponding live, AB and K rows. The start-share and opener signals
  remain those in [the job comparison](../returns/losses.csv).
* [Decisions](decisions.csv) has the exact young QB book (primary), its pick
  sensitivity (qb_picks), all eligible players (all), W14 including picks
  (picks), focal quote only (fixed), a fully reconstructed price book
  (replay), and position and first/fourth week splits within all. The three
  paired 95% intervals resample origins (t), draft cohorts (entry) and players
  (player_id) respectively. Dollar errors refer to total discounted settlement.
* [Clock](clock.csv) separates the weekly total from the NFL component
  (isolated) and the old vs new prior update (prior vs slate). W14 turns
  off the QB switch for the NFL component. Later weeks in the live and B
  component retain the incumbent's ongoing QB refit for parity with the
  original calendar study. The pooled and kernel component rows hold the
  role fixed throughout. The total always includes the actual role choice.
  [Weight](weight.csv) holds current statistics fixed and refits with the
  previous support and exposure mass versus the current mass. The
  [extreme stress](stress.csv) pins W14 evidence all season. stress.py also
  verifies both full challengers on each clock W0–18. [DNP](dnp.csv) is
  a separate synthetic missed team game, including opportunity to play.
* [News](news.csv) varies just the QB role evidence. [Examples](examples.csv)
  has unrounded-then-displayed endpoints across methods for named players.
  [Movers](movers.csv) ranks the ten largest changes per method and league
  at the current Week 14 evidence cut. [Tiers](tiers.csv) splits the TE and
  broad decision effects after scoring. No change here was published.
