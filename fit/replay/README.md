# League replay (Dec 12, 2026)

PLAN.md "Next" item 2: run the app's own engine on past seasons of Colin's real leagues, as it would have run during
those seasons, and score what it said against what happened. `fit/replay.py` does it; `fit/replay_players.py` traces
where the MaxPF miss comes from player by player, and `fit/replay_split.py` splits each team's miss between the players'
projections and the adding-up. Tests: `tests/test_replay.py`.

    python3 -I fit/replay.py cpdodger 2000          # every completed season, checkpoints 0,4,6,9,11,13,14 (~1 min cached)
    python3 -I fit/replay.py --score                # the tables again from the saved files
    python3 -I fit/replay_players.py cpdodger 0,6   # player by player: expected against scored
    python3 -I fit/replay_split.py cpdodger 2000    # team miss split: player projections, adding up, moves (~5 min)

Seasons: every completed season reachable through `previous_league_id` from the user's current leagues: Die Nasty 2023,
2024 and 2025, Super Dynasty 2025 (its first season). 48 team-seasons. 2026 joins after this season ends. Files:
`forecasts.csv.gz` (one row per league-season, checkpoint and team: MaxPF mean and 10-90% range, playoff, title and
slot odds), `outcomes.csv.gz` (what happened), `players.csv.gz` (the player-level trace).

## How a past week is recreated

Checkpoint W is the app as it would have run on the eve of week W+1, with weeks 1..W banked (W = 0: before week 1). A
Sleeper client (`AsOf`) answers as Sleeper would have then:

- **Rosters**: each team's Sleeper player list for week W+1 (the players Sleeper counts toward Max PF). Trades and
  pickups after that aren't known. Sleeper keeps the week's final list, so a pickup made on game morning is on it.
- **Banked weeks**: record and points for from the matchups; MaxPF rebuilt from Sleeper's weekly player points.
- **Weeks to come**: Sleeper's pairings, points removed.
- **NFL team and injury tag**: Sleeper's player file only has today's, so they come from nflverse's weekly rosters and
  injury reports for week W+1's games. Reserve lists read as IR (PUP as PUP); otherwise the week's final report (Out,
  Doubtful, Questionable). *Assumption*: the final report comes out late in the week, so the replay knows a few days
  more than a Tuesday run would. Game-day inactives aren't used. A team on its bye keeps the roster of the week before.
- **Years in the NFL**: nflverse's for that season; age from the birth date.
- **Sleeper's projection for week W+1**: the one Sleeper published for that week.

**What happened**: Sleeper's final Max PF, the playoff field and finish from the winners bracket, and the draft order
the league rule gives (non-playoff teams by MaxPF, lowest first; playoff teams by finish, champion last, except that
the 5th-place game's winner picks before its loser, the app's default since Dec 12). The real drafts that followed are
scored too (see "Draft order" below).

**Checks**: for the 288 team-weeks after a checkpoint, the best lineup rebuilt from Sleeper's stat lines in the
league's scoring equals the rebuild from Sleeper's own player points exactly, so "kept roster" below is on the same
footing as Sleeper. After week 14, the banked MaxPF equals Sleeper's for 44 of 48 teams; four are 3-16 points off (the
rebuild gap the app already reports).

## Results

Averages over the 48 team-seasons. "Kept roster" is what the roster the engine was given would have scored with no moves
after the checkpoint, which separates the engine's own miss from trades and pickups it can't see. Three versions: the
first (Dec 12), after the availability refit (fit/README.md, "Availability"), and now: Sleeper's week-1 projection and
QB roles before week 1, and Sleeper rescaled over the NFL's players instead of the league's rosters in season
(fit/README.md, "Sleeper before week 1 and QB roles"). `scores.txt` has the full table for now.

