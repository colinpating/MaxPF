# Fitting and checking the player model

`maxpf/params.json` is fitted on nflverse data (weekly player stats, players, schedules, weekly rosters, injury
reports, and ffopportunity's usage-based expected points) for 2012–2025. Everything in it is scale-free (games, ratios, percentages), so it carries over to any league's scoring;
position averages come from the league's own scoring at run time. Needs `pyarrow` in addition to the app's packages.

```
python -I fit/download.py <data_dir> 2012 2026
python -I fit/fit_params.py <data_dir> maxpf/params.json > fit/fit_log.txt
python -I fit/backtest_league.py <data_dir> 2000
python -I fit/backtest_next.py <data_dir> 1500
git show 8402f93:maxpf/params.json > before.json        # the Nov 27 2026 model, for a paired comparison
python -I fit/compare_models.py <data_dir> before.json 5 1500
VERSIONS='{"old": ["before.json", false], "new": ["maxpf/params.json", true]}' python -I fit/backtest_pair.py <data_dir> 1000
python -I fit/fit_sleeper.py <data_dir> <sleeper_dir> && python -I fit/fit_role.py <data_dir> <sleeper_dir>   # after fit_params
python -I fit/fit_return.py <data_dir> <sleeper_dir> > fit/fit_return_log.txt   # after fit_params (reads cleared_rows.csv.gz)
```

## What was fitted (refined Nov 27 2026, availability Dec 12 2026, refit Dec 13 2026; full output in fit_log.txt)
**Preseason level** = recent seasons weighted by games (each older season counts about 0.31–0.55 as much), pulled
toward a low target by K0 "games", times an age factor. Held-out seasons, players with 4+ games:

| | Last season's pts/game alone | Model | Typical miss (pts/g) |
| --- | --- | --- | --- |
| QB | 0.17 | 0.38 | 4.0 |
| RB | 0.24 | 0.43 | 3.7 |
| WR | 0.24 | 0.47 | 3.0 |
| TE | 0.20 | 0.38 | 2.6 |

- Fitted per game played since Dec 13 2026 (each player-season weighted by its games, every player with a game; before,
  each player-season with 4+ games counted once). The simulator multiplies the level by the games a player plays, and
  players who end up playing more score more (backups who take the job, starters who keep it), so per player-season
  the level came up about 3% short in the games that count. Rosterable players, held out, points a game played ÷ level:
  QB 1.032 → 1.007, RB 1.029 → 0.998, WR 1.030 → 1.016, TE 1.023 → 1.007; squared miss a game played −0.09 ± 0.17
  (8 of 11 seasons better). The unweighted R² above dips by up to 0.015. The no-history target m rose (QB 0.26 → 0.44,
  RB 0.28 → 0.40, TE 0.28 → 0.43): players with little history who get games are the ones who earned them. The
  pull and decay barely moved, so in-season weights, uncertainty and the rest were refit on the new levels in the same
  run (all within a few percent of before; fit_log.txt).

- Pulling toward the position average with the strength that game-to-game noise implies did worse (WR 0.47 → 0.41)
  and overrated players with few recent games by 1.7–4.2 pts/g; the fitted pull is unbiased for them.
- Age: a steady % change per year beat curves with 1–4 bends for RBs, WRs and TEs; QBs keep bends at 25 and 33.
  Versus age 26: RB 0.93 at 28, 0.86 at 30, 0.79 at 32; WR 0.93 / 0.87 / 0.82; TE 0.97 / 0.94 / 0.92;
  QB 1.25 at 22, 1.08 at 24, about 0.97–0.99 from 28 on.

**In season** (refined Nov 27 2026). The level blends the preseason level with this season's games:
`(n × this season + K × preseason level) / (n + K)`.
- This season's rate leans partly on usage-based expected points (what a player's targets, carries and throws usually
  produce, from ffopportunity), so touchdown luck counts for less. Weight on usage: QB 50%, RB 44%, WR 39%, TE 64%.
- Recent games count more: a game six games back counts half as much.
- The preseason level counts as K games, fewer when it rests on little history: K = K1 × (W + W0) / (two full seasons
  + W0), W = games behind it with older seasons discounted. K1: QB 6.6, RB 3.4, WR 5.7, TE 4.6; for QBs K is
  proportional to history (a backup's preseason level counts for little). Rookies, whose preseason level comes from
  their NFL draft slot, have their own K: QB 5.8, RB 2.9, WR 2.6, TE 3.7.
- Not played yet once the season is under way: such players score 67% (tier 0), 76% (tier 1) and 94% (tier 2) of their
  preseason level when they do play, so the level is marked down by that much.

Held-out R² for points per game over the rest of the fantasy regular season (checkpoints after weeks 1–13 together;
in brackets after weeks 3 / 6 / 9 / 11):

| | Before (K1 only) | Without usage data | Refined |
| --- | --- | --- | --- |
| QB | 0.345 [0.41 / 0.38 / 0.35 / 0.22] | 0.383 | 0.390 [0.46 / 0.44 / 0.38 / 0.26] |
| RB | 0.508 [0.53 / 0.55 / 0.50 / 0.42] | 0.524 | 0.530 [0.56 / 0.57 / 0.52 / 0.44] |
| WR | 0.499 [0.56 / 0.55 / 0.48 / 0.41] | 0.507 | 0.510 [0.58 / 0.55 / 0.48 / 0.42] |
| TE | 0.427 [0.49 / 0.45 / 0.43 / 0.37] | 0.432 | 0.442 [0.52 / 0.47 / 0.44 / 0.38] |

Refit Dec 13 2026 on the per-game-played preseason levels: QB 0.383, RB 0.528, WR 0.508, TE 0.441 (within 0.007 of
the refined column; fit_log.txt).

"Without usage data" is the fallback the app uses when the expected-points file can't be downloaded. Sleeper lists
nflverse (GSIS) ids for only about a quarter of fantasy-relevant players, so the app matches players by GSIS id, then
ESPN id, then name and birth date (`maxpf/usage.py`, Matcher): all 514 players with a 3+ point Sleeper projection in
a 2025–26 week match. Most of the
gain for QBs and RBs comes from the history-based K and the mark-down for players who haven't played.

Tested and not used: usage-based expected points in the preseason and next-season level (held-out R² QB 0.393 →
0.389, RB 0.439 → 0.437, WR 0.467 → 0.466, TE 0.379 → 0.375; last season's points per game already carry it);
a half-life of 4 games instead of 6 (about the same).

**Uncertainty** of a player's true level (sd, as a share of it), by tier, because stars' levels are steadier than
depth players': QB 0.29 / 0.17 / 0.13, RB 0.38 / 0.31 / 0.20, WR 0.25 / 0.23 / 0.17, TE 0.32 / 0.29 / 0.17 (tiers
0 / 1 / 2, Dec 13 refit; one value per position before Nov 27: 0.22, 0.33, 0.22, 0.28). Wider with less history. A rookie's level with his
NFL draft slot known: QB 0.30, RB 0.54, WR 0.59, TE 0.39. In season the sd narrows as `sqrt(Ku / (Ku + n))`, with Ku
(QB 8.7, RB 2.2, WR 3.2, TE 5.9) set so the predicted spread of rest-of-season points per game matches the real
spread for starters (weeks 3 / 6 / 9 / 11, e.g. WR 0.20 / 0.18 / 0.16 / 0.15 predicted vs 0.18 / 0.16 / 0.19 / 0.21
real).

**Availability** (refit Dec 12 2026, after the league replay showed rostered starters playing more games than the
app expected; see "Availability refit" below), by position and tier (level vs the position average). Fitted on
players a 12-team dynasty league would roster (top 48 QB / 108 RB / 120 WR / 48 TE).
- Weekly chain: deep-bench players (tier 0) miss the next game 13–27% of the time after playing, starters 4–8%, in
  every week but the NFL's last. The last week is fitted on its own, because starters rest and the hurt are shut down:
  the miss rate after a game played is 1.2× (tier 0), 2.2× (tier 1) and 3.4× (tier 2) the usual one, and a player
  already out stays out 58–91% of the time.
- Players differ in how often they get hurt (Dec 13 2026): each simulated season draws a player's own miss rate after
  a game played around his tier's (a Beta with 16 games' worth behind it, `model.miss_spread`). With one rate for
  everyone, the chain under-counts the games of players who stay healthy (expected games fall off more slowly than
  the rate rises), and healthy rostered players were projected 0.15–0.25 games short over the rest of a season.
  Next season's projection keeps one fixed rate, because nextmodel's share of games is fitted to that.
- Injury report: Out 0%, Doubtful 1%, Questionable 68%. Not listed, on a team and having played the team's last game
  (since the evening of Dec 13 2026, by position): tier 0 90-93% (QBs 78%: backups), tier 1 98-99%, tier 2 99-100%.
  Before, that rate counted players moved to a reserve list or cut as not listed: 85% (tier 0) to 97%. In week 1, not
  listed: 78%, 97% and 99.5% (deep-bench players are more often inactive then).
