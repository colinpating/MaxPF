# KTC Redux lineup values and simulated title chances

## December 21 · common lineup basis

The [future draft check](../futures/WINDOW.md) covers both pages and the offline finder. When valuing a team pass the team index to `teamValue` or `windowValue`, including after removing a player. The index tells the scorer who owns the later, untradeable opportunities. An isolated asset has no such entitlement. Keep the actual trade inventory untouched.

The third draft follows its original franchise for slot strength and its owner for lineup credit. Later drafts belong to the projected team. Every comparison uses the same pre-trade distribution. Run `desk.cjs` before building HTML so both releases agree.

## Shared trade finder

The [finder module](finder.cjs) supplies the weekly exporter, Dynasty Desk and standalone KTC Redux with eligibility rules, adjusted KTC limits, warning reasons and ordering. Rank on the full-precision discounted lineup gain, then use lifetime asset value to break ties. The browser loads the shared lineup functions before the finder. Run `node fit/ktc/page/test_finder.cjs` to check the trade rules and `node fit/ktc/page/test_window.cjs` to compare every positive single swap with Desk. Standalone keeps one-for-two and two-for-one searches for all managers. It can price a manual trade even when a review blocks automatic suggestions.

[The weekly plan](team_plan.cjs) searches two-for-twos once. The signal study reuses the existing packages and requires a reviewed disagreement for all four players. The team shortlist excludes flagged players. If a low RB flag leaves an otherwise eligible study candidate outside that list, the exporter saves just its four indices in `signalExtras`. Desk rechecks ownership, status, KTC and both gains before showing a change under resale.

## Shared front office

The hub owns `office/office.css` and `office/office.js`. Change them there and run `python3 tools/office.py --sync` in the hub with the three repositories side by side. Commit the matching copies here. The regular `build.py` command inlines them into the single HTML file for both the private artifact and the public copy. Keep the data refresh command unchanged. `tools/copy_redux.py` checks the built bytes against the paired hub, and the hub’s `python3 tools/office.py` verifies the whole set. Browser navigation uses the selected league. The standalone file links to Pages in the same tab.

## Reading the dashboard · December 21, 2026

The trade box leads with the change in lifetime prize dollars. Count the first projected season in full and divide each later forecast by another 1.08. The [career adjustment](../README.md#career-pricing--december-19-2026) is included once. A 2028 or 2029 pick includes its later years even though the lineup comparison ends in 2031. Missing player prices suppress the verdict. Check model warnings before acting on a gap.

- **Lineup dollars** count starters and one quarter of the four best reserves. Ranks use unrounded amounts. A trade can improve both lineups. That alone cannot tell you who gains more over a career.
- **KTC $** scales the market quotes to the total lifetime prices of players and picks with both estimates. Gap measures the difference from the usual quote at a given forecast. For the separate team lineup comparison we use the veteran curve and annual weights. None of these comparisons changes a price.
- **MaxPF odds** show the share of simulated seasons in which the team made the playoffs or won. The card gives the roster date for the lineup and the simulation date for the odds. A trade leaves those baseline probabilities fixed.
- **Experimental trade simulation** accepts a matching two-team result from a separate research simulator outside this release. Compare the two arms of that run. A separate baseline may use different rosters or draws. The chance of at least one championship counts repeat winners once.

Build the Desk review first so the finder and surplus list skip players on hold. A historical snapshot without the matching reports supports manual comparisons only. After a full refresh, or to rebuild the view from the dated inputs, check both formats from the repository root.

```sh
python3 fit/ktc/page/build.py fit/ktc/current/roster_titles.json fit/ktc/current/index.html
node fit/ktc/page/test_window.cjs
node fit/ktc/page/test_team_plan.cjs
```

Use [the paired copy step](../README.md#dynasty-desk-reports) for the HTML, reports, values and lineup script. Rebuild against any newer input snapshot before merging.