| Checkpoint | Preseason | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- | --- |
| MaxPF miss (avg, points), first | 176 | 119 | 79 | 49 | 31 | 16 |
| ... availability refit | 151 | 105 | 67 | 46 | 29 | 16 |
| ... now | 140 | 103 | 65 | 45 | 29 | 16 |
| MaxPF bias, first | −149 | −92 | −75 | −25 | −17 | −5 |
| ... availability refit | −106 | −69 | −55 | −14 | −11 | −3 |
| ... now | −85 | −63 | −52 | −12 | −10 | −3 |
| From the engine (vs kept roster), first | −113 | −69 | −56 | −19 | −15 | −5 |
| ... availability refit | −70 | −46 | −36 | −7 | −8 | −3 |
| ... now | −48 | −39 | −33 | −6 | −7 | −2 |
| From moves after the checkpoint (all) | −36 | −23 | −19 | −6 | −2 | 0 |
| Real MaxPF inside the 80% range, first | 71% | 65% | 75% | 79% | 90% | 85% |
| ... availability refit | 77% | 75% | 83% | 83% | 90% | 88% |
| ... now | 81% | 79% | 83% | 85% | 90% | 90% |
| Kept-roster MaxPF inside the 80% range, now | 90% | 90% | 88% | 85% | 90% | 92% |
| Rank correlation, projected vs real MaxPF, now | 0.54 | 0.78 | 0.89 | 0.92 | 0.97 | 0.99 |
| Playoffs, Brier (coin flip 0.25), now | 0.206 | 0.141 | 0.112 | 0.070 | 0.048 | 0.024 |
| Draft slot, log score (blind −2.48), now | −2.12 | −1.77 | −1.59 | −1.44 | −1.34 | −1.09 |
| Draft slot, avg miss of expected slot (blind 3.0), now | 2.3 | 1.6 | 1.3 | 1.2 | 1.2 | 1.0 |