- Whole season lost (not retired), preseason, for players who start it healthy (on a team, no injury tag), positions
  pooled: tier 0 1.6–5.9% by age, tier 1 0–1.1%, tier 2 0. Players who start it on a reserve list (IR, PUP,
  suspended) get an extra chance on top of what the chain gives a player out long: 44%, 26% and 0 by tier. Both from
  2016–2025 since Dec 13: nflverse's weekly rosters list only 78–87% of the players who played in week 1 as on a team
  in 2012–2015 (99–100% from 2016), which put dozens of healthy 2015 players on reserve lists or on no team. The weekly
  chain reads only games played and keeps every season.
- In season, each player's own record: the miss rate after a game played is (16 × the tier's rate + w × misses after
  a game played) / (16 + games played followed by another team game + w × those misses), so a player who keeps
  playing misses less than the tier; each simulated season then draws his rate around that, with that many games'
  worth behind it. w is 1 for the deep bench, whose misses are lost roles that last, and 0 for starters (tiers 1-2),
  whose misses are injuries that heal: held out, a starter who had missed a game after playing one went on to miss at
  the tier's rate, not the higher one w = 1 gave him (since the evening of Dec 13 2026; before, w = 1 for everyone).
- In season, a player with no injury tag who missed his team's last games (the evening of Dec 13 2026, "Players on a
  team with no injury tag" below): his chance of playing the next one is fitted on such players, by position, tier, 1,
  2 or 3+ games missed and whether he has played that season (`model.back_game`, `return_play`). Tier 1 back from one
  game: receivers and tight ends 90-93%, backs 68%, QBs 49%; tier 2 about 97%. The chain's chance of coming back,
  fitted on everyone who missed a game (most of them hurt and listed), said 28-47%. And a player on a reserve list in
  season plays no more games that season, beyond what the chain gives a player out long, 53% / 38% / 24% of the time by
  tier (`model.reserve_out_now`); the chain alone had them playing about twice the games they did.
