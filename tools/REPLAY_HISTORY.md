# Player profile replay history

The current [Season $ report](SEASON_DOLLARS.md) uses a production conversion. The payout replay below describes the older display retained for comparison. Its correction CSVs and the 2026 actual-team Evidence comparison do not feed pricing or grading.

## Rebuild the current history

Use the public nflverse players and weekly player statistics through 2025. The profile history builder also uses the games counts already published on the hub, where available. This rebuild is independent of the offline replay solver.

~~~sh
python -c "from pathlib import Path; from tools.replay_history import production; import os; production(Path(os.environ['RAW_STATS'])).to_csv('tools/display_players.csv', index=False)"
cd ../vibe-projects-hub
python3 -I tools/earned.py ../maxpf --copy
python3 -I tools/earned.py ../maxpf
python3 -I tools/check_desk.py
~~~

## Reproduce the prior display calibration

Use the local historical SF 1.00 build described in [the scoring notes](../fit/ktc/SF_100.md) and [active roster study](../fit/active/README.md). The replay environment needs the frozen S, O, F, OLD_PAYOUT, RAW and C paths, including the compiled historical lineup engine in O and the original external lineup cache in C. Set RAW_STATS to the nflverse parquet directory containing players and 2008–25 weekly stats. This is an offline rebuild, separate from the weekly job.

~~~sh
python3 tests/test_replay_history.py
python3 tools/replay_history.py
~~~

The historical solver first reproduces each league-season’s original cash outcomes. Before changing projections, it records every weekly roster for each draw, including 1QB waiver pickups and SF roster moves. Both passes use the same read-only ownership grids. The simulator can still reselect starters. A common seed alone is insufficient because a different free-agent order changes the player selected by the same random draw.

Recomputing claims after the starter correction changed 72 of 900 1QB draws (two in 2020 and 70 in 2022) and zero SF draws. The fixed replay matched ownership, recipient teams and ancillary points across all 1,800 pairs. Compared with the first display build, 317 1QB cash rows changed, including 264 distinct player-seasons on public profiles. The largest difference was Davante Adams in 2022, $246.38 to $254.48. The largest 15 corrections against the fitted targets held, led by Javonte Williams in 2025 at +$21.06. The original current-season display used recorded weekly rosters for completed games and the simulation roster for projections. It never redraws waivers.

The historical solver holds calendar draws and league scoring fixed. The shared starter rule suppresses unavailable players even with positive forecasts. For missing estimates, require a dated active designation, a submitted start in a cached non-best-ball lineup that week and at least one preceding positive projection. Use the median of the last three such forecasts, with no recursive imputation. Never restore a QB workload from this evidence. Historical lineups are simulated, so the archived submission is evidence that a start was plausible, not evidence about the simulated owner. Cache coverage varies. Do not use a later stat line as a starter flag.

Only 2020–25 used the weekly projection archive. The 2015–19 method already accounted for dated availability and estimated the starting QB from prior weeks. Historical TE scores already used 1.00 per catch in SF and 0.50 in 1QB. Do not apply the 2026 banked 1.25 exception to them. The former weekly current-season export kept production at current scoring through the last completed week, separate from prize dollars including completed games of a live week.

The two display correction CSVs store changed payout rows plus the original amount as a guard. The third CSV supplies draft identities and full regular-season totals, games and NFL entry years. All three are frozen. Only public draft or roster keys and numeric season amounts ship to the hub. A missing simulation stays blank.

## Before any pricing change

The display repair would alter 1,993 SF and 1,698 1QB player-season payout targets if copied into calibration. In a fixed-level sensitivity calculation over 2015–25 the $/PAR slope moved from 2.826129 to 2.824339 SF and 3.201067 to 3.203408 1QB. No such change was made. With existing rebuilt top-48 rookie orders and denominators held fixed, the largest position adjustment would be −0.65% for SF tight ends. Other consumers include the small-season discount, QB studies and retrospective trade outcomes. The college production fit and NFL availability targets are separate.

Pre-register an out-of-time comparison on archived data before considering adoption. Keep all 2026 outcomes sealed. Use rolling forecast dates with only prior completed years for training. Rebuild the original and revised cash labels on common draws and fit only in scratch. Keep contemporaneous player pools, scoring, projection cutoffs, draft order and market quotes identical. Reserve entire league histories for judging the two methods. Exclude those histories from starter evidence. For each withheld history compare projected versus submitted starters, full-season incremental dollars, signed error, RMSE and close-trade decisions against the same independent outcomes. Report by position, backup QB, injury status and missing-forecast group, with uncertainty clustered by league history and season. Earlier studies have inspected these years. Treat reuse as a retrospective check and require new independent evidence before repricing. Reject changes driven by a handful of names, postgame availability or a worse close-decision result.
