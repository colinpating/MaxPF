# Remaining forecast error · December 18, 2026

**Prioritize running back production among players with NFL history. Keep the current forecasts.** The weekly scoring trend tied in Redux and showed a small year-end MaxPF gain. Test that gain on fresh seasons before considering adoption. The private rookie test was inconclusive. Neither trial demonstrates a large recoverable gain.

Local `codex/gains-level` from `366438d`. Research code `b064ce6`. This replay uses the historical nflverse files through Week 14 and the same December 17 veteran source as the hub. The two HTML files match blob `49bf87d`. No new forecasts were generated for the live season, and the scheduled Week 17 comparison is unchanged. Bias throughout is forecast minus outcome.

## Redux

The [replay](redux.py) uses 2,387 matched player and base-year pairs with at least four games across the current and previous season. It cuts every base at Week 14, refits the four components from completed prior seasons only, and refits the PAR slope and low-value correction through the previous season. Annual outcomes are replay d_title × 100, summed with 1/1.08 annual discount over 4, 3, 2 and 1 available years after 2021–24. Missing player seasons count as zero. The SF forecast uses 1.25 per TE catch in year one and 1.00 thereafter. The historical SF title labels retain the replay's own premium. 1QB uses half PPR. Each baseline PAR forecast must match one_method.project. The 2024 rolling corrections must match one_method.discounts.

| Position | Forecasts | SF RMSE | SF bias | SF squared miss | 1QB RMSE | 1QB bias | 1QB squared miss |
|---|---:|---:|---:|---:|---:|---:|---:|
| QB | 282 | 3.656 | +0.126 | 16.3% | 2.032 | +0.207 | 5.4% |
| RB | 627 | 4.215 | −0.272 | 48.1% | 4.605 | −0.129 | 62.0% |
| WR | 961 | 2.308 | +0.137 | 22.1% | 2.480 | +0.151 | 27.5% |
| TE | 517 | 2.456 | +0.022 | 13.5% | 1.448 | +0.100 | 5.1% |
| All | 2,387 | 3.114 | +0.003 | 100% | 2.998 | +0.073 | 100% |
| Third season or later | 1,741 | 2.910 | +0.019 | 63.7% | 2.717 | +0.090 | 59.9% |
| First two NFL seasons | 646 | 3.608 | −0.039 | 36.3% | 3.650 | +0.028 | 40.1% |

Positions and experience are two views of the same observations. Error shares are sums of squared misses, computed before rounding. The first two seasons already use the NFL model once the four-game threshold is met.

- Within this panel, scoring above replacement per appearance accounts for **49.9% / 55.0%** of squared miss in SF / 1QB. Games account for **20.1% / 18.2%**, the conversion to realized replay value and forecast discount for **30.0% / 26.8%**. The last piece includes noise in measured title odds. For each annual PAR miss, multiply the games difference by the mean of forecast and actual rates, and the rate difference by the mean of forecast and actual games. At zero games charge everything to absence. Translate both with that year's fitted slope. After discounting and summing, attribute each component's dot product with the total error divided by total squared error. This splits interactions evenly. These are exposures, not causal or recoverable fractions.
- The companion private study aligns 60 next-draft picks, 60 following-draft picks where outcomes exist and a snapshot-sized sample of prospects under four games to the same windows. The NFL model represents about **79%** of the resulting asset error in both formats, around 39% / 43% for its scoring component alone. The next draft and thin-history prospects account for about 14% / 13%. The remaining 7% / 8% are generic later picks. Historical roster identities and November draft boards are missing. Pick misses include selection luck. The estimates describe individual assets and cannot establish the error of actual trades.
- Even allowing hindsight offsets by position and age bands at the live knots explained only another 0.77% / 0.37% of veteran squared miss beyond position means. That check can miss level-by-age interactions. The [prior aging evidence](../ktc/README.md) includes a genuine improvement from the original move to one method. Further age cuts reversed across eras. The [MaxPF age replay](../check_age_form.py) reproduced 3.2254 → 3.2267. This supports prioritizing production. It does not establish that any prospect change beats all future aging work.

## Candidate A

The season average discards the order of the weeks. Add the exponentially weighted mean of the current season's weekly scores minus its ordinary mean, reduced by games / (games + 4). No appearance gives zero trend. This distinguishes equal averages with rising and falling scores. Existing between-season weights and usage features stay in both arms.

For Redux, add the contrast only to the probability of clearing replacement and margin above it. Retain the exact play and games fits, sign bounds and position-specific coefficients. Fit the low-value adjustment independently on earlier residuals. Choose by mean of both leagues' RMSE on bases 2016–19 with outcomes **ending in 2020**. This prevents the later seasons of early forecasts leaking into confirmation. Half-lives 1, 3, 6 and 12 weeks crossed with column scales 0.04, 0.2, 1, 3 and 10 control recency and regularization. The best was 12 weeks at scale 10, with development RMSE 3.175 → 3.152. The scale grid was widened while debugging the baseline parity check, before confirmation.

