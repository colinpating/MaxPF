# MaxPF draft-order projector

Projects where each team's next rookie-draft pick lands in a Sleeper dynasty league whose draft order is:
- teams that miss the playoffs first, by regular-season MaxPF (max potential points), lowest first;
- playoff teams after them, by playoff finish, champion last; the 5th-place game's winner picks before its loser
  (the default; the leagues decide it each year, so it's a setting).

Weeks already played come straight from Sleeper (Max PF, record, points for). The rest of the season, playoffs
included, is simulated player by player: a data-driven level for every player, his availability week by week
(byes, the injury report, chances of missing and returning), and weekly scores drawn from how real games scatter.
Mike Clay's ESPN projections are no longer used.

MaxPF needs points per game and availability for each simulated week. Its next-season
[form and boosted mix](maxpf/nextmodel.py) is separate from [Dynasty Desk pricing](fit/ktc/README.md),
which estimates lifetime winnings with five annual forecasts and one adjustment for later seasons.
See the [shared replacement levels and separate conversions](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft). The two share fitted season weights. Redux supplies
the tank report's pick values and later-season estimates. MaxPF simulates title chances.

When only Redux has refreshed on the **same** roster snapshot, run
`python -I tools/refresh_tank_values.py ../vibe-projects-hub/maxpf/data/latest.json > /tmp/latest.json`.
Compare the tank annotations before copying the result back. This preserves the run date,
odds and owned slot distributions. The weekly Redux copy also runs this step. When a curve
changes it recalculates pick expectations and differences and drops obsolete paired errors.
Use the regular publisher for any new simulation or roster.

The removal comparison counts $3,700, $1,250 and $500 for the first three finishes and $40 per
remaining regular-season weekly high, shared on a tie. The displayed difference subtracts lost prize dollars
from the change in expected pick dollars. Both simulated draft classes get five discounted annual inputs
from entry. This partial difference excludes the cost of replacing later production and any assets
or opponent gains in a real deal. It does not justify a tank recommendation.

- **App:** `streamlit run app.py` (or `Launch MaxPF.bat`); deployed on Streamlit Cloud from `master`.
- **Command line:** `python main.py --league-id <id>` or `python main.py --username <name>`; add `--next` for next season.
- **Rookie board:** the draft order is a consensus of published dynasty rookie rankings and mocks. The lists live in
  the NFL prospect model's `boards/dynasty_mocks_2027.json`, shared with its 2027 class tab, whose consensus uses the
  same rule, so the two orders match (since Nov 30, 2026). Add new lists there, then run
  `python -I tools/export_rookies.py <NFL-prospect-model clone> 2027 data/prospect_model_2027.csv`, which copies the
  model's board (NFL draft slots, values, payout prices in fields historically named for title odds) and the lists (`data/rookies_2027_consensus_sources.csv`, one row
  per player per list), and `python -I tools/consensus_board.py 2027`. Rerun both after the NFL draft, when real picks
  replace projected ones.
- **Method:** [docs/how_it_works.md](docs/how_it_works.md); design and next steps: [PLAN.md](PLAN.md).
- **Hub page:** a weekly GitHub Action in `colinpating/vibe-projects-hub` runs `tools/publish.py` for the leagues in its
  `maxpf/config.json` and commits the numbers the page at colinpating.github.io/vibe-projects-hub/maxpf/ shows.
  Colin's standing instruction (Dec 2, 2026: "Always update hub too"): when a session changes something the hub page
  shows (the page's files, `tools/publish.py`, the numbers behind it), update the hub in the same session, without asking
  first, rather than waiting for Tuesday's Action. The same goes for the Desk price export (see fit/ktc/README.md).

## Layout
| Path | What it does |
| --- | --- |
| `maxpf/sleeper.py` | Sleeper API client (small disk cache in `cache/`) |
| `maxpf/league.py` | League → simulator inputs; rebuilds each past week's MaxPF (the weekly table, and a check against Sleeper's total) |
| `maxpf/model.py` | Player levels, uncertainty, availability, weekly scatter (reads `maxpf/params.json`) |
| `maxpf/lineup.py` | Exact best-lineup math (MaxPF) and the lineup a manager would start |
| `maxpf/report.py` | Tables: pick odds, chance of each pick, MaxPF by week by team (`weekly_table`), standings and playoff scenarios (`standings`, `playoff_scenarios`) |
| `maxpf/sim.py` | Season simulator: weeks → standings → playoff bracket → draft order |
| `maxpf/schedule.py` | NFL bye weeks (nflverse schedule) |
| `maxpf/nextseason.py` | Next season: aging, chance of no games, rookies from picks, waiver floor, full season |
| `maxpf/nextmodel.py` | Next season's levels and availability (`maxpf/next_params.json`, `next_trees.json.gz`, fitted by `fit/fit_next.py`): MaxPF's form with touchdowns at usage mixed with boosted models, from nflverse data |
| `maxpf/tank.py` | Tank sell list: each of your players sold on his own and a ladder selling them together, re-simulated on the same draws; pick value from KTC Redux's spot values (`fit/ktc/current/pick_values.json`) |
| `maxpf/board.py` | Who's likely there at your picks: the consensus rookie board played out on each simulated draft order, you taking the prospect model's best |
| `data/rookies_<year>.csv` | Rookie board: consensus draft order by format, with NFL draft slots (`tools/consensus_board.py`) |
| `data/rookies_<year>_consensus_sources.csv` | The published rankings and mocks behind it, one row per player per list, copied from the prospect model's `boards/dynasty_mocks_<year>.json` (`tools/export_rookies.py`) |
| `data/prospect_model_<year>.csv` | NFL draft slots, annual points and career-adjusted payout prices for the manager’s draft. In the public formats `price_unit=payout37` identifies the price in units of $3,700. Other managers follow shuffled consensus. |
| `fit/` | Fits `maxpf/params.json` on 2012–2025 NFL data and checks the whole engine ([fit/README.md](fit/README.md)) |
| `tests/` | Lineup math vs an exact solver; playoff scenarios on made-up simulations; mock leagues built from real NFL data for end-to-end runs |

## Tests
```
python -I tests/test_lineup.py
python -I fit/backtest_next.py /path/to/nfl 2000           # one-season-ahead check
python -I fit/download.py /path/to/nfl                 # nflverse files (needs pyarrow)
python -I tests/make_mock_league.py /path/to/nfl /path/to/mock
python -I tests/run_mock.py /path/to/mock mock_sf /path/to/nfl/games.csv
python -I tests/run_mock_next.py /path/to/mock mock_sf /path/to/downloads   # next season, end to end
```

## Dynasty Desk

The hub pins two approved league IDs in `maxpf/desk.json` beside the existing config. Its presence enables the Desk and bypasses discovery. The original config and workflow stay unchanged.
The standard publish command writes `maxpf/data/desk-{sf,1qb}.json` beside
latest and history. It stages validated files outside the job's commit directory.
Check `tools/desk.py`, `fit/ktc/page/desk.cjs`, the hub companion file and the hub release check together at rollover. Past display names survive only in snapshots already published for that league.

After the weekly Redux refresh run
`python3 -I tools/copy_redux.py ../vibe-projects-hub` from this checkout.
Stage the two new `ktc-redux/basis-*.json` files with the values files in the hub.
See [the copy and checks](fit/ktc/README.md#dynasty-desk-reports).
