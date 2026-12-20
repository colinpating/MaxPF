# Why the model was low on superflex quarterbacks

**December 20, 2026. Keep the current prices.** The strongest proposal changed the replacement level and the rate paid per point together. It improved average trade calls and squared error but increased the recent SF overestimate in both held-out bases. Keep this proposal frozen for January. The evidence does not justify buying every QB or automatically selling someone the model values less than the market.

[Decision and dated amendments](PLAN.md) · [Original confidence audit](../market/v2/CONFIDENCE-RESULTS.md) · [Model review queue](../ktc/INSIGHT-FLAWS.md)

## Check the price before drawing a conclusion

Error means **forecast minus earned dollars**. The 36 August 2021 SF quarterbacks earned $346 on average through 2025. Their model quote averaged $296, $50 too low. The DynastyProcess price averaged $333, $13 too low. The board and model were on one dollar scale. This is one purchase year with five paid seasons, no residual. The original diagnostic compared a whole set of prices. It did not measure what someone earned by choosing a quarterback over a similarly priced player.

| August 2021 QB | Age during 2021¹ | Prior starts / appearances² | Rush points per start | Model | Market | Paid | Model error | With newer job rules³ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Jalen Hurts | 23 | 3 / 13 | 9.9 | $42 | $307 | $923 | −$881 | $65 |
| Josh Allen | 25 | 15 / 15 | 6.0 | $737 | $1,070 | $1,533 | −$796 | $779 |
| Joe Burrow | 25 | 10 / 10 | 3.2 | $320 | $645 | $1,022 | −$702 | $320 |
| Deshaun Watson | 26 | 15 / 15 | 4.1 | $771 | $313 | $80 | +$691 | $771 |
| Ryan Tannehill | 33 | 15 / 15 | 3.5 | $386 | $333 | $39 | +$347 | $386 |
| Kyler Murray | 24 | 15 / 15 | 9.8 | $783 | $1,028 | $480 | +$303 | $798 |

¹ Calendar year minus birth year for this description. Fits retain their continuous age. ² Through Week 16 of 2020, the archived closing cut. Rush points include yards and touchdowns. ³ Same vintage refit with the branch's provisional job and retention rules. This is a counterfactual, not a price someone saw. Rounded columns can differ by a dollar.

* Hurts had ten non-start appearances depressing a 7.1-point average. Allen already averaged 25.1. Burrow had no starts in the final five weeks of the cut and an absence flag. The medical exception keeps the original games forecast. These are different ways a quarterback can be underpriced. Watson's prior starts looked secure on paper but his field availability changed sharply. Giving him a generic premium compounds that miss.
* Removing the three largest underestimates leaves a **+$17** model error and +$30 market error. Also remove Watson and they become −$4 and +$24. This is a concentration check selected after seeing errors, not a reason to discard any career. August 2022 alone is +$35 / +$100 with only four seasons earned. Pooling 2021 and 2022 equally gives the earlier −$8 / +$44 sensitivity.
* The 18 under 27 missed by −$134 versus +$33 for the other 18. The 13 younger QBs with three or more starts missed by −$170. Across ages, eight-plus starts averaged −$24, fewer starts −$111. The 11 averaging at least four rushing points per start missed by −$23 versus −$62 for the rest, including nonstarters. Murray shows why a rushing premium can be expensive. The QB13–24 group missed by only −$8 versus −$22 for the market.
* Replaying the provisional job rules on the 36 names changes −$50 to −$41. The three big misses persist. Years without a secure starter, outlier careers and actual upside are all present. One August cannot identify a permanent SF premium.

## How much does the second slot actually cost?

[Real rosters](slots.py) from 70 anonymized active SF histories, 73 league-seasons and 12,264 team-weeks in 2021–25. Equal history weight gives 84.3% actually using two QBs and 86.8% in projected lineups at Colin's SF scoring. Among recorded starts, Hurts, Allen and Burrow occupied the literal superflex slot 22%, 16% and 22% of the time. Only 4%, 4% and 16% of their starts were as the lower projected QB on a two-QB lineup. A manager can put his best quarterback in either slot. These are repeated lineups, not independent careers. Most games are from the later seasons.

Remove the lower projected starter and choose again on pregame projections. He scored 15.48 and the replacement 10.95, a **4.52-point loss**. With a third QB available and chosen (54% of replacements), the mean loss was 1.89. When a non-QB filled in, it was 7.63. A contender starting one healthy QB has a reason to pay more for a second. With another startable QB, first ask which weeks the acquisition actually fixes.