The settings fix of Dec 12 (MaxPF #7: in season the app had ignored Die Nasty's divisions) moved the in-season odds
rows too; against the same code before the Sleeper changes, the in-season odds moved within ±0.006 and the preseason
rank correlation fell from 0.59 to 0.54 (Pearson 0.79 both: within noise for 12 teams a league). With the role values
fitted on 2020-2022 only, before any replayed season, the preseason row reads 140 / −87 / −51 / 81%.

Before the availability refit, the odds rows were within noise of these (rank correlation 0.58 / 0.78 / 0.89 / 0.93 /
0.97 / 0.99; playoffs Brier 0.201 / 0.141 / 0.114 / 0.070 / 0.048 / 0.025; slot log score −2.14 / −1.77 / −1.58 /
−1.46 / −1.36 / −1.09): the refit lifted every team's MaxPF by a similar amount, so the order and the odds barely moved.

Calibration now, checkpoints pooled (each team counts once per checkpoint, so the rows aren't independent):

| Forecast | Playoffs: n, happened | Top-3 pick: n, happened | No. 1 pick: n, happened |
| --- | --- | --- | --- |
| under 10% (avg 1%) | 83, 1% | 182, 0% | 250, 0% |
| 10-30% | 19, 11% (avg 19%) | 27, 19% (avg 19%) | 11, 0% (avg 21%) |
| 30-50% | 34, 38% (avg 41%) | 12, 33% (avg 39%) | 4, 2 of 4 |
| 50-70% | 33, 73% (avg 61%) | 7, 71% (avg 58%) | 6, 5 of 6 |
| 70-90% | 58, 78% (avg 79%) | 16, 88% (avg 82%) | 6, 6 of 6 |
| over 90% | 61, 97% (avg 98%) | 44, 100% (avg 98%) | 11, 11 of 11 |

Reading it:

- **Pick and playoff odds hold up.** Both beat a blind guess from preseason on and sharpen steadily. Calibration is
  about right; if anything the middle bins are a little timid (60% calls came in 72%), but four seasons can't settle
  that. Title odds can't be judged: four champions, each given 11-13% at the end of the regular season.
- **MaxPF ran low early, mostly from missed games and role changes; the fixes took most of it.** The first version
  under-projected the rosters it was given by 113 points preseason and 56 after week 6 (about 6% for each week left),
  in both leagues and at every strength, so the 80% range caught the real total only 65-75% of the time before week 9.
  After the availability refit: 70 and 36, and 75-83%. With Sleeper before week 1 and QB roles: 48 and 33, and 79-85%.
  What's left preseason is mostly deep-bench players' games (next section), plus the 36 points that moves after the
  checkpoint add, which no projection of the roster as it stands can see.

## Where the MaxPF shortfall comes from (`replay_players.py`)

Each rostered player's expected points over the weeks left (level, chance of playing each week, and what the
scatter table's draws average) against what they scored, a game counted the way the app counts one for a level
(Sleeper's games-played flag). Per team, all rostered players, scored minus expected:

| | Preseason: refit | now | After wk 6: refit | now |
| --- | --- | --- | --- | --- |
| All | +191 | +168 | +91 | +88 |
| ... from games | +137 | +139 | +66 | +66 |
| Starters (tiers 1-2: 80% of the position average and up), from games | +19 | +29 | +27 | +27 |
| ... games − expected, each | +0.20 | +0.28 | +0.21 | +0.21 |
| Deep bench (tier 0), from games | +120 | +113 | +42 | +43 |
| Young deep bench (NFL years 2-3), from points a game | +51 | +22 | +14 | +13 |

Corrected Dec 13: until then the trace took the plain mean of each scatter table's 201 numbers as what a game
averages, but the simulator draws along straight lines between them, which averages less for deep-bench players (the
plain mean is 1-15% higher for tier 0). That overstated their expected points, so the "points a game" figures above
read about 30-55 points a team lower before the correction. The first version's figures (before the availability refit)
used the plain mean and aren't comparable; its games gap was +223 preseason and +105 after week 6.

Before the refit nearly all of the gap was games: rostered players, starters especially, played more often than the
availability chain expected. Three causes, all in the fit (`fit_params.py`), all fixed on Dec 12:

1. The chance of losing the whole season was fitted on every player, including those already hurt at week 1, whose
   injury tag already keeps them out: they were counted twice. Healthy at week 1, starters almost never play zero games.
2. The weekly miss rate pooled all 18 NFL weeks, and starters sit far more in the final week (rest, shutdowns): 15-20%
   of the time against about 7%. That spread the last week's sitting over every fantasy week.
3. Every player in a tier shared one miss rate; a player who keeps playing misses less than one who has been in and out.

After the refit, what was left preseason was the deep bench (tier 0): young players who broke out (+51 a team in
points a game for tier-0 players in NFL years 2-3), backup QBs named the starter (tier-0 QBs +24 a team), and bench
rookies, who came in 34 points a team under on points a game though they played 0.8 games more each than expected.
Most of those were role changes that Sleeper's week-1 projection knows and past seasons can't, so since Dec 12 the
preseason level blends it in and QBs get a role from Sleeper's projected throws (fit/README.md, "Sleeper before week 1
and QB roles"). Now: young deep bench +22, tier-0 QBs +5, bench rookies −11. Starters' games went the other way (+20 to
+29) without getting worse: QBs whose past put them at tier 1 but who were backups in week 1 (Anthony Richardson
2025, Michael Penix 2024, Kirk Cousins 2025) had been projected for about 11 games and played 2-6, which offset other
starters' extra games; now they're projected for about 3.5. Rookie Drake Maye (2024) went the other way: 3.5 projected
behind Jacoby Brissett, 9 played.

What's left is mostly the deep bench's games. Part of it is counting: Sleeper's games-played flag includes special-
teams-only games, which the fit's nflverse stat lines mostly don't (for 2023-2025 rostered players, Sleeper counts 9%
more games for tier 0, at most 2% more for tiers 1-2), so a deep-bench player's games run high here and their points a
game low; the two mostly cancel in their points. The rest is managers keeping the backups who get on the field.
Kickers and defenses ran 0-7 points a team high.

## Player projections or adding up? (Dec 13, `replay_split.py`)

Colin: "Can we separate error from player vs error from the way it's aggregating up to team level?" The same simulator,
run on the same rosters six ways (`split.txt`, `split.csv.gz`): as projected; with the game-scatter tables corrected to
average exactly 1 (below); with each player's real games instead of the chance of playing; with each player's real
points a game in the weeks left instead of his level; with both (only the week-to-week scatter left to chance); and with
every player's real weekly points (no chance at all). The last one equals the kept-roster MaxPF above to the point for
every team at every checkpoint: the lineup rules and the adding-up are exact. MaxPF, projected minus real, per team:

| Checkpoint | Preseason | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- | --- |
| Total, bias (RMS) | −85 (173) | −63 (127) | −52 (87) | −12 (60) | −10 (37) | −3 (21) |
| Player projections: games | −90 (112) | −52 (68) | −50 (60) | −28 (34) | −18 (22) | −5 (7) |
| ... points a game | −3 (117) | −17 (79) | −11 (66) | +5 (48) | +1 (31) | −2 (20) |
| Adding up: scatter tables' mean | +17 (17) | +12 (12) | +9 (9) | +5 (5) | +3 (3) | +1 (1) |
| ... week-to-week scatter and the best-lineup max | +28 (42) | +18 (26) | +19 (26) | +12 (17) | +7 (10) | +4 (6) |
| Roster moves after the checkpoint | −36 (112) | −23 (59) | −19 (37) | −6 (25) | −2 (12) | 0 (3) |

Games and points a game are split by averaging the two orders of swapping them in. Sleeper's games include
special-teams-only games (deep bench, see above), which counts some of the games gap here that is really a points-a-game
gap; their sum is solid. A level built from the same season's points carries that season's luck, so the run with real
points a game sits above its own season by construction (15-20 points a team before week 9); that part, measured inside
the model with seasons drawn from it, is counted with points a game, not scatter.

Correction (the evening of Dec 13, a review check in HANDOFF.md): the run with real points a game also moved each
player's availability chain to the tier his real average would get, so its games weren't quite as projected. It now
keeps the tier he had. Rerun on the evening's engine, that moves the games term +2 a team preseason and −1 to −2 in
season (at most 20 for one team), with points a game the other way; the totals, the adding-up and moves don't change.
The tables in this section and the next were run before the correction; the last section's split is after it.

- **Nearly all the error is the players' projections and roster moves.** Of the squared miss, player projections carry
  78% preseason (games 36%, points a game 42%), 99% after week 6 and 84% after week 9, and moves 35%, 20% and 20%. The
  adding-up's share is slightly negative (−13%, −19%, −3%): it runs the other way.
- **The adding-up has a small upward bias, about 3 points a team for every week left, in all four league-seasons.** Two
  parts. (1) The scatter tables are 201 quantiles from the smallest to the largest game on record, and the simulator
  draws along straight lines between them, so the top step reaches the single biggest game: draws average 2-6% above
  the level for deep-bench players (tier 0), 0.5-1% for tier-1 backs and receivers, nothing for the rest. (2) Given each
  player's real games and real average, the simulated weeks still produce a higher MaxPF than the real season did, by
  about 2 points a team-week (+23 to +40 preseason, +17 to +23 after week 6, by league-season): the simulated weeks
  scatter more, or more independently across a roster, than real ones, and the best-lineup max picks up booms. Together
  they offset part of the games shortfall, so fixing them alone would make MaxPF run lower (about −130 preseason).
- **What luck leaves.** With every player's real games and average known, a team's MaxPF would still miss by about 42
  (RMS) preseason, 26 after week 6 and 17 after week 9: week-to-week scatter. The engine's miss against the kept roster is
  145, 77 and 53.
- **Pick odds.** Knowing every player's real games and average (kept rosters) moves the slot log score from −2.12 to −2.00
  preseason, −1.59 to −1.54 after week 6, not at all after week 9, and −1.09 to −1.01 after week 13. Even with every
  real weekly point, the run puts non-playoff teams (picks 1-6, by MaxPF) in their real slot 33% of the time preseason
  (moves change rosters), 71% after week 6, 83% after week 9 and 92% after week 13, but playoff teams (picks 7-12, by
  finish) only 21-46%: their slots turn on playoff matchups decided by the lineups managers start, close to coin flips.

## Fixing the adding-up and deep-bench games (Dec 13)

Colin approved fixing the adding-up together with the deep-bench games, tested on held-out seasons first (fixing the
scatter tables alone would have dropped MaxPF further: −29 → −78 a team preseason in the simulated leagues, because the
tables' extra had been covering for a player-side shortfall). Eight changes, each checked held out (fit/README.md):

1. **Games counted the way the fit counts them.** The player model is fitted on nflverse, which has a row only when a
   player did something; Sleeper's games-played flag also counts special-teams-only snaps (18% more games for QBs, RBs,
   WRs and TEs in 2020-2025, 40% for TEs, nearly all deep bench). The app now counts a game when Sleeper's weekly stats
   show a stat line (`scoring.stat_line`), for this season's level and for past seasons' history.
2. **Scatter tables that add up.** Each player's game scatter is read at his level ÷ the position average (5 bins for
   QBs, 8 for the others, interpolated between them) instead of 3 tiers, with each player's own level taken from his
   other games and that estimate's noise taken out; the end steps average what the sample's ends average, so a table
   averages exactly 1 as the simulator draws it (`model.drawn_mean`).
3. **Deep-bench roles.** Tier-0 backs, receivers and tight ends by Sleeper's projection (half-PPR bands at 0.5, 1.5, 3
   and 4.5), before week 1 and after weeks 3, 6, 9 and 11 (`fit_role.py`): players Sleeper doesn't project play under a
   third of their team's games, players with a job about 80%; the tier chain gave them all about 71%.
