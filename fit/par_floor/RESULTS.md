# Does a bad start cost anything? • December 21, 2026

**Keep the current prices.** A manager eats the bust. In the replays, among starts projected at or above the bar, 38.6% SF and 40.7% 1QB actually missed it. Those misses averaged 3.94 and 3.98 points below the bar. The decision is whether to pay less for a volatile player *before* seeing the games. The matched comparisons and prospective test give no reason to do that across the board.

## What the floor covers

At a bar of 10, scores of 20 and 4 earn 4 PAR in [one_method](../ktc/one_method.py). The second start costs six. Flooring each week would give 10. Scores of 14 and 4 earn zero for the season even though the raw margin is −2. In the live inputs a negative fantasy score itself is clipped to zero. That is a separate, much lower floor. The third regression fits a season PPG indicator with game weights. Multiplying by conditional positive margin and expected games forecasts the positive part of a **season total**. An uncertain player can have a positive forecast even if his mean PPG would be below the bar.

That approximation can miss real harm. In 2024 C.J. Stroud averaged 13 starts in the SF insertion trials and −22.5 points against the fixed bar. He added 4.5 points against the actual alternatives, but cost $29 in expected payouts given the timing. His season PAR was zero. The payout can be negative even when lineup points rise. Of the 42 SF and 34 1QB below-bar seasons with eight games and a prior Week 14 first-year quote of at least $74, 36% and 50% lost money. As a group they still added $11 and $16. The bar is an economic average. The backup actually displaced may be much worse. [Loss accounting](losses.csv) includes starts at all projected levels.

## A • Explaining a finished season

Reproduced all 6,318 incremental cash labels per format from 2015–25 to less than a cent. The [instrument](starts.cpp) calls the replay's own start selector on the recipient's weekly roster with the player inserted, retaining tie order, original ownership and the exclusive waiver allocations. Zero-point starts count. Actual scores enter after selection. The separate marginal measure subtracts that roster's lineup without him, including a donor replacement if applicable. Same 150 allocations and 40 schedules per allocation, SF TE 1.00, $3,700/$1,250/$500 plus $40 per regular-season high. Dated projections include modeled pregame estimates in earlier years. A projected start is a simulation of a manager's decision.

Each measurement has a slope through zero. Allowing position slopes to differ with shrinkage was chosen separately by target on rolling 2018–20 outcomes. The incumbent uses the original single-rate specification trained through 2020. Test on 2,971 player-seasons in 2021–25 per league. The title columns are RMSE in percentage points of incremental title probability. Dollar columns are incremental season payout RMSE. Lower is better. The last column evaluates the same estimates on 1,200 independent roster draws.

| Measurement | SF $ | 1QB $ | SF title | 1QB title | Redraw $ SF / 1QB |
|---|---:|---:|---:|---:|---:|
| Live season floor | 34.98 | 34.45 | .976 | .961 | 33.03 / 31.68 |
| Floor each week | 40.95 | 40.50 | 1.064 | 1.042 | 38.86 / 38.64 |
| Count all games signed | 77.63 | 76.52 | 1.642 | 1.606 | 75.12 / 75.89 |
| Signed when started | 39.83 | 39.79 | 1.038 | 1.028 | 38.10 / 37.31 |
| Points over actual alternative | 34.16 | 33.47 | .969 | .961 | 32.94 / 31.29 |
| Starts, separate playoff rate | 31.36 | 31.41 | .756 | .754 | 28.83 / 28.71 |
| Actual alternative, separate playoff rate | 22.75 | 22.58 | .638 | .644 | 20.45 / 19.92 |
| Season floor plus both split measures | 20.12 | 20.63 | .607 | .613 | 17.26 / 17.03 |

