# Young quarterbacks at Week 14 · December 20, 2026

**Later owner decision.** [Provisional starter-only update and every guard](PROVISIONAL.md). The text below records the original frozen selection. Colin subsequently requested a post-hoc review of B. The staged version protects medically unavailable QBs and requires a separate January read.

**Keep live pricing. Carry the frozen starter-only forecast into the next test.** Recent starts carry useful information about a young QB's opportunity. Keeping much of his draft price whenever he has barely played also protects players who have been passed over for years. That hurt the order of the 1QB board. The [plan](PLAN.md) was committed at b03bd40 and [early selection](SELECTION.md) at 090b0a0. Only the combination could qualify. Switching to the starter-only runner-up after seeing these classes would give it an unfair advantage.

## Money from changed decisions

87 quarterbacks from seven entry classes, 2016–22, with 250 snapshots in NFL years one through three. Prices concern the next full season onward. Compare the same plausible counterparts in each format, including young QBs repriced on both sides. The 73,947 SF and 86,299 1QB directed comparisons are hypothetical offers. Many share the same anchor. Give equal weight to classes, then players, then each player's checkpoints, then offers. A dollar here is a marginal expected prize dollar at Colin's payouts. A negative realization can happen in a noisy replay.

| Change from live | SF dollars | 95% class | 95% player | 1QB dollars | 95% class | 95% player |
|---|---:|---|---|---:|---|---|
| A · change draft weight | −1.88 | −5.11 to 2.54 | −5.12 to 1.80 | +0.33 | −2.32 to 4.28 | −1.73 to 3.00 |
| B · forecast games from starter evidence | +6.38 | 0.65 to 12.97 | 0.07 to 12.48 | +0.34 | −2.15 to 2.68 | −2.62 to 3.26 |
| A+B · selected early | +5.87 | 0.11 to 12.22 | −0.38 to 11.81 | +0.70 | −1.97 to 3.24 | −2.12 to 3.53 |

[Full paired results](checks.csv) include both intervals for every estimable change. The deciding interval resamples whole classes. The second resamples players within class and round band, so a singleton cell cannot vary. Both use 10,000 draws and keep a player's dates together. Seven reused classes limit confidence. Team context, seasons and opponents overlap. See the [ledger](../HOLDOUTS.md).

- A+B changes 7,937 / 8,391 calls, gains in four of seven classes in both leagues, loses in 2016, 2021 and 2022. Removing any one class leaves +3.58 to +7.44 SF and −0.04 to +1.64 1QB. Removing each held QB in turn on **both** sides, including his pick outcome, leaves +4.20 to +7.13 / −0.44 to +1.62. The lows omit Mahomes / Burrow. [Class results and anchor-only deletions](influence.csv).
- Discount each completed season after the snapshot through 2025 at 8%, first season in full. The same closed 2025 model price for 2026 onward supplies every arm's residual, discounted for the intervening paid seasons. Average outcome $131 paid + $45 residual SF, $86 + $28 1QB. Dropping the residual leaves +$4.71 / +$0.39 of decision gain. The incumbent supplies the terminal mark, so recent players have limited independent evidence.
- A+B on the independent payout redraw +$5.90 / +$0.69, veteran counterparts only +$7.83 / +$0.86, young counterparts +$7.90 / +$1.08, draft slots +$7.86 / +$8.17. Same short window as the RB check +$1.07 / +$0.60. Five complete years on bases 2016–20 +$12.26 / +$8.16. No adverse whole-class interval on these decisions.
- Lifetime first two years through class 2023 +$7.12 / +$0.32. Third alone +$0.05 / +$0.45. Newest 2023–24 entries +$0.08 / +$1.38 but RMSE worsens $162.84 → $168.21 / $100.93 → $104.47. Daniels, Richardson and McCarthy are three expensive early endorsements against a short return history. Only two classes. Both player ranges on the RMSE change include zero.

## Pricing guards

| Lifetime forecast | SF live | A | B | A+B | 1QB live | A | B | A+B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dollar RMSE | 312.64 | 308.36 | 311.43 | 308.65 | 235.43 | 233.47 | 235.69 | 234.37 |
| Signed error | −62.5 | −54.7 | −59.8 | −54.9 | −54.9 | −50.7 | −54.2 | −51.5 |
| Round 1, 24 QBs | −168 | −164 | −159 | −156 | −138 | −136 | −136 | −134 |
| Top ten picks, 16 | −244 | −238 | −226 | −222 | −184 | −181 | −179 | −177 |
| Other firsts, 8 | −130 | −125 | −137 | −133 | −134 | −131 | −138 | −136 |
| Rounds 2–3, 16 | −87 | −67 | −87 | −74 | −97 | −87 | −96 | −89 |
| Later or undrafted, 47 | −8 | −4 | −10 | −8 | −10 | −8 | −11 | −9 |
| Outcome on price slope | 1.29 | 1.30 | 1.35 | 1.36 | 1.38 | 1.38 | 1.43 | 1.44 |
| Within-class rank correlation | .658 | .613 | .649 | .626 | .704 | .620 | .710 | .654 |