- A game is a game with a stat line (a throw, carry, target, return, tackle or penalty), in the fit (nflverse) and in
  the app (`scoring.stat_line` on Sleeper's weekly stats) since Dec 13; Sleeper's games-played flag also counts special-teams-only games, 18% more games for QBs, RBs, WRs and TEs
  in 2020–2025 (40% for TEs), nearly all of them deep-bench players.

**Season-wide swing in scoring** (Dec 13 2026, fit_params.py, same run): some seasons score more than others across
the whole NFL (points a game played ÷ level, held out, 0.95 in 2017 and 2023, 1.13 in 2018), which moves every team
together. Measured on players a lineup might use (level at least half the position average) as the spread across
seasons of log(points scored ÷ projected), less the spread the players' own luck gives (bootstrap within each season):
4.4% preseason, 2.5% after week 3, 1.2% after week 6, 0 after week 9, 2.1% after week 11 (noisy). Fitted as
sd0 × K / (K + weeks played): sd0 0.044, K 2.8 weeks. Each simulated season draws one factor with mean 1 on every QB,
RB, WR and TE's level (`Season.swing_sd`, `model.season_swing`; next season uses sd0), so it widens the MaxPF ranges
without moving their middle or the pick odds.

**Next season** (fit_params.py, same run):
- Chance of no games next season, retirement included, by position, tier and age. Deep bench (tier 0) at 33+: QB 42%,
  RB 52%, WR 57%, TE 53%. Starters: 0–17%.
- A rookie's year-one level by NFL draft slot, as a share of the position's pool average (made monotone with
  weighted pool-adjacent-violators). Picks 1–10 / 11–32 / 33–64: RB 1.50 / 1.06 / 0.94, WR 0.95 / 0.84 / 0.64,
  QB 0.86 / 0.80 / 0.68, TE 0.91 / 0.91 / 0.61. Chance of no games rises from 0–4% to 21–69% for picks 151+.
- Tested and not used: a second-year factor. Players entering year 2 beat the projection on average (QB +1.5 pts/g,
  TE +0.7, WR +0.5), but scaling them up didn't improve held-out accuracy at any position (RB 0.439 → 0.433).

## Whole-engine check (`backtest_league.py`)
Ten simulated 12-team superflex leagues (2016–2025), rosters of 26 drafted from preseason levels, random schedules,
real weekly points. Mildly in-sample: params.json was fitted on these seasons. Since Dec 12 2026 each checkpoint knows
what the app would: reserve lists and the injury report for the next game (nflverse weekly rosters and injury reports)
and who is on no NFL team. Before, every player started healthy, which hid the season-lost double count described in
"Availability refit" (the old table: bias −42 preseason, −12 after week 6; 79% preseason inside the 80% range). Before
and after the refit, both with the app's information:

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Bias in final MaxPF | −81 → −29 | −33 → −12 | −12 → −0.5 | −6 → +0.2 |
| Typical miss | 209 → 196 | 106 → 102 | 70.9 → 70.0 | 47.7 → 47.4 |
| Real result inside the 80% range | 76% → 84% | 83% → 83% | 87% → 84% | 90% → 86% |
| Top-3 pick, Brier (blind guess 0.19) | 0.184 → 0.183 | 0.094 → 0.093 | 0.091 → 0.090 | 0.059 → 0.058 |
| Draft-slot log score (blind −2.48) | −2.480 → −2.482 | −2.011 → −2.013 | −1.827 → −1.819 | −1.638 → −1.626 |
| Old app's structure: inside its 80% range | 28% | | | |

Per league, the squared miss fell by 5,399 ± 5,870 preseason (8 of 10 seasons), 821 ± 1,180 after week 6 (9 of 10),
123 ± 352 after week 9 (7 of 10) and 26 ± 116 after week 11 (4 of 10); ± two standard errors.

Dec 13 2026: the adding-up and deep-bench games fix (games by stat line, scatter tables by level that average 1 as
drawn, levels per game played, each player's own injury rate drawn per season, the season-wide swing; replay/README.md).
The same leagues projected by both models (`backtest_pair.py`, 1,000 simulations each):

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Bias in final MaxPF | −30 → −26 | −12 → −23 | 0 → −9 | 0 → −7 |
| Typical miss | 196 → 194 | 101 → 104 | 69.9 → 69.9 | 47.3 → 47.3 |
| Squared miss, new − old | −911 ± 2,080 | +464 ± 533 | +2 ± 187 | −7 ± 140 |
| Real result inside the 80% range | 83% → 79% | 83% → 77% | 84% → 78% | 88% → 78% |
| Draft-slot log score | −2.419 → −2.425 | −1.831 → −1.812 | −1.689 → −1.691 | −1.491 → −1.493 |

The Dec 12 numbers rested on offsetting errors: scatter tables that averaged above 1 as drawn (+82 a team preseason,
+42 after week 6) against too few games and too low a level. Now each piece is right held out and the ranges match
the spread within a season (implied sd 0.099 / 0.053 / 0.037 / 0.026 of MaxPF against a real 0.098 / 0.054 / 0.039 /
0.026), and with the season-wide swing above they hold 77-79% (73-77% without it). Pick and playoff odds didn't
move: the draft ranks teams against each other. In season MaxPF still ran short on games (about −24 a team after week 6),
which the next fix takes most of; see "Players on a team with no injury tag" below. The preseason ranking
can't be judged here, because a snake draft makes the teams nearly equal. The pick and playoff odds are close to
calibrated: in `compare_models.py`'s 50 leagues after week 9, teams given about 60% or 80% for a top-3 pick got one 59%
and 83% of the time, and teams given about 40% or 60% for the playoffs made it 42% and 64% (Nov 27 model).

## League replay (Dec 12 2026; `replay.py`, `replay_players.py`)
The same engine on Colin's real leagues (Die Nasty 2023-2025, Super Dynasty 2025), as it would have run before week 1
and after weeks 4, 6, 9, 11 and 13; full write-up in replay/README.md. Pick and playoff odds beat a blind guess from
preseason on and look calibrated. Unlike the simulated leagues above, MaxPF ran low on real rosters: −113 against the
rosters it was given preseason, −56 after week 6, nearly all of it games rostered players played beyond what the
availability chain expected. After the refit below: −70 and −36, the real total inside the 80% range 77% and 83% of
the time (71% and 75% before), with the odds unchanged within noise. Real drafts gave the 5th-place game's winner pick
7 and its loser pick 8; the engine now does the same by default (`Season.fifth_winner_first`; Colin: decided year by
year, so it's a setting in the app, `main.py` and the hub's config). Then Sleeper before week 1 and QB roles (below):
preseason −70 → −48 (−51 with the role values fitted on 2020-2022 only, before any replayed season), the real total
inside the 80% range 77% → 81%.
Split by source (Dec 13, `replay_split.py`): fed every player's real weekly points, the engine's adding-up equals the
kept-roster MaxPF exactly; nearly all the squared miss is the players' projections (games and points a game) and roster
moves; the adding-up runs about 3 points a team-week high (scatter tables that average 2-6% above 1 for deep-bench
players as drawn, and simulated weeks that scatter more than real ones), offsetting part of the games shortfall.
Then the adding-up and deep-bench games fix (Dec 13, above and replay/README.md): kept-roster bias −48 → −13
preseason, −33 → −21 after week 6, 0 after week 9; mean absolute miss and slot log score better at every checkpoint;
the real total inside the 80% range 81% preseason and 77-85% in season.

## Availability refit (Dec 12 2026; `fit_params.py`, `availability_heldout.csv.gz`)
The replay traced the shortfall to three things in the availability fit:
1. The chance of losing the whole season was fitted on every player, including those already hurt at week 1. The app
   also starts a hurt player from their injury tag, so they were counted twice: tier 0 / 1 / 2 got 9.9 / 3.4 / 0.8%
   where players healthy at week 1 lose the season 3.4 / 0.5 / 0% of the time. Now it's fitted on players healthy at
   week 1, and players on a reserve list get only what the weekly chain doesn't already give them.
2. The weekly chain pooled all 18 NFL weeks. Starters miss 15-20% of the final week (rest, shutdowns) against about 7%
   otherwise, so pooling spread that over every fantasy week. Now the final week has its own rates.
3. Everyone in a tier had one miss rate. Now each player's own record this season counts as well, shrunk toward the
   tier's rate by 16 games' worth (chosen from 4, 8, 16, 32, 64 on held-out seasons).

Held out one season at a time (2015-2025, every player in the fit's population who was on a team, games in fantasy weeks
1-14 or 7-14), expected minus played games and squared miss, old fit against new:

| | Bias, old → new | Squared miss, new − old | Seasons better |
| --- | --- | --- | --- |
| Preseason | −0.46 → −0.14 games | −0.50 ± 0.34 | 9 of 11 |
| After week 6 | −0.18 → −0.14 | −0.010 ± 0.016 | 9 of 11 |
| Own record after weeks 3, 6, 9 (healthy players), against the tier's rate | −0.23 → −0.15 | −0.067 ± 0.039 | 10 of 11 |

Every group in the preseason table moved toward zero except two small ones: tier-1 players listed on the week-1 report
(n = 51, +0.39 → +0.62 games) and tier-1 players on a reserve list (n = 46, −0.05 → −0.42). The other fitted numbers
were unchanged then: a full rerun on Dec 12 moved them only in the third or fourth digit (newer nflverse files), so
params.json kept the Nov 27 values for them. Since Dec 13 everything comes from one full run (fit_log.txt), because
the level is now fitted per game played and the in-season weights rest on it. The backtest and the replay above show
the refit in the whole engine.

## Players on a team with no injury tag (the evening of Dec 13 2026; `fit_params.py`, `availability_heldout.csv.gz`)
Colin asked whether in season MaxPF was still consistently low. After week 6 it was: −24 a team, low in 8 of 10
simulated seasons and in all four replayed ones. Real games swapped in for one group of players at a time (on the
same simulated seasons) put it on games of players with no injury tag: those who had missed their team's last games
(+7 a team), those who had missed one earlier and played since (+7), and those who never missed (+13, noisy), with
players on a reserve list the other way (−7: projected to play about twice the games they did). Three causes:
1. **A player with no tag coming back from a miss was given the chain's chance of coming back**, which is fitted on
   everyone who missed a game, most of them hurt and on the injury report. One with no tag has been cleared: tier-1
   receivers and tight ends back from one game missed played the next 90-93% of the time, backs 68%, QBs 49% (benched
   starters), tier 2 about 97%, where the chain gave 28-47%. Now `return_play` gives the chance by position, tier, 1, 2
   or 3+ games missed and whether he has played that season (one who hasn't is mostly a backup kept inactive: 12-44%).
   Cells under 30 take the position's tier over all runs, then all positions, then the tier below.
2. **The healthy chance of playing the next game counted players moved to a reserve list or cut as not listed** (the
   injury report doesn't list them; the app gives them a tag). Fitted on players on a team who played the team's last
   game, by position: tier 0 90-93% (QBs 78%), tier 1 98-99%, tier 2 99-100%, where it was 85% / 95% / 97%.
3. **The own record counted every miss after a game played.** In 2016-2025, a starter who had missed a game after
   playing one went on to miss at the tier's rate (tier 1, no tag, the rest of the season: 5.6% of games after a game
   played with one miss behind him, 5.7% with none), while a deep-bench player's misses last (lost roles: 16% against
   10%). A miss now counts 0 for starters and 1 for the deep bench (chosen
   from 0, 0.25, 0.5 and 1 on held-out squared miss, one weight for tier 0 and one for tiers 1-2).
And the other way: **a player on a reserve list in season** gets a chance of no more games that season beyond what the
chain gives one out long, 53% / 38% / 24% by tier (`reserve_out_now`), set so the two together give the games such
players played (2016-2025, from week 2 on), as the preseason one does.

Held out one season at a time (fit_log.txt), games over the weeks left to 14, expected minus played:

| | Before → now | Squared miss, now − before | Seasons better |
| --- | --- | --- | --- |
| After week 6, tier rates (healthy / reserve list) | −0.06 overall; healthy −0.21 / −0.16 / −0.23 → −0.03 / +0.01 / −0.05 by tier; reserve +0.98 / +0.91 / +0.60 → −0.09 / +0.16 / +0.02 | −0.187 ± 0.064 | 9 of 10 |
| Own record after weeks 3, 6, 9 (no tag) | −0.08 → +0.10; missed earlier −0.13 / −0.46 → −0.02 / +0.10 (deep bench / starters), on a run of misses +0.27 / −1.38 → +0.45 / −0.02 | −0.150 ± 0.056 | 10 of 10 |

The deep bench on a run of misses runs +0.45 games high: mostly players who haven't played all season (backups kept
inactive), whom the chain brings back after the first game too readily. They rarely make a lineup.

The whole engine on 40 simulated leagues (`backtest_pair.py` with `REPS=4`: each season's league as above plus three
drafted with managers disagreeing, 1,000 simulations each), the same leagues projected by both:

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Bias in final MaxPF | −25 → −25 | −23 → −12 | −10 → +3 | −7 → +2 |
| Seasons low (of 10) | | 8 → 7 | 7 → 4 | 6 → 4 |
| Typical miss | 194 → 194 | 108 → 106 | 67.6 → 67.0 | 45.2 → 44.9 |
| Squared miss, now − before (2 se over seasons) | 0 | −547 ± 385 | −91 ± 289 | −25 ± 145 |
| Real result inside the 80% range | 82% | 75% → 76% | 79% → 78% | 83% → 82% |
| Draft-slot log score, now − before | 0 | −0.011 ± 0.015 | 0.000 ± 0.017 | 0.000 ± 0.012 |
| Top-3 pick Brier / playoff Brier, now − before | 0 | +0.0023 ± 0.0024 / −0.0017 ± 0.0019 | −0.0005 / +0.0005 | +0.0015 ± 0.0013 / −0.0010 ± 0.0013 |

On the ten leagues alone (one per season) the slot log score after week 9 came out −0.040 ± 0.016, which is why the
other 30 were added: with them it is 0.000. What's left after week 6 (−12, 7 of 10 seasons low, not distinguishable
from zero): rookies' games (about +5 a team with their real games in; rookies aren't in the availability fit, which
needs an NFL past) and deep-bench players who never miss (these leagues have no Sleeper projections, so their deep
bench runs on tiers alone; the app gives tier-0 backs, receivers and tight ends Sleeper's role).

## Before and after the Nov 27 2026 refinement (`compare_models.py`)
The same 50 simulated leagues (five per season, 2016–2025, managers disagreeing a little in the draft), projected by
the model as of Nov 27 2026 and by the refined one:

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Typical miss in MaxPF, before → after | 214 → 204 | 109 → 107 | 71 → 70 | 47.6 → 46.8 |
| Inside the 80% range | 80% → 80% | 85% → 83% | 88% → 87% | 89% → 88% |
| Draft-slot log score (blind −2.48) | −2.49 → −2.48 | −2.02 → −2.02 | −1.79 → −1.76 | −1.54 → −1.52 |
| Top-3 pick, Brier | 0.190 → 0.185 | 0.110 → 0.110 | 0.082 → 0.080 | 0.056 → 0.055 |

Per league, the squared miss fell at every checkpoint (preseason by 4,290 ± 1,508, after week 9 by 200 ± 137, after
week 11 by 72 ± 55; ± two standard errors), and the slot log score rose after week 9 (+0.022 ± 0.013). The gains are
real but modest: once points are banked, most of what's left is week-to-week scatter that no data removes. The
preseason gain comes mostly from rookies starting at their NFL draft slot instead of the rounds 1–3 average. Without
the usage file, the in-season results are a little worse than with it (typical miss after week 9: 70.0 vs 69.6).

## Sleeper's projection for the next game (used since Nov 29 2026; `fit_sleeper.py`)
Sleeper's past weekly projections, 2020–2025 (the "Collect Sleeper projections" job keeps them on the data branch),
rescored in the fit's half-PPR. They know news, depth charts and matchups that games so far can't show. Each week:
- rescale Sleeper's numbers so that, by position, they average the same as our levels over the players they cover
  (as-is, Sleeper's QBs run about 7% high in this scoring and would lift every team's MaxPF together);
- leave players with an injury tag alone (the injury model already gives them a chance of sitting, and Sleeper's
  number may discount the injury too);
- level for the next game = `(1 − w_next) × ours + w_next × Sleeper`, and for the games after it the same with
  `w_later`; the level's uncertainty shrinks by `sd_scale`.

| | Weight, next game / later | Next game R² | Later games R² | Rest of season R² |
| --- | --- | --- | --- | --- |
| QB | 0.59 / 0.64 | 0.248 → 0.260 | 0.187 → 0.199 | 0.470 → 0.494 |
| RB | 0.88 / 0.49 | 0.315 → 0.356 | 0.281 → 0.291 | 0.536 → 0.566 |
| WR | 0.89 / 0.55 | 0.267 → 0.294 | 0.259 → 0.266 | 0.541 → 0.560 |
| TE | 0.60 / 0.47 | 0.181 → 0.201 | 0.155 → 0.163 | 0.382 → 0.403 |

Held out by season, all players (with no usable projection a player keeps our level). On 30 paired simulated leagues
(`compare_models.py` with the Sleeper folder), the gain gets small once a whole team is added up, because most of
what's left in a team's MaxPF is week-to-week scatter (about 89% of a team's remaining uncertainty after week 11):
draft-slot log score +0.007 ± 0.019, +0.019 ± 0.012 and +0.003 ± 0.015 after weeks 6, 9 and 11; top-3 Brier a little
better at every checkpoint; MaxPF miss unchanged (101.5, 69.1, 45.7). Caveat: Sleeper keeps its last projection
before each game, so late-week news is in the test, while the weekly job reads Tuesday's.

**Over which players (Dec 12 2026).** The fit rescales over every player Sleeper projects (our level above 0.5, no
injury tag); the app rescaled over the league's rostered players instead. Managers roster the players Sleeper likes,
so over their rosters Sleeper's numbers run 3-6% higher against ours than over the NFL's top players (before week 1,
in every league-season of the replay), and the rescale took that back from exactly the players it should lift. The app now rescales over the same
players as the fit. League replay, against the same code before (kept-roster MaxPF bias after weeks 4 / 6 / 9 / 11:
−46 / −36 / −7 / −8 → −39 / −33 / −6 / −7; MaxPF miss 105 / 67 / 46 / 29 → 103 / 65 / 45 / 29; slot log score and
playoffs Brier unchanged within ±0.006).

## Sleeper before week 1 and QB roles (Dec 12 2026; `fit_role.py`, `role_heldout.csv.gz`, `role_qb_heldout.csv.gz`)
The replay's preseason shortfall came mostly from players whose role changed over the offseason: backup QBs named the
starter (Jordan Love 2023, Sam Darnold 2024, Bo Nix as a rookie) and young backs and receivers who took a starting job
(Kyren Williams, Puka Nacua, Chase Brown). Before week 1 the app knew only past seasons; Sleeper's projections, which
know depth charts, came in from week 1 on. Two additions, fitted on 2020-2025 week-1 projections and held out by season
(`python3 -I fit/fit_role.py <data_dir> <sleeper_dir>`, after `fit_params.py`, which keeps what it writes):

- **Level.** Sleeper's week-1 projection is blended into the preseason level as in season (`sleeper_pre`: weight for
  week 1 / weeks after: QB 1.00 / 0.86, RB 0.78 / 0.57, WR 0.66 / 0.52, TE 0.66 / 0.48), put on our scale over the top
  players in the NFL by our level (48 QB, 90 RB, 120 WR, 42 TE), not over the league's rosters (see above).
- **QB roles.** A QB's tier stands in for his role in the availability chain, and tier 0 mixes backups (who rarely
  play) with weak starters (who play nearly every game): tier-0 QBs played about half their games either way. Sleeper's
  projected pass attempts say which: 20 or more is the starter, who gets the chain at tier 1 or above whatever his past
  points; another QB on a team whose starter Sleeper names plays week 1 8% of the time and misses 45% of games after
  one he played (`qb_role_pre`; starters played week 1 every time and missed 7%). Where Sleeper names no starter for a
  team (its entry for the starter has no stats now and then: Tom Brady and Ben Roethlisberger in 2021, Philip Rivers in
  2020), the tier chain as before. While Sleeper's entries carry no stats at all (the early offseason: none of the 2027
  week-1 entries did on Dec 12), fewer than 24 teams have a named starter and the app skips roles.

