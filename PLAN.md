# MaxPF rebuild plan (Nov 2026)

## What the tool answers
1. **In season:** where each team's next rookie-draft pick will land.
2. **One season ahead:** what each team's MaxPF looks like next season, and so where its pick a year later lands.

## League rules the tool follows (Colin, Nov 27 2026)
- Teams that miss the playoffs pick first, ordered by regular-season MaxPF, lowest first.
- Playoff teams pick after them, ordered by playoff finish (champion last), except that the 5th-place game's winner
  picks before its loser. Colin, Dec 12 2026: usually so, but decided year by year, so it's a setting (default on).
- Rosters are projected as they stand. No trades are modeled.
- Taxi players count toward Max PF (Sleeper's rule). IR is checked by rebuilding past weeks and matching Sleeper's own Max PF.

## One engine, two horizons
Every player gets a **level**: league points per game when he plays.
- **Preseason level:** his recent seasons weighted by games played (older seasons count less), pulled toward the
  position average by a fixed number of "average games", then adjusted for age. Rookies start from a position prior.
  Fitted per game played (since Dec 13 2026), since the simulator multiplies it by the games he plays.
- **In-season level:** the preseason level blended with this season's points per game, with the preseason level
  counting as a fixed number of games.
- The level is uncertain. Each simulated season draws a true level once (narrower as games accrue), and one
  season-wide swing in scoring on every QB, RB, WR and TE (some seasons score more across the NFL; Dec 13 2026).
- **Availability:** byes from the NFL schedule. Next week from the injury report. After that, a chance of missing each
  game and of coming back, by position and tier, from past seasons, with the NFL's final week on its own (starters
  rest) and, in season, each player's own record this season counting too. Each simulated season draws a player's own
  miss rate around that (players differ in how often they get hurt). Deep-bench backs, receivers and tight ends by the
  role Sleeper's projection gives them. A game counts when there's a stat line, as in the fit (Dec 13 2026).
- **Weekly score:** level times a draw from how real games scatter around a player's level (boom weeks and duds), by
  position and level ÷ position average, averaging exactly 1 as drawn (Dec 13 2026).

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

