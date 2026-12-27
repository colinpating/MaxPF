# Refresh the pre-draft board between weekly runs

Set PROSPECT_ROOT to a freshly built prospect checkout and PAGES_ROOT to the public site checkout. Use the same roster run that produced the current prices. Run from MaxPF.

```sh
python -I fit/ktc/sync_rookies.py "$PROSPECT_ROOT" "$PAGES_ROOT/maxpf/data/latest.json"
python -I tools/copy_redux.py "$PAGES_ROOT"
```

The first command exports the four positions and the mock lists, checks both draft orders,
then prices all 60 slots per format. It holds NFL player rows, roster ownership, the market
snapshot and later drafts fixed. It reruns the price comparisons, keeps the existing
personnel reviews, rebuilds both trade reports and the page, and records the release.
A new watchlist candidate without a full review or a change of signal direction requires
a weekly refresh. Commit the three CSV inputs in `data/`, the updated `current/` files and
the new archive record together. Stage the matching public prospect boards in the hub
before the second command. The copier checks the simulator input files, projected NFL picks,
dollar prices and dynasty rank against both boards. It includes a `draftSync` digest of
the public comparison and slot prices in each values file.

The weekly refresh imports the latest forecasts automatically. To check the inputs alone,
run `python -I tools/rookie_sync.py "$PROSPECT_ROOT"`. A separate pick run compares
the data files with a new export and stops on any mismatch.
