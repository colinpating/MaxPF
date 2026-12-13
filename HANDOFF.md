# MaxPF handoff

## Last checked 2026-12-13 (evening)

- **Baseline** · `master` with [#11](https://github.com/colinpating/MaxPF/pull/11), merged Dec 13 on Colin's approval together with [hub PR #9](https://github.com/colinpating/vibe-projects-hub/pull/9) (page text), then a manual hub MaxPF refresh. #11: games counted by stat line, scatter tables averaging 1 as drawn, deep-bench roles from Sleeper, level per game played (preseason and next season), each player's own miss rate drawn, a season-wide swing in scoring, and in season the games of players with no injury tag (`model.back_game`, healthy rate by position, `own_miss_weight`, `model.reserve_out_now`).
- **Review check done** · `fit/replay_split.py`'s real-points-a-game run now keeps each player's availability tier. The games versus points-a-game split moved at most 2 points a team on average; totals, adding-up and moves didn't change (fit/replay/README.md).
- **Evidence** · 39 tests pass on the merged head. Results and rejected alternatives in [EXPERIMENTS.md](EXPERIMENTS.md).
- **Next** · Check each league's refreshed hub data. Then [PLAN.md](PLAN.md) Next 2: after week 6 MaxPF still leans about −12 a team (rookies' games, deep bench without Sleeper roles), next season's top-24 QB games, preseason reserve-list starts, QB roles in season, and scoring 2026 once it's complete.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.