The season payout threshold estimates something else. [Refitting replay cash](slot_thresholds.py) on 2015–25 gives 15.31 SF at $2.83 per PAR point, 15.11–15.52 leaving out one season. At that shared rate, QB13–24 by realized total points averaged $31 predicted and $48 earned. Replacing 15.31 with 10.95 raises QB-season dollar RMSE from $43 to $105. Even a one-point reduction raises it to $48. Fitting only QB observations lowers the estimated threshold **and** dollars per point to 14.02 and $2.14. This full-history fit motivated a separate dated test and never priced a held-out year.

## Held-out decisions

The [early rules](rules.json) were frozen at 1632195. The two follow-ups were specified after seeing the first results, then frozen separately at fa77747 and 8a7932d. Every row reuses prior holdouts. No independent confirmation is claimed. Develop on 2009–14 with the 2015 close. Evaluate Week 14 bases 2016–24 on all following full seasons through 2025 plus the same discounted August 2026 model balance for both arms. No 2026 outcome. A dollar here is incremental expected prizes under the $3,700/$1,250/$500 plus $40 regular-season weekly high schedule. Discount 8% each year. The average SF QB checkpoint carries $199 of payments and $76 of modeled residual, 1QB $130 and $47. Recent cohorts depend most on the common mark.

Hold the peer book fixed within 25% or $37 of the original forecast, whichever is larger. Update both sides of a trade. The 98 QBs with at least three starts at a checkpoint contributed 329 observations, 36,639 directed SF and 60,395 1QB comparisons. The table shows incremental dollars per decision. The brackets are paired 95% whole-base ranges, with the separate recurring-player range in parentheses. Thousands of comparisons still depend on nine seasons.

| Change | SF | 1QB |
|---|---:|---:|
| All-age starter credit | −18.19 [−26.12, −10.71] (−30.71, −3.93) | −1.89 [−9.67, 7.49] (−13.64, 11.89) |
| Younger productive starter retention | −2.12 [−15.50, 11.09] (−13.05, 10.34) | +4.71 [−4.53, 14.78] (−5.82, 17.36) |
| Rushing credit, sensitivity | −3.88 [−15.98, 9.12] (−14.82, 8.14) | +4.33 [−4.77, 13.89] (−6.28, 17.48) |
| Refit scoring after short appearances | +1.43 [−0.11, 3.71] (−0.17, 3.90) | −0.08 [−1.10, 0.61] (−1.00, 0.76) |
| QB-specific threshold and rate | **+1.14 [−0.44, 2.61]** (−2.37, 4.90) | **+4.13 [0.41, 8.79]** (−1.00, 10.50) |
| Medical return, all affected positions | −0.13 [−0.62, 0.36] (−0.59, 0.31) | +0.15 [−0.28, 0.55] (−0.24, 0.59) |

[Full checks](checks.csv) · [Relief scoring](relief.csv) · [Joint level fit](threshold.csv) · [August purchases](opening.csv)

The broad credit lost in every SF base. Young retention and rushing overshot the mature August error to +$32 and +$35. A small cameo premium alone gained $1.59 / $0.80, with $0.51 / $0.40 left after removing Lamar Jackson on both sides. It worsened absolute five-season SF bias and was a sensitivity only. Retraining the scoring fits told the same cautionary story. The early choice ignored non-starts below ten dropbacks for scoring evidence and used one eighth of the repriced difference. Removing Jackson reduced the gain to +$0.34 / −$0.38. The August SF bias went from −$41 to −$40. Hurts himself went from $65 to $96. His eventual earnings still required a development outcome the prior season alone could not guarantee.

### Strongest option to keep frozen

The joint level fit shrinks the new estimates toward eight seasons at the original values. Fit only with years preceding each forecast. Re-estimate the share above replacement and positive margin at the new level. Keep the two availability fits, job rules, original career multiplier, draft prior and low-season coefficient fixed. On today's history this would mean 14.56 at $2.43 in SF, 16.46 at $2.48 in 1QB.

| Check | SF | 1QB |
|---|---:|---:|
| Lifetime RMSE | $302.66 → $301.55 | $221.66 → $219.26 |
| Signed error | −$21.48 → −$16.81 | −$40.95 → −$32.52 |
| Calibration slope | 1.028 → 1.040 | 1.091 → 1.089 |
| Within-base rank correlation | .674 → .676 | .671 → .675 |
| Other payout draw, gain | +$1.02 | +$3.73 |
| Veteran peers, gain | +$2.14 | +$6.43 |
| Five earned seasons, gain | +$0.04 | +$2.44 |
| All earned seasons only on bases 2016–20, gain | +$0.54 | +$3.17 |
| Same mature August QB purchases, error | −$41.11 → −$33.42 | −$116.44 → −$100.49 |