4. **The level per game played** (`levels.py`): fitted with each player-season weighted by its games. The simulator
   multiplies the level by the games a player plays, and the players who play more are the ones who score more, so per
   player-season the level ran about 3% short in the games that count.
5. **Each player's own injury rate**, drawn once per simulated season around his tier's or role's (16 games' worth,
   plus his own record in season): with one rate for everyone the chain under-counts the games of players who stay
   healthy. Held out, after week 6: bias −0.11 → −0.06 games a player, squared miss better in 9 of 10 seasons.
6. **2015's weekly rosters left out** of the pieces that read roster status (start of season, the held-out checks):
   nflverse lists only 78% of that season's week-1 players as on a team (99-100% from 2016).
7. **A season-wide swing in scoring** (`Season.swing_sd`, `model.season_swing`): each simulated season draws one factor
   on every QB, RB, WR and TE's level, sd 4.4% before the season and sd0 × K / (K + weeks played) after (K = 2.8 weeks:
   2.1% after week 3, 1.4% after week 6, 0.9% after week 11), fitted held out in `fit_params.py` (between-season spread
   of points scored ÷ projected, less what the players' own luck explains). Mean 1, so MaxPF's average doesn't move.
8. **Next season's level per game played too** (fit/README.md, "Fitted per game played"): next season's level ran
   2-5% short per game played held out, for the same reason as item 4, and the old tables' extra had been covering for
   it. Refitted at every cut: points a game played ÷ level 1.031 → 1.009, season points ÷ scored 0.962 → 0.984; on the
   simulated leagues projected a season ahead, bias −71 with the old level → −43 (the Dec 12 engine: −29), squared miss
   better (−3,302 ± 1,138), odds the same. The −43 is mostly one season: 2018, the NFL's high-scoring year, is −251;
   the other eight average −17, and over nine seasons it's −43 ± 63, not distinguishable from zero (fit/README.md,
   "Where the −43 comes from").

