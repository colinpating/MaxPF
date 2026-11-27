# MaxPF rebuild plan (Nov 2026)

## What the tool answers
1. **In season:** where each team's next rookie-draft pick will land.
2. **One season ahead:** what each team's MaxPF looks like next season, and so where its pick a year later lands.

## League rules the tool follows (Colin, Nov 27 2026)
- Teams that miss the playoffs pick first, ordered by regular-season MaxPF, lowest first.
- Playoff teams pick after them, ordered by playoff finish (champion last).
- Rosters are projected as they stand. No trades are modeled.
- Taxi players count toward Max PF (Sleeper's rule). IR is checked by rebuilding past weeks and matching Sleeper's own Max PF.

## One engine, two horizons
Every player gets a **level**: league points per game when he plays.
- **Preseason level:** his recent seasons weighted by games played (older seasons count less), pulled toward the
  position average by a fixed number of "average games", then adjusted for age. Rookies start from a position prior.
- **In-season level:** the preseason level blended with this season's points per game, with the preseason level
  counting as a fixed number of games.
- The level is uncertain. Each simulated season draws a true level once (narrower as games accrue).
- **Availability:** byes from the NFL schedule. Next week from the injury report. After that, a chance of missing each
  game and of coming back, by position, from past seasons.
- **Weekly score:** level times a draw from how real games scatter around a player's level (boom weeks and duds), by
  position and level tier.

The model's weights are fitted offline on 2012–2025 NFL data (`fit/`, nflverse) and stored in `maxpf/params.json`.
They are scale-free (games, ratios, percentages), so they carry over to any league's scoring. At run time the app uses
only Sleeper data in the league's own scoring, plus the NFL schedule for byes.

## Season simulator
For each simulated season:
1. Draw each player's true level, his availability week by week, and his weekly scores.
2. Each week: MaxPF = the best legal lineup in hindsight. Actual score = the lineup a manager would start (best on
   expected points, knowing who is out).
3. Head-to-head results from Sleeper's schedule (and the league-median win if the league uses it), standings
   (wins, then points for), playoff teams, then the playoff bracket.
4. Draft order by the league rules above.

In season, banked weeks come straight from Sleeper (Max PF, wins, points for); only the remaining weeks are simulated.

## Next season (stage 2)
- Age curve and the pull toward average from the preseason model.
- Retirement and attrition: chance a player is gone next season by position and age; announced retirements override.
- Rookies: each team's picks, in the draft order the simulation produces, become rookies in the prospect model's board
  order (`colinpating/NFL-prospect-model`), with rookie-year levels by position and draft capital.
- Free agents' landing spots are unknown in November, so their ranges widen rather than guessing. Rerun after free
  agency, the NFL draft, the rookie draft and the schedule release.
- Waiver floor: no lineup spot projects below the best unrostered player at that position.
- Output: next-season MaxPF ranges and each team's odds for every slot in the following draft.

## How we know it works
- Player model: held-out seasons, one at a time; an input stays only if it beats the simpler baseline.
- Whole engine: simulated leagues drafted from past seasons, projected preseason and at weeks 6, 9 and 11, against the
  MaxPF those rosters actually produced. Ranges should hold the outcome as often as they claim.
- League replay from Sleeper history once it runs where Sleeper is reachable; save dated forecasts to score later.

## Not used
- Mike Clay / ESPN projections (removed).
- Dynasty trade values: they price long-term value, not next season's points.
- Market projections, Vegas totals and redistributing a hurt teammate's touches: challengers to test later.

## Status (Nov 27 2026)
- Done: the in-season engine (banked Max PF + simulation, pick odds under the league rule) and the next-season view
  (second tab). Fitted and checked on 2012–2025 NFL data: `fit/README.md`.
- Not yet run on a real league from here: this workspace can't reach Sleeper. The app runs where Sleeper is reachable
  (Streamlit Cloud or a local copy). On the first real run, check the "Check against Sleeper's Max PF" table: a gap
  near zero means the lineup rules and the IR/taxi handling match Sleeper.

## Next
1. First real run: confirm the rebuilt Max PF matches Sleeper; fix anything the live API does differently from the mock.
2. After the NFL draft (late April): refresh `data/rookies_2027.csv` from the prospect model so real draft slots replace
   projected ones. After the rookie draft, the rookies are on rosters and the board is no longer needed.
3. League replay from Sleeper history (`previous_league_id`): project each past season from its weeks and score it.
4. Challengers to test on held-out seasons: market projections (Sleeper weekly), Vegas team totals, a hurt teammate's
   touches going to his backup, in-season waiver pickups for next season.
