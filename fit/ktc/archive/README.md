# Weekly price archive

Keep the UTC-named `.json.gz` records in this repository. Each holds one
successful refresh's manifest and both leagues' full precision annual
amounts. Never substitute a replay for a missing release. To inspect one,
use `gzip -dc fit/ktc/archive/<stamp>.json.gz | python3 -m json.tool`.

For the Wednesday trade task, leave REDUX_ARCHIVE unset and after a
successful refresh replace the current-only staging line with

```sh
git add -- fit/ktc/current/ fit/ktc/archive/
```

Include both in the same refresh commit. Check that only additions appear
under archive. Until that external staging change, fresh jobs lose their
records. This folder is separate from Desk copies. Keep raw inputs elsewhere.

Allow 192 KiB per weekly release, about 10 MiB per 52 releases. The writer
warns above that size. Review growth or consider release assets if it
persists. See [measurement and source limits](../../inseason/ARCHIVE.md).