The replay, Dec 12 model → this one (`scores.txt`; kept roster = the rosters at the checkpoint, kept to the end):

| Checkpoint | Preseason | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- | --- |
| Kept-roster bias | −48 → −12 | −39 → −25 | −33 → −22 | −6 → 0 | −7 → −4 | −2 → 0 |
| Kept-roster miss (mean abs) | 115.5 → 112.2 | 84.8 → 80.4 | 57.3 → 54.8 | 42.6 → 42.7 | 27.8 → 27.5 | 15.9 → 15.8 |
| MaxPF bias, later moves included | −85 → −49 | −63 → −48 | −52 → −41 | −12 → −6 | −10 → −6 | −3 → −1 |
| Real MaxPF inside the 10-90% range | 81% → 85% | 79% → 77% | 83% → 79% | 85% → 81% | 90% → 85% | 90% → 88% |
| Draft-slot log score | −2.117 → −2.125 | −1.767 → −1.737 | −1.594 → −1.571 | −1.440 → −1.427 | −1.341 → −1.329 | −1.092 → −1.079 |

(With the season-wide swing below. The slot log score moves about ±0.015 preseason with the simulation's seed alone:
−2.095 to −2.126 over three seeds without the swing, −2.101 to −2.125 with it, so the swing leaves the odds alone.)

Split by source as above (`split.txt`): the scatter tables' term is now 0 at every checkpoint (was +17 to +1); player
projections −18 / −33 / −29 / −6 / −8 / −4 (were −93 / −69 / −61 / −23 / −17 / −8), of which games −53 / −31 / −34 /
−21 / −13 / −4 and points a game +35 / −2 / +6 / +15 / +5 / 0; the week-to-week scatter +6 / +7 / +7 / +6 / +4 / +3
(was +28 to +4); moves unchanged. Real rosters still play more games than projected, now partly offset preseason by
points a game (2023 was a low-scoring season: points a game played ÷ level 0.95 for every NFL roster, held out).