The SF 2016–20 earned-only signed error actually increased from +$7.68 to +$11.19. The veto was on **2023–24 SF absolute bias**, $0.85 → $11.98, paired increase $11.14 [+$8.25, +$12.65]. The [separate bases](threshold_bases.csv) show +$2.38 → +$10.63 in 2023 and −$0.69 → +$13.34 in 2024. The common closing model supplies 54% and 77% of their respective mean outcomes. Only two bases, 74 forecasts of 53 players, with a player range [−$13.05, +$13.13]. This is a weak basis for a general football claim, but dropping that guard now would change the rule after seeing the result. The proposal passed in 1QB alone. Keep one decision across formats. After the locked January scoring, add the completed 2026 payouts and the next common residual, extend the bases by one and show 2023, 2024 and 2025 separately. Recheck the same frozen rules and assess how much the newest error depends on the choice of residual before considering any change.

**Week 14 illustration only.** SF incumbent → held proposal, dollars rounded after summing unrounded discounted seasons. Allen $711 → $716, Burrow $534 → $541, Hurts $232 → $244, Purdy $566 → $553, Maye $438 → $449, Ward $312 → $343, Daniels $334 → $351, Mendoza $156 → $169, Dart $145 → $145. Actual prices are unchanged. The new slope can reduce the value of outstanding seasons while increasing middling ones. Injury and depth-chart evidence still matter. The QB review holds remain in force.

## Offseason laggards and other reviews

Laggards gained less than their matched peer between May and August. Of 235 mature 1QB purchases in 2019–21, 54 had no outright decline. Error on the 181 actual decliners was −$17 model / −$12 market. Omitting five purchases of Derrick Henry and Davante Adams takes the original −$30 / −$21 to −$1 / +$2. Separately, omitting 41 purchases with absence flags gives −$27 / −$28. Those 41 purchases alone gave −$47 / +$14. Do not infer those absences caused the wider gap. The biggest careers can also make both prices look far too low.

The early rule required at least three missed weeks, a prior track record and an age taper. It chose just 1/16 strength. On the broad medical book (195,861 / 221,006 comparisons), RMSE improved $161.25 → $160.98 / $152.72 → $152.44 but the primary SF decision was negative. Replaying newer rules takes the mature 1QB error to −$29.74, then medical credit to −$29.42. It flips one of 559 priced same-cost 1QB comparisons for −$0.06 per decision. No SF flip on 398. Look for an actual route, target or carry recovery and competition for the role before buying. The younger-package result remains a note on two trades in one league.

The supplemental August book uses matched DynastyProcess prices within 5%, all mature and short vintages through August 2025 and a common August 2026 model balance, dated to purchase. Two-sided quotes cover 553/560 and 558/564 QB pairs and 398/401 and 559/561 laggard pairs (SF then 1QB). Missing model quotes are excluded, not zeroed. The joint level change gained $1.36 / $3.75 on the QB matches. The broad youth credit's lifetime bias was nearly zero on those SF purchases but it lost $17.34 per decision. Correcting the average is insufficient.

## Reproduction

Use the external caches in [young QB](../young_qb/PLAN.md), [lifetime study](../market/v2/DESK-LIFETIME.md) and [confidence](../market/v2/CONFIDENCE.md). Set B to private scratch outside the repos. SFBASE and ONEBASE contain the respective 1.00 TE and 1QB replay base CSVs. Use the adjacent read-only prospect checkout and its WORK path. Keep T on the trade archive and POSDIR on the mature archive including the reference log. One BLAS thread and nice 10.

1. Run diagnose.py and slot_thresholds.py. Run slots.py in the SF active-league replay environment instead, with B unchanged. Raw roster data stays outside the repos.
2. Run base.py with early and later separately. Use trial.py early to verify the first lock before check.py and influence.py. The relief.py and threshold.py programs also take early then later, independently.
3. Run opening.py then archive.py. Compare the original closing NFL forecast before applying either change. The original values reproduced within $0.001 in every vintage. prices_now.py reproduces the incumbent before the counterfactual. test_review.py checks the aggregate files without private data.
4. In the CSVs, cash is lifetime, other is the redraw, five and earned exclude residuals. The opening file uses earned for mature bias, lifetime for all priced cohorts' bias and dollars for the incremental choice result relative to inc. Bootstrap intervals concern changes. The historical conclusions and current individual flags are unchanged.
