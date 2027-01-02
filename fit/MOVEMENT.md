# Do rebuilding teams add less and sell more?

January 2, 2027 · [Lineup and rookie replay](ROOKIE_LIFT.md) · [Peer selection](PEER_REPLAY.md#sampling-and-checks)

**Keep the forecast before trades.** Teams outside the top six acquired fewer players and sent more away. Waiver production remained substantial. Simulating player trades widened the spread but usually raised team forecast error. Neither finding supports automatically removing waiver points from projected non-playoff teams.

## How much did the wire matter?

Use standings **entering each week** from Week 8 through Week 14, including median games where applicable. Rank on record and then points scored. This groups teams by record regardless of division rules. It never consults the final playoff field. Count successful waiver and free-agent additions from Tuesday noon to Sunday 17:00 UTC by completion timestamp. Cross-check both waiver types together because league rules vary.

Remove a group of pickups still on that week's roster, refill the best legal lineup and measure the difference in MaxPF. This holds all other players fixed. Fresh pickups are a subset of all retained pickups since Week 2. Do not add the columns.

| League or sample | Weekly rank | Adds per week | Net from fresh pickups | Net from all retained pickups |
|---|---|---:|---:|---:|
| Active peers | 1–6 | 0.503 | 1.09 | 5.25 |
| Active peers | 7–12 | 0.443 | 0.93 | 5.88 |
| Super Dynasty 2026 | 1–6 | 0.619 | 0.96 | 4.06 |
| Super Dynasty 2026 | 7–12 | 0.452 | 1.35 | 3.64 |
| Die Nasty 2026 | 1–6 | 0.857 | 2.53 | 11.54 |
| Die Nasty 2026 | 7–12 | 0.643 | 2.12 | 10.35 |

The main peer panel covers 398 verified teams in 34 active league-seasons, or 2,786 team-weeks. Compare sides within each league-week, then weight leagues within years and years equally. The pickup gap was −0.060 per week with a linked-history jackknife standard error of 0.062. Requiring submission and completion in the window gave −0.064. The gap reversed in 2026. Teams outside the top six traded away 0.115 players per week against 0.080 for those inside, and acquired 0.085 against 0.108. These are player counts, including package trades.

Weaker teams have more room for a pickup to crack the optimal lineup. Controlling for league-week, preseason strength and MaxPF through the prior week changed the retained-pickup gap from positive to −1.36 per week. In seven extra five-round leagues the adjusted gap was +0.44. These are associations. Past additions can affect current strength. The local rows use each league's own scoring, including K and DEF in Die Nasty. Peers use Super Dynasty rules.

### Does owning the first change behavior?

Roll forward the following year's first from the prior league archive using completed trades before each weekly window. Exclude one league-season with a broken chain. Pooled weekly addition rates in 33 league-seasons were 0.401 with the first versus 0.606 without among teams ranked 7–12. They were 0.438 versus 0.582 among teams ranked 1–6. The extra difference for trailing teams was −0.062 (SE 0.097), or −0.081 (SE 0.101) after strength controls. In the five-round supplement the extra difference was +0.002.

Managers who trade away their first could be more active at any record. We cannot identify intent, unsuccessful bids, all league draft rules or what a manager would have done with different incentives. The [existing sale scenarios](../maxpf/tank.py) include a separate choice to skip waivers.

## Can we predict moves?

The [replay](move_replay.py) samples an entire earlier league-season per draw. Use the same prior activity screen as the peer study. Remove every year of the evaluated history and every season at or after the test year. The 2025 test uses 10–11 donors from 2024. The 2026 test uses 20–22 from 2024–25. The 2024 targets supply the first training year.

- Use completed player trades only. Keep players present the prior winter at QB, RB, WR and TE. Collapse repeat transfers within a window to the net change. Opening, early and late windows contain about 33, 7 and 10 veteran moves per donor in 2024, then 27, 9 and 8 in 2025.
- [Map](movement.py) preseason teams by their strongest legal returning lineup on expected points adjusted for availability. Map the late window by record through Week 7, using the simulated schedule and games on the forecast side. The offseason moves apply before Week 1. Approximate the timing of trades in Weeks 1–7 and 8–14 by applying them before Weeks 4 and 11.
- For each seller match the closest veteran at the same position within 0.30 of that position's average scoring rate on the normalized scale. Charge 0.04 per year of age difference when selecting among matches. Skip a missing analogue. Each player moves at most once per window. Scores, injuries, byes and learned expectations follow the player. Re-optimize MaxPF and select starters again for affected team-weeks.
- Keep the draft, picks and waiver options fixed when isolating trades. This approximates the player side of trades. It does not forecast compensation, future pick transfers, cuts, changing roster limits or trades of that year's rookies. A multi-player package can match only partly. The randomized control maps the same historical patterns to randomly ranked teams.
- In the waiver test, teams ranked 10–12 after Week 7 lose one randomly selected waiver position for Weeks 8–14. A stress test removes all four. The combined case uses the standings with trades. The incentive variant limits the combined reduction to teams holding their first in the **following** draft at the winter cutoff. Actual future changes of pick ownership are labels only. The waiver settings are sensitivity tests. The observed data do not establish those exact pickup probabilities.

## Accuracy on the same draws

Team MaxPF root mean square error, lower is better. Spread is the average standard deviation across all 12 teams **within** a simulated season. Score errors exclude teams that failed native reconciliation. The two primary years have 126 and 144 verified teams. The 2026 five-round check adds 82. Local tests use each league's own settings and prior pick rights. The transfer patterns come from superflex leagues, so Die Nasty tests portability to one QB.

| Test | Base error | Less wire | Late trades only | All trades | Both | Spread base → trades / observed |
|---|---:|---:|---:|---:|---:|---:|
| 2025 peers, 11 leagues | 180.9 | 180.4 | 180.5 | 187.9 | 187.7 | 202 → 236 / 227 |
| 2026 peers, 12 leagues | 239.5 | 239.2 | 239.4 | 239.6 | 239.5 | 214 → 241 / 282 |
| 2026 five-round peers, 7 leagues | 240.4 | 240.4 | 240.3 | 243.5 | 243.6 | 214 → 238 / 275 |
| Die Nasty 2025 | 147.5 | 145.6 | 145.3 | 167.7 | 166.1 | 190 → 213 / 227 |
| Die Nasty 2026 | 232.2 | 231.5 | 231.6 | 242.9 | 242.3 | 196 → 207 / 302 |
| Super Dynasty 2026 | 233.6 | 233.3 | 233.3 | 242.0 | 241.8 | 195 → 223 / 272 |

[Paired analysis](move_results.py) gives NFL years equal weight. Across the 23 primary league-seasons, trades helped eight and raised RMSE by 3.09 points (95% linked-history bootstrap interval −1.92 to +7.97, resampling 18 histories 3,000 times with fixed forecasts). Less wire changed error by −0.37 (−0.97 to +0.07). Even shutting off all four waiver options for the bottom three raised 2026 spread only from 214 to 225. Limiting the waiver reduction to owners of their first changed the trade model's RMSE by −0.07. These intervals do not capture common NFL shocks.

The second seed gave +3.56 for trades and −0.35 for less wire. The directed version beat random team assignment by 0.51 points on the first seed and lost by 0.39 on repeat. A simple pull toward the league mean fitted on prior years gave RMSE 183.3 and 239.5. Trades raised error even on the nine completely reconciled 2025 leagues, 192.3 → 198.5.

The 2025 team rank correlation fell from .65 to .54 with trades. The 2026 change from .51 to .55 disappeared on repeat. Starter RMSE on ten-starter leagues rose 187 → 195 and 225 → 228. Coverage of 80% MaxPF intervals moved 86% → 89% and 74% → 80%. The intervals widened by 89 and 79 points. The interval score worsened in 2025 and improved in 2026. Playoff Brier scores moved .203 → .209 and .202 → .202. Top-three pick Brier moved .157 → .161 and .154 → .152. [Peer labels](move_grade.py) use native standings and ascending MaxPF among nonqualifiers as proxies. All 516 native records matched. Custom brackets and actual draft rules can differ.

**Follow-up after seeing the results.** Another seed isolated the offseason. Its error increased by 5.6 and 2.1 points. In-season moves alone changed error by +0.4 and +0.2. Matching teams within groups of four instead of by exact rank still raised error in both years. Reassessing the bottom half every week and restricting one waiver option only for teams with their own first changed error by −0.6 and +0.2. These variants reuse the same outcomes.

**2027 illustration.** With December 29 rosters, the December 30 board and 4,000 draws, Super Dynasty’s highlighted team went from 1,978.9 to 1,976.6 with less wire, 1,948.2 with trades and 1,945.6 together. The combined case moved fourth to fifth. The team stayed fourth with in-season moves alone. The effect on the rank depends heavily on guessing offseason trades.

## Reproduction

Use the private C and S directories from the [peer replay](PEER_REPLAY.md) and its rookie-split caches. Keep all raw transactions and team rows outside Git. Run from MaxPF. The [waiver audit](waiver_activity.py) uses the local 900-draw run. The base seeds add each peer's zero-based index. Local runs use five schedule batches and peers use two. The [holdout ledger](HOLDOUTS.md) covers shared historical fits and previous use of the same outcomes.

```sh
python -m fit.move_replay --collect
python -m fit.move_replay
python -m fit.move_replay --seed 4100 --sims 250
python -m fit.move_replay --group five
python -m fit.move_replay --group local --seed 17 --sims 900
python -m fit.move_replay --group local --seed 41 --sims 600
python -m fit.waiver_activity
python -m fit.waiver_activity --local
python -m fit.move_results "$C/movement-main-1700-240"
python -m fit.move_results "$C/movement-main-4100-250"
python -m fit.move_results "$C/movement-five-1700-240" --group five
python -m fit.move_results "$C/movement-local-17-900" --group local
python -m fit.move_replay --seed 7100 --sims 300
python -m fit.move_results "$C/movement-main-7100-300"
```