The simulated leagues (fit/README.md, "Whole-engine check"), paired: the same leagues projected by both models:

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Bias | −30 → −26 | −12 → −23 | 0 → −9 | 0 → −7 |
| Typical miss | 196 → 194 | 101 → 104 | 69.9 → 69.9 | 47.3 → 47.3 |
| Squared miss, new − old (2 se over seasons) | −911 ± 2,080 | +464 ± 533 | +2 ± 187 | −7 ± 140 |
| Real MaxPF inside the 80% range | 83% → 79% | 83% → 77% | 84% → 78% | 88% → 78% |
| Slot log score, top-3 and playoff Brier | same within noise (slot log score −0.006 ± 0.032, +0.019 ± 0.037, −0.002 ± 0.029, −0.001 ± 0.032) | | | |

- **Every piece is now right on its own, held out**: games (preseason, healthy players +0.06 games a player, stars +0.3;
  after week 6 −0.06), points a game played (÷ level 0.998 to 1.016 by position), and the adding-up (exact). The Dec 12
  model was close at team level in the simulated leagues because errors offset: tables that averaged above 1 (+82 a
  team preseason, +42 after week 6) against too few games and too low a level (a one-off split of those leagues the
  way `replay_split.py` splits the replay; the script wasn't kept).
- **What's left in season is games**: about −24 a team after week 6 in the simulated leagues (−34 in the replay):
  healthy players still project 0.15-0.25 games short over weeks 7-14 against the tier rates, 0.08 against their own
  record, and tier-0 players near the starter line (0.6-0.8 of the position average) play 7-10% more than projected.
  The simulated leagues can't use Sleeper's projections (none before 2020), so their deep bench runs on tiers alone.
- **The ranges match the spread within a season, and now the spread between seasons too.** Without the swing (item
  7), implied sd against the real miss within a season, share of MaxPF: 0.099 vs 0.098 preseason, 0.053 vs 0.054 after
  week 6, 0.037 vs 0.039 after week 9, 0.026 vs 0.026 after week 11 (the Dec 12 ranges were 10-20% wider), and the
  ranges held 76% / 73% / 75% / 77%. What they missed is a season-wide swing in scoring that moves every team
  together: points a game played ÷ level by season 0.95 (2017, 2023) to 1.13 (2018), 4.4% preseason once the players'
  own luck is taken out, 2.5% after week 3, about 1% after week 6 and nothing measurable after week 9. It doesn't
  change the draft order (non-playoff teams are ranked against each other), so the pick odds don't move, but it moves
  a team's MaxPF against its range. With it the ranges hold 79% / 77% / 78% / 78%; what keeps them under 80% in season
  is the games bias above.

## Players coming back in season (the evening of Dec 13)

Colin: "Isn't that still consistently low?" Next season isn't: low in 5 of 9 seasons (4 of 8 without 2018), and a
scale correction fitted on the other seasons made the squared miss worse in 4 of 9. In season after week 6 it was:
−24 a team in the simulated leagues, low in 8 of 10 seasons, and low in all four replayed league-seasons (−13 to −32).
Swapping real games in for one group of players at a time put it on players with no injury tag, and the fix is three
fitted pieces and one correction the other way (fit/README.md, "Players on a team with no injury tag"):

1. **Back from a miss with no tag.** The app gave such a player the chain's chance of coming back (28-47% for starters),
   which is fitted on everyone who missed a game, mostly the hurt and listed. Cleared players come back far more often:
   tier-1 receivers and tight ends 90-93% the next game, backs 68%, QBs 49% (benched starters), tier 2 about 97%. Now
   `model.back_game` gives that, by position, tier, games missed and whether he has played that season.
2. **The healthy rate** counted players moved to a reserve list or cut as not listed. From players on a team: tier 1
   98-99% (was 95%), tier 2 99-100% (97%), tier 0 90-93% (85%; QBs 78%).
3. **A starter's past misses no longer raise his miss rate** (injuries heal; a deep-bench player's misses, lost roles,
   still count whole).
4. **On a reserve list in season**, a chance of no more games that season beyond the chain (53% / 38% / 24% by tier):
   the chain alone had these players playing about twice the games they did.

The replay, before → now (`scores.txt`; kept roster = the rosters at the checkpoint, kept to the end):

| Checkpoint | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- |
| Kept-roster bias | −25 → −23 | −22 → −15 | 0 → +7 | −4 → 0 | 0 → +2 |
| Kept-roster miss (mean abs) | 80.4 → 79.3 | 54.8 → 52.9 | 42.7 → 42.6 | 27.5 → 27.9 | 15.8 → 16.1 |
| Real MaxPF inside the 10-90% range | 77% → 75% | 79% → 85% | 81% → 85% | 85% → 83% | 88% → 81% |
| Draft-slot log score | −1.737 → −1.736 | −1.571 → −1.560 | −1.427 → −1.438 | −1.329 → −1.320 | −1.079 → −1.079 |