Negative means too low. Compute each subgroup within its available classes before averaging. Large successes drive the first-round averages. They are poor flat bonuses to an individual price. A+B gets average bias closer, but high and low quotes are still too close together. Slope distance from one worsens by .073 / .057 with class intervals crossing zero. RMSE change −$3.98 [−9.96, +1.02] / −$1.06 [−3.43, +1.02]. [Supplemental coverage](sensitivity.csv) using early 80th percentiles of absolute dollar error divided by the square root of one plus price in points gives 81.3% → 79.3% / 81.6% → 79.3%.

**The binding guard is rank.** A+B changes 1QB Spearman by −.050 [−.100, −.008] across classes, [−.105, +.013] across players. Six classes went down. The biggest drops came in 2021 and 2022. In year three Mond rises $7 → $49 and Trask $7 → $27 with zero later value, both passing Mills ($15, returned $22). Ridder and Corral both pass Purdy after year one. This matters even away from the low end. On live anchors worth at least $37, 1QB decisions lose $10.06 [−19.83, −0.22]. The SF estimate is +$12.97 [−0.03, +26.75]. Treat these subgroup patterns as descriptive.

## Why the curves fall

In the December 18 Desk export all 28 priced under-27 QBs in SF and 21 in 1QB have a lower fifth season, even undoing the annual discount. The age term in the NFL fits can only lower estimates. The horizon term also captures the risk of losing the job. Holding Mendoza at his first forecast age moves his fifth-year games from 3.36 to just 3.72. Most of his fall survives that check. His estimated chance to play at all falls from 88% to 42% and games if active from 10.0 to 8.0. No separate rise for a successful developmental path is guaranteed.

- [Broader historical check](under27.csv). Among 28 QBs under 27 at approximately December 1 with at least three starts in their last four team games, 60 snapshots on 2016–20 bases, mean starts declined from 10.3 to 8.5 between years one and five. Zero-start seasons rose from 9 to 19. SF payout before discount fell $99 → $81 and 1QB $66 → $58. Yet 23 of the 60 paid more in SF in year five and 24 in 1QB. The 32 with at least eight starts in year five earned $133 → $148 SF and $90 → $108 1QB. Conditioning on survival is hindsight. Both job losses and development are real.
- [Matched confirmation subset](trajectory.csv). The 39 recent starter snapshots with both outcomes in our three-year entry window averaged 12.05 → 11.23 actual statistical games. Live expected 11.56 → 8.66, B expected 11.92 → 9.24. These are simple means to compare the same players at both ends. Recent starters across the full primary lost $7.24 / $11.51 per A+B decision. Four low-game takeovers gained $84.68 / $9.05. Goff and Tagovailoa account for most of that small group.
- [Games by horizon](jobs.csv). With primary weighting on all available checkpoints, first-round year-five game RMSE fell 6.97 → 6.25 and year-one rose 3.82 → 3.88. For recent starters the experimental opener head predicted 81% versus 69% actual. Draft capital buys patience but current starts may overstate security. Statistical games include cameos. We use schedule QB designations for starts and keep departures at zero. These data cannot separate all injuries from benchings.

## What Colin would see

[Illustrations](now.csv) use the Week 14 snapshot only. Dollars below round each discounted season in value points as the Desk does, then convert at $37. Research scores use unrounded dollars. Columns are SF / 1QB.

| QB | Live | A | B | A+B | Football read |
|---|---:|---:|---:|---:|---|
| Fernando Mendoza | 112 / 63 | 98 / 55 | 145 / 81 | 144 / 79 | Four straight starts give the team time to develop him. The market asks for more than a longer leash alone can justify. |
| Cam Ward | 258 / 139 | 258 / 139 | 284 / 152 | 285 / 152 | 13 starts and first-pick investment make the longer runway plausible. |
| Jaxson Dart | 145 / 89 | 141 / 85 | 99 / 63 | 98 / 61 | On reserve after two starts. The model reads lost starts as career risk. Check medical and team news before selling. |
| Shedeur Sanders | 38 / 24 | 38 / 25 | 47 / 30 | 47 / 30 | Two of the last four starts raise the price a little. The opener estimate is still just 30%. |
| J.J. McCarthy | 72 / 41 | 68 / 39 | 84 / 48 | 83 / 47 | Four recent starts in New York. Dart's return could change that opportunity. |
| Drake Maye | 437 / 264 | 437 / 263 | 425 / 258 | 425 / 258 | Fibula absence in the injury reports, Weeks 12–14. Little reason to infer a lost job. |
| Caleb Williams | 395 / 233 | 395 / 233 | 400 / 235 | 401 / 236 | Ten starts, including the last four. Most of the role was already priced. |
| Bo Nix | 273 / 168 | 275 / 169 | 296 / 180 | 298 / 181 | 13 starts. B projects nearly one extra game in year five. |
| Ty Simpson | 29 / 19 | 157 / 96 | 53 / 33 | 126 / 77 | No appearances. Keeping 54% draft weight treats waiting behind a starter and failing to win a job alike. |