Squared miss of points in weeks 1-14, held out by season, against the projection before (mean over the six seasons,
± two standard errors; seasons better):

| Players | n | Before | Level blend | Level blend and QB roles (used) | Points bias before → used |
| --- | --- | --- | --- | --- | --- |
| Rosterable (12-team dynasty) | 2,059 | 2,202 | −124 ± 76 (6) | −289 ± 132 (6) | +0.2 → −0.5 |
| ... QBs | 315 | 4,660 | −231 ± 288 (5) | −1,308 ± 728 (6) | +5.4 → +0.1 |
| ... NFL years 2-3 | 557 | 1,616 | −158 ± 85 (6) | same | −3.9 → −2.3 |
| ... rookies | 262 | 1,478 | −90 ± 60 (5) | same | +1.6 → −1.7 |
| ... veterans | 925 | 1,922 | −80 ± 70 (5) | same | +0.6 → +0.8 |
| All | 3,719 | 1,565 | −102 ± 54 (6) | −248 ± 80 (6) | +3.6 → +2.4 |

Tested and left out: tiers for RBs, WRs and TEs from Sleeper's projection or the blended level (no better than the level
blend for them); QB roles in season (the in-season rows in `fit_role.py`'s output are against a level without the
in-season Sleeper blend, which already lowers a backup's level, so they can't say). League replay (Colin's leagues,
2023-2025): preseason kept-roster bias −70 → −48, MaxPF miss 151 → 140, real total inside the 80% range 77% → 81%,
playoffs Brier 0.204 → 0.206 and slot log score −2.124 → −2.117 (both within noise). With the values fitted on 2020-2022
only: −51, 140, 81%. Player by player in the replay, the squared miss fell at every position (QB 5,283 → 3,904, RB
2,720 → 2,514, WR 1,651 → 1,555, TE 1,522 → 1,348). Two caveats. Sleeper keeps its last projection before each game,
which is what's fitted here; in the summer its projections are rougher and depth charts unsettled, so the blend knows
less then than these numbers say. And the top 12 QBs by our level now come out about 11 points low over weeks 1-14
(about right before; the rescale is one factor a position, and Sleeper spreads QBs less than we do), though their
squared miss still falls a little (5,032 → 4,908); the QB rescale over the top 24, 32 or 64 instead of 48 changed the
QB result by under 50 against a ±700 band. In the replay, the rank order of teams' MaxPF before week 1 came out a
little worse (Spearman 0.59 → 0.54 averaged over the four league-seasons, Pearson 0.79 both): within noise for 12
teams a league.

## Back from a miss, by Sleeper's role (Dec 14 2026; `fit_return.py`, `cleared_rows.csv.gz`, `fit_return_log.txt`)
In season, a player on an NFL team with no injury tag who missed his team's last games gets his chance of playing the
next one from a table by position, tier, games missed and whether he had played that season (`return_play`, Dec 13,
`model.back_game`). The table pools starters back from an injury with backups kept inactive. In week 14 of 2026 it gave
Brenton Strange (tier 0, missed week 13, off the injury report, Sleeper projecting 4 catches) 69%, with a Super Dynasty
playoff spot riding on his Monday night. Sleeper's projection for the game tells the two apart: from `fit_params.py`'s
rows (`cleared_rows.csv.gz`: every team game of a rosterable player on a team and off the injury report, before the
final NFL week) for 2020-2025, back from 1+ team games missed, 4,057 rows:

| Sleeper's projection for the game | n | Played | `back_game` said | Used (`return_role`) |
| --- | --- | --- | --- | --- |
| RB/WR/TE over 4.5 half-PPR | 421 | 97.6% | 67.4% | 97.5% |
| RB/WR/TE 3-4.5 / 1.5-3 / 0.5-1.5 | 180 / 278 / 299 | 86% / 77% / 64% | 51% across the three | 86% / 77% / 64% |
| QB, 20+ throws | 85 | 100% | 34.2% | 99.4% |
| None, or 0.5 or less | 2,784 | 12.3% | 25.1% | the table |