**December 18 scope.** [Redux](fit/ktc/README.md) uses four position-specific fits for veteran points above replacement. Its low-value adjustment belongs to trade values. Keep the weekly simulation separate after the [next-season scoring check](fit/README.md#december-18-next-season-aging-check). The November trade entries below describe the earlier baseline.

- Level (since Dec 1 2026, `maxpf/nextmodel.py`): a fitted mix of preseason form with touchdowns at usage and a boosted model
  (usage, team scoring, draft slot, contract), fitted for the week the app runs at. Fitted per game played since
  Dec 13 2026, as the preseason level is.
- Retirement and attrition: chance a player is gone next season and his games otherwise, from his own availability,
  draft slot and NFL years mixed with boosted models (by position, tier and age for players nflverse doesn't have).
- Rookies follow the simulated draft order and pick ownership. Opponents follow shuffled public consensus.
  The [adjustment for independent NFL projections](fit/draft_order/README.md) remains experimental. The pick report and next season use the same highest remaining [career-adjusted payout
  price](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) for your picks. The rookie's first-year level comes from his position and projected NFL draft slot
  (`colinpating/NFL-prospect-model`).
- Free agents' landing spots are unknown in November, so their ranges widen rather than guessing. Rerun after free
  agency, the NFL draft, the rookie draft and the schedule release.
- The [roster experiment](fit/ROSTER_REPLAY.md) applies cuts, taxi eligibility and waiver limits before scoring.
  Keep all four waiver options. The [trade and waiver replay](fit/MOVEMENT.md) did not justify predicting future trades or removing access for rebuilding teams.
- [Weekly lineup decisions](fit/ROOKIE_LIFT.md) use earlier simulated games. Export starter PF and MaxPF with
  and without drafted rookies, the signed differences, MaxPF ranges and each team's odds for every draft slot.

## How we know it works
- Player model: held-out seasons, one at a time; an input stays only if it beats the simpler baseline.
- Whole engine: simulated leagues drafted from past seasons, projected preseason and at weeks 6, 9 and 11, against the
  MaxPF those rosters actually produced. Ranges should hold the outcome as often as they claim.
- League replay (since Dec 12 2026, `fit/replay.py`, fit/replay/README.md): the app's engine run on Colin's completed
  league-seasons as it would have run during them, scored against what happened.

## Not used
- Mike Clay / ESPN projections (removed).
- Dynasty trade values: they price long-term value, not next season's points.
- Market projections, Vegas totals and redistributing a hurt teammate's touches: challengers to test later.

## Status (Nov 27 2026)
- Done: the in-season engine (banked Max PF + simulation, pick odds under the league rule) and the next-season view
  (second tab). Fitted and checked on 2012–2025 NFL data: `fit/README.md`.
- First real run (cpdodger's two leagues, through week 11): rebuilding Max PF from Sleeper's weekly player points
  matched Sleeper exactly for 22 of 24 teams; the other two were 1.7 and 5.9 points short over 11 weeks. Projections
  start from Sleeper's own Max PF, so those gaps don't move the numbers.
- Divisions: division winners make the playoffs and take the top seeds, as Sleeper does. Fixed Dec 12, 2026: in season
  the loop over Sleeper's weekly projections reused the league settings' variable, so every run from Nov 29 to Dec 9
  loaded with no divisions, no median game and 4 rookie rounds (Die Nasty has 2 divisions; both leagues draft 5 rounds).
  tests/test_league_settings.py checks it; KTC Redux's pick values now take the rounds from latest.json too.
- Refined Nov 27 2026 (fit/README.md): in season, usage-based expected points (nflverse ffopportunity), recent games
  weighted up, the preseason level counting for less when it rests on little history, a mark-down for players who
  haven't played yet; level uncertainty by tier, with the in-season narrowing matched to real spreads; rookies start
  from their NFL draft slot. Held-out in-season R2 up 1-4.5 points; on 50 paired simulated leagues the MaxPF miss
  fell at every checkpoint. Usage data didn't help next season's levels, so it's in-season only.
- Weekly page: `tools/publish.py` writes JSON for the hub page (vibe-projects-hub `maxpf/`), run every Tuesday by that
  repo's GitHub Action. It lists the picks the user owns and who holds their own 1st.
- Nov 29 2026: on the page, the user's own picks next season go down the NFL prospect model's board for the league
  (values at the replacement levels measured for it); "Rookies for your roster" shows what each top rookie adds to the
  user's next-season title odds and MaxPF (`nextseason.rookie_adds`). Each player now gets his own random game draws,
  so with/without comparisons differ only by the player added.
- Nov 29 2026 (night): a separate dynasty tool, not part of the MaxPF engine: `fit/ktc` values every rostered player and
  pick in both leagues in title odds over 2027-31 (comparable players' seasons at the measured levels, recalibrated to
  the title odds MaxPF's replays measured, the unit the prospect model's title odds use), sets KTC (TE+) against it and
  scores trades through both teams' lineups, on a claude.ai page ("Dynasty trade check"). `tools/publish.py` now writes
  every team's roster and who owns the next two drafts' picks into latest.json for it. The page is a snapshot: rebuild
  it after rosters change (fit/ktc/README.md).
- Nov 30 2026: the trade check counts short runs for less (Jonah Coleman, a 4th-round rookie with six games, had come
  out the No. 2 back) and recalibrates players in their first two seasons by draft round; later seasons count 8% less a
  year (Colin); and `fit/contender.py` measured the contender edge (a top-four team gets 8-14% more title odds from the
  same points, the weakest two 11-36% less), shown under each trade for 2027.
- Nov 30 2026 (evening; Colin: "we're being overly quick to reject potential improvements... be thoughtful about how
  you're testing best possible version"): `fit/ktc/fair_test.py` re-tests every projection idea on one held-out design
  with its own recalibration, on trade accuracy and squared error. Adopted: half Marcel-style (every position, RBs too)
  and half a boosted tree model (`fit/ktc/boosted.py`: usage, draft pick, contract, team scoring), trade accuracy 85.8%
  to 86.7% (Super Dynasty) and 85.9% to 86.7% (Die Nasty), squared error -3.9% and -4.3%; RBs past 28 get their own age
  multiplier. Age curves, the points-a-game split and the big-season curve stay out (fit/ktc/README.md, "Fair tests"). Then (same evening) age, tested several ways: one rule for
  every position's fade, dropping recal's age bands, one aging curve per position and bending the projection's own age
  fits all tied or lost; backs' multiplier by finer bands past 28 (29.5-31 had produced a quarter of their projection)
  was adopted: Christian McCaffrey 12.4 to 6.2 in Super Dynasty.
- Nov 30 2026 (night): a level-by-age term (stars' level carrying forward less as they age) and a multiplier for old
  stars in the calibration tied held out; kept out. KTC's full lists replace its top 47 (Colin: "A lot of players don't
  show a ktc value... Also no scatter for die nasty?"): `fit/ktc/ktc_lists.py` reads a public daily scrape of all of
  KTC's pages, superflex and 1QB, so every rostered player but six deep backups and every pick has a KTC value in both
  leagues (TE+ in Super Dynasty, 1QB in Die Nasty), against a curve of what KTC pays (lowess on the square root of title
  odds; a straight line no longer fits the whole list), and the page's KTC chart, trade-box totals and table columns
  cover Die Nasty too.
- Nov 30 2026 (late night): the trade check refreshes every week (Colin: "add a regular refresh with the rest"):
  `fit/ktc/refresh.sh` rebuilds it from nothing in about four minutes (latest games, rosters, prospect values, pick
  odds, KTC), the NFL week now read from the data (`nflweek.py`); a scheduled task runs it Wednesday mornings through
  January 20, 2027, publishes the page, commits `fit/ktc/current/` and sends Colin what moved. Before 2027: rebase the
  projections on the 2027 season (the class drafted, a new five-season horizon).

- Dec 1 2026 (Colin: "Can we learn anything from our trade model that's worth incorporating into our max pf model?"):
  every trade-check idea tested at its best on one held-out design (`fit/next_fair.py`, fit/README.md, "What the trade
  check teaches"). Worth it: each player's own availability for next season's games (games error -17%, -25% with a
  boosted games model) and the boosted model mixed half and half with the level (points a game -3%, 11 of 11 seasons);
  in the whole engine, 90 paired leagues, next-season MaxPF miss 202 to 197 and the draft slot odds a little better. Not
  worth it: touchdowns at usage, the young players' draft-round factor, backs' age bands near 30, recalibration by age, the
  top pulled in, QBs' recent form.
- Dec 1 2026 (Colin: "Yes to both. I also like the idea of adding touchdowns based on usage for consistency."): in the
  app (`fit/fit_next.py`, `maxpf/nextmodel.py`; fit/README.md, "In the app"). The level with touchdowns at usage, half
  and half with the boosted model; every model fitted at seven points of the base season (before week 1 to after the
  season) and interpolated by week: held out, points a game -14% before week 1 to -3% after the season against what the
  app did, games -16% to -25%, season points -11% to -15%, 11 of 11 seasons each. Availability fixed for young players
  (draft slot and NFL years, and a boosted no-games classifier): the first version gave young picks fringe players'
  odds of no games. Whole engine, 90 paired leagues: MaxPF miss 202 to 196, bias -48 to -29, slot log score +0.021 +-
  0.018. The app needs pyarrow now (contracts).
- Dec 6 2026 (Colin: "can you show an in season weekly view of max pf per week by team"): "MaxPF by week" in the app's
  this-season tab, replacing the remaining-weeks table: every regular-season week by team, weeks played rebuilt from
  Sleeper's player points (Sleeper gives Max PF only as a season total) and weeks left projected, shown per week, as a
  running total or as the week's rank (`report.weekly_table`). Also printed by `main.py` and written to latest.json as
  `weekly` (`tools/publish.py`), which the hub page shows the same way since Dec 7 (vibe-projects-hub, `maxpf/`).
- Dec 7 2026 (Colin: "Can you run the real time for this week"): a week under way counts what's already happened
  (`league.live_games`, `league.live_lineups`, `Season.live`, `Player.fixed`): a game is final four hours after kickoff
  (nflverse schedule); its players score what Sleeper's live matchup lists give them (on the team's list for the week,
  else nothing), players dropped or traded after kickoff stay on their old team's list for that week (as Sleeper keeps
  them; checked on both leagues' drops this season), the lineups as set decide the matchups, and those games count in the
  players' levels. Only the players still to play and the open matchups are simulated. Mock league, every game final:
  the week's MaxPF and started points equal the rebuild from Sleeper's lists and Sleeper's matchup points exactly.
- Dec 7 2026 (Colin: "Show the playoff scenarios on the hub page", after asking why "win and in" was only 46%):
  playoff scenarios (`report.playoff_scenarios`, `report.standings`, `Result.games`). The standings as they stand, and
  for each team between 0.5% and 99.5%: each way its own games can go (every path up to three games, else by wins), how
  often and its playoff chance then; under each, the other games that move it most, at least 3 points and three
  standard errors apart so noise stays out. In the app's this-season tab, printed by `main.py`, and written to
  latest.json as `scenarios`, which the hub page shows with a team picker. Super Dynasty, week 13 under way:
  cpdodger lose 13/win 14 85% (Team 5 over Team 1 91% vs 72%, Team 8 over Team 10 97% vs 79%), lose both 0%;
  the miss after a win is the points-for tiebreak.
- Dec 12 2026 (PLAN item 2): league replay (`fit/replay.py`, `fit/replay_players.py`, fit/replay/README.md). Die Nasty
  2023-2025 and Super Dynasty 2025 projected as the app would have run before week 1 and after weeks 4, 6, 9, 11 and 13
  (rosters, record and banked MaxPF from Sleeper; NFL teams and injury tags from nflverse's weekly rosters and reports),
  scored against what happened. Pick and playoff odds beat a blind guess from preseason on and look calibrated (draft
  slot log score -2.12 preseason, -1.59 after week 6, -1.10 after week 13, blind -2.48; playoffs Brier 0.20 / 0.11 /
  0.02 against 0.25). MaxPF ran low: the engine under-projected the rosters it was given by 113 points preseason and 56
  after week 6 (moves after the checkpoint add 36 and 19), nearly all of it games that rostered players played beyond
  what the availability chain expected. Fixed the same day (Colin: "Shouldn't we fix that part about missing games?";
  fit/README.md, "Availability refit"): the chance of losing the season is fitted on players healthy at week 1 (it had
  counted the already hurt twice), the NFL's final week has its own rates, and in season each player's own record
  counts, shrunk toward the tier by 16 games. Held out by season: preseason games bias -0.46 to -0.14, squared miss
  better in 9 of 11 seasons. Replay after: -70 and -36, the real total inside the 80% range 77% and 83% of the time (was
  71% and 75%), odds unchanged within noise. Simulated leagues given the app's injury information: preseason bias -81 to
  -29, 80% range 76% to 84%. Draft order: in all four real drafts the 5th-place game's winner picked 7th and its loser
  8th; now the default and a setting (`Season.fifth_winner_first`, a checkbox in the app, `main.py --fifth-loser-first`,
  the hub config's `fifth_place_winner_first`), and the hub page says which rule it used. Die Nasty's draft after 2023
  went by record at picks 5-6.
- Dec 12 2026 (Colin: "Ok to both", the replay's breakout follow-up; `fit/fit_role.py`, fit/README.md "Sleeper before
  week 1 and QB roles"): the replay's preseason misses were mostly role changes (backup QBs named the starter, young
  backs and receivers who took a job), which Sleeper's depth charts know and past seasons can't. Before week 1 the app
  now blends Sleeper's week-1 projection into the level (`params['sleeper_pre']`, rescaled over the NFL's top players
  by our level), and a QB's role comes from Sleeper's projected throws: a starter (20+) gets the chain at tier 1 or
  above, another QB on a team whose starter Sleeper names plays at backup rates (`params['qb_role_pre']`; on a team with
  no starter named, the tier chain; skipped while fewer than 24 teams have one, as in the early offseason, when
  Sleeper's entries carry no stats). Held out by season 2020-2025, squared miss of rosterable players' points in
  weeks 1-14: -13% (QBs -28%), better in all six seasons. Replay preseason: kept-roster bias -70 to -48 (-51 with the
  values fitted on 2020-2022 only), real total inside the 80% range 77% to 81%, odds within noise. In season, Sleeper's
  next-game projection is now rescaled over the players it projects, as fitted, not over the league's rosters (which
  managers fill with the players Sleeper likes, so the rescale took back its lift): replay bias after week 4 / 6 -46 /
  -36 to -39 / -33, odds within noise. Caveat: top-12 QBs come out about 11 points low over weeks 1-14 before week 1.

- Dec 12 2026 (Colin: "1-4 and 6" from a list of ways to make the dashboards more actionable): two new views, both in
  latest.json and on the hub page.
  - Tank sell list (`maxpf/tank.py`, `sell_list`): for each of your players, the same simulation with him off your roster
    (level 0, gone every week; everyone else's draws stay the same, so differences are paired), and what that does to
    your expected pick, your playoff and title odds, and the title odds your own picks are worth in that draft (KTC
    Redux's `pick_values.json`, by slot). Net = pick value gained minus title odds lost, each with a standard error. Then a
    cumulative ladder: sell the players who cost the fewest real points per MaxPF point first (bench and depth), re-simulated
    after each sale, until pick 1 is 99%. Each row also shows the later-season title odds the sold players carry (KTC
    Redux's per-season values), because the net assumes a sale returns that value; a full tank sells a lot of it. Also
    "skip waivers" (your waiver floor set to nothing) as a lever. This season only before the trade deadline
    (`trade_deadline` from Sleeper); next season always. Super Dynasty next season, 4000 sims: base pick 5.9, full ladder
    1.03 after 21 sales for +6.0 ± 0.3 title odds in the 2028 pick, the first 14 (bench and depth) to 3.2 for +3.2; skipping waivers
    +0.9. Die Nasty: base 6.9, full ladder +4.3, skipping waivers +0.2. One starter on his own is about even or worse.
    The sim's title loss for a player is about half KTC Redux's first-season value for him (a weaker team uses him less),
    so the two aren't mixed in the net.
  - Board at your picks (`maxpf/board.py`, `at_my_picks`): the consensus board played pick by pick with the mock
    noise `next_season.build` uses (rank + N(0, 1.5 + 0.2 x rank)), other teams taking the lowest noisy rank and you the
    model's best title odds (prospect model, `board_titles`), over your expected slots. For each pick you own: who is
    there how often, who you'd take, where each usually goes and the latest pick he's still there 80% of the time
    (consensus only, so your own picks don't move it), with hints to trade back or up.
  - latest.json rows (`rows_now`, `rows_next`) also carry `title` (share of sims a team wins the title); KTC Redux's
    contend-or-rebuild card reads next season's playoff and title odds and pick from it (`roster_titles.py`, `maxpf_next`).

- Dec 13 2026 (Colin: fix the adding-up together with the deep-bench games, held out first): games counted by a stat
  line in the app as in the fit (`scoring.stat_line`; Sleeper's flag counts special-teams snaps), game-scatter tables
  read at level ÷ position average that average exactly 1 as drawn (`Season.pool`, `model.scatter_table`), deep-bench
  RB/WR/TE roles from Sleeper's projection before week 1 and in season (`depth_role_pre`, `depth_role_in`), the
  preseason level fitted per game played (`fit/levels.py`; every other fitted value rerun on it), each player's own
  miss rate drawn per simulated season (`Player.miss_n`, `model.miss_spread`; next season keeps fixed rates), and 2015
  left out of the roster-status fits (incomplete nflverse rosters), a season-wide swing in scoring in every simulated
  season (`Season.swing_sd`, `model.season_swing`: sd 4.4% preseason, shrinking as weeks are played), and next
  season's level fitted per game played as well (`next_fair.level_rows`, refit at every cut into next_params.json and
  next_trees.json.gz; it ran 2-5% short per game played, which the old tables had covered). Replay kept-roster bias
  -48 / -33 to -12 / -22 (preseason / after week 6), miss better at every checkpoint, odds within noise. Simulated
  leagues, paired: typical miss within noise, after week 6 bias -12 to -23, odds unchanged, 80% ranges hold 77-79%.
  Next season a year ahead: bias -43 (Dec 12 engine -29; -71 before the per-game refit), squared miss within noise of
  Dec 12, ranges 80%; the -43 is mostly 2018 (-251; the other eight seasons -17). fit/replay/README.md and
  fit/README.md have the details.
- Dec 13 2026, evening (Colin: "isn't that still consistently low"): next season isn't (low in 5 of 9 seasons, and a
  held-out correction didn't help), but in season after week 6 it was (-24 a team, 8 of 10 simulated seasons, all four
  replayed). Cause: games of players with no injury tag. A player with no tag back from a miss now gets a fitted chance
  of playing the next game (`model.back_game`, `return_play`: by position, tier, games missed and whether he has played
  that season; the chain had given 28-47% where tier-1 receivers came back 90%), the healthy rate comes from players on
  a team (`status_play.healthy` by position; it had counted players moved to a reserve list), a starter's past misses
  no longer raise his miss rate (`own_miss_weight` [1, 0, 0]), and a player on a reserve list in season gets a chance of
  no more games (`model.reserve_out_now`). Held out: games' squared miss down in 9-10 of 10 seasons. 40 simulated
  leagues (`backtest_pair.py REPS=4`): after week 6 -23 -> -12 (squared miss -547 +- 385), week 9 -10 -> +3, week 11
  -7 -> +2, odds and ranges unchanged within noise. Replay kept-roster after week 6 -22 -> -15 (all four
  league-seasons less low), slot log score the same within noise.

## Next
1. Follow the [rookie refresh guide](tools/ROOKIE_SYNC.md) as new rankings and mocks come out. After the NFL draft (late April), real
   draft slots replace projected ones, and post-draft rankings replace these. After the rookie draft, the rookies are on
   rosters and the board is no longer needed.
2. From the league replay (fit/replay/README.md, "Next"): in season after week 6 MaxPF still leans low (−12 a team in
   the simulated leagues, 7 of 10 seasons, not distinguishable from zero; -15 in the replay): rookies' games
   (rookies aren't in the availability fit) and the deep bench where there are no Sleeper roles; reserve-list starts
   projected 0.5-0.9 games high preseason; QB roles in season against the level with Sleeper's in-season blend; score
   2026 once it's complete (also a tenth season for the next-season check). Done Dec 13: deep-bench games counted as
   the fit counts them and the adding-up's upward bias, fixed together; season-wide swings in the ranges; next season's
   level per game played; next season's remaining −43 a team checked (mostly 2018's scoring surge, −43 ± 63 over nine
   seasons; fit/README.md); in-season games of players with no injury tag (players coming back from a miss, the
   healthy rate, starters' miss record, reserve lists in season: fit/README.md, "Players on a team with no injury tag").
3. Challengers to test on held-out seasons: a hurt teammate's touches going to his backup, in-season waiver pickups
   for next season, route data (Fantasy Points Data exports; no API) for next season's WR/TE levels, and his team's
   passer next season (Dec 4, 2026, in the trade check: backs and receivers whose team starts a passer a point a game
   worse, or a rookie, produced about 10% less in season 1 and caught up in season 2, so five-season values didn't
   move; MaxPF needs only season 1, so test it here once 2027's starters are known; fit/ktc/qb_test.py). Tested and not
   used (fit/README.md): opponent strength and betting lines. Used since Nov 29 2026: Sleeper's projection for the
   next game (rescaled, players without an injury tag); since Dec 12 2026 also before week 1, with QB roles.
4. Rookie first-season levels come from position and projected NFL draft range, so "Rookies for your roster" ties
   players in the same range (Jeremiah Smith and Charlie Becker, say). Challenger: the prospect model's own
   first-season projection for each player; test it on past rookies' first seasons before switching.
5. Next season's pool average early in the season is this season's top players so far, which is noisy (the form's R2
   dips after week 6 below week 3's, which uses last season's). Challenger: a blend of the two by games played.
6. Done Dec 13 2026: late in the season the MaxPF range was a little wide (88% inside an 80% range after week 11). The
   ranges now match the within-season spread (fit/README.md, "Whole-engine check"); see item 2 for what's left.
