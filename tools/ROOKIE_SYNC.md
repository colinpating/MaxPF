# Refresh the pre-draft board and Dynasty Desk prices

Start from the rebuilt prospect checkout. For a list change, update its mocks and late rookie prices first.
Run from MaxPF. The [resolver](prospect_path.py) recognizes either `nfl-prospect-model` or
`NFL-prospect-model` beside MaxPF. Export `PROSPECT_ROOT` to choose between two distinct
checkouts or use a different location.

```sh
PROSPECT_ROOT=$(python3 -I tools/prospect_path.py)
export PROSPECT_ROOT
PAGES_ROOT=$(cd ../vibe-projects-hub && pwd)
```

## Rebuild once

- **Weekly:** [refresh.sh](../fit/ktc/refresh.sh) already imports the forecasts and consensus lists
  and prices the picks against the hub's latest rosters. Follow the [weekly review](../fit/ktc/REVIEW.md).
- **Between runs:** use the same roster run that produced the current prices and run
  `python3 -I fit/ktc/sync_rookies.py "$PROSPECT_ROOT" "$PAGES_ROOT/maxpf/data/latest.json"`.
  This exports all four positions, checks both orders, prices 60 slots per format, rebuilds the trade
  reports and records the release. NFL player rows, ownership, market quotes and later drafts stay fixed.
  Use the weekly refresh if those change or a new trade signal needs a full review.

## Check and release together

These checks can also run alone. With one sibling checkout the read-only command `python3 -I tools/rookie_sync.py` finds it automatically. They compare the three CSVs with a fresh export in a temporary directory,
then check NFL slots, payout prices, annual contributions, rates and ranked consensus rows in both leagues.

```sh
python3 -I tools/rookie_sync.py "$PROSPECT_ROOT"
python3 -I "$PROSPECT_ROOT/tools/check_maxpf_board.py" . 2027
```

Review the changed CSVs in `data/`, `fit/ktc/current/` and the new `fit/ktc/archive/` entry together.
Keep the archive in MaxPF. Follow the [hub release procedure](https://github.com/colinpating/vibe-projects-hub/blob/main/README.md#refresh-ownership)
to build the matching public prospect boards and companion files **before** running
`python3 -I tools/copy_redux.py "$PAGES_ROOT"`. The copier checks the simulator inputs,
NFL picks, dollar prices and consensus orders. It binds each board to its slot prices with `draftSync`.

Run `(cd "$PAGES_ROOT" && python3 -I tools/check_desk.py)` and review both leagues on the Desk.
Even the prospect-only check requires matching price files. Land the sources first and release
both sets of hub files in one commit.
