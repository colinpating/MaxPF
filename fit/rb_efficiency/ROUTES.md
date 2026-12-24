# Do estimated routes tell us more than targets?

**Use both route rates to understand passing-down roles. Keep yards per target in the research model. No live price change.** With rushing held in the feature set, substituting both estimated rates for yards per target lowered next-year target-share RMSE from 3.343 to 3.307 percentage points. That is 0.036 points [0.014, 0.057] of improvement, roughly a fifth of a target on 550 team targets. It hardly changed lifetime error, and the extra trade calls lost money in Die Nasty. Adding the two rates alongside yards per target produced the lowest lifetime error here. Its decision downside in Die Nasty still fails [Colin's standard](../SCORING.md).

[Plan](ROUTES_PLAN.md) · [Previous test and controls](RESULTS.md) · [Code](route_study.py)

## Four Week 15 reads

“Route” below means estimated team dropbacks with this RB on the field. Blocking counts. Neither the team feed nor the participation file tells us how often he actually released into a pattern. YPRR means receiving yards per such play. TPRR means the fraction that resulted in a target. They are linked mechanically — yards per target times TPRR equals YPRR. A high rate can reflect play design as well as skill.

Medians after the slash are the 30 nearest young RB seasons by estimated opportunity at Week 14 of 2016–25. All four had complete target matches. [Current and historical peers](routes/peers.csv) includes the nearest 12 this year. Even the highest-volume current peer has 67 fewer opportunities than Jeanty.

| Back | Estimated opportunities | Targets | YPRR / peers | TPRR / peers | SF, live → rushing + YPT → all | 1QB, same order |
|---|---:|---:|---:|---:|---:|---:|
| Ashton Jeanty | 376 | 84 | 1.83 / 0.98 | 22.3 / 16.7% | $910 → $885 → $884 | $940 → $915 → $914 |
| Jonah Coleman | 199 | 35 | 1.15 / 0.95 | 17.6 / 16.6% | $258 → $251 → $251 | $255 → $248 → $249 |
| Woody Marks | 309 | 42 | 0.60 / 1.01 | 13.6 / 17.2% | $85 → $70 → $65 | $80 → $64 → $59 |
| RJ Harvey | 139 | 46 | 2.67 / 0.85 | 33.1 / 16.5% | $199 → $189 → $197 | $192 → $183 → $190 |
| Blake Corum | 177 | 29 | 0.93 / 0.98 | 16.3 / 16.2% | $180 → $214 → $218 | $167 → $201 → $206 |

* **Harvey changes the most relative to the earlier read.** He got more targets than Coleman despite about 60 fewer pass plays. The DEN pair can coexist. The strongest passing role here nearly offsets the previous discount. Whether Denver keeps using him that way matters more than his 36 carries. A specialist can earn a big fraction of a small role without becoming a lead back.
* **Jeanty has the strongest combination of volume and efficiency.** The rushing concern remains. His 84 targets, scores and draft investment already support the incumbent price. The model asks if he outperformed even those expectations. The hardest move to trust is a further small reduction for him despite 688 receiving yards. Refitting all coefficients changes the rushing contribution too. The fixed-fit direction checks below show no penalty for better receiving. Above $300, changed SF calls lost $5.47 per opportunity. I would avoid an efficiency-driven sale.
* **Coleman is slightly above his peers.** Receiving ability supports a complementary role. It gives little reason to assume he takes Harvey's passing work. The weekly model review already flags offseason competition as worth checking.
* **Marks has two separate weaknesses.** Houston's rushing context explains some of the ground numbers. Targets were scarce even on pass plays and those targets yielded only 4.43 yards each. Check protection duties before treating that as a talent judgment. His exposure to new competition remains the strongest concern.
* **Corum's price increase is mostly a rushing bet.** His passing rates are ordinary. Managers who expect a three-down role from a strong rushing average could be disappointed.

[All shadow prices](routes/today.csv). Dollar differences across versions include retuning inside each fold. The [weekly review](../ktc/current/FLAGS.md) and these results alone do not establish a market inefficiency.

## What we could measure

* Start with [PFR offensive snaps from nflverse](https://github.com/nflverse/nflverse-data/releases/tag/snap_counts) × the team's share of run/pass plays that are dropbacks in each game. Estimate the difference in the RB's own pass rate from his offensive snap share, carries per snap and team mix. Use a snap-weighted ridge fit to previous seasons only, no receiving outcomes as predictors. Bound the count by non-carry snaps and the number of actual targets. Aggregate before dividing. A back with every snap taken as a handoff gets no receiving evidence.
* [Participation](https://github.com/nflverse/nflverse-data/releases/tag/pbp_participation) provides offensive player IDs for 2016–25. Its route label describes the targeted receiver. The [weekly FTN charting](https://github.com/nflverse/nflverse-data/releases/tag/ftn_charting) schema inspected has no on-field list or full route counts. [nflverse's release schedule](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html) puts 2023 onward participation after the postseason. Never use same-season participation to forecast, even in the earlier years. From 2013–16 use the bounded game-rate estimate alone. Missing pre-2013 snap data get zero route weight. No PFF inputs.
* Check against pass plays with the RB listed among eleven offensive players, filtering validation and training games to within two snaps or 12% of PFR, whichever is larger. That covers 5,074 of 5,687 player-games and 90.1% of snaps for the matched young backs. It never selects the evaluation cohort. This checks pass involvement only. A pass-protecting back will have his true yards per route understated.

| Validation cuts | Player-seasons | Mean absolute miss in dropbacks, simple → adjusted | Signed bias | Correlation |
|---|---:|---:|---:|---:|
| 2016–25 | 682 | 14.03 → 7.40 | +8.83 → +1.00 | .985 → .992 |
| 2017–22 | 425 | 14.75 → 7.23 | +9.16 → +1.06 | .984 → .992 |
| 2023–25 | 193 | 12.18 → 6.96 | +7.68 → −0.34 | .989 → .994 |

For the 380 with at least 50 measured dropbacks, the absolute rate errors fell from 0.118 to 0.064 yards and from 2.00 to 1.09 percentage points. The volume split is diagnostic only. [Count errors](routes/validation.csv) · [Rate checks](routes/validation_rates.csv)

## Same rolling comparison

The 630 Week 14 workload forecasts and 579 priced forecasts cover NFL years 1–3 at 2016–24 origins. All 630 stay in the test, including nine without positive estimated opportunities. Use only previous completed outcomes for each horizon. The 2025 closing forecast never sees the 2026 season. Week 15 of 2026 is display-only. Same controls, 36-rule inner grid and stakes as the original. Each version selects independently on workload error, with route evidence shrunk by 36, 120 or 300 pseudo-opportunities. The old six-feature accuracy, error-change and decision tables reproduce byte for byte.

Next-season shares are RMSE in percentage points. Lifetime figures are dollar RMSE on earned winnings plus an equal split of live and shadow closing value. The exact dollar target therefore varies slightly by test. The control row uses the all-feature settlement. Rush means all five prior rushing measures. YPT means yards per target.

| Features added | Target | Carry | Games | Mean target, years +2/+3 | Lifetime SF | Lifetime 1QB |
|---|---:|---:|---:|---:|---:|---:|
| Control | 3.339 | 13.638 | 4.787 | 3.048 | 312.78 | 307.67 |
| YPT | 3.342 | 13.640 | 4.789 | 3.048 | 312.68 | 307.55 |
| YPRR | 3.320 | 13.636 | 4.786 | 3.039 | 312.56 | 307.46 |
| TPRR | 3.320 | 13.637 | 4.784 | 3.037 | 312.56 | 307.50 |
| YPRR + TPRR | 3.311 | 13.636 | 4.784 | 3.031 | 312.49 | 307.43 |
| Rush | 3.340 | 13.589 | 4.775 | 3.037 | 310.59 | 305.55 |
| Rush + YPT | 3.343 | 13.598 | 4.776 | 3.035 | 310.35 | 305.30 |
| Rush + YPRR | 3.316 | 13.576 | 4.773 | 3.030 | 310.38 | 305.36 |
| Rush + TPRR | 3.318 | 13.586 | 4.771 | 3.025 | 310.41 | 305.43 |
| Rush + YPRR + TPRR | 3.307 | 13.575 | 4.771 | 3.023 | 310.25 | 305.28 |
| All | 3.310 | 13.579 | 4.773 | 3.021 | 310.03 | 305.05 |

All features changed SF / 1QB next-year PAR error from 30.65 / 28.72 to 30.49 / 28.57. The target-share calibration slope went from 1.12 to 1.10, with 82.4% → 82.1% coverage and 6.57 → 6.56 points of width for nominal 80% bands. Lifetime bias was still −$54 / −$42. Descriptive 80% lifetime coverage was 79.4% / 80.1% at widths $363 / $354. Adding both rates to rush + YPT lowered lifetime RMSE by $0.32 [0.15, 0.50] / $0.25 [0.07, 0.44] on the shared head-to-head outcome. These are small gains on reused years. No claim of independent confirmation.

[Accuracy, bias, slope and forward coverage](routes/accuracy.csv) · [Paired changes](routes/changes.csv) · [Lifetime coverage](routes/lifetime_intervals.csv) · [Head-to-head workload](routes/incremental_workload.csv) · [Head-to-head dollars](routes/incremental_error.csv)

## Close decisions versus live

126,317 SF and 131,875 1QB close offers. Each comparison cell gives flips, percent correct and dollars per flip. Book dollars include unchanged calls and weight origin, then back, then peer equally. Brackets resample whole origins, 10,000 draws with seed 191219. The market column uses the August 2026 market price to settle remaining value.

| Features | SF changed calls | SF book [95%] | 1QB changed calls | 1QB book [95%] | Market book SF / 1QB |
|---|---|---:|---|---:|---:|
| YPT | 1,714, 56.5%, $12.36 | +0.56 [-0.02, 1.17] | 1,882, 55.0%, $2.00 | +0.13 [-0.19, 0.56] | +0.70 / +0.18 |
| YPRR | 4,215, 46.8%, $8.11 | +0.54 [-0.05, 1.21] | 4,841, 47.6%, $5.20 | -0.24 [-1.09, 0.54] | +0.71 / -0.10 |
| TPRR | 7,375, 45.3%, $-1.16 | +0.39 [-0.50, 1.31] | 8,206, 43.3%, $-1.44 | +0.23 [-0.90, 1.24] | +0.50 / +0.17 |
| YPRR + TPRR | 7,084, 46.3%, $1.49 | +0.19 [-0.81, 1.28] | 7,881, 44.7%, $0.52 | -0.06 [-1.57, 1.23] | +0.39 / -0.13 |
| Rush | 12,913, 55.2%, $15.94 | +5.02 [0.20, 10.17] | 13,744, 52.2%, $12.00 | +3.09 [-3.31, 8.42] | +4.91 / +2.69 |
| Rush + YPT | 12,928, 55.3%, $16.74 | +5.29 [0.71, 10.11] | 13,793, 52.0%, $14.21 | +4.13 [-1.45, 9.28] | +5.29 / +3.83 |
| Rush + YPRR | 13,715, 54.0%, $17.45 | +5.59 [0.47, 10.98] | 14,658, 51.1%, $13.53 | +4.28 [-1.43, 9.18] | +5.52 / +4.06 |
| Rush + TPRR | 14,820, 52.8%, $15.02 | +5.67 [0.35, 11.12] | 15,688, 49.6%, $11.03 | +3.53 [-2.84, 8.60] | +5.49 / +3.29 |
| Rush + YPRR + TPRR | 14,914, 52.4%, $14.88 | +5.80 [0.38, 11.32] | 15,822, 49.6%, $11.11 | +3.43 [-2.99, 8.59] | +5.63 / +3.21 |
| All | 14,917, 53.0%, $15.86 | +5.68 [0.32, 11.30] | 15,816, 49.8%, $12.28 | +3.90 [-1.72, 8.80] | +5.60 / +3.70 |

* With all features the player ranges were +$0.94 to +$11.17 and −$0.63 to +$8.46. Detectable effects per decision were $7.91 and $7.54. Removing either side one player at a time gave +$3.74 to +$6.31 and +$2.61 to +$5.50. Derrick Henry mattered most in both leagues. The more mature 2016–19 origins produced +$6.68 [−3.52, 16.89] / +$2.10 [−8.67, 11.43]. The 1QB all-origin market range also fails at −$1.91 to +$8.67.
* TPRR alone narrowly passes the overall origin ranges, including market. In the mature sample it lost $0.49 / $1.17 per decision, with the 1QB range entirely negative [−2.51, −0.07]. Its overall 1QB player range reaches −$1.08 and −$1.15 at market. Its raw flipped calls lose on average while the weighted book gains slightly. Cheap players have many more matches. Treat this as inconclusive.
* Better rates never lowered the incremental quote at fixed evidence. Raising YPRR by 0.25 or TPRR by five percentage points in the full fit added 0.28 or 0.38 next-year SF PAR on average. No live weekly integration or end-to-end clock test of this candidate has been attempted.

[Full settlements, mature years, earned only, player ranges and detectable effects](routes/decisions.csv) · [Player deletions](routes/influence.csv) · [Price bands](routes/tiers.csv) · [Direction](routes/direction.csv)

### Should we replace yards per target?

**No.** Freeze eligibility at the same live quotes and score only calls where the research alternatives disagree. Each gets half the closing valuation, with market as a separate check. Against rushing plus YPT, replacing YPT with both rates made 6,856 / 7,609 different calls and earned +$0.49 [−0.93, 1.86] / −$0.72 [−2.38, 0.91] per decision. At market the changes were +$0.34 / −$0.62. Retaining YPT and adding both earned +$0.38 [−0.87, 1.60] / −$0.25 [−1.47, 1.03]. YPRR alone in place of YPT alongside rushing earned +$0.30 / +$0.14 but slightly worsened lifetime error. The decision evidence is mixed and the role measurements can't separate routes from protection. [All direct tests](routes/incremental.csv)

### Reproduce

Use the [original cache and environment](RESULTS.md#method-and-reproduction) from MaxPF root. Add 2013–25 snap_counts_YEAR.parquet to RAW. Put snap_counts_2026.parquet and pbp_participation_YEAR.parquet for 2016–25 from nflverse in EXTRA/routes. No downloaded participation rows are committed. The FTN participation data for 2023 onward are courtesy of FTN. The weekly FTN charting files are unnecessary for reproduction.

```sh
nice -n 10 python -m fit.rb_efficiency.routes
nice -n 10 python -m fit.rb_efficiency.route_study
nice -n 10 python -m fit.rb_efficiency.route_checks
nice -n 10 python -m pytest tests fit/rb_efficiency
nice -n 10 python -I tests/test_lineup.py
```
