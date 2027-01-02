**Draft order.** Teams that miss the playoffs pick first, ordered by regular-season MaxPF, lowest first. Playoff teams
pick after them by playoff finish, champion last, except that the 5th-place game's winner picks before its loser (the
default; the leagues decide it each year, so the app's settings can turn it off). Rosters are projected as they stand
(no trades).

**Banked points.** Weeks already played come straight from Sleeper: each team's Max PF, record and points for. Only
the rest of the season is simulated.

**A week under way.** Once some of the week's games are over (four hours after kickoff), those players' points count
as Sleeper scored them, and the lineups each manager set stand: only the players still to play and the matchups still
open are simulated. A player stays on a team's list for the week once his game starts, even if he's dropped or traded
after, as Sleeper does.

**Playoff scenarios.** The standings as they stand (record, points for, the week under way so far, who each team
still plays), and for each team still in the hunt, every way its own games can go: its final record, how often that
happens in the simulated seasons and its playoff chance then. Under each, the other games that move that chance most,
with the chance if one side wins and if the other does; only gaps bigger than simulation noise are listed. Ties in the
standings go to points for, as Sleeper breaks them, so a team can win and still miss. With more than three games left,
the paths are grouped by how many the team wins.

**MaxPF by week.** A table of each team's MaxPF in every regular-season week, as it was or as projected, or as a
running season total, or as its rank that week. Sleeper reports Max PF only as a season total, so each week played is
rebuilt from Sleeper's player points for that week (the best lineup the team could have set); the check against
Sleeper's total shows how closely they add up. Weeks still to play are the average of the simulated seasons.

**Each player's level** is his expected points per game when he plays, in your league's scoring.
- Before the season: his last three seasons, weighted by games played (older seasons count less), pulled toward the
  position's average, then adjusted for age. A rookie starts from where he went in the NFL draft: for example, a
  running back taken in the top 10 starts at about 1.5× an average rostered back. The level is fitted to be right per
  game played (since Dec 13 2026): the players who end up playing more are the ones who score more, so a level fitted
  to the average player-season came up about 3% short in the games that count.
- Once Sleeper has projections for week 1 (late summer), they are blended in too, because past seasons can't show a
  new starter: about 65–80% of the weight for week 1 and about half for the weeks after it (all of week 1 and 86% after
  it for QBs). Sleeper's numbers are first put on our scale over the NFL's top players at each position, not over your
  league's rosters, since managers roster the players Sleeper likes.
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
    about half for the games after it, after its numbers are rescaled so each position averages the same as ours over
    the players Sleeper projects.
- The level is uncertain, so each simulated season draws a true level once. Stars' levels are steadier than depth
  players', so the range depends on how good he is, and it narrows as games accrue.
- Some seasons score more than others across the whole NFL (2018 about 13% above what the levels said, 2017 and 2023
  about 5% below). Each simulated season draws one such swing for every QB, RB, WR and TE together: about 4% before the
  season, shrinking as weeks are played, since the levels learn part of it from the games. It widens the MaxPF range
  without moving its middle or the draft order (Dec 13 2026).

**Availability.** Byes come from the NFL schedule. The injury report sets the next game: Out 0%, Doubtful about 1%,
Questionable about 68%. After that, each player has a chance of missing a game and of coming back, by position and by
how good the player is. Deep-bench players miss far more games than starters. In the NFL's final week starters sit
more often (rest, shutdowns). Players differ in how often they get hurt, so each simulated season draws a player's own
chance of missing around his group's: across seasons a healthy player keeps playing more than one average rate says.
Once the season is under way, a player's own record counts too: one who keeps playing misses less than others at the
same level; a deep-bench player who has been in and out misses more (a lost role lasts), while a starter's past
injuries don't count against him once he's back. A player with no injury tag who missed his team's last games has
been cleared and usually plays the next one (starting receivers and tight ends about 90% of the time, backs 68%, by
position and level), and one on a reserve list during the season often doesn't play again that season. A game counts
when the player records a stat (a throw, carry, target, return or tackle), as in the data the model is fitted on; a special-teams snap alone doesn't. Preseason, a
player who starts
healthy has a small chance of a season lost to injury (deep bench up to about 5%, starters about 1% or less); one who
starts on a reserve list stays out until coming back, with an extra chance of never playing that season. Before week 1,
a QB's role comes from the throws Sleeper projects for him: the starter plays like a starter even if his past points
are a backup's (a new starter), and another QB on a team whose starter Sleeper names plays like a backup (about 8% of
the time in week 1, and in and out after that). Deep-bench backs, receivers and tight ends play by the role Sleeper's
projection gives them, before week 1 and through the season: one Sleeper doesn't project plays under a third of his
team's games, one with a job about 80%.

