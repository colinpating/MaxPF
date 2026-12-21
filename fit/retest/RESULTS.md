# What survived a current-price retest?

The young RB investment adjustment warrants a provisional comparison beside the two [shortlist candidates](../shortlist/RESULTS.md). Keep a dated consensus comparison outside the price pipeline. No model or market weights changed. Do not combine these changes without a separate test.

* The selected RB adjustment is (old dollar quote + 37) × log(105 / draft pick) / 128, floor the resulting price at zero. The input panel uses 300 for undrafted. It applies to the first three NFL seasons. A team has more reason to try a high selection again after a quiet stretch. Annual dollar RMSE under proportional allocation fell from 81.81 to 81.75 SF and 82.82 to 82.78 1QB. In [38 first-32 observations](tiers.csv) lifetime bias improved from −353 to −340 SF and −345 to −331 1QB. The first-round gain is still uncertain in 1QB. Picks 106+ lost just $0.04 / $0.02 per decision. Do not sell a productive late pick on pedigree alone. In 2018 extra credit helped Barkley in SF but made the Elliott overestimate worse. Over the latest three origins gains shrink to $0.12 / $0.21. Test a continuous fade before the fourth year. Keep the existing January recent-era rule sealed and separate.
* Consensus can flag news the model misses. Pulling 10% toward budget-normalized DynastyProcess improves price accuracy and decisions even using all overlapping player anchors against the full set of peers. An older release still helps. A boost to Michael Thomas in 2020 would have been a severe mistake. The test supports an **external check**, not a market blend on the site.
* A full closed-season update helps calls, but the 1QB slope deteriorates from 1.232 to 1.285. The change in slope distance is −0.015 to +0.114 across years and +0.023 to +0.087 across players. St. Brown's late 2021 breakout was useful news, Thomas's late 2024 price rise overshot the settlement. Recheck recalibration across more closing boards.
* Favoring a back over a receiver near market parity earns $13.58 / $10.21 per decision in the primary book. Only 26 / 38 calls change. At 2.5% matching the year ranges extend to −$3.92 / −$10.75. Cutting receiver prices broadly hurts forecast accuracy. Avoid turning the offer comparison into a universal adjustment.

## Reproduction

Use the existing local input panels for the [SF QB](../sf_qb/RESULTS.md), [shortlist](../shortlist/RESULTS.md), [replay](../par_floor/RESULTS.md) and [August](../market/v2/LIFETIME.md) studies. Set RAW to nflverse raw files including weekly stats, expected points, player identifiers, snaps and contract vintages. BOOK contains the SF QB early, later and opening pickles. B is the replay rerun folder. Retain the shortlist settings for PROS, OUT, META, ADJ, BLEND and COLLEGE. DP is the archive of published boards, POSDIR has positional history cut panels, T has the closed Week 17 mark and L the lifetime pairs. Supply trusted local intermediates only. Run these research scripts from this directory, single-threaded at low priority. The study does not download inputs or write live files.

1. Run `nfl.py`, then `stress.py`, `tiers.py` and `rolling.py`. Lifetime selection uses 2009–14 Week 14 origins with settlements ending 2015. Hold out each early origin when selecting the step, refit on the early sample and test 2016–24. Use equal-fold loss. Signed inputs get positive steps 1/32 through 1/2. Ridge tests include nonlinear terms and position interactions. Trees compare direct and residual fits at two complexities with four blend sizes. Cap changes at 40% of old plus $37. See specs and fit for column order and the zero-based rule index. Games with stat lines anchor usage rates, not routes. Missing features are zero-filled. Earlier signing years proxy guarantees, not a dated guarantee balance. Missing injury weeks and low usage proxy a blocked role. Passing efficiency and attempts proxy the passer environment, not a pregame depth chart. Recalibration of early years and the fifth-year state tests incremental horizon exposure on top of the hybrid. It does not rebuild the ten-year chain or a lineup simulator.
2. [Influence](influence.csv) omits the most favorable anchor or year while holding the peer set fixed. Annual errors spread the correction proportionally across the original forecast, putting a new positive quote at zero base in year one. [Stress](stress.csv) varies role, age and opportunity. [Rolling](rolling.csv) refits on annual payouts with origin + 1 strictly before prediction, using only available early errors for step choice. This is deliberately a sensitivity, not an opportunity to select again on test money.
3. Run `previous.py` to attach coverage diagnostics to the preserved shortlist and `starts.py` to choose replay corrections on 2018–19 origins ending in 2020. Freeze the label and training row cutoff together before 2021–24. Use seed 210126 and 5,000 draws for replay variants. Other tests use 191219 and 10,000 draws. Player resampling clusters recurring anchors, holding alternatives fixed. The previous shortlist's intervals remain authoritative.
4. Run `late.py` for lost teammate work and completed-season information. The latter is a decision **after** the final game on the August reconstruction of that season's closed data versus leaving the Week 14 quote alone. Restrict to priced overlap, 2020–24 SF and 2018–24 1QB. Keep missing counterpart quotes fixed. It cannot justify using closing data at Week 14.
5. Run `market.py`, `market.py --tight` and `market_checks.py`. August uses archived player matches within a market ratio of 1.05 on 2021–25 SF and 2019–25 1QB, updated closed NFL prices with archived entrants, the same discounted payout rows and an end-2025 model balance. Where the market thesis prescribes a premium or discount, move the bid by 10% of dated market cost. Disagreement instead increases both gaps by 10%. These are hypothetical decisions, not actual accepted trades. Extra Week 14 tests use 2020–24 SF and 2019–24 1QB, last prior board, normalized to the player overlap. Some releases are as old as 37 days. Repeat at 5% and 20%, never select on the later result. [Tight](tight.csv) narrows matching to 1.025. [Other checks](market_checks.csv) cover QB13–24, a role requirement, earlier boards, unrestricted peers, actual recent points and documented missed time.

## Reading the evidence

Research only, December 21, 2026. Compare with the [plan](PLAN.md). The eligibility rules were frozen on the original quotes. One row is a mechanism, even where historical tests used many definitions. The challenger tests whether that information adds value to today's price, sometimes via a proxy. A loss only applies to this implementation. No change to the released method, consumer files, January tests or 2026 seal.

Settlement adds observed marginal prizes through 2025 to the same model value for the remaining career before 2026 play. Discount at 8% annually. This reduces censoring but can favor the incumbent. See the independent earned-only decision column for direction. Both formats use league scoring including SF TE 1.00. Replacement, rookie conversion, low-season adjustment and career reference follow the incumbent for each dated book except for the part under test. We replay the modern recipe on historical information. Where a parameter is re-estimated at the cut it need not equal today's numeric constant.

Lower root mean squared error in lifetime dollars is better. Review signed bias (forecast minus settlement), slope of settlement on price (ideal one), coverage and width. To assess dispersion, hold a block out and take the 80th percentile of absolute errors on **other** blocks in the same old price band, split at $37, $150 and $400. Pool if fewer than 15 observations. Score a symmetric 80% interval by width plus ten times any miss beyond its edge. This uses later observations for the diagnostics. Neither the prices nor the selector see those intervals. They are **not** usable historical prediction intervals.

