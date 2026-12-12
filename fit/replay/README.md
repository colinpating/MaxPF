# League replay (Dec 12, 2026)

PLAN.md "Next" item 2: run the app's own engine on past seasons of Colin's real leagues, as it would have run during
those seasons, and score what it said against what happened. `fit/replay.py` does it; `fit/replay_players.py` traces
where the MaxPF miss comes from. Tests: `tests/test_replay.py`.

    python3 -I fit/replay.py cpdodger 2000          # every completed season, checkpoints 0,4,6,9,11,13,14 (~1 min cached)
    python3 -I fit/replay.py --score                # the tables again from the saved files
    python3 -I fit/replay_players.py cpdodger 0,6   # player by player: expected against scored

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
after the checkpoint, which separates the engine's own miss from trades and pickups it can't see. First version (before)
and after the availability refit of Dec 12 (fit/README.md, "Availability"); `scores.txt` has the full table for after.

| Checkpoint | Preseason | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- | --- |
| MaxPF miss (avg, points), before | 176 | 119 | 79 | 49 | 31 | 16 |
| ... after | 151 | 105 | 67 | 46 | 29 | 16 |
| MaxPF bias, before | −149 | −92 | −75 | −25 | −17 | −5 |
| ... after | −106 | −69 | −55 | −14 | −11 | −3 |
| From the engine (vs kept roster), before | −113 | −69 | −56 | −19 | −15 | −5 |
| ... after | −70 | −46 | −36 | −7 | −8 | −3 |
| From moves after the checkpoint (both) | −36 | −23 | −19 | −6 | −2 | 0 |
| Real MaxPF inside the 80% range, before | 71% | 65% | 75% | 79% | 90% | 85% |
| ... after | 77% | 75% | 83% | 83% | 90% | 88% |
| Kept-roster MaxPF inside the 80% range, after | 90% | 90% | 88% | 85% | 90% | 90% |
| Rank correlation, projected vs real MaxPF (after) | 0.59 | 0.78 | 0.89 | 0.92 | 0.97 | 0.99 |
| Playoffs, Brier (coin flip 0.25), after | 0.204 | 0.141 | 0.113 | 0.070 | 0.048 | 0.024 |
| Draft slot, log score (blind −2.48), after | −2.12 | −1.76 | −1.59 | −1.44 | −1.36 | −1.10 |
| Draft slot, avg miss of expected slot (blind 3.0), after | 2.3 | 1.6 | 1.3 | 1.2 | 1.2 | 1.0 |

Before the refit, the last four rows were within noise of these (rank correlation 0.58 / 0.78 / 0.89 / 0.93 / 0.97 /
0.99; playoffs Brier 0.201 / 0.141 / 0.114 / 0.070 / 0.048 / 0.025; slot log score −2.14 / −1.77 / −1.58 / −1.46 /
−1.36 / −1.09): the refit lifted every team's MaxPF by a similar amount, so the order and the odds barely moved.