| Base | SF RMSE | 1QB RMSE |
|---|---:|---:|
| 2021 | 3.917 → 3.940 | 3.656 → 3.673 |
| 2022 | 3.290 → 3.281 | 3.131 → 3.120 |
| 2023 | 2.934 → 2.928 | 2.923 → 2.923 |
| 2024 | 1.918 → 1.919 | 1.990 → 1.991 |
| Combined | 3.1142 → 3.1180 | 2.9979 → 3.0002 |
| Signed bias | +0.0034 → +0.0150 | +0.0729 → +0.0783 |
| 95% paired RMSE change | −0.028 to +0.035 | −0.019 to +0.023 |

Tie. QBs worsened in both leagues. TE gains did not cover that loss. Bootstrap 5,000 whole careers with seed 17, so repeated forecasts stay together. Different players still share NFL seasons. The live MaxPF decay and replacement conventions were previously estimated with these years. Refitting decay separately using completed outcomes before each base from 2018, with 0.5 before then, chose the same settings. RMSE 3.1312 → 3.1325 and 3.0135 → 3.0146. The common structural choices remain retrospective.

## What can be established about 2026

The historical note gives plain regression 20.08 vs 20.83 SF and 16.77 vs 17.55 1QB in raw PAR through Week 14. The original per-player comparator, cutoff recipe and common row list are absent. **The exact differential cannot be attributed from aggregate RMSE.** The locked forecasts are in a separate chat. They were neither read nor changed.

A diagnostic refit uses 590 eligible players at Week 14 of 2025, outcomes before that base for training, and raw 2026 PAR through Week 14. Scale the forecast by 13/16 to match a partial schedule. Keep the December 17 low-value discount out of raw PAR. This yields 20.79 / 17.53 with mean errors −1.28 / −1.20. Even a hindsight constant offset gives 20.75 / 17.49. A single optimal multiplier gives 20.40 / 16.92. A new one-year least-squares proxy on the same design, clipped at zero, gives 20.75 / 17.61. It also fails to consistently beat the baseline in the previous four Week 14 checks. This proxy cannot reproduce the reported regression result.

An additive shift can reduce mean squared error by at most the squared bias. Explaining the reported gap this way would require absolute bias of at least 5.54 / 5.17 PAR. Even hindsight shifts by position give 20.67 / 17.41 on the proxy. There is a stronger signal in forecast spread. As a diagnostic for partial-season PAR, regress actual Week 14 PAR through zero on predicted Week 14 PAR separately by position in 2022–25 and apply the slopes to 2026. This gives 20.39 / 17.09 with bias −0.61 / −0.59. The largest slopes were 1.23 / 1.24 at RB. Estimating the slopes with 2026 outcomes themselves gives 20.19 / 16.84. This describes compression of the final PAR totals, which combine rate and games. It leaves QB fantasy scoring and the replacement rules unchanged. The partial-season convention and overlap with the earlier backtest preclude treating this as a new candidate win.

Player-specific rate errors explain 78% / 81% of the reconstructed miss by the same symmetric split. Their signed contributions were +0.02 / −0.39 PAR, versus −1.30 / −0.82 from games. Backs accounted for about 47% / 61% of squared error and ran 4.31 / 3.99 PAR above forecast, roughly half from games and half from rate. A uniform scoring correction would miss these differences. Obtain the original paired residuals to identify the source of the reported advantage. Leave January 6 scoring intact.

## MaxPF next season

The 90-league [existing oracle check](../next_pergame_check.txt) for 2017–25 had team RMSE 200.94, bias −42.95. Substituting actual veteran scoring without level uncertainty gives 139.30, games alone 163.20 and both 73.63. Adding rookie truth gives 49.12. Average each veteran component's reduction in squared miss over both orders, then apply the rookie step. This gives **52.2% scoring, 34.3% availability, 7.5% rookies and 6.0% residual**. The rookie fraction is conditional on replacing veterans first. The residual includes weekly timing and lineup effects.

[Form replay](form.py) refits the TD-adjusted leg with a trend term, keeping the plain level, boosted features, training rows, trees and random state 7 common. Both versions choose tree weights from 0 to 1 by 0.05. Choose on 2018–20 targets only, leave 2021 out of selection, confirm 2022–25. Refit from outcomes before the base season. Candidate half-lives are the same four, with residual penalties 0, 1, 4 and 16. The Week 12 / 15 fits use 12 / 1 week and penalties 16 / 0, with 35% / 30% trees in both. Combine them 1/3 and 2/3 on identical Week 14 inputs. Year-end uses six weeks and penalty 1, tree weights 30% → 25%.

