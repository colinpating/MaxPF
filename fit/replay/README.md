# League replay (Dec 12, 2026)

PLAN.md "Next" item 2: run the app's own engine on past seasons of Colin's real leagues, as it would have run during
those seasons, and score what it said against what happened. `fit/replay.py` does it; `fit/replay_players.py` traces
where the MaxPF miss comes from. Tests: `tests/test_replay.py`.

    python3 -I fit/replay.py cpdodger 2000          # every completed season, checkpoints 0,4,6,9,11,13,14 (~5 min)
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
the league rule gives (non-playoff teams by MaxPF, lowest first; playoff teams by finish, champion last). The real
drafts that followed are scored too (see "Draft order" below).

**Checks**: for the 288 team-weeks after a checkpoint, the best lineup rebuilt from Sleeper's stat lines in the
league's scoring equals the rebuild from Sleeper's own player points exactly, so "kept roster" below is on the same
footing as Sleeper. After week 14, the banked MaxPF equals Sleeper's for 44 of 48 teams; four are 3-16 points off (the
rebuild gap the app already reports).

## Results

Averages over the 48 team-seasons. "Kept roster" is what the roster the engine was given would have scored with no moves
after the checkpoint, which separates the engine's own miss from trades and pickups it can't see.

| Checkpoint | Preseason | After wk 4 | After wk 6 | After wk 9 | After wk 11 | After wk 13 |
| --- | --- | --- | --- | --- | --- | --- |
| MaxPF miss (avg, points) | 176 | 119 | 79 | 49 | 31 | 16 |
| MaxPF bias | −149 | −92 | −75 | −25 | −17 | −5 |
| ... from the engine (vs kept roster) | −113 | −69 | −56 | −19 | −15 | −5 |
| ... from moves after the checkpoint | −36 | −23 | −19 | −6 | −2 | 0 |
| Real MaxPF inside the 80% range | 71% | 65% | 75% | 79% | 90% | 85% |
| Rank correlation, projected vs real MaxPF | 0.58 | 0.78 | 0.89 | 0.93 | 0.97 | 0.99 |
| Playoffs, Brier (coin flip 0.25) | 0.201 | 0.141 | 0.114 | 0.070 | 0.048 | 0.025 |
| Draft slot, log score (blind −2.48) | −2.14 | −1.77 | −1.58 | −1.46 | −1.36 | −1.09 |
| Draft slot, avg miss of expected slot (blind 3.0) | 2.2 | 1.7 | 1.3 | 1.2 | 1.2 | 1.0 |

Calibration, checkpoints pooled (each team counts once per checkpoint, so the rows aren't independent):

| Forecast | Playoffs: n, happened | Top-3 pick: n, happened | No. 1 pick: n, happened |
| --- | --- | --- | --- |
| under 10% (avg 1%) | 82, 1% | 180, 0% | 250, 0% |
| 10-30% | 19, 16% (avg 18%) | 30, 13% (avg 19%) | 12, 0% (avg 21%) |
| 30-50% | 34, 26% (avg 40%) | 11, 45% (avg 40%) | 3, 2 of 3 |
| 50-70% | 33, 76% (avg 61%) | 8, 75% (avg 58%) | 7, 6 of 7 |
| 70-90% | 59, 80% (avg 79%) | 16, 88% (avg 82%) | 5, 5 of 5 |
| over 90% | 61, 97% (avg 98%) | 43, 100% (avg 98%) | 11, 11 of 11 |

Reading it:

- **Pick and playoff odds hold up.** Both beat a blind guess from preseason on and sharpen steadily. Calibration is
  about right; if anything the middle bins are a little timid (60% calls came in 75%), but four seasons can't settle
  that. Title odds can't be judged: four champions, each given 11-13% at the end of the regular season.
- **MaxPF runs low, early.** The engine under-projects the rosters it's given by about 6% for each week left through
  week 6 (113 points preseason, 56 after week 6) and 3-4% later, in both leagues and at every strength (preseason to
  week 6: the three weakest teams −82, the three strongest −50). Roster moves add another 36 points preseason. Since it hits every team alike, ranks and pick odds are
  mostly unaffected, but the 80% range catches the real total only 65-75% of the time before week 9.

## Where the MaxPF shortfall comes from (`replay_players.py`)

Each rostered player's expected points over the weeks left (level, chance of playing each week, scatter table) against
what he scored. Per team, all rostered players: +224 points more than expected preseason, +102 after week 6. About
two-thirds is **games**: rostered players played more often than the availability chain expects. Starters especially:
veterans at 80-120% of their position average played 0.65 more games each over 14 weeks than expected, those above
120% 0.94 more. The rest is points a game, mostly young bench players (NFL years 2-3, below 80% of the position
average): +57 a team preseason. Managers keep the ones who break out. Rookies on the bench played 1.1 games fewer than
expected. Kickers and defenses ran 0-7 points a team high.

One cause is visible in the fit: `fit_params.py` measures availability over all 18 NFL weeks, and starters miss more
games in weeks 15-18 (rest, shutdowns). On a stand-in for the fit's population (last season's top 48 QB / 108 RB / 120
WR / 48 TE by points a game, 2016-2025), fitting on weeks 1-14 alone moves a starter's expected games out of 14 up by
0.2-0.9 (QB tier 1: 10.9 to 11.4; WR tier 2: 11.6 to 12.0), about a third to a half of the gap. Not changed here.

## Draft order (questions for Colin)

- In all four drafts, the **winner of the 5th-place game picked 7th and the loser 8th**. The app's rule (playoff teams
  by finish, champion last) gives the 5th-place team pick 8 and the 6th-place team pick 7. Scored against the real
  drafts, the slot log score after week 14 is −1.36 instead of −0.99.
- Die Nasty's draft after 2023 went by record at picks 5 and 6 (mohtani808, 6-8 and 1,903 MaxPF, picked 5th; ianoya,
  7-7 and 1,814, picked 6th); every other pick in all four drafts fits the MaxPF rule. That season's last-place team
  scored 233 points all year against a 1,117 MaxPF, so the MaxPF rule likely started with the next draft. The replay
  scores every season by the current rule.

## Next

1. Fit availability on fantasy weeks (1-14 for the regular season, 15-17 on their own for the playoffs) and test it on
   held-out seasons and this replay.
2. Look for a signal for young bench players' breakouts (usage trend, snap share) and test it the same way.
3. Settle the 5th/6th-place draft order with Colin.
4. Score 2026 here once it's complete.
