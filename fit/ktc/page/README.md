# KTC Redux lineup values and simulated title chances

## December 21 · common lineup basis

The [future draft check](../futures/WINDOW.md) covers both pages and the offline finder. When valuing a team pass the team index to `teamValue` or `windowValue`, including after removing a player. The index tells the scorer who owns the later, untradeable opportunities. An isolated asset has no such entitlement. Keep the actual trade inventory untouched.

The third draft follows its original franchise for slot strength and its owner for lineup credit. Later drafts belong to the projected team. Every comparison uses the same pre-trade distribution. Run `desk.cjs` before building HTML so both releases agree.

## Shared front office

The hub owns `office/office.css` and `office/office.js`. Change them there and run `python3 tools/office.py --sync` in the hub with the three repositories side by side. Commit the matching copies here. The regular `build.py` command inlines them into the single HTML file for both the private artifact and the public copy. Keep the data refresh command unchanged. `tools/copy_redux.py` checks the built bytes against the paired hub, and the hub’s `python3 tools/office.py` verifies the whole set. Browser navigation uses the selected league. The standalone file links to Pages in the same tab.

## Reading the dashboard · Dec 15, 2026

The trade box measures a change in lineup value points. Each year's contribution includes the discount for that season. The [historical model notes](../README.md) use “title odds” for the player valuations because historical title outcomes were the calibration target. Adding those valuations cannot give a roster's championship probability.

- **Lineup index** divides the team's lineup value by the league mean in the same season and multiplies by 100. A 114.3 index means 14.3% above average. Ranks use unrounded scores. A two-team trade moves the assets on both sides, then recalculates the league mean and all ranks. Value points can change by a different amount than the index.
- **MaxPF odds** show the share of simulated seasons in which the team made the playoffs or won. The card gives the roster date for the lineup and the simulation date for the odds. A trade leaves those baseline probabilities fixed.
- **Experimental trade simulation** accepts a matching two-team [paired result](https://github.com/colinpating/MaxPF/blob/codex/five-season-roster-paths/fit/five_seasons.md#redux-trades). Compare the two arms of that run. A separate baseline may use different rosters or draws. The chance of at least one championship counts repeat winners once.

Build the Desk review first so the finder and surplus list skip players on hold. A historical snapshot without the matching reports supports manual comparisons only. After a full refresh, or to rebuild the view from the dated inputs, check both formats from the repository root.

```sh
python3 fit/ktc/page/build.py fit/ktc/current/roster_titles.json fit/ktc/current/index.html
node fit/ktc/page/test_window.cjs
```

Use [the paired copy step](../README.md#dynasty-desk-reports) for the HTML, reports, values and lineup script. Rebuild against any newer input snapshot before merging.
