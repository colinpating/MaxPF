# December 19 review of the largest moves

**Keep the staged blend.** It can undervalue a first-round QB who spends his rookie season on the bench. The selected draft-round adjustment does not generalize well enough to ship. Treat Ty Simpson's 0.8 SF and Jeremiyah Love's 19.9 SF as uncertain. The direction for Jonah Coleman has stronger support.

## How much confidence to place in a sitting quarterback

Use Week 14 of the rookie season and zero to three statistical games, counting regular-season player-week rows. This definition includes injuries and short appearances. It cannot identify why someone sat. Windows start the next season. [The full table](sitter-errors.csv) separates five complete seasons through the 2020 draft from ten through the 2015 draft. The player universe is the intersection with held-out prospect forecasts by NFL position. The match covers all 2008–20 NFL draft QBs from rounds one through three. In later rounds five draft QBs have no matched prior, one was modeled at TE and one WR draft pick appears in the NFL QB panel.

Mean price under the old four-game policy → proposed blend → realized payout points. N counts individual QBs. Each column uses its own complete cohort.

|Draft round|Five n|SF five|1QB five|Ten n|SF ten|1QB ten|
|---|---:|---|---|---:|---|---|
|1|4|9.68 → 2.18 → 11.80|6.51 → 1.03 → 8.98|1|19.43 → 3.01 → 0.20|13.68 → 1.56 → 0.30|
|2|6|2.12 → 1.46 → 1.84|1.20 → 0.61 → 1.56|4|1.69 → 0.57 → 2.36|0.87 → 0.23 → 2.06|
|3|8|1.19 → 0.77 → 0.21|0.65 → 0.31 → 0.24|4|0.88 → 0.59 → -0.03|0.33 → 0.23 → 0.02|
|4|17|0.92 → 0.67 → 0.75|0.57 → 0.27 → 0.36|9|0.73 → 0.57 → 2.36|0.31 → 0.23 → 1.20|
|5|17|0.61 → 0.52 → -0.02|0.36 → 0.20 → 0.07|12|0.71 → 0.48 → -0.04|0.42 → 0.19 → 0.05|
|6|22|0.20 → 0.47 → 0.22|0.13 → 0.18 → 0.12|13|0.21 → 0.36 → 0.39|0.13 → 0.13 → 0.17|
|7|21|0.15 → 0.42 → -0.02|0.14 → 0.18 → 0.02|13|0.16 → 0.36 → -0.01|0.16 → 0.16 → 0.06|

The two zero-game first-round examples, Patrick Mahomes and Jordan Love, both earned more than their blend quotes. Mahomes alone accounts for 41.63 of 47.18 realized SF points. Without him the first round averages 10.10 → 2.27 → 1.85 in SF and 6.94 → 1.07 → .86 in 1QB. Johnny Manziel is the only first-round ten-year case. His draft price was especially high. This cannot settle a lifetime pricing question. The 2024 class, including Michael Penix Jr. and J.J. McCarthy, will have five full follow-up seasons after 2029. Mahomes reaches ten after 2027.

### Fix tested