**Weekly scores** are drawn from how real games scatter around a player's level, boom weeks and duds included, not a
bell curve, read at how good the player is against his position's average (a deep-bench receiver's games scatter about
twice as much as a starter's). Each table averages exactly 1 as drawn, so a player's simulated games average his level.
That matters for MaxPF, because your bench's boom weeks count.

**Each simulated week:** MaxPF is the best legal lineup in hindsight. The score that decides matchups is the lineup a
manager would start, the best one on expected points. Then come standings (wins, then points for), the playoff bracket
and the draft order.

**How well it works** (fitted and checked on 2012–2025 NFL seasons):
- Next-season points per game: the level explains 38% (QB), 43% (RB), 47% (WR) and 38% (TE) of the differences between
  players in held-out seasons, against 17–24% for last season alone.
- In season, for points per game over the rest of the fantasy regular season, the level explains 38% (QB), 53% (RB),
  51% (WR) and 44% (TE) of the differences between players in held-out seasons. Before the Nov 27 2026 refinement it
  was 35%, 51%, 50% and 43%.
- On 40 simulated 12-team leagues drafted from 2016–2025 (four a season, managers disagreeing a little in three), each
  checkpoint knowing the injury report and reserve lists as the app does, the 80% MaxPF range held the real result 82%
  of the time from the preseason and 76–82% during the season (Dec 13 2026). The ranges match how much a team's MaxPF
  varies within a season, plus a swing in scoring
  across the whole NFL from one season to the next (each simulated season draws one: about 4% preseason, 1.4% after
  week 6), which moves every team together and so doesn't change the draft order. Before Dec 13 they held 83–88%,
  being wider than the within-season spread. The old version of this app, with a fresh bell-curve draw every week
  and no injuries, held it 28% of the time.
- The chance of a top-3 pick scored 0.09 after week 6 and 0.06 after week 11 (Brier score, lower is better), against
  0.19 for a blind guess.
