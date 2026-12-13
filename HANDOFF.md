# MaxPF handoff

## Last checked 2026-12-13

- **Baseline** · `master` at `5186716` includes [#10](https://github.com/colinpating/MaxPF/pull/10), the preseason Sleeper blend and QB roles.
- **In review at this checkpoint** · [#11](https://github.com/colinpating/MaxPF/pull/11) at `ca95844` changes game counting, weekly scatter and next-season projections. Check its current status and head before continuing. The matching [hub PR #9](https://github.com/colinpating/vibe-projects-hub/pull/9) follows the engine change.
- **First check for the reviewer** · In #11, `fit/replay_split.py` changes the scoring tier in the points-per-game run and clears `avail_tier`. In `maxpf/sim.py` availability then falls back to the new tier. Compare against a run that preserves each player's original effective availability tier. Quantify any change to the games versus scoring split. Its size is unverified.
- **Evidence** · #11 reports 33 passing tests. That result belongs to its author and commit. Verify the latest head before relying on it. See [experiment history](EXPERIMENTS.md).
- **After the decision** · Confirm the hub copy matches the merged engine and inspect the refresh for each league. If #11 is already resolved, check [PLAN.md](PLAN.md) under “Next” for remaining work.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.
