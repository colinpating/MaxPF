**Draft order.** Teams that miss the playoffs pick first, ordered by regular-season MaxPF, lowest first. Playoff teams
pick after them by playoff finish, champion last. Rosters are projected as they stand (no trades).

**Banked points.** Weeks already played come straight from Sleeper: each team's Max PF, record and points for. Only
the rest of the season is simulated.

**Each player's level** is his expected points per game when he plays, in your league's scoring.
- Before the season: his last three seasons, weighted by games played (older seasons count less), pulled toward the
  position's average, then adjusted for age. A rookie starts from where he went in the NFL draft: for example, a
  running back taken in the top 10 starts at about 1.5× an average rostered back.
- During the season, that preseason level is blended with this season's games:
  - Recent games count more. A game six games back counts half as much as last week's.
  - This season's scoring leans partly on usage: the points a player's targets, carries and throws usually produce
    (nflverse's expected-points model). A run of touchdowns on few touches says less about next week than the touches
    do. Usage gets about 40–50% of the weight for QBs, RBs and WRs and about 60% for TEs.
  - The preseason level counts as a few games (about 3–7), and fewer when it rests on little history, such as a backup
    QB's or a rookie's. So this season takes over as games pile up.
  - A player who hasn't played yet once the season is under way is marked down. Such players score about 70–80% of
    their preseason level when they do play. For the best players it's about 95%.
  - Sleeper's projection for the next game is blended in for players without an injury tag. Sleeper knows news,
    depth charts and matchups that games so far can't show. It gets about 60–90% of the weight for that game and
    about half for the games after it, after its numbers are rescaled so each position averages the same as ours.
- The level is uncertain, so each simulated season draws a true level once. Stars' levels are steadier than depth
  players', so the range depends on how good he is, and it narrows as games accrue.

**Availability.** Byes come from the NFL schedule. The injury report sets the next game: Out 0%, Doubtful about 1%,
Questionable about 67%. After that, each player has a chance of missing a game and of coming back, by position and by
how good he is. Deep-bench players miss far more games than starters.

**Weekly scores** are drawn from how real games scatter around a player's level, boom weeks and duds included, not a
bell curve. That matters for MaxPF, because your bench's boom weeks count.

**Each simulated week:** MaxPF is the best legal lineup in hindsight. The score that decides matchups is the lineup a
manager would start, the best one on expected points. Then come standings (wins, then points for), the playoff bracket
and the draft order.

**How well it works** (fitted and checked on 2012–2025 NFL seasons):
- Next-season points per game: the level explains 39% (QB), 44% (RB), 47% (WR) and 38% (TE) of the differences between
  players in held-out seasons, against 17–24% for last season alone.
- In season, for points per game over the rest of the fantasy regular season, the level explains 39% (QB), 53% (RB),
  51% (WR) and 44% (TE) of the differences between players in held-out seasons. Before the Nov 27 2026 refinement it
  was 35%, 51%, 50% and 43%.
- On simulated 12-team leagues drafted from each of 2016–2025, the 80% MaxPF range held the real result 79% of the
  time from the preseason and 84–88% during the season. The old version of this app, with a fresh bell-curve draw
  every week and no injuries, held it 28% of the time.
- The chance of a top-3 pick scored 0.10 after week 6 and 0.06 after week 11 (Brier score, lower is better), against
  0.19 for a blind guess.
- Sleeper's projection for the next game raised that accuracy further for 2020–2025: for the rest of the season, QB
  47% → 49%, RB 54% → 57%, WR 54% → 56%, TE 38% → 40% (all players, held-out seasons). Over a whole team the gain is
  small, because most of what's left in a team's MaxPF is week-to-week scatter.
- Tested and left out: usage data for next season's level (last season's points already carry it), and matchups
  (opponent strength, betting lines) on top of Sleeper's projection.

**Next season (second tab).** Rosters as they stand now, no trades or pickups, each player a year older.
- Each veteran's next-season level comes from this season and the two before, the same way as the preseason level.
- Each player also gets a chance of playing no games next season (retired, released or hurt all year), by position,
  age and level. Deep-bench players 33 and older are gone about half the time; starters rarely are.
- In each simulation, this season's finish sets the rookie-draft order (and traded picks follow their owners).
  Picks go down a consensus of published dynasty rookie rankings and mock drafts for this league's format: Draft
  Sharks, Dynasty Nerds, RotoBaller and KeepTradeCut, superflex and 1QB lists (superflex leagues use the superflex
  order, TE premium or not). A player's consensus is his average spot across that format's lists; a list too short to
  reach him counts him just past its end. Each simulation shuffles the order a little, because managers rank
  differently: roughly as much as those lists disagree with each other. A rookie's year-one level comes from his
  projected NFL draft slot (the NFL prospect model's consensus big-board rank; for the few players it doesn't have,
  estimated from his place at his position in the dynasty consensus). For example, a running back taken in the top 10
  starts at about 1.5× an average rostered back.
- On the hub page, your own picks go down the NFL prospect model's board for the league instead (its value at the
  replacement levels measured for that league), since that's the board you'd draft from; everyone else's follow the
  consensus.
- **Rookies for your roster** (hub page): for each of the consensus top 30 (plus the prospect model's top 12), your
  title odds and MaxPF next season with him on your roster against without him, no other rookies drafted, on the same
  simulated seasons (each player gets his own random draws, so the only difference is him). His first season comes from
  his position and projected NFL draft range, so players in the same range tie. Beside it, the prospect model's title
  odds for him: what he'd add to an average team over his first three seasons (its title_ fields).
- Each team can always add a waiver-level player at any position.
- Next season's schedule and byes aren't out yet, so they're random.

How well it works: on simulated leagues projected from the end of each of 2016–2023, the next season's real MaxPF fell
inside the 80% range 81% of the time. The typical miss was 215 points, against 244 for "same as this season" and 296
for ignoring aging and retirements, and the ranking matched better (0.34 against 0.25). A year out, the pick order is
very uncertain: the chance of a top-3 pick scored 0.17, against 0.19 for a blind guess.
