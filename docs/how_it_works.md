**Draft order.** Teams that miss the playoffs pick first, ordered by regular-season MaxPF, lowest first. Playoff teams
pick after them by playoff finish, champion last. Rosters are projected as they stand (no trades).

**Banked points.** Weeks already played come straight from Sleeper: each team's Max PF, record and points for. Only
the rest of the season is simulated.

**Each player's level** is his expected points per game when he plays, in your league's scoring.
- Before the season: his last three seasons, weighted by games played (older seasons count less), pulled toward the
  position's average, then adjusted for age.
- During the season: that preseason level blended with this season's points per game. The preseason level counts as
  about 4 games for RBs and 6–7 for QBs, WRs and TEs, so this season takes over as games pile up.
- The level is uncertain, so each simulated season draws a true level once, with a narrower range as games accrue.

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
- In season the blend beats either piece alone. For WRs after week 6, it explains 50%, against 39% for the preseason
  level and 27% for this season's points.
- On simulated 12-team leagues drafted from each of 2016–2025, the 80% MaxPF range held the real result 85% of the time
  from the preseason and about 89% during the season. The old version of this app, with a fresh bell-curve draw every
  week and no injuries, held it 28% of the time.
- The chance of a top-3 pick scored 0.10 after week 6 and 0.07 after week 11 (Brier score, lower is better), against
  0.19 for a blind guess.

**Next season (second tab).** Rosters as they stand now, no trades or pickups, each player a year older.
- Each veteran's next-season level comes from this season and the two before, the same way as the preseason level.
- Each player also gets a chance of playing no games next season (retired, released or hurt all year), by position,
  age and level. Deep-bench players 33 and older are gone about half the time; starters rarely are.
- In each simulation, this season's finish sets the rookie-draft order (and traded picks follow their owners).
  Picks go down the NFL prospect model's board for this league's format, with some shuffle because other managers
  rank differently. A rookie's year-one level comes from his projected NFL draft slot. For example, a running back
  taken in the top 10 starts at about 1.5× an average rostered back.
- Each team can always add a waiver-level player at any position.
- Next season's schedule and byes aren't out yet, so they're random.

How well it works: on simulated leagues projected from the end of each of 2016–2023, the next season's real MaxPF fell
inside the 80% range 81% of the time. The typical miss was 215 points, against 244 for "same as this season" and 296
for ignoring aging and retirements, and the ranking matched better (0.34 against 0.25). A year out, the pick order is
very uncertain: the chance of a top-3 pick scored 0.17, against 0.19 for a blind guess.