- Replayed on Colin's real leagues (Die Nasty 2023–2025, Super Dynasty 2025) as it would have run during those seasons
  (fit/replay/README.md): pick and playoff odds beat a blind guess from the preseason on and land close to how often
  they came true. Real rosters outplayed the projection early (about 70 points preseason, from deep-bench players and
  young players' breakouts), and moves after the projection added about 36 more. With Sleeper's week-1 projection and
  QB roles (Dec 12 2026), the preseason gap fell to about 48 points. Against the rosters as they stood at each
  checkpoint it is about 12 points preseason and 15 after week 6 since Dec 13 2026 (games counted as the model counts
  them, scatter that adds up exactly, deep-bench roles, levels per game played, each player's own injury rate, and
  players with no injury tag coming back from a miss), down from 48 and 33; what's left after week 6 is mostly games
  that rostered players play beyond the projection.
- Sleeper's week-1 projection and QB roles, for 2020–2025 before week 1: the squared miss of a rosterable player's
  points over weeks 1–14 fell 13% (QBs 28%), better in every held-out season.
- Sleeper's projection for the next game raised that accuracy further for 2020–2025: for the rest of the season, QB
  47% → 49%, RB 54% → 57%, WR 54% → 56%, TE 38% → 40% (all players, held-out seasons). Over a whole team the gain is
  small, because most of what's left in a team's MaxPF is week-to-week scatter.
- Tested and left out: matchups (opponent strength, betting lines) on top of Sleeper's projection.

**Next season (second tab).** Rosters as they stand now, no trades or pickups, each player a year older.
- Each veteran's next-season level blends MaxPF's own form and a boosted model. Their weights depend on the week.
  [KTC Redux](../fit/ktc/README.md) uses the same past-season weights for trade values. Its four fits by position
  and low-value discount apply to the tank report's later-season veteran values. Simulated scores use the blend.
  The form is this season and the
  two before, weighted by games (older seasons count less), pulled toward the position average and adjusted for age,
  with part of any touchdowns above what his usage usually produces taken off. The boosted model also sees his usage
  (targets, carries, air yards, throws), his team's scoring, his draft slot and his contract. Both are fitted for the
  point of the season the app runs at, from before week 1 to after the season, and per game played, like the level
  this season (since Dec 13 2026; before, they came up 2-5% short in the games that count).
- Each player also gets a chance of playing no games next season (retired, released or hurt all year) and his
  expected games otherwise, from his own record (his games over his teams' games, last three seasons), his draft slot
  and NFL years, each mixed with a boosted model. Players nflverse doesn't have get the form alone and a chance of
  no games by position, age and level.
- In each simulation, this season's finish sets the rookie-draft order (and traded picks follow their owners).
  Picks go down a consensus of published dynasty rookie rankings and mock drafts for this league's format: Draft
  Sharks, Dynasty Nerds, RotoBaller and KeepTradeCut, superflex and 1QB lists (superflex leagues use the superflex
  order, TE premium or not). A player's consensus is his average spot across that format's lists; a list too short to
  reach him counts him just past its end. In an [optional experiment](../fit/draft_order/README.md), opponents also use
  the NFL projection for that position and format. Slots inferred from the same fantasy ranks get no extra vote.
  Each simulation shuffles the order a little, because managers rank
  differently: roughly as much as those lists disagree with each other. A rookie's year-one level comes from his
  projected NFL draft slot (the NFL prospect model's consensus big-board rank; for the few players it doesn't have,
  estimated from his place at his position in the dynasty consensus). For example, a running back taken in the top 10
  starts at about 1.5× an average rostered back.
- Your draft board and the next-season simulation use the same choices. At every pick you own, including traded
  picks, take the highest remaining [career-adjusted payout price](../fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft)
  in your league format. The price uses the same money-weighted replacement levels as veteran prices. It counts five
  seasons with one adjustment for years 6–10 and divides each later season by another 1.08. Ties go in consensus order. Unrated prospects follow rated ones. Without a usable
  personal board everyone follows the same opponent rule. The original slot determines the order, including the
  reversal of even rounds in a snake draft. Until NFL destinations are known each pick gets a separate random
  bye per simulated schedule. Two picks can still draw the same week.
- **Trade back** asks what happens if the most frequent target is still there and you sell this pick. Keep every
  pick already made, then let the buyer and the intervening managers follow the same opponent rule. For a move
  from 1.05 to 1.07 the player must get past both 1.05 and 1.06. Only count drafts where the player got to 1.05
  and the destination exists. The sample size can differ for two and four picks back. These are estimates before
  the draft. They do not know the actual picks made on draft night or value the compensation offered.
- **Rookies for your roster** (hub page): for each of the consensus top 30 (plus the prospect model's top 12), your
  title odds and MaxPF next season with him on your roster against without him, no other rookies drafted, on the same
  simulated seasons (each player gets his own random draws, so the only difference is him). His first season comes from
  his position and projected NFL draft range, so players in the same range tie. Draft dollars estimate discounted lifetime earnings
  on an average roster. Rookie and veteran forecasts have separate conversion rates. The next-season simulation estimates
  the change in championship probability for your roster separately.
- Teams keep one waiver option at each of QB, RB, WR and TE. Cuts, taxi promotions and limited waivers remain
  [separate experiments](../fit/ROSTER_REPLAY.md).
- **Starter PF** counts the lineup chosen before games. In each simulated season a manager starts with preseason
  expectations and updates them using prior active games, including scoreless appearances. Missed games add no
  evidence. Rookies and veterans use separate weights. Waiver slots, kickers and defenses retain their priors.
  **MaxPF** uses the highest-scoring legal lineup in hindsight. Only starter points decide matchups.
- **Draft impact** repeats each regular season with every rookie pick scoring zero. Waivers, schedule, byes
  and random draws stay fixed. The difference in each total is the net contribution of picks a team owns.
  A rookie can displace a higher scorer in a submitted lineup, so the starter difference can be negative.
  The [historical replay](../fit/ROOKIE_LIFT.md) checks lineup decisions and rookie contributions separately.
- Next season's schedule and byes aren't out yet, so they're random.

Earlier version. On simulated leagues projected from the end of each of 2016–2023, the next season's real MaxPF fell
inside the 80% range 81% of the time. The typical miss was 215 points, against 244 for "same as this season" and 296
for ignoring aging and retirements, and the ranking matched better (0.34 against 0.25). A year out, the pick order is
very uncertain: the chance of a top-3 pick scored 0.17, against 0.19 for a blind guess. The December 2026 version
(levels and availability above), on 90 leagues projected from the end of each of 2016–2024 with inputs fitted without
that season or those players: typical miss 196 against 202 for the version before, ranking 0.43 against 0.41, and
better pick odds. With the Dec 13 2026 engine (scatter that adds up exactly, levels per game played): typical miss
201, about 43 points a team low on average (29 before), nearly all of it one season (2018, when scoring jumped across
the NFL; the other eight seasons average 17 low), the real result inside the 80% range 80% of the time, pick odds the
same within noise. Player by player, its error in points a game is 3% lower after the season and 5–14% lower during it
(the old one used settings fitted on whole seasons), and in games played 16–25% lower.