The combined measure also improves the 1,236 observations from incoming classes 2021–25, $28.83 → $19.06 SF and $25.72 → $16.83 1QB. Signed all-games PAR charges for 11 quiet weeks on the bench as readily as 11 starts. Retaining genuinely negative weekly fantasy scores in that specification still gives $79.83 / $78.34 with a common rate. [All rates' scores, bias, calibration and ranges](measurement.csv).

**Timing explains the large retrospective gain.** In the pooled early fit, a marginal regular-season lineup point corresponds to $1.36 / $1.75, a playoff point to $6.26 / $7.16. The latter is useful only if the team gets that far. In 2023 Amari Cooper and DK Metcalf both averaged 12.73 points in 15 games. Cooper's weekly SD was 10.95 vs 6.63. Their season-floor estimates were $153 each SF. Cooper added 47 playoff lineup points vs 14 and earned $413 vs $168 in simulation. In the reverse direction, Dyami Brown's 2022 spikes earned 14.4 weekly-floored PAR in SF but he averaged just 0.4 starts and lost $3. A manager can remember either kind of highlight. Betting that another spike lands in a semifinal is a different question.

### Matched volatility

Within the same position and season pair without replacement, nearest first on absolute PPG difference plus half the absolute games difference. Require eight games, within one PPG, within two games, SD difference at least two. Positive means the more volatile player's estimate was **too high relative to his peer**, after subtracting the actual payout difference. The remaining mean PPG difference favors the volatile player by .15 / .16. Use estimates for both sides. Whole-year 95% ranges below.

| Comparison | SF | 1QB |
|---|---:|---:|
| Season-floor error difference, 321 / 312 pairs | −$4.82 [−13.04,+0.53] | −$5.92 [−11.54,+0.18] |
| Weekly-floor error difference | +$18.98 [+10.80,+24.13] | +$19.32 [+14.47,+25.07] |
| Season floor on redraw | −$3.86 [−10.79,+1.96] | −$4.43 [−11.36,+0.39] |
| Week 14 forecast vs lifetime money, 206 / 200 pairs | −$16.33 [−43.47,+10.81] | −$12.57 [−42.78,+17.63] |

The last row uses only dispersion known by that Week 14. [Position detail](volatility.csv). The concern is real for a weekly floor. We found no consistent excess price for volatility in the actual model.

### Can we trade on it?

Use the prior [SF QB book](../sf_qb/PLAN.md) with the provisional jobs and TE corrections, dated prospect weights and frozen residual. Condition on the live NFL forecast. Keep availability, the prospect leg and the career factor fixed. Learn the difference between rate-converted targets and the incumbent from earlier seasons. Alternatively fit the target directly with the incumbent as offset. Test a broad ridge basis and a narrower volatility basis with position deviations. The latter adjusts observed SD for mean production, shrinks by games, and interacts it with level, annual projection and horizon. The general basis also sees lagged projected start frequency. No actual future weekly scores, playoff performance, availability or lineup decisions enter the forecast. Rate penalties are tuned inside the earlier calendar. [Primary selection](tuning.csv) and [direct comparison](direct-tuning.csv) score annual errors on 2018–19 origins with seasons complete through 2020. This leaves limited development support for the longer horizons. The lifetime test, including later horizons, is the decision.

The early winner was projected starts with the narrow basis and full step. It cut development MSE by 0.23%. Freeze correction coefficients at the 2020 close, then apply to 2021–24 Week 14 forecasts for 2,263 NFL player observations per format. Compare with all eligible players and fixed picks in the same book. Realized money is discounted 8% annually through 2025 plus the frozen end-2025 residual discounted to the same date. Recent bases depend heavily on this residual. A second comparison strips it out.

| Paired comparison | SF | 1QB |
|---|---:|---:|
| Lifetime close decisions | −$1.14 [−2.53,+0.72] | −$2.70 [−4.17,−0.38] |
| Entering classes 2021–24, 824 observations | −$1.22 [−2.89,+0.03] | −$2.28 [−3.57,−0.86] |
| Earned money alone | −$0.49 | −$1.45 |
| New draws with residual | −$1.12 | −$2.64 |
| Lifetime RMSE | $165.62 → $166.28 | $152.55 → $154.11 |
| Lifetime bias, estimate minus outcome | −$12.07 → −$15.64 | −$10.89 → −$15.00 |
| Realized on predicted slope | 1.179 → 1.172 | 1.217 → 1.215 |

No single NFL player's removal from both sides reverses the decision (−$1.24 to −$0.91 / −$2.94 to −$2.22). The early direct-regression winner, the combined target, gains $0.45 [−0.06,+0.96] / $0.76 [+0.37,+1.16]. Its RMSE changes by +$0.04 [−0.17,+0.18] / −$0.28 [−0.37,−0.14]. But absolute bias worsens by $1.97 [1.93,2.02] / $0.75 [0.73,0.78] and SF calibration gets worse. The smaller combined correction is an exploratory 1QB lead (+$0.40 [+0.21,+0.62]). SF gets +$0.02 with worse absolute bias and slope. It lost in development. No late substitution. Revisit both on an untouched block.

**Correction after PR #52 review.** For origins 2022–24 the original fit admitted outcomes through the preceding year despite stopping replay labels at 2020. This penalized the standalone regression for imaginary losses and diluted the paired correction. Both paths now restrict training to covered seasons before weighting repeated observations. Only a missing player in a covered year receives zero. The selected rule's gains changed from −$0.83 / −$2.18 to −$1.14 / −$2.70 and its RMSE from $166.11 / $153.81 to $166.28 / $154.11. Standalone combined gains changed from +$0.52 / +$0.57 to +$0.45 / +$0.76. Withdraw the earlier finding that standalone RMSE deteriorated in both leagues. The bias guard still fails. Fresh replays reproduced all player-season inputs. Development choices, 2021 quotes, current examples and all career tests reproduced unchanged.

[Trades](decisions.csv) · [annual consistency](by-base.csv) · [forecast guards](forecast.csv).

## B • Career safeguards

[Original selection](../longrun/selection.csv) chose 75% of the **change** toward the career-relative quote. Relative MSE .99409 vs .99453 at 100% and .99486 at 50%. A 5% limit beat 3% on an earlier [smoothed ratio table](../longrun/PLAN.md). The same limit was carried over after 52 SF and 39 1QB low-price birthday cliffs. It limits just the multiplier's one-year age effect with everything else held fixed. There is no 5% limit on a player's actual decline after losing a job. The earlier check did not establish 5% as a precise optimum.

Let B be five discounted seasons, T the adjacent-transition tail scaled to the early population's observed excess E. Before age smoothing the quote is B + weight × ((B + T) / (1 + E) − B). Before the age guard, a $100 five-year estimate with an average tail remains $100. To compare implied years 6–10 to actual discounted seasons, reverse normalization once, **quote × (1 + E) − B**. That includes the share shrunk toward an average tail. The quote change on the page alone is not the tail payout. Also score the relative quote and the absolute restored total separately.

Recreated the archived 75/5 quotes to numerical tolerance. Same dated transitions and fifth-season states as [the original study](../longrun/README.md), player excluded from the realized anchor. Development through 2012 veteran bases and 2011 draft classes. Confirmation has ten observable seasons, including zeros after exit, for 1,692 veteran rows (2013–15 bases) and 366 rookies (2012–16). No 2026 outcome. 2015 onward uses the pooled independent replay labels, with earlier archive simulations for older seasons. This isolates the career settings. These historical panels predate the latest NFL evidence and young-QB adjustments. The primary class split allows overlapping long labels and other classes in the prospect fit. It is a method comparison on reused cohorts. The calendar sensitivity also restricts observed excess to completed histories known before each base.

| Setting | Tail RMSE SF / 1QB | Ten-year quote RMSE SF / 1QB | Change per close decision SF / 1QB |
|---|---:|---:|---:|
| 50%, 5% cap | $107.62 / $92.07 | $268.05 / $243.50 | +$0.80 / −$0.73 |
| **75%, 5% cap** | **$107.35 / $92.02** | **$267.82 / $243.49** | reference |
| 100%, 5% cap | $107.33 / $92.14 | $267.62 / $243.50 | −$0.99 / +$0.07 |
| Early choice 75%, 10% cap | $107.35 / $92.03 | $267.81 / $243.50 | +$0.14 / −$0.05 |

The looser cap missed the two-format sign rule. Its trade ranges were [−$0.005,+$0.377] / [−$0.170,+$0.021]. Tail RMSE changed −$0.004 [−0.018,+0.004] / +$0.009 [−0.004,+0.038]. Restored ten-year RMSE was $276.07 → $276.07 / $251.53 → $251.54. With calendar-restricted excess the trade changes shrink to +$0.009 / +$0.011. In that check the incumbent tail beats zero ($84.18 → $79.34 / $73.54 → $70.16) and the unscaled chain ($80.75 / $71.37). These calendar numbers weight individual observations equally. The primary estimates weight starts equally, so the two sparse rookie-only years get substantial weight.

[All 12 settings by age and position](tail-cells.csv) · [development grid](tail-selection.csv) · [paired checks](tail-checks.csv) · [trades](tail-trades.csv) · [calendar sensitivity](calendar.csv). c0 removes the decline cap while preserving monotonicity. Only three aligned starts and five complete classes limit precision.

* Moving 5% to 10% changes veteran tail RMSE by less than a cent in every position and in each age band. At 75/5 veteran RMSE is $93 / $89 under 25, $55 / $42 at 25–29 and $31 / $19 at 30+. Rookie QB and WR error edges down, RB up, TE unchanged to the cent.
* **RB exception.** Implied RB tail bias is +$8 / +$7 in veterans and +$21 / +$21 in rookies. Full weight helps veteran RBs and hurts rookies. We froze a [post-hoc correction](rb-early.csv) from earlier starts, shrinking the observed-to-expected ratio with 100 typical RB forecasts. It retains about 68% / 65% of the calibrated RB chain. Veteran RB tail RMSE improves $29.54 → $26.23 / $28.01 → $24.58. Rookie RB tail RMSE improves $114.84 → $107.96 / $120.55 → $112.85. But the [held-out calls](rb-later.csv) lose $2.70 [−12.46,+3.89] / $3.25 [−10.05,+1.30] per RB decision, and $1.44 / $1.46 overall. Keep the rule. Long-term attrition alone is a poor reason to fade a productive young back whose early points matter most.

## What a manager would notice

Illustrative Week 14 NFL prices, rounded to whole dollars after adding the unrounded contributions. For the example only, refit the frozen A specification on all earlier outcomes. No price was published or overwritten.

| Player | Current SF / 1QB | Start correction | 50% career weight | 100% career weight |
|---|---:|---:|---:|---:|
| Drake Maye | 438 / 264 | 401 / 143 | 431 / 261 | 445 / 266 |
| Josh Allen | 711 / 453 | 691 / 380 | 714 / 451 | 707 / 456 |
| Jaxson Dart | 145 / 89 | 118 / 19 | 141 / 91 | 148 / 88 |
| Sam Roush | 89 / 58 | 37 / 21 | 88 / 56 | 90 / 59 |
| Puka Nacua | 766 / 774 | 786 / 800 | 789 / 798 | 743 / 751 |

The largest change from loosening the cap is sixteen cents or less per current NFL quote, both maxima on LeQuint Allen Jr. Weight matters more. A higher weight can lower a star's quote when a very strong first five already beats his relative tail. Do not count the extension twice.

Maye has 10 statistical games and 11.2 points of weekly dispersion. A manager in 1QB has more good alternatives, yet a $120 discount for that spread is unsupported. Dart has two games, so the signal could just be interrupted availability. Roush has ten low-output appearances. A small steady role and a volatile starter should not attract the same penalty. Nacua has seven games and gets a bonus for relative consistency. None of these reversals justify a trade without checking injury and role. Keep the weekly [player review](../ktc/current/FLAGS.md). Avoid paying for the last December spike.

## Reading and reproduction

* Trades compare choices within max($37, 25% of the anchor price) at the same origin. Each changed call gets the signed realized dollar spread, ties half. Average peers, anchors, then years. Both sides update. A has 695,967 / 773,838 directed comparisons and B has 505,039 / 568,414. Those counts are dependent. Use whole-year ranges. The secondary ranges resample anchor players keeping their appearances together with the peer book fixed. Both use 5,000 draws. Small numbers of years make either range indicative. The error files' old and new biases are signed. Intervals compare RMSE, absolute bias, and absolute slope distance from one. The position and age cell tables are unweighted within cells.
* Use an external private scratch directory B, the [clean replay environment](../active/README.md) with S for the historical pools, O for the active replay files, F for SF experiments, OLD_PAYOUT for the earlier levels and C for the external Sleeper cache. Use the SF 1.00 inputs and original 1QB controls, and the historical NFL RAW files. Compile `starts.cpp` to `$B/starts.so` with `g++ -O3 -fPIC -shared`. Run `measure.py` in a fresh directory. The kernel checks every payout against the release. Run `verify.py` to check sampled starts against explicit roster moves in 2015 and 2025, excluding ambiguous reordering of ties. Set BOOK to the paired panels from `fit/sf_qb/base.py` and DRAW to the private 54,000-offset replay folder. Run `pricing.py`, then `pricing.py --standalone` only to reproduce development. Run `score.py` and `losses.py` for comparisons before `stress.py` reads their results. The target names are seasonal, weekly, signed, start, marginal, the two phase-specific variants ending in 2, joint, and direct cash. The par_ variants learn paired differences, fit_ uses the forecast as offset. Only starts known before the cutoff enter features.
* Set ADJ to the existing private adjacent-study panel directory and META to the historical players parquet. Run `tail.py select`, then `tail.py confirm`, `stress.py`, `backs.py select`, `backs.py confirm`. For examples run `today.py` with Week 14 inputs and the full starter history back to 1999. Its repeat of current career pricing checks every NFL factor. No individual training or manager data should be copied to this folder.
