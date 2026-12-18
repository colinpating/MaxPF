# Five seasons of the same league

Research only. A roster's odds of winning at least once in 2027–31 depend on how often the same simulated roster wins in multiple years. Count each path with a title once. For expected titles, count every win. These measures use no discount. Annual title probabilities sum to one across teams, and league-wide expected championships sum to five.

## What the two tools answer

KTC Redux evaluates roster fit. The five columns in Contend or rebuild compare each lineup with that season's league average of 100. A trade can change those ranks. The 2027 title column is the share of MaxPF seasons in which each team won the championship. Playoffs is the share in which it qualified. The chance of winning at least once over five years requires tracking repeat winners across seasons.

This runner uses MaxPF's 2027 engine and a historical career simulation for the four subsequent seasons. Veterans in 2028–31 follow matched historical careers. The runner imports the trade and ownership details, not the December 17 Redux player forecasts. Apply the 8% discount to lineup value comparisons only. Title probabilities count wins as events.

The [historical comparison](window_results.md) still uses the earlier Redux fits. To test a new hybrid, refit the veteran method, conversion rate and low-value adjustment using only data available at each cutoff. Match rosters, scoring, rookie selections and random draws. Check calibration against fresh playoff and title outcomes before changing the runner.

## Run

Use the MaxPF requirements, Python 3.12, the hub checkout and the nflverse draft picks CSV. Only the draft year, overall pick, GSIS ID, position and age are used. The tool reads current Sleeper rosters, so saving the hub JSON alone does not freeze a run. The supported starting point is the 2026 season, a linear draft and the two existing formats.

```sh
python -m pytest -q tests
python -I tests/test_lineup.py
python -I fit/five_seasons.py ../vibe-projects-hub/maxpf/data/latest.json /path/to/draft_picks.csv --league sf --sims 4000 --batches 40 --seed 1
```

Use `--league 1qb` for the other league. To compare a veteran acquisition after 2026, add `--buy SLEEPER_PLAYER_ID --sell YEAR ROUND ORIGINAL_TEAM_INDEX`. The last argument is the zero-based original team's index in the snapshot, even if the right has changed hands. The veteran moves onto your roster, the other team gets your pick and the baseline stays intact. The first version supports one 2028–31 pick for one rostered veteran. Only already-recorded ownership and this one transaction are modeled. The tool never sends an offer.

Annual outputs are ordered from 2027 through 2031. In `Paired`, entries 1–5 are changes in championship probabilities by year, followed by changes in probability of at least one title, expected titles and expected playoff appearances. A change of .01 in probability is one percentage point. Monte Carlo standard errors are calculated across equal schedule batches and exclude model error.

## Redux trades

1. On KTC Redux, choose the league and the team giving up the assets. Clear any loaded example or past trade. Add players or picks from exactly two teams. Under **Contend or rebuild → Experimental trade simulation**, choose **Save matchup**.
2. Use the `codex/five-season-roster-paths` checkout of MaxPF ([draft PR #16](https://github.com/colinpating/MaxPF/pull/16)). Install its requirements and place the [nflverse draft history](https://github.com/nflverse/nflverse-data/releases/download/draft_picks/draft_picks.csv) and the exported `redux-trade.json` in your working directory. From the repository root, with the hub checked out alongside it, run the command below. Use `--league 1qb` for Die Nasty. Choose a new output filename for each run.

```sh
python -I fit/five_seasons.py ../vibe-projects-hub/maxpf/data/latest.json draft_picks.csv \
  --league sf --sims 4000 --batches 40 --seed 1 \
  --trade redux-trade.json --result redux-result.json
```

3. Return to the unchanged trade and choose **Open result**. Select `redux-result.json`. The page checks the league, dates, teams, seasons, and both sides of the deal. The runner reads current Sleeper data and checks who owns every traded asset. If an owner has changed, refresh the inputs and rebuild the deal. No offers are sent.

Each row compares the selected team's title chances under matching random draws. The two runs start from the same live roster, which can differ from the dated MaxPF card. The 2027 pick follows the original manager's draft strategy in both runs. Its selection then goes to its new owner. A 2028 pick uses each run's own draft order. Players must match a unique name and position. The export supports quarterbacks, running backs, wide receivers, tight ends and 2027–28 picks.

**Any title** counts a path once even if a team wins more than once. A change from 10% to 12% is +2 percentage points. Compare it with the reported standard error to gauge simulation noise. Model uncertainty is additional, especially after the switch to the historical career model in 2028. Treat the results as experimental.

## How a path works

1. Simulate the current season for draft order. Build 2027 with the published rookie board and the manager's five-year ranking. Use the same player and pick draws in both arms. Record simulated points and appearances, including the playoff weeks, without taking another random draw. Compare all teams' 2027 finish, playoff berth, draft slot and MaxPF arrays with a standalone run using the same seed and batch count.
2. For each player, sample one whole historical path from the ten closest position matches. Veterans use age, games and scoring rate, rookies use NFL pick, games and scoring rate. The anchor rate blends simulated and preseason points with five games of prior weight for veterans and four for rookies. Historical scoring comes from the two format-specific league replay files. Anchors in 2015–21 have four subsequent seasons through 2025. A missing year can be followed by a return. A drafted player's missing debut counts as zero. Unknown veteran ages default to 27.
3. Feed each season's draft order into the next rookie draft. Keep original pick identity separate from its owner. Sample one 2021–25 format-specific rookie class template per path per draft. Shuffle its market ranks, preserve NFL draft slot and position, then draw a historical rookie career by position and slot. There is no named prospect forecast or assumed manager edge in 2028–31. Untraded future picks default to the original manager.
4. For later years, spread a sampled season's game count over 17 fantasy weeks, with at most 16 appearances. Draw weekly outcomes around its per-game rate with MaxPF's scoring distributions. Choose starters using active status, prior rates and **earlier weeks only**. Recompute MaxPF, started points, standings, playoff bracket and draft order with the existing lineup and finish routines. Positions and ownership persist across the career.
5. Keep the same random streams for corresponding assets, draft classes, schedules and score noise under both decisions. The future draft order can diverge because a changed roster can change the finish.

## Limits and handoff

Treat all figures beyond 2027 as a prototype. Check these before publishing any percentage.

- **Backtest the new years.** At each forecast date, rebuild the pool with donor careers that ended by that date. Use saved preseason rosters and contemporary boards, with known pick transfers only. Compare annual title and playoff Brier scores, calibration by projected strength, MaxPF bias and interval coverage against a uniform league and a simple regression toward average. Compare joint title frequency on complete five-year windows. Keep overlapping years together when estimating uncertainty. Historical leagues may be too short to establish calibration.
- **Check career realism.** Elite players have few close matches. Measure shrinkage, lost seasons, position-specific aging and five-year attrition separately. Drafted donors omit many undrafted career paths. Current matches use fixed distances and prior weights. Repeated draws of the same donor across assets are allowed. Later-year games are spread randomly without teammate, injury-streak or shared-bye dependence. K, DEF and waiver proxies keep their starting levels. Waiver players do not change hands. No offseason cuts, roster caps, midseason moves or later manager trades are simulated.
- **Check decision stability.** Vary donor count, roster churn, future draft policy and the availability model. Use both schedules and multiple seeds. Only after that add a separate, clearly labeled probability view to the hub. Keep Redux lineup scores available for explaining a trade.