Calibration after the refit, checkpoints pooled (each team counts once per checkpoint, so the rows aren't independent):

| Forecast | Playoffs: n, happened | Top-3 pick: n, happened | No. 1 pick: n, happened |
| --- | --- | --- | --- |
| under 10% (avg 1%) | 83, 1% | 180, 0% | 250, 0% |
| 10-30% | 17, 12% (avg 17%) | 31, 16% (avg 19%) | 12, 0% (avg 21%) |
| 30-50% | 33, 30% (avg 39%) | 10, 40% (avg 41%) | 3, 2 of 3 |
| 50-70% | 36, 72% (avg 60%) | 8, 75% (avg 59%) | 7, 6 of 7 |
| 70-90% | 59, 80% (avg 80%) | 14, 86% (avg 82%) | 5, 5 of 5 |
| over 90% | 60, 97% (avg 98%) | 45, 100% (avg 98%) | 11, 11 of 11 |

Reading it:

- **Pick and playoff odds hold up.** Both beat a blind guess from preseason on and sharpen steadily. Calibration is
  about right; if anything the middle bins are a little timid (60% calls came in 72%), but four seasons can't settle
  that. Title odds can't be judged: four champions, each given 11-13% at the end of the regular season.
- **MaxPF ran low early, mostly from missed games; the refit fixed most of it.** The first version under-projected the
  rosters it was given by 113 points preseason and 56 after week 6 (about 6% for each week left), in both leagues and at
  every strength, so the 80% range caught the real total only 65-75% of the time before week 9. After the refit: 70 and
  36, and 75-83%. What's left preseason is mostly deep-bench players and young players' breakouts (next section), plus
  the 36 points that moves after the checkpoint add, which no projection of the roster as it stands can see.

## Where the MaxPF shortfall comes from (`replay_players.py`)

Each rostered player's expected points over the weeks left (level, chance of playing each week, scatter table) against
what they scored, a game counted the way the app counts one for a level (Sleeper's games-played flag). Per team, all
rostered players, scored minus expected:

| | Preseason, before | Preseason, after | After wk 6, before | After wk 6, after |
| --- | --- | --- | --- | --- |
| All | +224 | +144 | +102 | +65 |
| ... from games | +223 | +144 | +105 | +69 |
| Starters (tiers 1-2: 80% of the position average and up), from games | +84 | +20 | +53 | +28 |
| ... games − expected, each | +0.71 | +0.20 | +0.39 | +0.21 |
| Deep bench (tier 0), from games | +142 | +127 | +56 | +45 |
| Young deep bench (NFL years 2-3), from points a game | +39 | +39 | +7 | +7 |

Before the refit nearly all of the gap was games: rostered players, starters especially, played more often than the
availability chain expected. Three causes, all in the fit (`fit_params.py`), all fixed on Dec 12:

1. The chance of losing the whole season was fitted on every player, including those already hurt at week 1, whose
   injury tag already keeps them out: they were counted twice. Healthy at week 1, starters almost never play zero games.
2. The weekly miss rate pooled all 18 NFL weeks, and starters sit far more in the final week (rest, shutdowns): 15-20%
   of the time against about 7%. That spread the last week's sitting over every fantasy week.
3. Every player in a tier shared one miss rate; a player who keeps playing misses less than one who has been in and out.

What's left is mostly the deep bench (tier 0). Part of it is counting: Sleeper's games-played flag includes special-
teams-only games, which the fit's nflverse stat lines mostly don't (for 2023-2025 rostered players, Sleeper counts 9%
more games for tier 0, at most 2% more for tiers 1-2), so a deep-bench player's games run high here and their points a
game low; the two mostly cancel in their points. The rest is managers keeping the backups who get on the field and the
young ones who break out (+39 a team in points a game for tier-0 players in NFL years 2-3). Bench rookies came in 47
points a team under on points a game preseason, though they played 0.8 games more each than expected. Kickers and
defenses ran 0-7 points a team high.

## Draft order

- In all four drafts, the **winner of the 5th-place game picked 7th and the loser 8th**. Colin (Dec 12): that's how the
  leagues have usually done it, but it's decided year by year. So it's a setting now, defaulting to the winner first:
  `Season.fifth_winner_first` in the engine, a checkbox in the app's settings, `main.py --fifth-loser-first`, and
  `"fifth_place_winner_first"` in the hub's config (true, false, or per league). Before, the app gave the 5th-place
  team pick 8 and the 6th-place team pick 7. The replay scores the default; swapping the two slots in both the forecast
  and the outcome leaves every score above unchanged, so only the scores against the real drafts move (slot log score
  after week 14: −1.36 before, −1.33 now; the 5th-place game is still to play then, so the odds of 7 and 8 are close).
- Die Nasty's draft after 2023 went by record at picks 5 and 6 (mohtani808, 6-8 and 1,903 MaxPF, picked 5th; ianoya,
  7-7 and 1,814, picked 6th); every other pick in all four drafts fits the MaxPF rule. That season's last-place team
  scored 233 points all year against a 1,117 MaxPF, so the MaxPF rule likely started with the next draft. The replay
  scores every season by the current rule.

## Next

1. Look for a signal for young bench players' breakouts (usage trend, snap share) and test it on held-out seasons and
   here.
2. Count deep-bench games the same way in the fit and the app (special-teams-only games), if it matters for MaxPF.
3. Score 2026 here once it's complete.