The rate barely moves with games missed (over 4.5: 97-98% after 1, 2 or 3+) or tier (95-100%). Held out by season (each season's
rates from the other five; the table was fitted on all of them, which flatters it): Brier 0.172 → 0.130, better in 6 of 6
seasons. Using band 0's own rate too: 0.112 (6 of 6) and no bias, but not used: Sleeper's projections here are the last
before each game, and the app often runs earlier in the week (the hub on Tuesdays), when a player still to be cleared
may have no projection yet. Leaving band 0 on the table keeps those rows about twice as likely to play as they were, so
over all rows back from a miss the games now run 0.09 a row high where the table's errors cancelled; band 0 is mostly
deep bench. Applied only when the team's game next week is still to come (not on a bye, not already final in a week under way).
League replay (Colin's 2023-2025 leagues, checkpoints after weeks 4-13, 2,000 simulations, seed 1, against `c285eb3`):
kept-roster bias −22.9 → −19.2 after week 4, −14.7 → −11.6 after 6, +7.0 → +8.4 after 9, +0.3 → +0.9 after 11; kept-roster
miss 52.9 → 51.7 after week 6, the same within 0.2 elsewhere; playoff Brier and slot log score unchanged to the third
decimal. Not run through the engine backtests (`backtest_pair.py`).

## Tested and not used: matchups (Nov 28 2026)
Opponent: points the defense has allowed to the position so far, against the league average, as
`1 + b × (factor − 1)` (b fitted, 0.07–0.16: mostly regression). Line: the team's implied points for the next game from
the spread and total, as `(implied / average) ^ g` (g 0.29–0.39); only the next game has a line when the app runs.
Without Sleeper, held-out R² for the next game rose by under 0.01 (QB 0.184 → 0.193, RB 0.306 → 0.312, WR 0.246 →
0.250, TE 0.203 → 0.213) and rest-of-season R² moved −0.002 to +0.002. On top of Sleeper's projection, which already
reflects matchups: QB next game +0.008, TE +0.003, RB +0.001, WR −0.001, and QB rest of season −0.004. Not worth the
extra data.

## One season ahead (`backtest_next.py`)
Eight simulated leagues (end of 2016–2023): play season Y with real points, rookie draft in the real order with the
real NFL rookies in NFL-draft order (three rounds), rosters frozen, then project Y+1 as the app does. 96 team-seasons:

| | Model | Same as this season | No aging, no retirements |
| --- | --- | --- | --- |
| Typical miss in next-season MaxPF | 204 | 235 (rescaled) | 296 |
| Rank correlation within the league | 0.32 | 0.22 | 0.24 |

The real result fell inside the 80% range 79% of the time; bias −42 (about −2.5%). For the next draft, the slot log
score was −2.43 against −2.48 for a blind guess, and the top-3 Brier was 0.17 against 0.19. Snake-drafted leagues start
nearly equal, so a real league with contenders and rebuilders should separate more. On the same leagues, the model
before the refinement (one uncertainty per position) scored the same within noise: miss 204, 80% inside, rank
correlation 0.31, top-3 Brier 0.169 vs 0.167.

## Rookie value and titles: are QBs priced right? (Nov 29 2026; `title_value.py`, `title_value_report.py`)
The NFL prospect model values a rookie by his points above the average backup at his position over his first three
seasons (in the superflex league: QBs above QB25-36, 10.19 a game; backs and receivers above the 24 best left out of
the lineups; TEs above TE13-24). The question: does a point of that value buy as many titles at QB as elsewhere?

Set up before running. Replay 2015-2025 as the superflex TE-premium league with real weekly points: per season, 300
drafts of 12 rosters of 26 from preseason levels (with noise), each played under 60 random schedules; lineups started on
the in-season levels; 6-team bracket. Each drafted QB, RB, WR and TE in his first three seasons goes to a random team
(leaving the team that drafted him, which adds the best undrafted player at his position), and we record that team's
title odds, started points and MaxPF with and without him. Primary metric: title odds per 100 points of the model's
value, QB over RB, WR and TE together, ranges from resampling whole draft classes. Classes 2015-2023, 1,950
player-seasons.

| Superflex league | QB / others | 95% range |
| --- | --- | --- |
| Title odds per value point (primary) | 0.52 | 0.39-0.64 |
| Same, at most 3 QBs a team (36 rostered, not about 44) | 0.55 | 0.41-0.68 |
| Started points per value point | 0.64 | 0.61-0.67 |
| Title odds per started point | 0.82 | 0.64-0.98 |

Against WRs alone 0.63 (0.47-0.81); against RBs 0.45 (0.32-0.57). Most of the gap is roster context: a QB added to a
superflex team pushes out the team's worse starting QB (there are about 32 NFL starters for 24 spots), not a backup, so
he adds about two-thirds of his value in started points; backs, receivers and TEs add about all of theirs (1.01), since
three flex spots make the player they push out about as good as the average backup. QB points also bought fewer titles
per started point. Valuing QBs against about 13.6 a game makes the title rates match (13.85 is QB24, the last
superflex starter); that halves the model's superflex QB values. On the 2027 board, QB values times 0.52 leave 4 QBs in
the superflex top 12 instead of 6 (Mestemaker 4th, Carr 8th, Sellers 11th, Mensah 12th), the same number as the
consensus of rankings and mocks.

1QB league (2 flex, no TE premium, the model's 1QB QB value above QB13-24, 15.03): QB / others 0.64 (0.44-0.86) in
title odds per value point, 0.78 (0.70-0.95) in started points; the rates match near 17 a game (QB12 averages 17.56).

Exploratory, not set up in advance: big seasons buy more titles per point at every position (others: 0.042 per 100
value points in seasons worth 0-50, 0.071 in seasons worth 100+), and RB points bought more titles than WR points
(1.39, 1.20-1.72), partly because more of RB value comes in big seasons (52% against 28%). In the 1QB league the shared
back-and-receiver level overstates WRs (0.69 started points per value point against 0.91 for RBs).

## Contenders (Nov 30 2026; `contender.py`)
Is a point worth more to a team that's already strong? The replays below, rerun recording each receiving team's
preseason strength (best lineup on preseason levels, ranked 1-12): title odds per 100 points above the level, against
all teams, for ranks 1-4, 5-10, 11 and 12: Super Dynasty 1.14, 0.98, 0.89, 0.64; Die Nasty 1.08, 1.02, 0.85, 0.72 (ranges
in the script). A modest contender edge, much less for the weakest; no extra stud premium for contenders. The trade
check (`fit/ktc`) shows it for 2027 under each trade (`leagues/<league>_contender.json`). Rerun Dec 8, 2026 with weekly
waiver pickups (below): Super Dynasty 1.12, 0.99, 0.96, 0.63; Die Nasty 1.10, 1.01, 0.82, 0.75, the same within the ranges.

## Replacement levels, measured (Nov 29 2026; `calibrate_levels.py`, `calibrate_report.py`)

Historical calibration. The [current pricing table](ktc/README.md#one-price-for-trades-and-the-rookie-draft) uses payout dollars from cleaned replays.

A player's value to a team is its best lineup with him less its best lineup without him; points above a replacement
level L (his points less L a game in the games he plays, a season at least zero) is the shortcut, and L is what has to
be right. This measures L for any league setup (`fit/leagues/<name>.json`: teams, lineup, scoring, and each real
team's QB, RB, WR and TE counts, which `tools/publish.py` now records). Replay 2015-2025 with real weekly points: per
season 150 drafts of rosters shaped like the real league's (the real teams' counts, shuffled), each played under 40
schedules; managers start the lineup that is best on the in-season level, blended for 2020-2025 with Sleeper's weekly
projection as the live model blends it; every player who played goes to a random team, and we record the started
points, MaxPF and title odds he adds. L by position is fitted by least squares; for titles with one curve for all
positions, title odds = k x (value / 100)^g, or a straight line (g = 1). Ranges from resampling whole seasons. 6,318
player-seasons per league; results in `fit/leagues/<name>_levels.json`.

Points a game. Superflex league (TE catches 1.25; real rosters 4.8 QBs, 7.0 RBs, 10.1 WRs and 4.3 TEs a team):

| | QB | RB | WR | TE |
| --- | --- | --- | --- | --- |
| Prospect model then (average backup) | 13.33 | 8.14 | 8.14 | 7.33 |
| Started lineups | 12.7 (12.3-13.0) | 7.3 (7.1-7.4) | 7.9 (7.8-8.1) | 7.5 (7.4-7.7) |
| MaxPF | 9.9 (9.5-10.2) | 4.5 (4.4-4.5) | 4.8 (4.7-4.9) | 4.4 (4.3-4.5) |
| Titles, straight line | 14.5 (13.5-15.2) | 8.7 (8.1-9.2) | 9.5 (8.8-9.9) | 8.8 (8.1-9.3) |
| Titles, with the curve (g 1.72, 1.48-2.06) | 11.3 (10.0-12.4) | 5.5 (4.1-6.5) | 6.3 (5.2-7.4) | 5.6 (4.4-6.5) |

1QB league (no TE premium, K and DEF left out; real rosters 3.2 QBs, 7.5 RBs, 10.2 WRs and 3.5 TEs a team):

| | QB | RB | WR | TE |
| --- | --- | --- | --- | --- |
| Prospect model then (average backup) | 15.03 | 8.33 | 8.33 | 6.76 |
| Started lineups | 16.9 (16.2-17.5) | 8.0 (7.9-8.2) | 8.9 (8.7-9.1) | 7.0 (6.8-7.2) |
| MaxPF | 14.4 (13.8-15.0) | 5.5 (5.4-5.7) | 6.1 (6.0-6.3) | 4.2 (4.0-4.4) |
| Titles, straight line | 18.4 (17.4-19.1) | 9.4 (8.9-10.0) | 10.1 (9.5-10.6) | 8.1 (7.5-8.8) |
| Titles, with the curve (g 1.77, 1.54-2.26) | 15.2 (13.9-16.4) | 6.4 (4.6-7.7) | 7.0 (5.6-8.3) | 5.1 (3.5-6.1) |

- WRs need a higher level than RBs in both leagues, by 0.6-0.9 a game for started points and titles: one level for
  both overvalues receivers against backs (in 1QB, a WR value point at 8.33 adds 0.82 started points, an RB's 1.10).
- 1QB QBs: 15.03 (the average backup) is too low; at it a QB value point adds 0.77 started points.
- Superflex QBs at 13.33 sit between the started (12.7) and title (14.5) levels; title odds per value point at the
  model's levels are now about even across positions (QB 0.059 per 100, RB 0.064, WR 0.048, TE 0.050).
- Titles reward big seasons: title odds grow with a season's value to the power 1.7-1.8, so a 200-point season is
  worth about 3.3 100-point seasons. The curve explains a little more of title odds than the line (0.78 against 0.76).
  Tested in the NFL prospect model (Nov 29, 2026; its NEXT_STEPS.md): a rookie target built on the curve ranks
  players by the title odds they added here (`<out>_players.csv`, first three seasons, classes 2015-2023) slightly
  worse than the straight line at the measured levels, and with the seasons known the line tracks them better (0.685
  against 0.660 superflex, 0.611 against 0.576 1QB): the higher level already rewards big seasons, so it stays.
- MaxPF levels are far lower (4-6 a game for RB, WR and TE): best-in-hindsight lineups use depth players' big weeks.
- Historically used by the prospect model (the title levels for every tab, and its title odds fitted to these replays' title
  odds) and `fit/ktc` (the trade check: veterans and past rookies recalibrated to these replays' measured title odds,
  `fit/ktc/replay_title_odds_<league>.csv`). The big-season curve was briefly tried there too and dropped for the same
  reason as in the prospect model.
- The shortcut itself holds: points above the started level explain 0.94-0.98 of the points players add (QBs in 1QB
  0.79, where a QB value point adds less the bigger the season: free slope 0.59).

## Replacement levels with waiver pickups (Dec 8, 2026; `calibrate_levels.py` with `CL_WAIVERS`, `waiver_usage.py`)

Historical calibration. The [current pricing table](ktc/README.md#one-price-for-trades-and-the-rookie-draft) uses payout dollars from cleaned replays.

Colin asked whether the replays' drafted teams were realistic; they had one gap: no waiver pickups, so a bye or an injury
could only be covered from the roster, which made depth worth too much. Now every replay team can also start, each week,
the k-th best free agent at each position by that week's projection (`waiver_line`). k is set so replay teams start
pickups as often as the real teams do, from the leagues' Sleeper history (`tools/collect_league_history.py`; started
pickups per 100 team-weeks and points a start: Die Nasty 2023-26 QB 4.2 at 16.2, RB 12.9 at 6.6, WR 14.7 at 4.8, TE 10.6
at 5.2; Super Dynasty 2025-26 QB 9.0 at 15.2, RB 14.5 at 7.7, WR 22.8 at 6.5, TE 4.3 at 5.2), matching the points from
started pickups per team-week: 1QB QB 5, RB 7, WR 6, TE 8; superflex QB 4, RB 8, WR 5, TE 12. A first try matched the
projections of the pickups real teams started (`waiver_history.py`), which put the 1QB QB pickup at the best free agent:
replay teams then started one 26 times per 100 team-weeks and the 1QB QB level went to 20.4. Colin caught it ("the
waiver wire quarterbacks are all projecting for like 11 points or less"); the 5th best projects about 10 in the weeks
he's started and scores 11.6.

Same replays otherwise (150 drafts x 40 schedules, 2015-2025, 6,318 player-seasons per league). Points a game:

| | QB | RB | WR | TE |
| --- | --- | --- | --- | --- |
| Superflex, titles (straight line), no pickups | 14.46 (13.46-15.21) | 8.66 (8.06-9.16) | 9.45 (8.84-9.90) | 8.75 (8.11-9.27) |
| Superflex, titles, pickups | 15.15 (14.40-15.76) | 9.26 (8.82-9.83) | 9.85 (9.37-10.27) | 9.34 (8.70-9.95) |
| Superflex, started, pickups | 13.37 (13.13-13.67) | 7.96 (7.77-8.19) | 8.39 (8.23-8.55) | 8.06 (7.92-8.19) |
| 1QB, titles (straight line), no pickups | 18.35 (17.45-19.09) | 9.37 (8.89-10.00) | 10.10 (9.50-10.55) | 8.11 (7.54-8.84) |
| 1QB, titles, pickups | 18.91 (18.15-19.64) | 9.92 (9.33-10.44) | 10.48 (9.83-10.87) | 8.75 (8.05-9.18) |
| 1QB, started, pickups | 17.72 (17.30-18.27) | 8.54 (8.36-8.72) | 9.05 (8.87-9.26) | 7.48 (7.25-7.69) |

- Every level rises 0.4-0.7 a game: with the wire there to cover byes and injuries, a fringe player adds less. Title
  odds a player-season added correlate 0.97-0.99 with the no-pickup replays; the losses are at the bottom (1QB QBs under
  15 a game 0.14-0.26 points of title odds -> about 0; RBs at 8-10 a game 0.86 -> 0.54 in 1QB, 0.98 -> 0.60 superflex)
  and the best seasons add the same (RBs at 16+ 12.3 -> 12.5 in 1QB).
- Straight-line rates: 1QB 0.0862 -> 0.0940 per 100 points, superflex 0.0712 -> 0.0757. At the new levels a point buys
  closer to the same title odds at every position in 1QB (per 100 points QB 11.0, RB 9.3, WR 9.2, TE 9.8; without
  pickups QBs and TEs bought more), superflex alike (7.1-8.2).
- Where the levels fall (points a game of the N-th best, 8+ games, 2015-2025): 1QB QB 18.9 is the QB9 (QB12 17.7), RB
  9.9 the RB29, WR 10.5 the WR30, TE 8.75 the TE10; superflex QB 15.2 the QB20 (QB24 14.0), RB 9.3 the RB32, WR 9.9 the
  WR35, TE 9.3 (TE premium) the TE18. About the last starters, a little above them for 1QB QBs and WRs.
- Used in the December 8 release (Colin: "ok rebuild but make sure this makes sense"): `fit/leagues/<league>_levels.json`, the
  prospect model's levels and title-odds curve, the trade check (`fit/ktc`: levels, rates and
  `replay_title_odds_<league>.csv`) and the contender edge (`contender.py`, now with the same pickups).

## What the trade check teaches the next-season projection (Dec 1, 2026; `next_fair.py`, `next_fair_stage2.py`, `backtest_next_fair.py`)
Colin: "Can we learn anything from our trade model that's worth incorporating into our max pf model? Again make sure don't
make the mistake of comparing old model optimized to non optimized new idea." Every idea from `fit/ktc` was tested at its
best on one held-out design, the trade check's: target seasons 2015-2025 held out one at a time and players in ten groups,
so neither the season scored nor the player's own seasons train anything. The current model is refitted on every fold too
(params.json saw all those seasons). Settings (blend weights, factors, knees) are chosen on the other seasons. Rows: the
players a 12-team dynasty league rosters (top 48 QB, 108 RB, 120 WR, 48 TE by recent points a game); points a game for
those with 4+ games, games for all of them (0 if they didn't play). Two timings: inputs at the end of the base season, and
the base season cut at week 12 (the next-season tab in November). Results in `next_fair_full.txt`, `next_fair_w12.txt`.

Points a game next season, squared error against the current model (90% range over resampled players; seasons better of 11):

| Idea (from the trade check) | End of season | Week 12 |
| --- | --- | --- |
| Half the current level, half a boosted model (LightGBM: the level, the last three seasons' points a game and games, usage from nflverse and ffopportunity, draft pick, contract from OverTheCap, team scoring; weight chosen on the other seasons, 0.5 nearly every time) | -3.1% (-4.3 to -1.7), 11/11; R2 0.590 to 0.603 | -3.2% (-4.6 to -1.9), 10/11 |
| The boosted model alone | -0.2%, a tie | -0.3% |
| Touchdowns at usage (fitted weight) | -0.5% (-1.0 to 0.0) | -0.4% |
| The mix with touchdowns at usage | -3.2% | -3.2% |
| Draft-round factor for players entering NFL year 2 or 3 | +0.4% (by position +0.7%), worse | +0.4% |
| Backs' own age factors near 30 (28-29.5, 29.5-31, 31+) | +0.6%, worse in 11/11 | +0.6% |
| Recalibration by position and age band | +1.1%, worse | +1.2% |
| The top pulled in (a knee, by position) | +0.3% | -0.1% |
| QBs' recent seasons held flat (weight chosen on the other seasons) | weight 0: no change | no change |
| The level fitted on base seasons cut at week 12, against today's params on cut inputs | | -1.6% (-2.5 to -0.8) |

By position (end of season, R2 current to mix): QB 0.403 to 0.427, RB 0.465 to 0.478, WR 0.518 to 0.531, TE 0.400 to 0.428.
The current model fitted on every roster row instead of the design rows gains 0.6%; the mix on top of that still gains 2.7%,
so the gain is the boosted model's, not more data.

Games next season (all roster rows, squared error): the current structure (no games by position, tier and age; a share of
the team's games by position and tier) 30.8; with each player's own availability over the last three seasons (games over
his team's, 1 : 0.5 : 0.25, a logistic for no games and a line for the share, by position) 25.4, -17% (-20 to -15), better
in 11/11; a boosted games model 23.5, -24%; their mix 23.2, -25% (week 12: -14%, -22%, -23%). Backs' age bands on games
don't help (-0.1%). Season points (points a game times games, what a roster gets): the mix level with the mixed games -10.8%
(R2 0.483 to 0.539), 11/11 seasons; week 12 -9.3%.

The whole engine (`backtest_next_fair.py`): 90 leagues, ten a season 2016-2024 drafted as compare_models.py does, Y+1
projected from the end of Y by both versions with held-out inputs (the current one refitted without the season and the
player, so this table's "current" is fairer than backtest_next.py's), paired:

| Version | MaxPF miss | Rank corr in league | Draft slot log score | Top-3 Brier |
| --- | --- | --- | --- | --- |
| Current | 202.3 | 0.409 | -2.429 | 0.1715 |
| Own availability only (logistic and line) | 197.4 | 0.440 | -2.421 | 0.1704 |
| Boosted mix level only | 199.5 | 0.425 | -2.426 | 0.1683 |
| Mix level, availability from own history and the boosted games model | 196.7 | 0.437 | -2.411 | 0.1673 |

Per league (mean +- 2 se), the full version against the current: squared MaxPF miss -2,247 +- 1,276, rank correlation
+0.029 +- 0.036, slot log score +0.018 +- 0.018, top-3 Brier -0.0042 +- 0.0043; own availability alone: -1,993 +- 969,
+0.032 +- 0.030, +0.009 +- 0.015, -0.0010 +- 0.0029; the level alone: -1,155 +- 691, +0.016 +- 0.020, +0.003 +- 0.012,
-0.0032 +- 0.0022. In the engine a player's availability comes from his chance of no games and the weekly chain's miss
rate, set per player so his season share of games matches the games model (worked out exactly over a season that starts
healthy: the chain's long-run share runs 5-10 points low for that).

So: what carries over from the trade check is what it added as information, each player's own availability (its
Marcel-style games fit) and the boosted model's usage, contract and team scoring. Its corrections (young players by draft
round, old backs, the top pulled in, recalibration by age) fixed its own five-season projection's biases; MaxPF's level is
fitted for one season ahead with its own age curve, and they add noise. In the app since Dec 1 (next section).

## In the app (Dec 1, 2026; `fit_next.py`, `maxpf/nextmodel.py`, `next_fair_avail.py`, `next_fair_cuts.py`)
Colin: "Yes to both. I also like the idea of adding touchdowns based on usage for consistency." Next season's player
inputs are now:

- **Level:** half MaxPF's form with touchdowns at usage (each season's points a game less a fitted share of its
  touchdowns over expectation; TE about all of it, WR 0.3-0.6, QB 0.1-0.5, RB 0-0.4 depending on the week), half the
  boosted model. The touchdown form is computed in league scoring from Sleeper's history and ffopportunity's expected
  touchdowns at the league's touchdown values; the boosted level (fitted in nflverse half-PPR) comes over to league
  scoring through the player's plain form, league over half-PPR. Blend weight 0.45-0.6 by week.
- **Fitted for the week it runs at.** The base season cut before week 1, after weeks 3, 6, 9, 12 and 15, and whole;
  every model fitted at each cut, and the app interpolates between the two nearest by week. (Today's params were fitted
  on whole base seasons, so in season they were off: the gap is the first column below.)
- **Availability:** a chance of no games next season and expected games otherwise, from his own record (games over his
  teams' games, three seasons at 1 : 0.5 : 0.25), his draft slot and NFL years, each mixed with a boosted model (a
  classifier for no games, weight 0.65-0.75; a model of his share of team games, 0.65-0.75). In the simulation his weekly
  miss rate is set so his expected games match. Players nflverse doesn't have keep the form and the old chance of no
  games by position, tier and age. The waiver floor uses the same levels.

Held out at every cut (`next_fair.py` and `next_fair_stage2.py` run at each; `next_fair_cuts.txt`), squared error, new
against what the app did (90% range over resampled players; seasons better of 11):

| Base season cut | Points a game vs the app | vs the form refitted for the cut | R2 app, refitted, new | Games | Season points (R2) |
| --- | --- | --- | --- | --- | --- |
| Before week 1 | -14.4% (-18.0 to -10.2), 11/11 | -4.7%, 10/11 | 0.473, 0.526, 0.549 | -15.9%, 11/11 | -15.0%, 11/11 (0.378 to 0.471) |
| After week 3 | -11.7%, 11/11 | -5.4%, 11/11 | 0.520, 0.552, 0.576 | -21.5%, 11/11 | -13.2%, 11/11 (0.422 to 0.498) |
| After week 6 | -10.2%, 11/11 | -3.4%, 11/11 | 0.504, 0.538, 0.554 | -21.0%, 11/11 | -13.1%, 11/11 (0.420 to 0.496) |
| After week 9 | -6.7%, 11/11 | -3.5%, 10/11 | 0.541, 0.556, 0.572 | -22.1%, 11/11 | -11.4%, 11/11 (0.449 to 0.512) |
| After week 12 | -4.8%, 9/11 | -3.2%, 10/11 | 0.565, 0.572, 0.586 | -23.4%, 11/11 | -10.5%, 11/11 (0.467 to 0.523) |
| After week 15 | -3.4%, 11/11 | -3.0%, 11/11 | 0.574, 0.576, 0.589 | -23.6%, 11/11 | -10.8%, 11/11 (0.474 to 0.531) |
| After the season | -3.2% (-4.5 to -1.7), 11/11 | the same | 0.590, 0.603 | -24.6%, 11/11 | -10.8%, 11/11 (0.483 to 0.539) |

(Games and season points here are the first availability version's; the one in the app is a little better again.)

**Availability, fixed for young players** (`next_fair_avail.py`, `next_fair_avail.txt`). On a mock league the first
version gave a first-round rookie WR with 3 games of 10 a 61% chance of no games next season. Held out, the logistic on
own availability alone gave young picks fringe players' odds: on the roster rows, players in NFL years 1-2 taken in
rounds 1-2 got 6.0% against 3.8% who had no games; later picks 14.0% against 7.5% (end of season; worse in season: 9.4%
against 4.6% and 18.9% against 11.0% after week 6). Adding draft slot and NFL years (log pick, years 1-2, their product)
and mixing with a boosted classifier on the boosted model's inputs (weight chosen on the other seasons):

| Cut | No games, log loss: own record, + draft, boosted, mix | Brier, own record to mix | Young rounds 1-2 / later, mix vs actual | Games MSE, first to final mix |
| --- | --- | --- | --- | --- |
| Before week 1 | 0.491, 0.485, 0.455, 0.445 | 0.162 to 0.143 | 7.3% vs 6.8% / 14.6% vs 15.2% | 29.68 to 29.60 |
| After week 6 | 0.417, 0.406, 0.367, 0.359 | 0.132 to 0.109 | 4.6% vs 4.6% / 10.3% vs 11.0% | 25.66 to 25.57 |
| After week 12 | 0.376, 0.365, 0.350, 0.337 | 0.117 to 0.102 | 3.8% vs 3.9% / 7.4% vs 7.5% | 24.05 to 23.94 |
| After the season | 0.351, 0.343, 0.330, 0.318 | 0.108 to 0.096 | 3.6% vs 3.8% / 7.3% vs 7.5% | 23.19 to 23.07 |

Separate blend weights for young players and veterans tie (log loss within 0.001). That rookie WR now gets about 20%.

**The whole engine, final version** (`backtest_next_fair.py`, version `final`, `backtest_next_fair_final_log.txt`; same 90
leagues and seeds as above, held-out inputs, end of season):

| Version | Bias | MaxPF miss | Inside 80% range | Rank corr in league | Draft slot log score | Top-3 Brier |
| --- | --- | --- | --- | --- | --- | --- |
| Current | -48.0 | 202.3 | 81.0% | 0.409 | -2.429 | 0.1715 |
| First version (mix, own availability) | -32.9 | 196.7 | 81.2% | 0.438 | -2.411 | 0.1673 |
| Final (touchdowns at usage, availability with draft slot and boosted models) | -28.8 | 195.8 | 81.6% | 0.432 | -2.408 | 0.1674 |

Per league, final against current (mean +- 2 se): squared MaxPF miss -2,624 +- 1,379, rank correlation +0.024 +- 0.036,
slot log score +0.021 +- 0.018, top-3 Brier -0.0040 +- 0.0044.

**Fitted per game played (Dec 13, 2026; `next_pergame_check.py`, `next_pergame_check.txt`).** The simulator multiplies
next season's level by the games a player plays, as it does in season, so the level is now fitted the way the in-season
one is (`levels.py`): every player-season with a game the season after, weighted by its games (capped at 17), for the
form (`next_fair.lev_fit`), the boosted level, and the blend weights (`next_fair_stage2.fit_w`, `fit_next.py`), at every
cut. `NEXT_PER_GAME=0` fits the version before. Fitted on the player-season average (4+ games, each once), the level ran
short in the games that count, because the players who play more score more a game. Held out, after the season, roster
rows:

| | All | QB | RB | WR | TE |
| --- | --- | --- | --- | --- | --- |
| Points a game played ÷ level | 1.031 → 1.009 | 1.031 → 1.006 | 1.043 → 1.012 | 1.021 → 1.005 | 1.038 → 1.022 |
| Season points (level × expected games) ÷ scored | 0.962 → 0.984 | 0.955 → 0.980 | 0.955 → 0.985 | 0.976 → 0.992 | 0.952 → 0.967 |

At the in-season cuts (before week 1, after weeks 3 to 15) points a game played ÷ level is now 1.004-1.016. The
typical miss in a player's season points is the same (60.8 → 60.9; squared miss +11 ± 22 by season). This mattered
once the scatter tables were fixed (Dec 13, "Whole-engine check" below): the old tables added 2-6% to everyone, which had
covered for it. The whole engine (`backtest_next_fair.py`, version `final`, the same 90 leagues, held-out inputs):

| Version | Bias | MaxPF miss | Inside 80% range | Rank corr in league | Draft slot log score | Top-3 Brier |
| --- | --- | --- | --- | --- | --- | --- |
| Dec 12 engine | -29.0 | 198.2 | 80.5% | 0.432 | -2.402 | 0.1675 |
| Dec 13 engine, the level as before | -71.1 | 209.0 | 77.4% | 0.412 | -2.410 | 0.1641 |
| Dec 13 engine, the level per game played | -43.0 | 200.9 | 80.0% | 0.416 | -2.409 | 0.1650 |

On the same rosters, per game played against before: bias +28.2 ± 0.6, squared miss -3,302 ± 1,138, inside the 80%
range +2.6 ± 1.5 points, rank correlation, slot log score and top-3 Brier the same (+0.004 ± 0.013, +0.001 ± 0.007,
+0.001 ± 0.001). Against the Dec 12 engine (each engine drafts its own leagues, so paired by season and seed only): bias
-14 ± 4, everything else within noise (squared miss +1,093 ± 3,862).

**Where the -43 comes from** (Dec 13; oracle versions of `backtest_next_fair.py`, `next_pergame_check.txt`). By the
season projected it runs +49 to -251: 2018 alone is -251 (real MaxPF 14% above the projection; it's the season that
scored 13% above the levels across the NFL, "Season-wide swing" above), and the other eight average -17 (about 1%).
Over the nine seasons that's -43 ± 63 (two standard errors), so it isn't a bias the data can tell from zero (the Dec 12
engine: -29 ± 65). Putting next season's truth in, piece by piece: each veteran's real points a game and real games
-6 (the adding-up then misses by 6, and by 2 with the rookies' real seasons too); real points a game alone -52, real
games alone -38; for each position's top 24 alone -18, QBs alone -36, everyone but QBs -13. Neither piece alone closes
it because players who score above their projection also play more games: among top-24 players by projection with 4+
games, log(points a game ÷ level) rises 2.8% for each game played above expectation (the simulation, drawing the level
and the games independently, gives 0.3%). Tying the two together in the simulation (each season's share of games moved
with the level draw, the level per game played kept) left the average where it was (+0.8), the odds the same and the
80% range over-covering (82.6%), so it isn't used. Recalibrating expected games by position on the other seasons
(isotonic or linear) made the games miss worse in 9 of 11 seasons, so top-24 QBs' games running 3.4% short (every cut)
isn't corrected either.

**Run time** (`maxpf/nextmodel.py`): the same nflverse files (weekly stats, ffopportunity expected points, the schedule,
the players file; CSV) for this season so far and the two before, and OverTheCap contracts (parquet only, so pyarrow).
`fit_next.py` writes `maxpf/next_params.json` (the forms, the availability models, the weights, by cut) and
`maxpf/next_trees.json.gz` (21 LightGBM models as arrays; numpy evaluates them, matching LightGBM within 1e-9 on every
training row). `check_next_runtime.py`: the app's rows reproduce `next_fair.build`'s exactly (every column, every player;
target seasons 2025 and 2021, before week 1 and after weeks 6 and 12 and the season). `tests/run_mock_next.py` runs a
mock league end to end. If the contracts can't be read, the touchdown form and own availability run alone; if nflverse
can't be reached, the old preseason form. Refit after each season: `next_fair.py build`, `run` and `next_fair_stage2.py`
at each cut, `next_fair_avail.py`, then `fit_next.py`.

Not tested yet: the pool average early in the season (this season's top players so far, once ten a position have 4+
games) is noisy, and the form's R2 dips after week 6 below week 3's, which uses last season's average. A blend of the
two by games played might help weeks 4-9.

## Past seasons' weights: MaxPF against the trade check (Dec 1, 2026; `weights_check.py`, `weights_check.txt`)
Colin: "Wait so is the maxpf model diff than trade value weighting of past season production and is that justified?"
They differ. MaxPF weights each season by its games and by a fitted decay per season back (after the season: the season
before counts 0.53 of the latest for QBs and WRs, 0.38 for RBs, 0.33 for TEs, two back the square of that). The trade
check (`fit/ktc/dynasty_title.py`) weights 3:2:1 by games, fixed: two thirds and a third. Held out as `next_fair.py`,
everything but the weights fitted on the training folds:

| Target | MaxPF's fitted decay | 3:2:1 | Free weights | The trade check's whole recipe |
| --- | --- | --- | --- | --- |
| Next season, base season whole (MaxPF) | R2 0.473 | +1.2%, worse in 8/11 | +0.3% | +2.8%, worse in 8/11 |
| Next season, base season to week 12 | 0.447 | +1.4%, worse in 10/11 | +0.2% | +2.7%, worse in 9/11 |
| 1 season ahead, 6+ games (trade check) | 0.441 | +1.2% | +0.1% | +1.6% |
| 2 seasons ahead | 0.345 | +0.2% | +0.1% | -0.3% |
| 3 seasons ahead | 0.279 | -0.5% | +0.2% | -1.3% |
| 4 seasons ahead | 0.212 | +0.9% | +0.4% | -1.3% |
| 5 seasons ahead | 0.170 | +1.0% | -0.2% | -0.5% |

(Squared error against MaxPF's decay, roster rows.) For next season MaxPF's recency is right: 3:2:1 is worse in nearly
every season, and weights fitted freely for the season before and the one before that tie the decay, so its shape costs
nothing. Further out no weighting wins: the fitted weights stay steep for QBs and WRs and wander for RBs and TEs (few
rows), and the trade check's recipe gains 1% at three and four seasons from its line in level and age, not from 3:2:1.
Over the trade check's five seasons it's a wash, and its boosted half fits its own weights. Neither changes.

## December 18 next-season aging check

Would the Redux age constraints improve the scoring component in MaxPF? An above-replacement total cannot directly supply a weekly score or a chance of playing. Test the transferable part in the touchdown-adjusted form. Retain the same plain level feature, boosted prediction, eligible roster pool and observed games on both sides. There are no random schedule or availability draws at this step.

[Run the check](check_age_form.py) from the root with the 2012–25 history from `fit/download.py`, LightGBM and the fitting dependencies.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 python fit/check_age_form.py /tmp/age /tmp/nfl/raw
```

The baseline refits the deployed form by position. The challenger refits decay, regression to the mean and touchdown adjustment with a nonpositive slope change at 24, 27, 30, 33 and 36, and a fitted intercept. Tune shrinkage (2, 8, 32) and each side's tree weight (0–100% in 5% steps) on 2018–21 target seasons. Each fit uses targets strictly before the base season. Apply the Week 12 and 15 fits to the same Week 14 inputs and interpolate as in the engine. Both use tree seed 7. Score half-PPR points per game weighted by games played. Bias is forecast minus actual.

| 2022–25 targets | Player-seasons | RMSE old → new | Bias old → new |
| --- | ---: | ---: | ---: |
| Week 14 | 1,037 | 3.2254 → 3.2267 | +0.2165 → +0.2311 |
| End of season | 1,044 | 3.1210 → 3.1225 | +0.2639 → +0.2951 |

With the published tree weights held fixed, Week 14 RMSE was 3.2170 → 3.2200 and bias +0.2155 → +0.2302. Those weights saw the test years. Use the earlier-only selection for the decision. Error rose in three of four Week 14 cohorts. The changes are small and the existing model design has seen these years in earlier research. Keep the current form. A future change would need fresh player outcomes and paired league checks of coverage, draft slots and playoff odds before release.