The decision score is half the change in sign of the quote difference times the actual discounted spread. Average all alternatives per anchor, including unchanged calls and half-credit ties, then average anchors within each block and give every block equal weight. Match within the larger of $37 or 25% of the old quote except for the August market exercise. Positive means added winnings. Whole-block bootstrap endpoints determine whether a $1 loss can be excluded. A lower endpoint above −$1 clears the allowance. An upper endpoint below −$1 is evidence of harm. An interval across the margin is inconclusive. A zero change with no flips is uninformative. MDE approximates the smallest detectable effect at 80% power and two-sided 5% by dividing block width by 1.4. Approximate only, especially with few blocks or changed calls.

Provisional means compare separately alongside live, never automatically apply. It requires lower point RMSE and decision clearance in both leagues, acceptable calibration, earned direction within the loss allowance, a mechanism and sensible football behavior. Review an error increase above 1% with paired adverse bounds even if the calls look good. Conflicting specifications remain open. These are overlapping historical samples and unadjusted uncertainty ranges. Screening many ideas creates selection risk. Post-hoc checks can challenge a result, never turn one into a winner.

## Full results by idea

Each line shows dollars per decision, 95% whole-block and player ranges, rough detectable effect, and earned-only change. For detailed checks the source column points to the CSV. Suffixes 0 and 1 mean incumbent and challenger. Fields include bias, calibration, width, interval scores, 95% bounds on the paired changes in RMSE and distance from unit slope, pair counts, and flips. Each source has a companion `-examples.csv` with five distinct players for each primary rule, ranked by combined absolute price movement. These are historical quotes for the year t, with an identical settlement for both arms.


### A02 · Medical absence

An established back can reclaim work despite an injury absence. **Adopt provisionally.** Keep the small recovery allowance only with both recent and prior workload. A missed week alone cannot distinguish lost work from a job already lost. Earned-only 1QB is slightly negative.

