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
