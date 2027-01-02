# From a winter roster to next year's points

> The [roster policy replay](ROSTER_POLICY.md) supersedes the roster choice below. For the earlier experiment use commit `c1527fe`.

January 2, 2027 · Draft. [Replay](roster_replay.py) · [League inputs](roster_history.py) · [Rookie order test](draft_order/README.md)

**Keep the published roster rules.** See [weekly starter decisions and rookie effects](ROOKIE_LIFT.md) for the selected settings. Cuts and fewer waiver options reduce the advantage of accumulating picks. They also pull Super Dynasty further below the scoring we saw. [The follow-up](#why-super-dynasty-ran-low) traces most of the winter miss to running backs. [Other active leagues](PEER_REPLAY.md) also ran low in 2026. Updating starter choices during the season helps independently of the scoring level.

## Four league seasons

Each row compares two forecasts of the same 12 teams. Error is root mean squared error in points over 14 games, lower is better. Bias is forecast minus actual. The 2026 checks use information through fantasy Week 14. Super Dynasty's tight end catches are rescored at 1.00 for comparison with the forecast.

| League | Actual mean MaxPF | MaxPF error, old → revised | MaxPF bias, old → revised | Starter error, old → revised |
|---|---:|---:|---:|---:|
| Die Nasty 2024 | 1,850 | 158 → 152 | −12 → −41 | 204 → 180 |
| Die Nasty 2025 | 1,827 | 151 → 137 | +62 → +1 | 168 → 166 |
| Die Nasty 2026 | 1,822 | 233 → 228 | −5 → −48 | 264 → 257 |
| Super Dynasty 2026 | 1,948 | 237 → 247 | −15 → −70 | 298 → 301 |
| All 48 teams | | 199 → 197 | +7 → −40 | 239 → 233 |

The [veteran fits](../maxpf/nextmodel.py) already include seasons through 2025. In the two 2026 regular seasons alone, MaxPF error rose from 235 to 238 and bias fell from −10 to −59. Team ordering is uncertain. With seed 17 the average within-league Spearman correlation across all four cases moved from .470 to .469. With seed 41 it went from .484 to .441. Seed 41 also gave 199 → 197 MaxPF error, +7 → −39 bias and worse Super Dynasty error (236 → 246). The small overall improvement masks a loss in the only superflex case. Several managers and NFL seasons recur.

## Which change mattered?

2,000 seasons per league, seed 17. Coverage is the share of actual MaxPF totals in the middle 80% of simulated seasons. Probabilities use mean squared error (Brier, lower is better). Slot error is the mean absolute miss of the projected original slot for 36 settled labels, including only non-playoff teams for 2026. The other measures cover all 48 teams.

| Forecast | MaxPF error | Bias | Coverage | Starter error | Playoffs | First | Top 3 | Slot error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 198.9 | +7.5 | 75% | 239.1 | .2156 | .0310 | .1104 | 2.40 |
| Cuts, four free waiver options | 196.1 | −30.4 | 77% | 241.3 | .2160 | .0300 | .1101 | 2.37 |
| Cuts, promotions and limited waivers | 196.8 | −40.4 | 75% | 232.6 | .2165 | .0321 | .1108 | 2.40 |
| NFL-adjusted opponent order alone | 199.3 | +9.0 | 77% | 239.1 | .2177 | .0302 | .1100 | 2.42 |
| Both changes | 196.9 | −39.5 | 77% | 232.7 | .2170 | .0312 | .1109 | 2.39 |

The first implementation allowed pickups only into open spots and left taxi players parked. It also overvalued backup defenses and omitted kicker and defense streams. It missed low by 55 and had 204 MaxPF error. We saw these results before revising the rules. The revised version still misses starter points low by 62 overall and 104 in Super Dynasty. A blanket increase based on one league season would risk fitting noise.

## What the simulation assumes

- Restore the prior Week 17 player lists, playoff finish, taxi carryovers still on the roster and draft rights through December. Follow trades across league renewals. Use historical NFL teams and experience where available. Current player identifiers and position eligibility can differ from historical designations. The 2024 Week 11 Taysom Hill QB/TE difference exactly accounts for an 11.44-point reconstruction gap. Use official totals for Die Nasty. In both leagues, score the actual playoff field and original draft order under the rules that determined them.
- Pair draws across variants, including zero columns for rookie positions missing from one scenario. Keep schedules, injuries, pick rights and veteran inputs aligned. All managers use the same draft rule in historical runs. March fantasy lists define the pool. NFL projections are undated historical spring boards for 2024–25 and an older November snapshot for 2026. The [draft study](draft_order/README.md) separates actual picks and later projections. No historical personal rankings were available.
- [Cutdown](../maxpf/roster.py) assumes season exits and rookies with no role are known at camp. It uses expected production relative to position and missed-game risk. Super Dynasty keeps up to 20 active players, Die Nasty 21, plus up to five eligible taxi players. Taxi counts for MaxPF and needs a permanent promotion to start. A promotion to cover a missing dedicated starter can cost a bench player.
- Waiver options compete for real space. Two consecutive non-bye misses stand in for an Out designation with up to two reserve spots. One fringe bench spot can cover an unfilled dedicated position. The bench profile can return the following week. Kicker and defense replacements use a position average only if needed. These are proxies for manager decisions. There is no league-wide waiver auction, in-season trading or explicit prediction of medical designations.

## Super Dynasty example

Using December 29 rosters and rights with Travis Hunter restored at WR, the December 30 rookie inputs and 4,000 draws (seed 1), cpdodger projects sixth in 2027 MaxPF at 1,868.5 (middle 80% 1,614–2,135) and seventh in starter scoring at 1,472.0. Phil projects at 1,936.6 and 1,675.6, Zack at 1,885.7 and 1,617.3. The mean of the highest MaxPF in each simulation is 2,198. The highest individual team's mean is 2,001. Each year a different team can beat its own projection.

In a separate comparison with common player columns, cpdodger went from 1,979 to 1,906 with roster rules alone, 1,941 with the opponent order alone and 1,869 with both. At 2.06 the personal board took Austin Simmons 74.5% → 40.6% of the time. With both rules, changing only the personal board to the common rule cost 36 MaxPF and 17 starter points in another paired run. That advantage is an assumption. The public 1,974.9 and paired control differ because we restored eligibility and aligned simulation columns. The example is a local reconstruction.

## Why Super Dynasty ran low

The revised forecast averaged 1,878.57 MaxPF per team for 2026 against 1,948.47 realized under the same TE premium. That's 134.2 versus 139.2 per week. To isolate the miss, keep every player on his Week 17 team from the prior winter and turn off the draft, cuts and waivers. Score those exact rosters twice, first in simulation and then using actual NFL scores in fantasy Weeks 1–14.

| MaxPF per team | Simulated | Actual | Forecast minus actual |
|---|---:|---:|---:|
| Winter rosters held fixed | 1,751.34 | 1,861.62 | −110.28 |
| Net effect of roster changes | +127.23 | +86.85 | +40.38 |
| Full season | 1,878.57 | 1,948.47 | −69.90 |

[Replacing simulated weekly scores with actual scores](roster_fixes.py) one position at a time explains the 110.28 points. RB contributed 60.49, QB 22.27, WR 16.46 and TE 11.06. We refilled every flex slot at each step and averaged all 24 replacement orders. These figures describe this season. Even on the revised model, 22.7% of the 2,000 simulations had a league mean above the observed one. Team totals were more spread out than usual, with a standard deviation of 272 versus an average 195 within simulated seasons.

The top 36 returning RBs by preseason projected points had 420.44 raw points per fantasy team against 359.56 expected. Using their actual games at forecast rates gave 375.70. About 16 points came from extra games and 45 from better scoring when active. This second calculation includes the bench, so it cannot be added to the optimized lineup gap.

**Why the earlier forecast looked closer.** Its four permanent waiver profiles lifted 1,851.53 to 1,933.09. The revision goes from 1,821.74 to 1,878.57 with its replacement options. [Actual weekly roster snapshots](roster_churn.py) give 1,832.04 from the winter pool on the teams holding them each week. Adding the drafted players gives another 79.13, other players present by Week 1 add 11.09 and the remaining new players add 26.21, re-optimizing at each step. The last two groups include undrafted players. Trades move existing players between teams. These are contributions by origin, not a count of waiver claims. There is little support for adding more free depth.

## Which fixes travel?

[Paired experiments](roster_fixes.py) use the revised roster rules above. The RB tests raise per-game rates for the same 36 returning backs, keeping tiers and attendance inputs fixed. The availability test raises the target share of games by 4% relative, capped at 99.5%, for the top 24 QB, 36 RB, 36 WR and 18 TE with individual miss rates. Only the chance of missing after playing can fall. Season exits and first-game chances stay fixed. Actual games gained vary.

| Change | Super Dynasty bias | Super Dynasty MaxPF RMSE | All 48 MaxPF RMSE | All 48 starter RMSE | All 48 playoff Brier |
|---|---:|---:|---:|---:|---:|
| Revised | −69.9 | 247.0 | 196.9 | 232.7 | .2170 |
| Update starter choices | −69.9 | 247.0 | 196.9 | 226.3 | .2121 |
| Availability | −44.4 | 239.3 | 192.5 | 229.1 | .2189 |
| RB +5% | −54.3 | 239.6 | 193.0 | 227.3 | .2157 |
| RB +10% | −38.6 | 233.3 | 190.4 | 223.2 | .2173 |
| Availability, RB +5% and updated starters | −28.4 | 233.4 | 190.2 | 221.0 | .2159 |

**Hold the scoring changes.** The combination overshot Die Nasty 2025 by 35 instead of 1. To check other years, [refit player levels and availability](roster_forward.py) on preceding seasons from 2015, blending the two methods equally. For each year from 2018 to 2025, allocate veterans at random to three synthetic 12-team Super Dynasty leagues. Each team gets 4 QB, 8 RB, 10 WR and 4 TE. Hold the rosters fixed and simulate 300 seasons per league. Grade the same ten starting slots over Weeks 1–14 with half PPR and another half point per TE catch. This isolates veteran forecasts. The three allocations share a year's outcomes, and the simulation still uses shared parameters fit through 2025 for weekly variation and absences. This is a sensitivity test with eight NFL seasons.

| MaxPF RMSE | Base | RB +5% | RB +10% | Availability | Availability and RB +5% |
|---|---:|---:|---:|---:|---:|
| 2018–25 | 217.4 | 217.2 | 218.5 | 217.1 | 219.4 |
| Exclude the largest miss, 2018 | 195.5 | 197.4 | 200.9 | 199.7 | 204.3 |

The combination helped in 2018, 2020, 2024 and 2025 and hurt in the other four years. We chose these tests after seeing 2026. There is only one real Super Dynasty season here. Keep the scoring level and test future seasons before adding a league adjustment.

**Let managers react to earlier games.** The `learn_starters` switch, now enabled for next season, updates expectations from prior active games using the existing position and rookie weights. Absences and byes are skipped, active zeros count and streamed players keep their original projection. MaxPF matched exactly in every draw. Starter RMSE fell in all four real league seasons at both seeds. With seed 41 overall starter RMSE moved from 233.2 to 226.6 and playoff Brier from .2229 to .2176. At seed 17 the original-slot error moved only from 2.39 to 2.38, first-pick Brier from .0312 to .0313 and top-three Brier from .1109 to .1097. Coverage stayed at 77%. Avoid inferring a draft-order advantage.

The effect survives **keeping the original roster rules**. Starter RMSE fell in each league season on both seeds, from 239.1 to 229.9 overall at seed 17 and 239.3 to 230.2 at seed 41. Overall playoff Brier moved from .2156 to .2131 and .2242 to .2212 respectively. The playoff improvement varies by league. The [separate peer test](ROOKIE_LIFT.md) keeps the original roster rules.

In the 2027 reconstruction above, this switch alone keeps cpdodger sixth in MaxPF at 1,868.5. His starter projection goes from 1,472 to 1,514 and playoff odds from 44.0% to 47.7%. This illustration uses the personal board and has no effect on the public forecast.

## Reproduce

From the repository root, run `python -m fit.roster_replay /tmp/desk-history --sims 2000 --seed 17`, then repeat with `--seed 41`. Include the normal MaxPF dependencies, PyArrow and SciPy. Use a dedicated cache outside Git for Sleeper and nflverse responses and public board downloads. Keep that cache for identical reruns because the remote player directory changes over time. The command prints the five forecasts for each season, for 2026 and overall. It leaves the reports and price files alone.

For the follow-up, reuse the league cache. The final command also needs LightGBM, scikit-learn, a separate empty output directory and the 2012–25 weekly NFL player stats, ffopportunity, player, schedule and contract parquet inputs described in [download.py](download.py). The run here converted public stats, opportunity, player and schedule CSVs to parquet and used the historical contracts parquet.

```sh
python -m fit.roster_churn /tmp/desk-history
python -m fit.roster_fixes /tmp/desk-history --winter --sims 2000 --seed 17
python -m fit.roster_fixes /tmp/desk-history --sims 2000 --seed 17
python -m fit.roster_fixes /tmp/desk-history --sims 2000 --seed 41
python -m fit.roster_forward /tmp/nfl-data /tmp/desk-forward --teams
```