[med](previous.csv) · [five examples](previous-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 235.04 → 234.92 | -28.42 → -28.24 | 1.532 → 1.531 | 72.6 → 72.9 | 195.2 → 195.2 | +0.260 | [-0.002, +0.630] | [-0.002, +0.723] | 0.45 | +0.23 |
| 1qb | 232.04 → 231.94 | -23.01 → -22.83 | 1.440 → 1.439 | 72.9 → 72.9 | 148.7 → 149.1 | +0.078 | [-0.006, +0.242] | [-0.008, +0.266] | 0.18 | -0.11 |

### A03 · Actual replacement

A player displaces a usable alternative in a real lineup. **Adopt provisionally.** Tapering the marginal alternative near zero helps avoid paying for a bench replacement. Four replay years and little separation from other starts targets warrant parallel use only.

[disp](previous.csv) · [five examples](previous-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 165.62 → 165.47 | -12.07 → -11.79 | 1.179 → 1.177 | 79.1 → 79.2 | 172.5 → 172.7 | +0.224 | [-0.121, +0.491] | [+0.062, +0.389] | 0.44 | +0.13 |
| 1qb | 152.55 → 152.33 | -10.89 → -10.33 | 1.217 → 1.208 | 79.9 → 80.0 | 148.8 → 148.7 | +0.247 | [+0.068, +0.482] | [-0.037, +0.551] | 0.30 | +0.12 |

### A06 · Young receiver upside

A young wideout can earn routes after a slow first season. **Harmful.** A delayed breakout is plausible for an individual receiver. The blanket premium loses beyond the allowance in both formats, even where squared error improves.

[wrup](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 166.28 → 165.00 | -4.30 → 4.51 | 1.178 → 1.089 | 79.7 → 80.2 | 178.9 → 187.6 | -2.122 | [-3.413, -1.051] | [-4.324, +0.111] | 1.69 | -1.88 |
| 1qb | 163.28 → 163.18 | -2.62 → 13.69 | 1.141 → 0.980 | 79.9 → 79.8 | 166.1 → 186.6 | -3.737 | [-5.894, -1.563] | [-6.949, -0.375] | 3.09 | -4.01 |

### A07 · Low-use TE penalty

Blocking-only work may never generate targets. **Inconclusive, keep testing.** A low target count can reflect blocking or a player still learning. Another penalty after the live snap cap raises both point errors.

[tecut](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 204.47 → 204.48 | -9.62 → -10.06 | 1.066 → 1.065 | 77.1 → 77.1 | 185.9 → 185.6 | +0.291 | [+0.114, +0.552] | [+0.051, +0.589] | 0.31 | +0.27 |
| 1qb | 155.45 → 155.46 | -9.83 → -10.15 | 1.032 → 1.032 | 77.9 → 77.6 | 134.4 → 134.1 | -0.021 | [-0.074, +0.048] | [-0.082, +0.034] | 0.09 | -0.01 |

### A08 · Patient QB development

A protected first-round passer can learn from the bench. **Inconclusive, keep testing.** Pulling a sitter toward his draft grade can reduce his quote for adding a start. It even boosts displaced Josh Rosen. The last three SF years lose $2.57.

[qseat](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 478.17 → 477.64 | -109.01 → -107.97 | 0.925 → 0.930 | 80.6 → 80.6 | 673.9 → 673.8 | +2.722 | [-0.551, +6.466] | [-0.819, +6.983] | 5.01 | +2.37 |
| 1qb | 360.04 → 359.77 | -109.09 → -108.59 | 0.930 → 0.934 | 75.8 → 75.8 | 356.7 → 356.7 | +0.570 | [-0.003, +1.185] | [-0.041, +1.282] | 0.85 | +0.50 |

### A09 · Young starter durability

A productive young starter usually keeps his job past the opener. **Inconclusive, keep testing.** A workload bonus rewards genuine starters but cannot distinguish future benchings well. Large forecast gains coexist with possible double-digit decision losses.

[qdur](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 428.44 → 420.13 | -86.44 → -26.23 | 1.030 → 0.866 | 79.5 → 77.6 | 720.8 → 735.0 | +7.747 | [-12.503, +28.246] | [-17.371, +35.223] | 29.11 | -1.44 |
| 1qb | 325.41 → 314.40 | -95.76 → -35.87 | 1.015 → 0.762 | 73.8 → 73.2 | 444.7 → 405.2 | +12.427 | [-11.245, +35.792] | [-13.435, +43.560] | 33.60 | +5.41 |

### A10 · Older QB survival

An older full-time passer has less runway despite a healthy last season. **Inconclusive, keep testing.** Reducing prices as a starter ages lowers SF error but raises 1QB error. Confirm against actual loss of starts, separating retirement and injury.

[oldqb](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 138.92 → 138.76 | 21.14 → 19.54 | 0.773 → 0.777 | 76.1 → 76.1 | 317.6 → 317.2 | +1.375 | [+0.458, +2.234] | [+0.083, +2.833] | 1.27 | +1.15 |
| 1qb | 86.17 → 86.36 | -0.88 → -1.74 | 0.895 → 0.899 | 78.7 → 78.7 | 185.0 → 184.8 | +0.237 | [-0.345, +0.933] | [-0.341, +0.875] | 0.91 | +0.32 |

### A11 · RB evidence

Backfield touches can identify a role faster than elapsed time. **Inconclusive, keep testing.** Fast evidence can strip the prior even when a player is only spelling an injured starter. Both errors rise and money is imprecise.

[rbuse](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 269.36 → 270.93 | -39.28 → -37.80 | 1.489 → 1.464 | 79.9 → 79.9 | 289.8 → 287.6 | -3.599 | [-9.277, +1.060] | [-8.385, +0.211] | 7.38 | -3.37 |
| 1qb | 264.98 → 267.63 | -30.96 → -29.57 | 1.413 → 1.385 | 79.6 → 79.5 | 277.8 → 278.0 | -5.906 | [-14.041, +0.996] | [-12.437, -0.867] | 10.74 | -5.74 |

### A12 · Ground scoring

Scrambles create points independent of passing opportunity. **Harmful.** The large SF bonus pays rushing twice when rushing already lifts the scoring level. It fails the SF dollar test. This says nothing against counting rushing once.

[legs](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 302.66 → 314.70 | -21.48 → 45.47 | 1.028 → 0.757 | 78.8 → 78.1 | 493.2 → 602.7 | -14.108 | [-23.146, -4.903] | [-27.452, -0.939] | 13.03 | -14.93 |
| 1qb | 221.66 → 220.14 | -40.95 → -3.64 | 1.091 → 0.804 | 79.1 → 79.1 | 288.3 → 322.4 | +1.181 | [-7.199, +10.563] | [-10.974, +14.961] | 12.69 | -0.73 |

### A13 · Relief appearances

Mop-up work dilutes the expected scoring of a full start. **Inconclusive, keep testing.** Starts should outweigh cameos but this also pays replacement starters like Colt McCoy. Lamar Jackson drives much of the gain. Require evidence he still holds the job.

[relief](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 302.66 → 302.60 | -21.48 → -21.36 | 1.028 → 1.028 | 78.8 → 78.8 | 493.2 → 493.1 | +0.185 | [-0.075, +0.535] | [-0.075, +0.573] | 0.44 | +0.14 |
| 1qb | 221.66 → 221.12 | -40.95 → -39.97 | 1.091 → 1.101 | 79.1 → 79.7 | 288.3 → 289.5 | +0.969 | [+0.192, +2.202] | [+0.285, +1.885] | 1.44 | +0.86 |

### A14 · Young RB investment

A team gives a high pick more chances after similar rookie production. **Adopt provisionally.** The selected smooth log-pick tilt raises early picks, improves annual error and helps all three experience bands. It barely hurts late picks. Check the transition out of year three and keep the separate January freeze intact.

[pedigree](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 269.36 → 268.02 | -39.28 → -38.70 | 1.489 → 1.467 | 79.9 → 79.7 | 289.8 → 288.7 | +1.224 | [+0.098, +2.919] | [+0.105, +2.743] | 2.01 | +1.18 |
| 1qb | 264.98 → 263.61 | -30.96 → -30.34 | 1.413 → 1.392 | 79.6 → 79.8 | 277.8 → 276.5 | +0.917 | [+0.188, +1.759] | [-0.156, +2.641] | 1.12 | +0.79 |

### A15 · RB workload retention

Backs who own their backfield are harder to displace. **Inconclusive, keep testing.** A team share is meaningful until competition returns. Held-out errors rise. The rolling check still loses in SF.

[touches](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 236.98 → 238.22 | -25.67 → -23.32 | 1.426 → 1.409 | 79.9 → 79.7 | 249.2 → 254.2 | -1.140 | [-4.062, +1.541] | [-2.899, +0.752] | 4.00 | -0.47 |
| 1qb | 233.92 → 234.43 | -20.60 → -19.68 | 1.368 → 1.367 | 79.8 → 79.9 | 234.1 → 237.0 | -0.379 | [-2.002, +1.053] | [-1.487, +0.703] | 2.18 | -0.18 |

### A16 · Protected development

An injured or blocked rookie has offered less evidence against his draft prior. **Inconclusive, keep testing.** Medical loss and sparse work are imperfect proxies for a blocker ahead of the player. The same rule can protect a lost job. Both errors rise.

[blocked](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 233.54 → 233.55 | -22.82 → -22.63 | 1.342 → 1.342 | 79.8 → 80.0 | 234.6 → 234.9 | -0.090 | [-0.184, +0.001] | [-0.209, +0.022] | 0.13 | -0.07 |
| 1qb | 214.17 → 214.25 | -19.83 → -19.16 | 1.329 → 1.329 | 79.9 → 79.9 | 198.0 → 199.3 | -0.257 | [-0.643, +0.095] | [-0.633, +0.110] | 0.53 | -0.24 |

### A17 · Nonlinear forecast

Role, production and age can reinforce each other differently at the extremes. **Harmful.** Even a tuned partial tree adjustment increases both forecast errors and the fixed SF version loses materially. Much smaller annual updates blunt the damage without improving both forecasts.

[trees](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 190.28 | -10.15 → -5.56 | 1.219 → 1.165 | 79.7 → 79.8 | 190.9 → 199.2 | -3.730 | [-5.130, -2.400] | [-5.138, -2.316] | 1.95 | -3.89 |
| 1qb | 172.04 → 175.92 | -9.86 → -6.22 | 1.244 → 1.278 | 79.9 → 80.0 | 158.8 → 166.5 | -0.569 | [-2.261, +1.059] | [-1.968, +0.740] | 2.37 | -1.08 |

### A18 · Scoring and availability

A healthy player's per-game level may survive missed weeks. **Inconclusive, keep testing.** Separating health from scoring is sensible, but applying a product correction to an existing factorized price worsens errors. Annual shrinkage largely removes the difference.

[rate](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 189.77 | -10.15 → -9.13 | 1.219 → 1.236 | 79.7 → 79.9 | 190.9 → 199.6 | -2.461 | [-4.688, -0.095] | [-4.217, -0.807] | 3.28 | -1.30 |
| 1qb | 172.04 → 172.20 | -9.86 → -9.66 | 1.244 → 1.245 | 79.9 → 80.0 | 158.8 → 160.2 | -0.437 | [-1.872, +1.021] | [-1.069, +0.236] | 2.07 | -0.28 |

### A19 · Components

Earning volume separately from efficiency helps distinguish empty opportunity from skill. **Inconclusive, keep testing.** The components help SF, with 1QB slightly worse on the primary error. The rolling annual check is encouraging, especially for SF. Confirm the latter on a fresh cohort.

[usage](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 180.50 → 180.27 | -9.53 → -8.73 | 1.278 → 1.282 | 79.9 → 80.0 | 181.2 → 184.9 | +0.626 | [-0.198, +1.477] | [+0.015, +1.464] | 1.20 | +0.63 |
| 1qb | 172.25 → 172.27 | -7.55 → -7.11 | 1.254 → 1.255 | 80.1 → 79.8 | 161.8 → 163.2 | +0.212 | [-0.562, +0.837] | [-0.246, +0.679] | 1.00 | +0.23 |

### A20 · Guaranteed investment

Recent guaranteed pay can protect future opportunities. **Inconclusive, keep testing.** A guarantee is a clue about patience. Signing-year dollars are a weak substitute for remaining protection and the two fits disagree. Need dated remaining guarantees.

[contract](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 188.53 | -10.15 → -5.92 | 1.219 → 1.225 | 79.7 → 80.0 | 190.9 → 201.6 | -1.076 | [-2.181, +0.090] | [-1.787, -0.343] | 1.62 | -0.79 |
| 1qb | 172.04 → 172.25 | -9.86 → -8.42 | 1.244 → 1.246 | 79.9 → 80.0 | 158.8 → 162.6 | -0.519 | [-1.262, +0.150] | [-0.904, -0.143] | 1.01 | -0.30 |

### A21 · Snap evidence

Playing regularly can lead box production. **Inconclusive, keep testing.** A blocking snap and a route count equally in this proxy. Neither a direct nor rolling snap update lowers both errors.

[snaps](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 180.50 → 181.80 | -9.53 → -10.53 | 1.278 → 1.294 | 79.9 → 79.8 | 181.2 → 183.7 | -0.327 | [-1.382, +0.693] | [-1.165, +0.519] | 1.48 | -0.12 |
| 1qb | 172.25 → 173.74 | -7.55 → -9.37 | 1.254 → 1.294 | 80.1 → 80.0 | 161.8 → 162.9 | -0.568 | [-1.243, +0.024] | [-1.033, -0.139] | 0.91 | -0.51 |

### A22 · Cheap WR capital

A mid-round receiver may have more chances than his early box suggests. **Inconclusive, keep testing.** Mid-round receivers below the price threshold include healthy reserves. Treating them all as hidden opportunities worsens calls without stable error gains.

[exception](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 100.74 → 101.45 | -2.41 → 14.83 | 1.265 → 1.012 | 77.1 → 78.2 | 134.2 → 155.6 | -2.588 | [-6.131, +0.640] | [-7.490, +3.345] | 4.84 | -2.48 |
| 1qb | 93.69 → 92.92 | -6.89 → 9.19 | 1.509 → 1.207 | 80.6 → 80.6 | 124.2 → 140.5 | -1.525 | [-3.693, +0.253] | [-6.247, +4.270] | 2.82 | -1.10 |

### A23 · QB scoring drift

Passers should be compared with contemporaneous starters. **Harmful.** Annual relative scoring cannot separate league inflation from the starter mix. Both errors rise clearly. The 1QB lifetime correction fails the loss limit.

[scale](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 233.03 → 242.68 | -13.89 → -34.57 | 1.036 → 1.211 | 79.6 → 78.7 | 265.2 → 261.7 | -5.833 | [-14.051, +1.818] | [-18.950, +4.309] | 11.34 | -1.42 |
| 1qb | 170.59 → 179.44 | -24.51 → -37.42 | 1.135 → 1.362 | 79.5 → 80.3 | 155.3 → 176.5 | -9.097 | [-14.743, -3.966] | [-17.592, -2.494] | 7.70 | -5.62 |

### A24 · Crowd information

Market boards may incorporate role and medical news before box scores. **Adopt provisionally.** Run as an external comparison only. A modest pull toward a dated consensus helps even with an older board or unpriced peers retained. Famous injured veterans illustrate why the comparison must stay separate from published prices.

[crowd](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 197.94 → 196.17 | -16.65 → -16.65 | 1.217 → 1.206 | 79.0 → 78.9 | 241.9 → 236.4 | +3.097 | [+1.343, +4.856] | [+1.757, +4.487] | 2.51 | +2.27 |
| 1qb | 177.78 → 176.54 | -13.58 → -13.58 | 1.238 → 1.235 | 79.4 → 79.4 | 200.1 → 202.9 | +3.134 | [+1.924, +4.495] | [+1.875, +4.458] | 1.84 | +2.82 |

### A25 · Team passer

A weak or changing quarterback limits receiving opportunities. **Inconclusive, keep testing.** Current teammates can help forecast next year but change teams long before year five. The lifetime version hurts while the rolling annual version improves both formats. Confirm the shorter-lived rule.

[passer](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 148.72 → 149.80 | -2.44 → 1.29 | 1.154 → 1.098 | 79.7 → 79.8 | 149.6 → 156.8 | -2.325 | [-3.536, -1.058] | [-3.576, -1.071] | 1.77 | -2.30 |
| 1qb | 136.24 → 138.77 | -1.82 → 1.90 | 1.129 → 1.059 | 79.8 → 79.9 | 122.8 → 134.7 | -2.754 | [-4.782, -0.759] | [-4.156, -1.327] | 2.87 | -2.75 |

### A26 · Recency

Earlier seasons buffer a noisy latest season. **Inconclusive, keep testing.** Additional smoothing can preserve a role that disappeared. Both errors rise and a near-zero annual update is much safer.

[history](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 188.88 | -10.15 → -8.32 | 1.219 → 1.233 | 79.7 → 80.0 | 190.9 → 200.1 | -1.647 | [-3.046, -0.463] | [-2.359, -0.945] | 1.85 | -0.89 |
| 1qb | 172.04 → 172.67 | -9.86 → -7.92 | 1.244 → 1.255 | 79.9 → 80.0 | 158.8 → 167.7 | -0.965 | [-1.978, -0.136] | [-1.649, -0.255] | 1.32 | -0.31 |

### A27 · Aging shape

Decline can accelerate at different ages by position. **Harmful.** A second flexible age penalty can confuse surviving older starters with normal careers. It materially hurts fixed decisions and increases error even when re-estimated annually.

[age](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 194.55 | -10.15 → -0.41 | 1.219 → 1.063 | 79.7 → 80.0 | 190.9 → 218.2 | -6.255 | [-7.747, -4.621] | [-8.872, -3.838] | 2.23 | -6.78 |
| 1qb | 172.04 → 176.76 | -9.86 → -2.63 | 1.244 → 1.197 | 79.9 → 79.7 | 158.8 → 175.1 | -4.120 | [-5.752, -2.317] | [-6.798, -1.789] | 2.45 | -4.36 |

### A28 · Former peak

A demonstrated ceiling can survive one down year. **Inconclusive, keep testing.** Peak form is a plausible injury reference but can hide genuine decay. Both errors rise and the annual version largely washes out.

[peak](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 190.09 | -10.15 → -9.63 | 1.219 → 1.230 | 79.7 → 79.8 | 190.9 → 198.2 | -3.271 | [-5.540, -0.980] | [-4.843, -1.786] | 3.26 | -2.39 |
| 1qb | 172.04 → 172.83 | -9.86 → -9.24 | 1.244 → 1.261 | 79.9 → 79.8 | 158.8 → 164.5 | -0.874 | [-2.187, +0.326] | [-1.638, -0.087] | 1.80 | -0.60 |

### A29 · Elite seasons

One dominant starter may matter more than two interchangeable options. **Inconclusive, keep testing.** Both lifetime errors dip, but regular SF annual error rises and SF calls worsen. Prize replays already reward high scores. No clean evidence of extra convexity.

[ceiling](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 188.13 | -10.15 → -9.61 | 1.219 → 1.204 | 79.7 → 79.7 | 190.9 → 190.6 | -0.118 | [-0.412, +0.186] | [-0.362, +0.121] | 0.43 | -0.13 |
| 1qb | 172.04 → 171.72 | -9.86 → -9.45 | 1.244 → 1.230 | 79.9 → 79.9 | 158.8 → 158.4 | +0.159 | [-0.312, +0.560] | [-0.210, +0.458] | 0.62 | +0.10 |

### A30 · Expected fantasy points

Touch locations may predict scoring better than converted touchdowns. **Inconclusive, keep testing.** Expected opportunities should damp lucky touchdown totals. After controlling for price the incremental correction is nearly flat with small adverse point errors.

[xf](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 180.50 → 180.50 | -9.53 → -9.47 | 1.278 → 1.278 | 79.9 → 79.9 | 181.2 → 181.5 | +0.008 | [-0.042, +0.064] | [-0.062, +0.083] | 0.08 | +0.04 |
| 1qb | 172.25 → 172.27 | -7.55 → -7.50 | 1.254 → 1.254 | 80.1 → 80.0 | 161.8 → 162.0 | -0.054 | [-0.192, +0.071] | [-0.127, +0.010] | 0.19 | -0.03 |

### A31 · Complete-season refit

Finished games should replace partial estimates. **Inconclusive, keep testing.** A late-season change of role deserves a refresh. Both dollar gains are strong, but the 1QB slope moves from 1.232 to 1.285 with more underpricing. Recheck a calibrated close on every team before recommending the replacement.

[offseason](late.csv) · [five examples](late-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 169.08 → 166.47 | -11.73 → -12.12 | 1.208 → 1.217 | 79.2 → 79.5 | 182.4 → 173.9 | +4.932 | [+2.694, +6.945] | [+3.282, +6.684] | 3.04 | +3.67 |
| 1qb | 162.53 → 162.23 | -10.65 → -13.15 | 1.232 → 1.285 | 80.0 → 79.9 | 156.9 → 154.6 | +4.012 | [+0.843, +6.315] | [+2.520, +5.504] | 3.91 | +2.94 |

### A32 · Recent form

A sustained run of usage can reveal a changed role. **Inconclusive, keep testing.** Recent form can be a temporary fill-in. Lifetime corrections lose and the annual signal is weak across formats.

[trend](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 188.64 | -10.15 → -9.19 | 1.219 → 1.244 | 79.7 → 79.8 | 190.9 → 198.7 | -0.447 | [-1.838, +0.913] | [-1.380, +0.472] | 1.96 | -0.15 |
| 1qb | 172.04 → 172.17 | -9.86 → -8.44 | 1.244 → 1.257 | 79.9 → 79.8 | 158.8 → 166.8 | -0.677 | [-2.050, +0.611] | [-1.440, +0.049] | 1.90 | -0.53 |

### A33 · Mean reversion

Small samples exaggerate player separation. **Harmful.** Pooling stars with ordinary depth compresses the forecast too far. The small decision gains do not offset clearly worse point error in both formats.

[mean](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 189.35 | -10.15 → -10.15 | 1.219 → 1.257 | 79.7 → 79.7 | 190.9 → 193.0 | +0.309 | [+0.149, +0.468] | [+0.138, +0.490] | 0.23 | +0.18 |
| 1qb | 172.04 → 173.92 | -9.86 → -9.86 | 1.244 → 1.325 | 79.9 → 80.0 | 158.8 → 163.9 | +0.227 | [-0.113, +0.518] | [+0.024, +0.432] | 0.45 | +0.07 |

### A34 · Sophomore growth

Second-year players can learn faster than the all-age trend. **Inconclusive, keep testing.** Players do develop but a universal bump can create value at zero and vanish at the next anniversary. Recent calls are adverse. Look for evidence of a job.

[soph](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 263.64 → 262.22 | -28.56 → -24.30 | 1.298 → 1.259 | 79.4 → 79.0 | 238.2 → 241.8 | +0.683 | [-0.446, +1.911] | [-0.366, +1.756] | 1.68 | +0.43 |
| 1qb | 240.88 → 239.58 | -23.76 → -19.94 | 1.287 → 1.248 | 79.5 → 79.4 | 214.7 → 218.6 | -0.272 | [-0.685, +0.111] | [-1.061, +0.494] | 0.57 | -0.47 |

### A35 · QB availability calibration

Mid-tier passers face unusually asymmetric job risk. **Harmful.** Extra starter-share calibration pushes uncertain jobs too far. Both lifetime errors rise and the fixed 1QB dollar range is entirely below the allowance.

[qgames](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 233.03 → 244.62 | -13.89 → -24.26 | 1.036 → 1.020 | 79.6 → 80.2 | 265.2 → 287.9 | -7.064 | [-14.381, +0.540] | [-21.600, +5.458] | 10.66 | -3.34 |
| 1qb | 170.59 → 179.01 | -24.51 → -31.10 | 1.135 → 1.142 | 79.5 → 79.9 | 155.3 → 175.9 | -6.672 | [-12.199, -1.037] | [-16.011, +0.939] | 7.97 | -4.11 |

### A36 · Market steepness

Depth can break out and replace expensive stars. **Harmful.** Stars lose too much to the bench when the whole curve is flattened. Both errors rise materially despite mostly unchanged ordering.

[flat](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 191.30 | -10.15 → -10.55 | 1.219 → 1.315 | 79.7 → 79.8 | 190.9 → 198.4 | +0.180 | [-0.009, +0.364] | [+0.004, +0.368] | 0.27 | +0.05 |
| 1qb | 172.04 → 174.87 | -9.86 → -9.54 | 1.244 → 1.339 | 79.9 → 79.8 | 158.8 → 165.8 | +0.050 | [-0.204, +0.315] | [-0.106, +0.204] | 0.37 | -0.05 |

### A37 · WR and passer link

Low target earning and uncertain QB availability jointly threaten a receiver. **Inconclusive, keep testing.** Combining receiver and passer context produces a material 1QB loss in the lifetime version. The annual refit avoids this but has no consistent accuracy benefit. Test actual expected passer availability.

[qbprob](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 141.96 → 142.81 | 0.15 → 0.68 | 1.141 → 1.116 | 79.6 → 79.8 | 149.7 → 151.9 | -1.159 | [-2.425, +0.117] | [-2.776, +0.436] | 1.82 | -1.09 |
| 1qb | 139.46 → 144.75 | 1.28 → 3.84 | 1.111 → 1.018 | 79.8 → 79.6 | 130.8 → 141.9 | -3.659 | [-5.548, -2.088] | [-6.564, -0.909] | 2.47 | -3.40 |

### A38 · Borderline QB

A marginal starter can fill a scarce superflex hole. **Harmful.** Extra credit near the bar also benefits fragile jobs. It hurts SF materially even though a second starting spot exists.

[soft](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 302.66 → 310.70 | -21.48 → 51.22 | 1.028 → 0.860 | 78.8 → 79.5 | 493.2 → 596.0 | -17.730 | [-29.249, -6.609] | [-32.051, -3.143] | 16.17 | -17.93 |
| 1qb | 221.66 → 218.66 | -40.95 → -2.54 | 1.091 → 0.929 | 79.1 → 79.3 | 288.3 → 321.5 | +0.270 | [-7.668, +8.691] | [-10.683, +12.209] | 11.69 | -1.31 |

### A39 · Level calibration

Forecast bias can vary by position and horizon. **Harmful.** Relearning position bias on a few old seasons extrapolates it into a different NFL. Both errors and calls deteriorate. Rolling corrections shrink close to zero.

[cal](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 193.98 | -10.15 → -1.96 | 1.219 → 1.090 | 79.7 → 79.9 | 190.9 → 213.3 | -5.549 | [-6.861, -4.366] | [-7.640, -3.562] | 1.78 | -6.00 |
| 1qb | 172.04 → 176.97 | -9.86 → -2.98 | 1.244 → 1.230 | 79.9 → 79.8 | 158.8 → 176.6 | -3.334 | [-5.078, -1.420] | [-5.733, -1.215] | 2.61 | -3.36 |

### A40 · Horizon

Near seasons may predict lifetime earnings better than distant guesses. **Harmful.** An added short-window recalibration overweights early production. Both lifetime errors and decisions deteriorate. A smaller rolling correction limits the loss but still raises errors.

[horizon](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 194.64 | -10.15 → 0.24 | 1.219 → 1.088 | 79.7 → 79.9 | 190.9 → 217.6 | -6.822 | [-8.074, -5.473] | [-8.902, -4.828] | 1.86 | -6.25 |
| 1qb | 172.04 → 176.79 | -9.86 → -2.88 | 1.244 → 1.221 | 79.9 → 80.0 | 158.8 → 172.3 | -3.492 | [-5.476, -1.328] | [-5.865, -1.386] | 2.96 | -3.31 |

### A41 · Tail extension

Long careers may warrant more weight on surviving the fifth year. **Inconclusive, keep testing.** Doubling down on the projected fifth year improves lifetime fit but worsens observed SF annual accuracy. The model close already rewards the same continuation pattern.

[chain](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 187.42 | -10.15 → -7.44 | 1.219 → 1.171 | 79.7 → 79.8 | 190.9 → 192.9 | -0.061 | [-0.470, +0.346] | [-0.348, +0.233] | 0.58 | -0.17 |
| 1qb | 172.04 → 171.77 | -9.86 → -9.34 | 1.244 → 1.232 | 79.9 → 80.0 | 158.8 → 158.7 | +0.009 | [-0.197, +0.164] | [-0.136, +0.149] | 0.26 | -0.02 |

### A42 · Tail strength

Uncertain age effects can distort relative long-run value. **Inconclusive, keep testing.** Tail weighting changes age exposure but SF earned-only dollars are negative and the last three SF years lose $1.43. Avoid steering on residual marks.

[guard](nfl.csv) · [five examples](nfl-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 188.44 → 188.41 | -10.15 → -9.89 | 1.219 → 1.214 | 79.7 → 79.9 | 190.9 → 190.3 | +0.231 | [-0.963, +1.396] | [-0.454, +0.951] | 1.68 | -0.34 |
| 1qb | 172.04 → 171.88 | -9.86 → -9.70 | 1.244 → 1.244 | 79.9 → 79.9 | 158.8 → 159.9 | +0.791 | [+0.198, +1.406] | [+0.164, +1.421] | 0.86 | +0.27 |

### A56 · Vacated touches

An injured starter can open work for another back. **Inconclusive, keep testing.** The next man up can gain carries temporarily. Proportional allocation improves point forecasts but the 1QB downside passes the loss boundary.

[vacated](late.csv) · [five examples](late-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 187.92 → 187.12 | -7.36 → -5.38 | 1.277 → 1.252 | 79.4 → 79.8 | 211.8 → 214.2 | -0.095 | [-0.725, +0.592] | [-0.848, +0.865] | 0.94 | +0.19 |
| 1qb | 177.15 → 176.43 | -5.28 → -3.40 | 1.256 → 1.231 | 79.8 → 79.8 | 195.4 → 198.1 | -0.347 | [-1.072, +0.284] | [-0.972, +0.260] | 0.97 | -0.26 |

### A58 · Started points

Managers absorb below-replacement starts. **Inconclusive, keep testing.** Projected starters do absorb busts. But a fixed alternative misses who was actually displaced and both lifetime errors rise.

[starts](starts.csv) · [five examples](starts-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 165.62 → 166.21 | -12.07 → -15.92 | 1.179 → 1.201 | 79.1 → 79.4 | 172.5 → 167.4 | +0.289 | [-0.175, +0.753] | [-0.111, +0.690] | 0.66 | +0.03 |
| 1qb | 152.55 → 153.13 | -10.89 → -14.65 | 1.217 → 1.243 | 79.9 → 79.9 | 148.8 → 145.1 | +0.682 | [+0.249, +1.114] | [+0.233, +1.176] | 0.62 | +0.34 |

### A59 · Playoff weighting

A point in a playoff elimination can be worth more. **Inconclusive, keep testing.** Playoff scoring matters most to a contender. A single playoff tilt has mixed error effects, although the decisions improve.

[playoff](starts.csv) · [five examples](starts-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 165.62 → 165.65 | -12.07 → -14.04 | 1.179 → 1.190 | 79.1 → 79.3 | 172.5 → 169.6 | +0.449 | [-0.058, +0.956] | [+0.017, +0.892] | 0.72 | +0.12 |
| 1qb | 152.55 → 152.27 | -10.89 → -11.64 | 1.217 → 1.215 | 79.9 → 80.1 | 148.8 → 147.8 | +0.764 | [+0.370, +1.159] | [+0.275, +1.308] | 0.56 | +0.35 |

### A60 · Weekly upside

A bench player can be deployed just for upside. **Inconclusive, keep testing.** Upside is useful when a manager can predict it. A slight lifetime error gain does not solve charging starts that bust. The forecast cannot assume the manager benched every bust.

[floor](starts.csv) · [five examples](starts-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 165.62 → 165.59 | -12.07 → -11.92 | 1.179 → 1.181 | 79.1 → 79.1 | 172.5 → 172.9 | +0.101 | [-0.146, +0.281] | [-0.011, +0.219] | 0.31 | +0.01 |
| 1qb | 152.55 → 152.49 | -10.89 → -10.62 | 1.217 → 1.216 | 79.9 → 80.0 | 148.8 → 148.9 | +0.219 | [+0.146, +0.292] | [-0.019, +0.495] | 0.10 | +0.12 |

### A61 · Direct prize forecast

Realized payout may contain information missed by a linear PAR rate. **Inconclusive, keep testing.** Prizes are the goal, but a marginal replay is a noisy training label. The direct adjustment has opposite error signs.

[cash](starts.csv) · [five examples](starts-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 165.62 → 165.71 | -12.07 → -13.24 | 1.179 → 1.188 | 79.1 → 79.2 | 172.5 → 170.9 | +0.098 | [-0.227, +0.368] | [-0.133, +0.329] | 0.43 | -0.03 |
| 1qb | 152.55 → 152.46 | -10.89 → -11.27 | 1.217 → 1.217 | 79.9 → 79.7 | 148.8 → 148.4 | +0.426 | [+0.208, +0.678] | [+0.079, +0.814] | 0.34 | +0.15 |

### A69 · Market RB capital

A manager overweights the first box scores relative to the team's investment. **Inconclusive, keep testing.** Capital matters more with genuine opportunity. Requiring eight touches or targets per stat game reverses 1QB money. The NFL-only credit is cleaner.

[investment](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 260.24 → 252.91 | -40.70 → -34.49 | 1.506 → 1.386 | 75.0 → 74.5 | 259.1 → 254.2 | +2.695 | [-0.579, +5.968] | [-2.713, +8.852] | 4.68 | +0.93 |
| 1qb | 242.94 → 236.64 | -27.63 → -21.31 | 1.372 → 1.267 | 78.9 → 79.0 | 321.7 → 320.1 | +0.274 | [-1.659, +2.043] | [-4.705, +4.965] | 2.64 | -0.86 |

### A70 · Buying older

Fear of the age cliff discounts productive veterans. **Inconclusive, keep testing.** Fear of age can discount starters but some retire quickly. Both point scores improve but neither format clears the loss allowance.

[older](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 333.59 → 323.72 | -61.41 → -35.86 | 1.181 → 1.087 | 80.1 → 78.4 | 603.7 → 577.7 | +2.888 | [-1.250, +8.122] | [-9.765, +16.852] | 6.69 | +3.63 |
| 1qb | 321.76 → 314.78 | -40.98 → -18.63 | 1.184 → 1.087 | 79.2 → 79.9 | 497.6 → 502.2 | +8.005 | [-6.750, +25.176] | [-5.628, +22.841] | 22.80 | +9.23 |

### A71 · Price disagreement

Crowd prices can lag a changed role. **Inconclusive, keep testing.** Exaggerating the same model signal worsens price accuracy without changing a single matched choice. No incremental decision effect can be identified.

[disagree](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 318.39 → 321.62 | -24.02 → -18.63 | 1.042 → 1.027 | 80.2 → 80.2 | 629.5 → 648.3 | 0.000 · no changed calls | — | — | — | +0.00 |
| 1qb | 351.70 → 354.89 | -47.14 → -44.07 | 1.256 → 1.230 | 80.1 → 79.8 | 607.3 → 619.9 | 0.000 · no changed calls | — | — | — | +0.00 |

### A72 · Offseason reversal

Summer pessimism can overshoot. **Inconclusive, keep testing.** A preseason slide can reverse or reflect real role news. Both point scores improve but the paired dollar evidence allows large losses.

[lag](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 347.30 → 334.15 | -63.92 → -36.77 | 1.296 → 1.200 | 79.4 → 79.7 | 639.2 → 623.1 | +5.164 | [-15.347, +31.530] | [-14.546, +26.751] | 33.48 | +3.58 |
| 1qb | 317.59 → 311.26 | -37.42 → -13.98 | 1.089 → 1.011 | 79.0 → 79.6 | 515.3 → 536.0 | +3.751 | [-11.941, +22.437] | [-10.179, +18.590] | 24.56 | +4.37 |

### A73 · Young WR premium

Managers pay for unrealized upside in early picks. **Inconclusive, keep testing.** Early WR picks carry resale appeal. Marking them down gets some calls right but worsens valuation accuracy. Avoid a blanket youth tax.

[hype](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 319.02 → 329.29 | -25.88 → -53.80 | 1.120 → 1.212 | 77.4 → 76.6 | 658.6 → 687.3 | +4.016 | [-6.523, +12.495] | [-7.875, +17.764] | 13.58 | +1.12 |
| 1qb | 352.07 → 360.50 | -39.96 → -68.62 | 1.064 → 1.168 | 78.5 → 77.0 | 652.3 → 663.5 | +14.134 | [-1.749, +38.150] | [-8.861, +44.336] | 28.50 | +13.40 |

### A74 · Production-age RB

Managers fear a short shelf life before production falls. **Inconclusive, keep testing.** More immediate workloads help both errors, but 1QB decisions lose. Production age does not distinguish committee backs.

[prime](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 385.14 → 368.22 | -126.38 → -103.30 | 1.487 → 1.379 | 78.7 → 80.0 | 714.9 → 649.5 | +7.250 | [+0.807, +14.235] | [-4.326, +20.021] | 9.59 | +7.07 |
| 1qb | 394.86 → 381.42 | -97.35 → -70.92 | 1.247 → 1.166 | 78.9 → 79.3 | 673.3 → 632.1 | -2.134 | [-11.545, +6.612] | [-18.325, +16.864] | 12.97 | +0.37 |

### A75 · Developing TE

Targets can arrive after learning blocking duties. **Inconclusive, keep testing.** Route growth can take years, but only a small set of developing TEs qualifies. The broad markup misses the downside.

[lateTE](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 380.98 → 383.79 | -15.11 → 4.42 | 0.559 → 0.535 | 70.4 → 77.4 | 471.9 → 524.3 | -0.932 | [-5.099, +2.303] | [-5.600, +2.341] | 5.29 | -1.45 |
| 1qb | 291.95 → 288.44 | -62.46 → -43.08 | 0.662 → 0.629 | 82.5 → 79.0 | 431.0 → 419.3 | -12.637 | [-45.175, +11.020] | [-43.683, +11.043] | 40.14 | -9.01 |

### A76 · Aging QB

Teams keep trusting veteran quarterbacks. **Inconclusive, keep testing.** A late-career starter is useful until a team replaces him. The premium raises SF error and loses on SF decisions.

[lateQB](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 156.98 → 161.56 | 24.44 → 42.46 | 0.592 → 0.569 | 80.6 → 83.3 | 453.1 → 449.5 | -7.527 | [-17.798, -0.518] | [-20.122, +3.350] | 12.34 | -7.27 |
| 1qb | 140.90 → 140.67 | 0.90 → 9.08 | 0.432 → 0.452 | 81.3 → 81.3 | 394.8 → 406.0 | -0.675 | [-2.024, +0.000] | [-2.527, +0.000] | 1.45 | -0.58 |

### A77 · Late young WR

Unfashionable low-investment receivers can earn routes. **Inconclusive, keep testing.** Cheap receivers can hit but this changes zero SF calls and just one 1QB call. No useful decision precision.

[cheap](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 411.93 → 411.97 | -66.25 → -61.31 | 5.177 → 4.629 | 60.0 → 60.0 | 164.4 → 175.6 | 0.000 · no changed calls | — | — | — | +0.00 |
| 1qb | 295.90 → 296.26 | -6.68 → -3.16 | 0.669 → 0.595 | 76.4 → 76.4 | 167.2 → 177.4 | -0.221 | [-0.662, +0.000] | [-0.842, +0.000] | 0.47 | -0.22 |

### A78 · Market QB

A second useful passer can be scarce. **Inconclusive, keep testing.** Quarterback scarcity is real. The model already accounts for a second slot and the additional price bump hurts SF decisions. Checking market QB13–24 separately does not resolve it.

[posQB](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 298.72 → 294.32 | -58.09 → -23.47 | 0.788 → 0.725 | 78.9 → 79.5 | 628.5 → 608.3 | -4.018 | [-21.083, +6.574] | [-22.172, +8.897] | 19.76 | -4.12 |
| 1qb | 323.44 → 317.74 | -103.93 → -88.16 | 0.918 → 0.863 | 76.8 → 78.6 | 511.1 → 497.1 | +9.144 | [+1.823, +17.147] | [-2.622, +21.901] | 10.95 | +7.45 |

### A79 · Market RB

A workload now can beat projected longevity. **Inconclusive, keep testing.** Carry volume matters and point forecasts improve. The broad 1QB purchase interval still permits material harm.

[posRB](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 397.93 → 380.53 | -125.20 → -102.03 | 1.499 → 1.399 | 78.4 → 78.8 | 734.4 → 687.2 | +5.139 | [-0.111, +10.389] | [-7.384, +18.061] | 7.50 | +4.25 |
| 1qb | 387.15 → 373.96 | -94.71 → -70.33 | 1.286 → 1.206 | 79.8 → 80.0 | 660.0 → 627.3 | +4.451 | [-1.710, +11.258] | [-7.036, +18.316] | 9.26 | +3.46 |

### A80 · Market WR

Managers hoard long-lived receivers. **Inconclusive, keep testing.** A receiver discount can improve choices against alternative assets while worsening the receiver's own price in both formats. Preserve the distinction between a comparison and a repricing.

[posWR](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 283.80 → 292.12 | -15.73 → -41.45 | 1.134 → 1.255 | 77.2 → 76.1 | 529.2 → 545.1 | +11.359 | [+4.294, +19.040] | [+1.152, +22.392] | 10.53 | +6.70 |
| 1qb | 278.06 → 285.97 | -17.07 → -42.18 | 1.174 → 1.323 | 78.0 → 78.7 | 452.8 → 463.5 | +10.084 | [+5.272, +15.453] | [+1.590, +18.649] | 7.27 | +7.55 |

### A81 · Market TE

Managers extrapolate elite scarcity to ordinary starters. **Inconclusive, keep testing.** Catch bonuses justify some premium but targets are concentrated. Both errors improve and both dollar intervals include material losses.

[posTE](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 350.65 → 346.17 | -80.62 → -65.29 | 0.798 → 0.767 | 78.5 → 78.4 | 579.4 → 577.2 | +3.465 | [-7.711, +10.554] | [-7.752, +13.588] | 13.05 | +0.85 |
| 1qb | 289.15 → 280.00 | -86.76 → -71.12 | 1.165 → 1.094 | 79.7 → 77.7 | 493.7 → 472.0 | +1.868 | [-2.129, +7.618] | [-6.345, +8.887] | 6.96 | +2.04 |

### A82 · Receiver depth

Replaceable weekly targets limit line-up gains. **Inconclusive, keep testing.** Fading replaceable depth helps these comparisons. The anchor errors worsen. Check the RB alternative before cutting the WR.

[depthWR](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 237.50 → 238.56 | 7.63 → -7.32 | 0.935 → 0.997 | 76.5 → 75.4 | 422.0 → 415.1 | +8.348 | [+5.578, +11.041] | [+1.285, +16.672] | 3.90 | +5.74 |
| 1qb | 224.80 → 226.55 | 2.81 → -13.50 | 1.016 → 1.121 | 76.4 → 77.2 | 317.2 → 303.5 | +6.898 | [+3.811, +9.570] | [+1.212, +12.916] | 4.11 | +5.94 |

### A83 · RB over WR

Scarcity of high-volume carries can justify shorter runway. **Inconclusive, keep testing.** A workload can beat projected WR longevity. Only 26 and 38 calls change. The tighter matches and the player intervals allow meaningful losses. Treat as a lead on offers.

[swap](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 381.36 → 363.89 | -130.16 → -108.27 | 1.536 → 1.437 | 78.7 → 78.4 | 702.3 → 643.5 | +13.577 | [+3.540, +23.614] | [-6.984, +36.694] | 14.34 | +9.96 |
| 1qb | 399.02 → 384.17 | -108.59 → -83.12 | 1.313 → 1.231 | 79.2 → 80.1 | 679.4 → 646.5 | +10.212 | [+1.140, +18.714] | [-2.618, +24.763] | 12.55 | +7.15 |

### A84 · Recent price and scoring reversal

Recent scoring may move price faster than sustainable output. **Inconclusive, keep testing.** A 28-day price reversal barely helps calls. Reversing actual recent scoring or requiring both signals hurts. A price move alone cannot identify an overreaction.

[momentum](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 201.83 → 201.85 | -17.37 → -17.42 | 1.218 → 1.220 | 79.2 → 79.3 | 252.1 → 252.7 | +0.121 | [-0.427, +0.656] | [-0.401, +0.671] | 0.77 | +0.28 |
| 1qb | 181.26 → 181.29 | -14.19 → -14.22 | 1.239 → 1.242 | 79.4 → 79.5 | 208.1 → 207.9 | +0.355 | [-0.504, +1.320] | [-0.261, +1.050] | 1.30 | +0.31 |

### A85 · Injury discount

Short-term IR fear can depress trade price. **Harmful.** An injury can cost the job itself. Buying every medically tagged discount fails in SF. Requiring missed time and a prior workload weakens that result without improving accuracy.

[injbuy](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 120.52 → 122.41 | 10.54 → 13.64 | 0.718 → 0.681 | 72.9 → 72.8 | 122.7 → 128.4 | -2.712 | [-3.816, -1.778] | [-5.018, -0.686] | 1.46 | -2.13 |
| 1qb | 104.37 → 105.54 | 6.38 → 8.77 | 0.716 → 0.685 | 74.6 → 74.8 | 97.7 → 103.4 | -1.306 | [-2.010, -0.289] | [-2.652, -0.043] | 1.23 | -1.17 |

### A86 · Post-hype sophomore

Slow starters lose attention before their second season. **Inconclusive, keep testing.** After a quiet rookie year the market may have learned something. Extra sophomore credit despite that discount loses in both formats.

[hype2](markets.csv) · [five examples](markets-examples.csv)

| Format | RMSE | Bias | Slope | Coverage % | Width | Δ dollars | Block 95% | Player 95% | MDE | Earned Δ |
|---|---|---|---|---|---|---:|---|---|---:|---:|
| sf | 156.67 → 156.89 | -3.61 → 0.14 | 1.455 → 1.404 | 77.6 → 77.1 | 150.0 → 155.8 | -1.704 | [-2.459, -0.534] | [-3.014, -0.452] | 1.37 | -1.12 |
| 1qb | 147.69 → 147.56 | -9.76 → -7.01 | 1.308 → 1.282 | 75.4 → 76.0 | 132.8 → 136.4 | -0.286 | [-1.550, +0.994] | [-1.596, +1.174] | 1.82 | -0.28 |