The [follow-up plan](PLAN.md#december-19-mover-review) kept the frozen blend and cohorts. The original development classes (2008–11) have three round-two sitters and no round-one sitters. To get earlier round-one support, add the 2004–07 bases with their own dated NFL fits. The college scores do not reach them. For those earlier QBs estimate a slot-only prior separately for each future season using drafted QBs from 2002–11, leaving out the entire target class. Use a Gaussian kernel with width .85 in log2 pick and floor negative expected payout at zero. These are development proxies. Keep them out of the accuracy table above. Their seven first-round sitters earned 6.91 / 5.01 over five and 11.69 / 8.16 over ten. The proxy blend predicts .74 / .45. The older outcomes strengthen the case for investigating a missing distinction between developmental QBs and players who cannot win jobs.

[The early grid](sitter-early.csv) covers first round, first two rounds, and four smooth capital curves, four game decay lengths, two time constants and 21 strengths. It uses equal weight on five-year squared error for all early QB examples and early first-two-round sitters in each format. [The early choice](sitter.json) protects the remaining share of the draft estimate for first-round QBs by exp(−career games / 16 − prior seasons). This is a continuous game-count response. At zero games in year one, Simpson goes from .79 to 5.40 SF and .50 to 3.31 in 1QB. His NFL inputs alone are .38 / .25. The protection is tested at Week 14 only.

* Seven round-one or round-two sitters in 2012–20. Five-year RMSE blend → protection is 15.22 → 14.33 SF and 12.30 → 11.64 1QB. Without Mahomes it reverses to 2.74 → 7.49 and 1.04 → 5.09. The protected price for Manziel climbs from 3.01 to 17.50 SF against .20 earned. Two later sitters have complete ten-year outcomes. The 1QB and SF ten-year comparisons are dominated by that one miss.
* Across all transition players, five-year RMSE changes by −.009 [−.054,+.037] SF and −.008 [−.035,+.018] 1QB. Ten-year RMSE worsens by +.037 [+.002,+.128] and +.021 [+.003,+.060] versus the proposed blend. The QB-only ten-year changes are +.244 [+.011,+1.423] and +.213 [+.027,+1.055]. Only four classes contribute. Both protected aggregates still tie the four-game policy by class.
* [Signed payout checks](sitter-trades.csv) retain the exact earlier pairs and draws. The original unprotected blend reproduces +$1.60 / +$.59 versus the four-game policy. Protection adds +$.11 [−2.30,+2.43] SF and −$.26 [−2.11,+1.13] 1QB per close decision. This benchmark excludes veterans below four games. The direct young-player versus established comparison includes them. Here protection adds +$.39 [−.34,+1.58] / +$.27 [−.16,+.99]. Removing Mahomes moves these to −$.02 / −$.06. No reliable dollar gain. The second-round extension also ties on the primary benchmark. None of these checks supplies new independent cohorts.

## Running backs

Match on position, NFL pick, statistical games and half-PPR scoring per game through Week 14. Rank by Euclidean distance with one doubling of draft slot, three games and three points per game each contributing one unit. Use the same eight neighbors in both formats. [Sensitivity table](rb-neighbors.csv) includes five and ten neighbors, square root slot instead of log slot, and omitting the largest earner. The individual tables are in the private prospect study under `explore/payout/MOVERS.md`.

* **Jeremiyah Love**, pick 3, six games, 7.98 PPG. His remaining SF draft estimate of 27.32 receives 52.93% weight alongside 11.52 from NFL evidence. The eight closest backs averaged 14.17 → 15.64 in SF against 18.02 earned, but only four got closer. Median earned was 13.04. Without McCaffrey the mean is 12.99. Square-root slot matching lowers it to 8.16 and raises RMSE from 3.12 to 5.25. No top-ten pick in this sample was within three games and three PPG. A rebound is plausible, but these examples give weak support for 19.9.
* **Jonah Coleman**, pick 108, nine games, 14.08 PPG. His remaining SF draft estimate of 2.57 receives 52.46% weight alongside 10.63 from NFL evidence. The eight nearest averaged 12.71 → 9.79 against 10.94 earned. Six prices got closer, including all five nearest in SF. The median outcome is 7.64. With Bell's 53.44 included RMSE worsens 14.30 → 15.10. Without Bell mean earned is 4.86 and RMSE improves 8.00 → 6.38. The same eight come back under the other slot scale. The downward direction has support but the upside risk is substantial.

[Replacing the early draft priors](rb-priors.csv) with the full retrospective leave-class-out dashboard fit changes the Love analog SF mean quote to 18.26. That improves full-group error slightly versus the old rule, but excluding McCaffrey reverses the gain. Coleman's analogs are all later players. The initial movement checks are descriptive, with no model selection on these outcomes.

## Position checks

[Transition sample](errors.csv) with 95% paired whole-class RMSE change intervals. Price minus realized outcome defines bias. The secondary intervals in the linked file resample players within draft round, preserving repeated forecasts. The nine five-year and four ten-year classes overlap in outcome seasons.

|Horizon|Position|n|SF RMSE [change]|SF bias|1QB RMSE [change]|1QB bias|
|---|---|---:|---|---|---|---|
|5|QB|336|6.065 → 6.071 [-0.3077,+0.2955]|+0.238 → +0.253|4.231 → 4.232 [-0.2533,+0.2226]|-0.184 → -0.242|
|5|RB|622|6.608 → 6.450 [-0.5481,+0.1557]|+0.703 → +0.557|7.040 → 6.892 [-0.5821,+0.2148]|+0.626 → +0.547|
|5|WR|867|4.381 → 4.337 [-0.0774,-0.0116]|+0.652 → +0.549|4.529 → 4.499 [-0.0557,-0.0003]|+0.544 → +0.465|
|5|TE|417|5.652 → 5.686 [-0.1578,+0.1362]|-0.084 → -0.102|4.428 → 4.456 [-0.1021,+0.0930]|-0.221 → -0.219|
|5|all|2242|5.567 → 5.509 [-0.2061,+0.0707]|+0.467 → +0.386|5.293 → 5.233 [-0.2309,+0.0790]|+0.315 → +0.254|
|10|QB|107|7.826 → 7.625 [-1.5142,+0.0575]|-0.676 → -0.757|4.426 → 4.240 [-1.1908,+0.0226]|-0.494 → -0.608|
|10|RB|204|6.764 → 6.573 [-1.3783,+0.4724]|+1.792 → +1.760|6.999 → 6.865 [-1.5064,+0.6266]|+1.780 → +1.836|
|10|WR|278|6.375 → 6.310 [-0.2212,-0.0350]|+0.371 → +0.207|6.452 → 6.404 [-0.1629,-0.0251]|+0.282 → +0.155|
|10|TE|144|9.760 → 9.892 [-0.3500,+0.2639]|-0.640 → -0.645|7.540 → 7.631 [-0.2477,+0.1846]|-0.628 → -0.613|
|10|all|733|7.470 → 7.405 [-0.4925,+0.1620]|+0.415 → +0.331|6.592 → 6.537 [-0.6221,+0.1841]|+0.407 → +0.361|