| Next-season half-PPR per game played | N | RMSE | Bias | Paired 95% Δ |
|---|---:|---:|---:|---:|
| Week 14 | 1,037 | 3.2254 → 3.2173 | +0.2165 → +0.2259 | −0.0174 to +0.0021 |
| End of season | 1,044 | 3.1210 → 3.1160 | +0.2639 → +0.2717 | −0.0096 to −0.0010 |

Weight by games played, resample the four target seasons 10,000 times, seed 136. The Week 14 result is a tie. End-of-season scoring improved slightly, with higher bias. Fixing the tree weights at published levels gives Week 14 RMSE 3.2170 → 3.2110 and year-end 3.1164 → 3.1090. Published weights have seen these years.

### Team test

[Paired simulations](leagues.py) use 10 noisy drafts per target season, 12 teams, 26 veterans each and three rookie rounds. Both sides get the same rosters, opponents, byes, rookie selections, tiers, miss probabilities and random draws. Only the level changes. The template uses the existing mock setup around the prior season. It takes rookies by actual NFL slot after that season's finish. This isolates veteran scoring from uncertainty in draft choices. Production weekly scatter and availability settings are common and have some all-season calibration. The next-season availability fits themselves use only earlier completed outcomes. This is a paired sensitivity check on mock teams, not historical results for the two private leagues.

The SF lineup has three flexes and a superflex, with 1.25 per TE catch in both realized scoring and the form. Pass the half-PPR boosted-to-plain ratio into premium scoring. The 1QB test uses two flexes, half PPR and offensive positions only. Neither run adds defense, kicker, transactions or waivers. Regular season ends at Week 14, with six playoff teams, a three-week bracket and fifth-place winner first. The slot outcome uses the common baseline started-lineup proxy. Compare season RMSE, bias, coverage of 80% intervals, top-three pick Brier and mean log probability of the actual slot separately.

All comparisons below use 40 leagues per format, 480 team outcomes, 1,000 simulations per league, five schedule batches. Draft generator seed 11 + base year, simulation seed 1,000 × base year + replicate. The season bootstrap uses seed 441 and 10,000 draws.

| 2022–25 | SF | 1QB |
|---|---:|---:|
| Team RMSE | 179.15 → 178.33 | 140.36 → 139.69 |
| ΔRMSE 95% over seasons | −1.30 to −0.31 | −1.16 to −0.18 |
| Signed bias | −3.70 → −3.44 | +6.85 → +6.92 |
| Inside 80% | 86.25% → 85.83% | 88.13% → 87.92% |
| Top-three Brier | .16622 → .16622 | .15538 → .15509 |
| Slot log score | −2.3789 → −2.3793 | −2.3650 → −2.3630 |
| RMSE, seed +200,000 | 179.21 → 178.39 | 140.78 → 140.11 |
| RMSE, published tree weights | 179.59 → 179.03 | 140.66 → 140.16 |
| Bias, published tree weights | −3.06 → −2.64 | +7.46 → +7.72 |

The trend lowered team RMSE in four of four SF and three of four 1QB seasons. The aggregate change survived the seed check but is under 0.5%. The four years provide little evidence about future regimes. There is no consistent pick-odds gain.

For a separate error budget, replace every weekly score in each of three groups with the actual points, including zeroes, in all eight combinations. Average reductions in team mean squared error across all six substitution orders (Shapley shares). The all-actual result matched team MaxPF within 0.01 on every path. Established players account for 70.2% / 72.8%, players in NFL seasons one and two at the base for 20.1% / 20.3%, and incoming rookies for 9.7% / 7.0%. The first two groups both use veteran form. Weekly truth includes playing time, scoring and the timing of the scores, so there is no residual in this split. Only MaxPF is evaluated on the substituted paths. These shares cannot measure the value of knowing draft order, which is fixed within each pair.

## Reproduction

Use Python 3.13, numpy 2.5.3, pandas 3.0.5, SciPy 1.18.1, scikit-learn 1.9.1, LightGBM 4.7.0 and pyarrow. From the repository root, set RAW to the historical nflverse directory from fit/download.py including player weeks starting in 2008, and OUT to an empty scratch directory. The four rebuilt inputs matched the prior replay byte for byte. The age check also rebuilds those inputs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
mkdir -p "$OUT/dated"
python fit/check_age_form.py "$OUT/rows" "$RAW"
python fit/gains/redux.py "$OUT"
python fit/gains/redux.py "$OUT/dated" "$OUT/rows"
python fit/gains/form.py "$OUT/rows" "$RAW" "$OUT"
python fit/gains/leagues.py "$RAW" "$OUT" 10 1000 1
python fit/gains/leagues.py "$RAW" "$OUT" 10 1000 0 200000
python fit/gains/leagues.py "$RAW" "$OUT/fixed" 10 1000 0
python -m pytest tests fit/gains
python -I tests/test_lineup.py
```

The private companion study consumes the two veteran parquet files. No private roster data, research predictions or new public files belong in a release. 51 checks and standalone lineup passed. Keep the existing page, locks, scoring date and settings.