**Mendoza.** The Week 5 cameo and four starts amount to 3.94 full snap equivalents. His SF price increases almost entirely from games, 8.79 → 11.15 next year and 3.36 → 5.49 in year five. The combined prior weight actually goes from 8.13% to 7.05%. The direct model leaves the NFL efficiency estimate alone. He averaged 14.78 fantasy points in those starts with 22 sacks. Even excluding the cameo that is below 15.31 SF and 17.64 1QB. The separate opener estimate of 86% is a diagnostic. It is not another multiplier. [Annual SF state](state.csv) shows the distinction. A manager can reasonably pay for a first pick's ceiling, scarcity and resale. Treat his current price as sensitive to job assumptions, with no instruction to buy at the December KTC quote of 6,091 / 4,750 market points.

**Past decisions.** At their first Week 14, SF live → A+B and estimated lifetime return in dollars [on the same basis](later.csv) were Lawrence 187 → 241 against 660, Fields 115 → 171 against 514, Wilson 126 → 180 against −17, Pickett 95 → 115 against roughly zero, Purdy 27 → 37 against 808, Stroud 614 → 602 against 199. Stroud's return includes $204 of remaining model value. Purdy only had one start. After another season the model actually cuts him $348 → $289 against $763. Job history and pedigree still lag exceptional late picks.

**Examples of changed SF calls.** The 2018 switch from Tannehill ($89) to Jackson ($75 → $103) captured $1,705 versus $307. Preferring Wilson ($126 → $180) to Goff ($150) in 2021 gave up about $872. Cutting Hurts ($310 → $190) below Brady ($251) that year gave up about $950. A manager hungry for a short-term starter could make the last deal while underestimating rushing upside. These illustrative book matches establish no actual market acceptance. The rookie draft or a new starter announcement may be much better trading evidence than an injury-filled December.

## Audit and reproduction

- MaxPF baseline 504f7fc. Read-only prospect code 26e32b7 and its paired MaxPF pricing engine checked for equality. Use the [broad book inputs](../absence/METHOD.md) including private retention_data, broad_data and broad_picks caches. Calendar-dated annual priors are inputs. The method and fitted live blend were developed retrospectively. This is a paired test against that fixed method.
- The [role model](roles.py) rebuilds the job predictors from schedules, volume, production, draft slot and recency. It omits contract assumptions and team context beyond observed starts. It extends the question in [qbstart.py](../ktc/qbstart.py) to each future horizon. Every date uses earlier outcomes only. The explicit opener mixture won $1.99 pooled in development against $2.55 from forecasting games directly. The selected B uses direct games. Official offensive shares when linked cover 2,363 of 2,365 accumulated QB statistical appearances across the 250 checkpoints. Before 2013 or without a match, use starts or dropbacks divided by 30, capped at one. Starter status follows the last team on which the QB recorded stats. A subsequent trade with no appearances can therefore be missed.
- [Accounting](coverage.csv). Independently sum all payments and compare to the book. No missing active anchor payments. All 49 unquoted primary QBs had fewer than four stat games in 2025. The earlier 2015 selection mark lacked one active anchor with four or more games. Some players changed listed position. Two early B.J. Daniels rows, one later Logan Thomas counterparty and current Tommy Mellott have no QB role row and stay fixed. The other 319 confirmation-period young QB rows, including peers, match the live formula within one millionth of a value point. All 18 current displayed quotes match the hub. Excluding all peers with an active season missing from payout records moves A+B by under one cent per decision in either format.
- Checkouts need the same private inputs. Set P to the companion prospect source, WORK to its work data, RAW to the nflverse cache, E to the paired broad book, OLD to early replays, REDRAW to the independent simulations, T to the dated trade boards and Y to private scratch outside Git. DESK optionally points to the December 18 hub ktc-redux folder. Use one BLAS thread, nice -n 10 and no bytecode. For development run roles.py early, prepare.py early and select_qb.py in a disposable copy. Check the freeze before any later run. For confirmation run roles.py later, prepare.py later, score.py later. Separately run roles.py now and score.py now for the current illustration. Run audit.py and sensitivity.py for post-selection checks. Run python verify.py from saved tables alone to check the decision totals, aggregation and guard verdict.
- Next read after the January scoring lock. Freeze B alone with the same direct fit before reading 2026 outcomes, log 2024 year three and 2025 year two, and retain the original combined arm as a reference. Do not pool a new read with these classes and call it fresh. Before a future redesign, distinguish medical absence from healthy loss of a role and test the risk of cutting productive mobile QBs.