By league-season after week 6, kept roster: −15 / −13 / −32 / −27 → −9 / −6 / −27 / −17 (Die Nasty 2023-2025, Super
Dynasty 2025). Preseason is unchanged. The ranges' share moves by one to three teams of 48 either way. Split
by source (`split.txt`): the games term after weeks 4 / 6 / 9 / 11 went −33 / −36 / −22 / −13 → −30 / −28 / −14 / −8, its
RMS 54 / 48 / 29 / 17 → 49 / 41 / 22 / 14 (both runs with the corrected split above); points a game and the
adding-up didn't move.

The simulated leagues, 40 of them this time (each season's league plus three drafted with managers disagreeing, since
the ten alone gave a slot log score after week 9 of −0.040 ± 0.016 that the other 30 didn't bear out: 0.000 ± 0.017
over all 40): bias after week 6 −23 → −12 (squared miss −547 ± 385), after week 9 −10 → +3, after week 11 −7 → +2;
low in 7, 4 and 4 of 10 seasons (were 8, 7, 6). Typical miss, ranges, slot and playoff odds within noise.

What's left after week 6 (−12, 7 of 10 seasons, not distinguishable from zero; −15 here): in the simulated leagues,
rookies' games (about +5 a team with their real games in: rookies aren't in the availability fit, which needs an NFL
past) and deep-bench players who never miss (no Sleeper roles there); here, stars who played every game left (tier 2
with no tag, 6.67 games projected against 7.02 played, 0.35 a player), which the ten seasons of history don't show
(tier 2 with no misses runs +0.08 there).

## Draft order

- In all four drafts, the **winner of the 5th-place game picked 7th and the loser 8th**. Colin (Dec 12): that's how the
  leagues have usually done it, but it's decided year by year. So it's a setting now, defaulting to the winner first:
  `Season.fifth_winner_first` in the engine, a checkbox in the app's settings, `main.py --fifth-loser-first`, and
  `"fifth_place_winner_first"` in the hub's config (true, false, or per league). Before, the app gave the 5th-place
  team pick 8 and the 6th-place team pick 7. The replay scores the default; swapping the two slots in both the forecast
  and the outcome leaves every score above unchanged, so only the scores against the real drafts move (slot log score
  after week 14: −1.36 before, −1.33 now; the 5th-place game is still to play then, so the odds of 7 and 8 are close).
- Die Nasty used record for picks 5 and 6 after 2023. The team at 6–8 with 1,903 MaxPF picked fifth.
  The team at 7–7 with 1,814 MaxPF picked sixth. Every other pick in all four drafts fits the MaxPF rule. That season's last-place team
  scored 233 points all year against a 1,117 MaxPF, so the MaxPF rule likely started with the next draft. The replay
  scores every season by the current rule.

## Next

1. In-season games after week 6 still lean low (−12 a team in the simulated leagues, 7 of 10 seasons; −15 here): rookies'
   games in season (rookies aren't in the availability fit) and the deep bench where there are no Sleeper roles.
2. Players who start the season on a reserve list are projected 0.5-0.9 games high preseason (held out 2016-2025; in
   season it's fixed, above).
3. QB roles in season: test them against the level with Sleeper's in-season blend (fit_role.py's in-season rows are
   against a level without it).
4. Score 2026 here once it's complete; with 2026 the next-season check gets a tenth season, which would show whether
   top-24 QBs' games (3.4% short a season ahead at every cut, not correctable on the seasons so far) hold up.

Done Dec 13: the adding-up's upward bias and the deep bench's games, season-wide swings in the ranges, and next
season's level per game played (above); next season's remaining −43 checked and found to be mostly 2018; in-season
games of players with no injury tag and of players on a reserve list (above). Tested and
not used: tying a player's games to his level draw (real, but it leaves MaxPF's average and the odds where they are).
Done Dec 12: young bench players' breakouts, through Sleeper's week-1 projection and QB roles (above). Usage trends and
snap shares weren't needed for the preseason gap: what the replay missed were role changes, which Sleeper's depth
charts know before any snap is played.
