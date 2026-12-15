# KTC Redux lineup values and simulated title chances

## Reading the dashboard · Dec 15, 2026

The trade box measures a change in lineup value points. Each year's contribution includes the discount for that season. The [historical model notes](../README.md) use “title odds” for the player valuations because historical title outcomes were the calibration target. Adding those valuations cannot give a roster's championship probability.

- **Lineup index** divides the team's lineup value by the league mean in the same season and multiplies by 100. A 114.3 index means 14.3% above average. Ranks use unrounded scores. A two-team trade moves the assets on both sides, then recalculates the league mean and all ranks. Value points can change by a different amount than the index.
- **MaxPF odds** show the share of simulated seasons in which the team made the playoffs or won. The card gives the roster date for the lineup and the simulation date for the odds. A trade leaves those baseline probabilities fixed.
- **Experimental trade simulation** accepts a matching two-team [paired result](https://github.com/colinpating/MaxPF/blob/codex/five-season-roster-paths/fit/five_seasons.md#redux-trades). Compare the two arms of that run. A separate baseline may use different rosters or draws. The chance of at least one championship counts repeat winners once.

After a full refresh, or to rebuild the view from the dated inputs, check both formats from the repository root.

```sh
python3 fit/ktc/page/build.py fit/ktc/current/roster_titles.json fit/ktc/current/index.html
node fit/ktc/page/test_window.cjs
```

Copy the verified HTML to the hub's `ktc-redux/index.html`. Rebuild against any newer input snapshot before merging.
