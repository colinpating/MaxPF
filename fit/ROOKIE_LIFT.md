# What do lineup decisions and draft picks add?

> The [roster policy replay](ROSTER_POLICY.md) supersedes the roster choice below. For the earlier experiment use commit `c1527fe`.

January 2, 2027 · [Earlier peer study](PEER_REPLAY.md) · [Local roster experiments](ROSTER_REPLAY.md)

**Use weekly lineup updates. Keep the existing player scoring scale, waiver options and shuffled consensus.** Show starter points and MaxPF before and after the draft. Starter decisions improved average scoring. The forecast still compresses the difference between strong and weak teams. Team-level rookie estimates are especially uncertain for managers with many picks.

## Lineup decisions

Each simulated manager starts with preseason expectations and learns from earlier active games. A played zero counts. An absence does not. Veterans and rookies use their own existing in-season weights. Waiver options, kickers and defenses keep their prior levels. We checked that every MaxPF draw stayed identical when only the lineup policy changed.

Using the **original roster rules**, starter RMSE improved in 27 of 29 active ten-starter seasons (28 on repeat). The previous [27 of 29 result](PEER_REPLAY.md#which-fixes-held-up) used experimental cuts and adjusted opponent rankings. This test reran the selected combination directly. All points here cover 14 regular-season weeks per team.

| Year | Verified teams | Fixed → weekly | Submitted | RMSE before → after | Weekly PF / MaxPF | Actual PF / MaxPF |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 116 | 1,562 → 1,596 | 1,666 | 235 → 222 | 81.7% | 84.9% |
| 2025 | 114 | 1,586 → 1,614 | 1,626 | 192 → 187 | 82.4% | 83.9% |
| 2026 | 108 | 1,539 → 1,570 | 1,637 | 235 → 225 | 82.0% | 84.6% |

Weighting NFL years equally, the shortfall fell from 80 to 50 points and RMSE fell from 221.9 to 212.5. Subtract each league’s average error first and RMSE barely changes, 203.48 → 203.46. The second seed gave 222.2 → 212.8 and 203.67 → 203.73 after centering. This supports improving the scoring level. It gives little evidence that the new model ranks teams better.

We rescore submitted lineups under Super Dynasty scoring. Managers picked those lineups for their own rules. Only one active season matched both the precise starting slots and catch weights. Its starter scoring rose from 1,541 to 1,572 against 1,658 submitted.

## Isolate the draft

Run the same season twice. Zero all incoming rookie draws on the second pass, preserving the other players, byes, waiver options, schedule and random draws. The difference is the net value of the picks each team owns **in next season’s points**. It can be negative for starter PF. It does not estimate a pick price or isolate an individual pick’s effect on title odds.

For the historical comparison, remove each league’s actual drafted rookies from the weekly rosters, keep all other arrivals and re-optimize the legal lineup each week. Give the contribution to the team holding the player that week. The baseline includes other roster changes and undrafted players. We cannot observe how the team would have filled an additional roster opening. The last column tests removing simulated waivers from both runs.

| Season | Teams | Without picks, projected / actual | Net rookie MaxPF, projected / actual | Projected net without waivers |
|---|---:|---:|---:|---:|
| 2024 | 128 | 1,836 / 1,829 | 117 / 133 | 131 |
| 2025 | 126 | 1,848 / 1,809 | 110 / 128 | 122 |
| 2026 | 144 | 1,837 / 1,864 | 81 / 71 | 91 |
| 2026 extra five-round leagues | 82 | 1,840 / 1,865 | 88 / 76 | 98 |

The 2026 baseline missed low by 27 while the incoming class ran high by 10. In the ten primary 2026 leagues with only rookies drafted and unchanged round counts, the rookie comparison was also 81 / 70.

**Picks concentrated on one team.** In each active league select the verified team with the largest projected rookie gain. The annual averages were 325 / 371, 302 / 293 and 227 / 145. The 2026 five-round supplement gave 216 / 110. This is an exploratory comparison. Trades of picks and players can separate the winter pick owner from the team receiving the points. We have no archive of personal boards. The historical simulation uses shuffled consensus for everyone.

**Starter points from rookies.** We can observe points scored by rookies in submitted lineups. We cannot see which replacements a manager would have started. For the forecast and the submitted lineups, count only the gross points scored by drafted rookie starters. The weekly forecast versus actual was 133 / 154, 128 / 138 and 86 / 67. The forecast’s net gain after replacing other starters was 48, 52 and 31. Only that last quantity is shown as the starter gain on the Desk.

## What creates the gap between teams?

Mean within-league standard deviation of MaxPF. Use only leagues with all 12 scores verified and compute simulated dispersion inside each draw before averaging. Each column keeps the preceding change. These are ordered comparisons and depend on which group is added first.

| Year | Leagues | Winter roster | Keep only players still in league | Move them to weekly team | Add other arrivals | Add drafted rookies |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 8 | 226 | 234 | 319 | 303 | 225 |
| 2025 | 9 | 222 | 238 | 332 | 302 | 235 |
| 2026 | 12 | 254 | 265 | 339 | 322 | 282 |

The largest widening came when returning players changed teams. This includes both trades and drop-and-claim sequences. In 2026, the simulation started at 247, fell to 235 with waiver options and reached 216 with picks. Adding only picks to winter rosters gave 225. The simulation holds returning players on their original teams. Even removing waiver options entirely leaves a substantial gap. The next test should model player movement using only prior-season information. A league-wide bonus cannot restore this spread.

## Could a separate correction help?

For each later season, train on earlier active peer years only. Exclude the entire evaluated league history, average teams within leagues, then weight histories equally within year and years equally. Test one adjustment at a time.

| Candidate | 2025 team RMSE | 2026 team RMSE |
|---|---:|---:|
| MaxPF as simulated | 182.1 | 239.8 |
| Shift only the no-draft baseline by its prior mean miss | 181.5 | 242.5 |
| Multiply only the rookie gain by the prior mean actual / projected ratio | 186.2 | 242.4 |
| Starter PF with weekly updates | 187.3 | 225.5 |
| Add the prior PF / MaxPF efficiency gap times projected MaxPF | 193.1 | 215.8 |

The rookie multiplier averaged 1.13 and 1.15. It increased total RMSE both years and did so again with the second seed. Neither of the other adjustments helped both years. No correction was applied.

## Local checks

Use the two leagues' own rules, prior pick rights and historical boards. All 12 teams per season, 1,200 draws, seed 17, five schedule batches. The [earlier attribution](roster_churn.py) added rookies before other arrivals. Here rookies enter last.

| Season | Starter PF fixed → weekly / actual | Without picks MaxPF projected / actual | Net rookie MaxPF projected / actual |
|---|---:|---:|---:|
| Die Nasty 2024 | 1,448 → 1,480 / 1,556 | 1,753 / 1,766 | 88 / 84 |
| Die Nasty 2025 | 1,475 → 1,507 / 1,514 | 1,787 / 1,711 | 99 / 117 |
| Die Nasty 2026 | 1,434 → 1,467 / 1,483 | 1,753 / 1,766 | 71 / 56 |
| Super Dynasty 2026 | 1,547 → 1,578 / 1,645 | 1,843 / 1,875 | 89 / 74 |

On the December 29 roster and December 30 board, 4,000 paired 2027 draws gave Super Dynasty’s highlighted manager +261.0 MaxPF and +110.2 starter points. The estimated simulation standard errors using five batch means were 1.9 and 1.0. These describe simulation noise only. Uncertainty about next year's players and roster changes is much larger. The personal board applies only to the highlighted team's picks.

## Reproduce

Use the [peer caches and activity screen](PEER_REPLAY.md#sampling-and-checks). Keep C and S outside Git. The same 36 primary league-seasons yielded 34 active comparisons. The seven additional five-round drafts are a separate check. Of 2,232 selections across all 43 drafts, 2,207 had zero years of experience at the draft. Exclude the 25 veterans. One source league changed its round count. Use the prior count for prediction. The forecast never reads actual selections. Each team must match both native score totals within 0.025. No player appeared twice in a weekly league snapshot.

These are retrospective comparisons on three shared NFL seasons. The veteran fits include 2024–25. The 2026 checks stop at fantasy Week 14. See the [holdout ledger](HOLDOUTS.md).

```sh
python -m fit.peer_drafts --collect
python -m fit.peer_rookies
python -m fit.peer_rookies --seed 4100 --sims 250
python -m fit.peer_rookies --five
python -m fit.peer_rookies --local --seed 17 --sims 1200
python -m fit.peer_components "$C/draft-regular-1700-400"
python -m fit.peer_components "$C/draft-regular-4100-250"
python -m fit.peer_components "$C/draft-five-1700-400" --five
```
