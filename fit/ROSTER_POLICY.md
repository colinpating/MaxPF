# How roster limits change next season

January 2, 2027 · Draft · [Replay](roster_policy.py) · [Observed rosters](roster_observed.py) · [Implementation](../maxpf/roster.py)

**Use the league rules even when they expose a scoring miss.** The earlier decision to keep unlimited depth let surplus players partly offset low scoring projections. This supersedes the roster recommendation in [the original replay](ROSTER_REPLAY.md). The same forecast still updates starters weekly and uses shuffled consensus for opponents. Simulated trades remain [research](MOVEMENT.md).

## Decisions before scoring

- Allow the offseason draft to finish. Then cut to 20 starters and bench players in Super Dynasty or 21 in Die Nasty. Both leagues allow five eligible taxi players and up to two reserve slots. Read the actual settings at load time. Do not recut banked or live weeks.
- Use the projected lineup including flex and superflex, then favor the first three rookie rounds over fringe depth. In 22 active peer seasons from 2024–25, 790 of 792 rookies from these rounds were on some roster in Week 1. Priority is a proxy for future value. The scoring draw for an incoming player with no games no longer erases his roster cost. Explicit sales and the no-draft scenario do remove the player.
- Preserve eligible taxi carryovers. A rookie can stay for his second season under the one-year experience limit. Park lower immediate contributors. Taxi players count in [Sleeper MaxPF](https://support.sleeper.com/en/articles/4028606-do-taxi-players-count-toward-max-pf). Promote to start, including flex starts, using only earlier games and current availability. No demotion after promotion.
- The NFL model combines departure and injury. Keep a veteran still on an NFL team who projects at or above his position average on a no-games draw. Treat other veteran exits as departures at camp. Two successive missed games approximate an Out tag in leagues that accept Out on IR. Byes neither initiate nor end that spell. Reconcile space on return.
- A waiver pickup uses an ordinary opening, temporary IR space or a real bench cut. A dropped player stays gone. Keep one representative waiver option per skill position and stream K or DEF only for an opening there. This still simplifies a shared market, especially simultaneous injuries at the same position. Weekly matchup lists lack historical medical and taxi designations, so precise activation and promotion dates are unverified.
- Run the same decisions without the incoming class. The difference includes cuts, promotions and replacement pickups. Removing rookies from observed lineups cannot recover those decisions, so observed rookie points are a separate attribution check.

## Does the roster look like a dynasty team?

The first version would promote a player for a one-week edge even at flex. That left an implausible number of empty taxi spots. Now a player normally needs to make the projected starting lineup in two consecutive weeks. Promote immediately if his dedicated position lacks cover even with waiver candidates. Both decisions still cost a slot. This is a behavioral assumption. We cannot see managers' weekly taxi decisions.

| League | Week 14 taxi if promoted immediately | With repeat rule | Archived taxi | Week 14 roster including IR, simulated / actual |
|---|---:|---:|---:|---:|
| Die Nasty 2024 | 3.43 | 4.12 | 4.50 | 26.91 / 27.25 |
| Die Nasty 2025 | 3.47 | 4.12 | 4.75 | 26.89 / 27.50 |
| Die Nasty 2026 | 3.46 | 4.15 | 4.58 | 26.93 / 27.25 |
| Super Dynasty 2026 | 3.09 | 3.94 | 4.42 | 25.79 / 26.25 |

400 draws per league, seed 17. Compare taxi to the later archive directionally. Weekly Sleeper matchup lists can also include a player dropped after kickoff. In Super Dynasty, the simulation kept 4.06 of five picks per team in Week 1. The actual league retained 53 of 60 rookies, or 4.42 per team. It also recorded 0.72 arrivals per team per week from outside the previous league pool. The model's 1.20 weekly waiver **occupants** include continued coverage, so those counts measure different things.

## The 2027 decision

Reconstructed December 29 rosters with WR eligibility restored, December 30 board, 4,000 paired draws, seed 1. Both versions use the same weekly lineup updates, pick rights, personal board for cpdodger and shuffled consensus for everyone else. The comparison isolates the new roster policy. The published Super Dynasty projection of 1,974.9 predates these other changes.

| cpdodger | Super Dynasty previous | With limits | Die Nasty previous | With limits |
|---|---:|---:|---:|---:|
| MaxPF without the draft | 1,717.9 | 1,684.2 | 1,709.4 | 1,703.9 |
| Net MaxPF from picks | 261.0 | 196.6 | 140.8 | 108.8 |
| Total MaxPF | 1,978.9 | 1,880.8 | 1,850.2 | 1,812.7 |
| MaxPF rank | 4 | 6 | 6 | 5 |
| Net starter PF from picks | 110.2 | 102.5 | 48.8 | 43.4 |
| Total starter PF | 1,563.1 | 1,552.0 | 1,450.2 | 1,472.2 |

With eight picks in Super Dynasty, the forecast previously credited the team for bench spikes from players it could not keep together. Of the 98.1 MaxPF reduction, 64.4 comes from the change in net draft impact. The starter projection moves only 11.1 points and stays sixth. Phil projects at 1,934.6 MaxPF and 1,690.0 starter PF, Zack at 1,885.2 and 1,627.6. cpdodger beats them on MaxPF in 40.9% and 48.5% of draws respectively. Fifth and sixth are effectively tied. The middle 80% for cpdodger is 1,622–2,153. The league's highest individual mean is 1,997 and its average winning MaxPF across draws is 2,191.

## Local backtest

Compare the identical prior-winter team and rookie draft on common random draws. Both variants update starters from earlier active games. Keep the extra K and DEF columns at zero in the previous forecast to preserve paired draws. Errors are root mean square errors in 14-week points. Use 1,200 draws per league, seed 17, with five schedule batches. Positive bias means the forecast was high.

| League | Actual mean MaxPF | Forecast before / after | MaxPF error before / after | Starter error before / after |
|---|---:|---:|---:|---:|
| Die Nasty 2024 | 1,850 | 1,842 / 1,807 | 159 / 155 | 183 / 165 |
| Die Nasty 2025 | 1,827 | 1,888 / 1,818 | 149 / 135 | 163 / 163 |
| Die Nasty 2026 | 1,822 | 1,823 / 1,770 | 234 / 229 | 260 / 255 |
| Super Dynasty 2026 | 1,948 | 1,932 / 1,862 | 235 / 245 | 288 / 290 |
| All 48 teams | 1,862 | 1,871 / 1,814 | 198.6 / 196.9 | 229.6 / 224.9 |

The local middle 80% covered 38 of 48 teams both times. Playoff Brier score stayed around .216. First-pick Brier changed from .030 to .033 and top-three from .109 to .108. Mean absolute slot error was 2.24 / 2.22 on settled labels. A second run of 800 draws with seed 41 gave 198.7 / 197.2 MaxPF error and 229.7 / 225.1 starter error. There is little evidence of improved rank ordering. Average rank correlation rose .462 to .502 but was .477 to .476 on repeat.

**Super Dynasty still runs low.** With cutdown and parked taxi players alone, the 2026 forecast averaged 1,815 MaxPF and 1,537 starter PF. Allow promotions and it moves to 1,814 and 1,554. A promotion can cost a bench player. Add legal waivers and it reaches 1,862 and 1,569, against 1,948 and 1,645. The remaining gap is 6.2 MaxPF per team per week. The [winter-only replay](ROSTER_REPLAY.md#why-super-dynasty-ran-low) found a 110-point shortfall before any roster changes, including 60 from RBs. The constrained forecast adds 57 net MaxPF from picks. Actual drafted rookies added 74 when removed last from realized weekly rosters. The other 70 points of the gap are already present without the class.

## Active peer leagues

Use the [original activity screen and league selection](PEER_REPLAY.md#sampling-and-checks). Compare 398 verified teams from 34 active league-seasons on common Super Dynasty scoring and lineup slots, with each league's own winter depth and taxi settings. Grade starter PF on the 338 verified teams in 29 ten-starter seasons. Weight leagues equally in each year, then years equally. Those teams share just three NFL seasons and some owners or leagues recur. Historical boards lack personal rankings. All managers draft from shuffled consensus.

| Year | Actual MaxPF | Previous | With limits | Team RMSE before / after | Net picks before / after | Observed rookie attribution |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 1,961 | 1,953 | 1,913 | 208.7 / 210.8 | 117 / 91 | 133 |
| 2025 | 1,937 | 1,957 | 1,907 | 181.9 / 184.7 | 110 / 84 | 128 |
| 2026 | 1,934 | 1,918 | 1,870 | 239.8 / 244.0 | 81 / 56 | 71 |

32 of 34 league-seasons ran low. MaxPF RMSE rose from 211.4 to 214.6 and starter RMSE from 212.4 to 213.4. Repeat seed gave 212.2 / 215.0 and 212.8 / 213.7. The middle 80% coverage fell from 82.5% to 79.1%. Playoff Brier went from .204 to .203 and top-three Brier from .156 to .154 using the prior league's standings rules and a non-playoff MaxPF proxy for original picks. The team order signal is weak. Mean rank correlation was .537 / .546 and .540 / .536 on repeat.

**Teams with at least eight picks.** Hold the sample fixed using the previous winter's pick ownership, matching the number cpdodger has in Super Dynasty. The attribution column removes rookies from the teams that actually held them each week. A pick or player changing teams and the value of a displaced player can separate the two measures.

| Group | Verified teams | Projected net gain before / after | Observed rookie attribution |
|---|---:|---:|---:|
| 2024 | 19 | 276 / 204 | 306 |
| 2025 | 9 | 290 / 204 | 368 |
| 2026 | 10 | 225 / 133 | 128 |
| 2026 supplemental five-round leagues | 6 | 234 / 161 | 115 |

Both 2026 groups were closer. The earlier seasons were further away. Across **all 82 verified teams** in the seven supplemental leagues, mean MaxPF ran 63 low and team RMSE rose from 239.1 to 248.7. The sample does not establish a fixed discount for a team accumulating picks.

### Does calibration help?

[Use only earlier NFL years](roster_calibration.py), excluding the evaluated history completely. For each earlier year, divide mean observed team MaxPF by mean projected MaxPF, weighting active leagues equally. Average those ratios over earlier years and multiply both team scores by that common factor. The shift affects scoring units only. It cannot improve team ordering, restore missing player movement or identify which position caused a miss.

| Test year | Mean factor | MaxPF RMSE with limits / scaled | Starter RMSE with limits / scaled |
|---|---:|---:|---:|
| 2025 | 1.0251 | 184.7 / 182.5 | 187.5 / 187.6 |
| 2026 | 1.0206 | 244.0 / 236.5 | 226.7 / 218.1 |
| Equal years | | 216.4 / 211.3 | 208.1 / 203.5 |

On repeat the two-year MaxPF result was 216.3 / 211.4. Applied separately to Super Dynasty, the 2024–25 factor lifted 2026 MaxPF from 1,862 to 1,901 and reduced team error from 245 to 234. It still missed by 48. Across the additional five-round leagues the same factor lowered RMSE from 248.7 to 241.6, still above the earlier uncapped result of 239.1. Scaling only the no-draft baseline gave 216.6 team RMSE across the two years and scaling only rookie gains gave 217.5. Fitting a separate starter ratio raised 2025 starter error from 187.5 to 194.8.

Keep the common scale as a sensitivity. Only two later years can be tested, a higher scale overshoots 2025 and there is no corresponding 1QB peer fit. The change from the earlier uncapped control is small on those same years (212.8 to 211.3). Investigate the underlying weekly scoring and games played, especially for returning backs. Do not inflate rookie scores to fill a league-wide gap.

## Reproduce

Use the [private caches and matching protocol](PEER_REPLAY.md#reproduce) including the draft labels from [the rookie replay](ROOKIE_LIFT.md#reproduce). Keep all identifiers and team-level results outside Git. Run from MaxPF. Start with fresh output directories under the private cache if inputs or rules change. The runs reuse cached winter player predictions. The normal entry points can reconstruct those inputs. Use the [holdout ledger](HOLDOUTS.md) for prior exposure. The veteran fits include 2024–25. All 2026 scoring comparisons end at fantasy Week 14.

```sh
python -m fit.roster_observed
python -m fit.roster_observed --policies
python -m fit.roster_policy local --sims 1200 --seed 17
python -m fit.roster_policy local --sims 800 --seed 41 --repeat
python -m fit.roster_policy main
python -m fit.roster_policy main --sims 250 --seed 4100 --repeat
python -m fit.roster_policy five
python -m fit.roster_calibration "$C/roster-main-1700-400"
python -m fit.roster_calibration "$C/roster-main-4100-250-repeat"
```

For peers use two schedule batches with base seed plus the zero-based sample index. The primary forecast uses 400 draws and seed 1700. Repeat with 250 draws and seed 4100. The repeat omits intermediate steps and no-draft runs. Compare only verified teams in both arms. The 2027 example is a reconstruction on the dated inputs, separate from the historical tests.
