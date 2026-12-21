# Releasing a reproducible trade quote

The Redux refresh writes one append-only gzip JSON record per successful
input cut to [fit/ktc/archive](../ktc/archive/README.md) by default.
For a fresh Wednesday workspace commit the new release alongside the
usual exports. Replace the current-only staging command with

```sh
git add -- fit/ktc/current/ fit/ktc/archive/
```

The external task still needs that change. Leave REDUX_ARCHIVE unset.
The override exists for local tests and separately managed storage.
Never include this folder in the hub copy.

Two offline Week 14 records measured 381,658 and 381,839 bytes including
803 players per league, 8,030 full-precision annual values and the
manifest. Gzip level 9 with no date in the header yielded 112,303 and
112,391 bytes. Both unpacked byte for byte. Allow about 5.6 MiB per year
at one release per week. Warn above 192 KiB per record (9.75 MiB/year)
and revisit storage if that persists. Do not check in reconstructed
vintages. Older plain JSON timestamps remain reserved.

Reusing a timestamp for changed
content fails before current/ is copied. This is file-level protection against
replacement by the job, not tamper-proof storage. Retain the input files
identified by the hashes separately. The record contains no raw rosters.

Annual numbers are **value points by absolute earning season**, after the career
factor, prior blend and legacy calibration, before time discount. Multiply by $37
and the corresponding discount to recover today's dollar legs. Preserve
floating point precision. The roster cutoff is the last observed Sleeper
snapshot, the upper bound on covered transactions, not a transaction feed.
Market release means the scraper stamp. NFL and prospect provider publication
times unavailable in source files stay null. Observation stamps for these are
fetch/read times. A cached history can include corrections. Do not backdate
a rerun or claim knowledge of the original first appearance of each record.

## Parity on 0351d69 before job experiments

The repository's summary, roster_titles and both hub bases say **Week 14**,
December 20 build with December 18 rosters and KTC. No matching Week 15
release was available. A synthetic rollover week cannot verify it.

Replayed both dynasty_title fits, one_method, picks, comparison, roster_titles
and display offline using the cached NFL inputs, published roster snapshot,
frozen market and prospect_recent with the matching board. Set REDUX_REPLAY
to that clean output directory and run
`python -m pytest tests/test_inseason_archive.py`. Without that variable the
test checks internal arithmetic only. For a separate independent incumbent refit from the archived legacy legs
set REDUX_REFIT=1 and point RAW at the matching NFL files. Set
REDUX_EXPECT_WEEK=15 with that refit to require the next reference explicitly.
The release check fails if the reference still reports 14. Repeat against
the next actual release.
Both formats matched the published players, owners, teams, picks, rounded
totals and display payloads (excluding build time), including all 709 current
method vectors at 1e-8. Of 940 annual entries across the 94 fallback players
per league, only 1QB Jackson Meeks 2028 and Qadir Ismail 2029 differed, each
by one upstream hundredth. Preserving the archived old_t inputs instead
reproduced all 8,030 raw annual legs. No backfilled manifest was published.

## Weekly mover attribution · schema 2

[Incumbent sweep and exceptions](CALENDAR.md). Refresh builds the candidate in
scratch. Before replacing current/ or writing a release, it reads
current/calendar.json and the exact UTC release it points to. Missing,
ambiguous, stale and mismatched records fail. A season change requires a
separate rollover review. The first comparison on the pre-archive branch
uses the published CSV and picks with an explicit warning. There is no
verified previous method then, so any old release difference is included
in news. After the first archived run the pointer and record must travel
together. Never delete them to bypass a failure.

For a matched asset the report reconciles four prices on the same dollar
scale. P is the published prior price. Keep the latest evidence, including
health, snaps and board, for the remaining three prices.

1. A uses the previous method and week. A − P is new information.
2. B uses the previous method and the new week. B − A is calendar movement,
   including cut-dependent fits, availability, weights and switches.
3. C is the new export. C − B is a deliberate method release. When the
   pricing hash is unchanged B equals C by construction.

All prices use the five annual amounts at $37 per unit with 8% annual
discount and any leading zero years for later picks. Rights stay keyed
by draft, round and original roster slot through transfers. Schema 2 adds
the pick legs at source precision. A test release measured 116,300 bytes
compressed. At fixed board and odds picks have no independent clock. The
model hash covers the deployed price code and parameters. It excludes
the generated legacy age files and review records. Source fingerprints
include the board inputs used to fit rookie slot prices. New prospect
exports, roster changes, MaxPF odds and corrected NFL records are inputs.
A changed upstream method inside a provider export cannot be separated
from provider news by this gate.

### On Wednesday

Run the usual command. summary.txt gives the five biggest matched changes
per format and all reviewed or blocked exceptions. calendar.json has
each component for every quote. New players have no prior or news amount.
Losing eligibility is reported separately. Neither event invents a zero.
The files stay in MaxPF. No Desk changes.

* If the pricing hash changed, use a trusted checkout at the previous
  release with the same incoming draft lists, prospect exports and NFL
  cache. Set `REDUX_PRIOR_ROOT=/path/to/previous/maxpf` for the refresh.
  This runs that checkout's reprice.py on the fresh inputs at every needed
  clock. It verifies the archived code hash, previous stamp, fresh input
  hashes and completeness. Missing bridges fail. Use this only on a
  release, with the current input data copied to the old checkout as
  needed. Keep old code and calibration tables. Never run code from the
  data archive. The offline same-method rehearsal reproduced all 1,778
  quotes exactly. Mixing two prospect export versions moved one pick
  $4.71, hence the additional pick consistency check.
* A move larger than max($25, 10% of the earlier clock's price) at fixed
  inputs blocks the entire refresh. Check both the net clock move and
  each intervening step. Review the printed blocked objects or the
  scratch file /tmp/nfl/ktc/calendar.json. No partial publication.
  Correct the cause first. For an intentional reviewed exception, copy
  each affected blocked object into the JSON array
  fit/ktc/calendar_reviews.json and add nonempty `reviewer` and `reason`
  strings explaining the release. Commit that note with the reviewed
  change, then rerun. Exact scope is previous stamp, season, format,
  asset, from/to weeks, candidate model hash and both dollar amounts
  to cents. Duplicate, incomplete or stale matches do not clear anything.
  The limit itself uses unrounded values. No blanket overrides.
* After success stage both directories as above. No external job was
  edited here. An expected test failure does not clear publication.
