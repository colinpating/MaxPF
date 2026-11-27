# Fitting and checking the player model

`maxpf/params.json` is fitted on nflverse data (weekly player stats, players, schedules, injury reports) for
2012–2025. Everything in it is scale-free (games, ratios, percentages), so it carries over to any league's scoring;
position averages come from the league's own scoring at run time. Needs `pyarrow` in addition to the app's packages.

```
python -I fit/download.py <data_dir> 2012 2026
python -I fit/fit_params.py <data_dir> maxpf/params.json > fit/fit_log.txt
python -I fit/backtest_league.py <data_dir> 2000
```

## What was fitted (Nov 27 2026; full output in fit_log.txt)
**Preseason level** = recent seasons weighted by games (each older season counts about 0.33–0.53 as much), pulled
toward a low target by K0 "games", times an age factor. Held-out seasons, players with 4+ games:

| | Last season's pts/game alone | Model | Typical miss (pts/g) |
| --- | --- | --- | --- |
| QB | 0.17 | 0.39 | 3.9 |
| RB | 0.24 | 0.44 | 3.7 |
| WR | 0.24 | 0.47 | 3.0 |
| TE | 0.20 | 0.38 | 2.6 |

- Pulling toward the position average with the strength that game-to-game noise implies did worse (WR 0.47 → 0.41)
  and overrated players with few recent games by 1.7–4.2 pts/g; the fitted pull is unbiased for them.
- Age: a steady % change per year beat curves with 1–4 bends for RBs, WRs and TEs; QBs keep bends at 25 and 33.
  Versus age 26: RB 0.93 at 28, 0.86 at 30, 0.79 at 32; WR 0.94 / 0.88 / 0.82; TE 0.97 / 0.94 / 0.91;
  QB 1.37 at 22, 1.11 at 24, about 0.95–0.99 from 28 on.

**In season**, the preseason level counts as K1 games against this season's points per game: RB 4.2, TE 6.3,
WR 7.0, QB 7.2 (stable early and late in the season). The blend beats either piece at every checkpoint (WR after
week 6: blend 0.50, preseason 0.39, this season 0.27).

**Uncertainty** of a player's true level (sd, as a share of it): QB 0.22, RB 0.33, WR 0.22, TE 0.28, wider with less
data, narrowing in season as games accrue.

**Availability**, by position and tier (level vs the position average). Deep-bench players (tier 0) miss the next game
13–26% of the time after playing, starters 5–9%. Injury report: Out 0%, Doubtful 1%, Questionable 67%, not listed
85% (tier 0) to 96%. Whole season lost (not retired): tier 0 3–15%, starters 0–8%. Fitted on players a 12-team
dynasty league would roster (top 48 QB / 108 RB / 120 WR / 48 TE).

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
real weekly points. Mildly in-sample: params.json was fitted on these seasons.

| | Preseason | After wk 6 | After wk 9 | After wk 11 |
| --- | --- | --- | --- | --- |
| Bias in final MaxPF | −61 | −9 | +4 | +7 |
| Typical miss | 210 | 107 | 68 | 48 |
| Real result inside the 80% range | 85% | 88% | 90% | 89% |
| Top-3 pick, Brier (blind guess 0.19) | 0.18 | 0.10 | 0.08 | 0.07 |
| Old app's structure: inside its 80% range | 28% | | | |

The preseason ranking can't be judged here, because a snake draft makes the teams nearly equal.

## One season ahead (`backtest_next.py`)
Eight simulated leagues (end of 2016–2023): play season Y with real points, rookie draft in the real order with the
real NFL rookies in NFL-draft order (three rounds), rosters frozen, then project Y+1 as the app does. 96 team-seasons:

| | Model | Same as this season | No aging, no retirements |
| --- | --- | --- | --- |
| Typical miss in next-season MaxPF | 215 | 244 (rescaled) | 296 |
| Rank correlation within the league | 0.34 | 0.25 | 0.29 |

The real result fell inside the 80% range 81% of the time; bias −43 (about −2.5%). For the next draft, the slot log
score was −2.41 against −2.48 for a blind guess, and the top-3 Brier was 0.17 against 0.19. Snake-drafted leagues start
nearly equal, so a real league with contenders and rebuilders should separate more.
