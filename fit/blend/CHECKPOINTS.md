# Draft to Week 14 · December 19, 2026

Stage the bounded calendar fit for year one only. All prices at Week 14 and later, all older classes, draft-day prices, picks, the prospect dashboard and simulation inputs are unchanged. It is compatible with draft #27. No public data refresh is needed now.

## Rule and timing

[Plan](early-plan.md) at 3cbee10. With g career games the Week 14 prior is 1 / (1 + R), where R = exp(a) g / 16 + exp(b) 14 / 17. Keep the deployed position coefficients and mix each annual forecast before 8% discounting. The new prior is 1 − u R / (1 + R), equivalent to precision evidence u R / (1 + (1 − u) R). The old u was week / 14. Interpolate u between [the fitted knots](dated.json). Every position selected the pooled path. Progress is zero at the draft, 1/7 at Week 1, 4/7 at Week 4 and one at Week 8. It stays at one through Week 14, so games and performance can still change the quote while elapsed time alone has no further effect there. Resume the existing formula beyond Week 14.

| Prior weight if a stat line every week | QB | RB | WR | TE |
|---|---:|---:|---:|---:|
| Draft | 100% | 100% | 100% | 100% |
| Week 1 | 86.9% | 93.4% | 86.5% | 90.8% |
| Week 4 | 47.5% | 73.3% | 46.0% | 62.9% |
| Week 8 | 8.1% | 52.6% | 5.4% | 34.8% |
| Week 14 | 8.1% | 51.7% | 5.4% | 34.3% |

The largest one-week reduction including a new game is 13.52 percentage points at WR. This bounds the effect of weighting with the two underlying prices held fixed. New performances can independently change the NFL price. Checkpoints are continuous in time and games. There is no threshold at four games.

## Evidence

Training used 300 drafted players, 2008–11. Leave out one class at a time to select by five-year mean squared error across the three weeks and both formats. The [unrestricted precision fit](checkpoint-results.csv) spent roughly 93% of the WR prior in Week 1. That is a cliff at weekly resolution. After seeing those results, we imposed a maximum weekly time change twice the old straight-line step. [Bounded class-holdout fit](weekly-results.csv) reached 90.9% of the change by Week 8. The [release fit](dated-results.csv) trained with dated draft estimates too and reached 100%. It used a slope penalty of 0.1. No later rows entered any fit of the checkpoint fractions. All comparisons reuse the same later classes. The bounded results are follow-up evidence and need prospective validation.

For every NFL year, cut the current season and all training bases at the same week. Include zero statistical games. Project the next five seasons using only completed NFL outcomes before the base. Use current scoring, payout rules and the same forecast specification in both arms, extending the NFL panel back to 2001 for early fits. Restrict population normalization to mature cohorts, with neutral career adjustment until ten-year outcomes exist. The private reconstruction uses the same position-specific annual prospect fits once at least three earlier classes have observed that career year. Before that it uses earlier drafted players smoothed on log draft slot. Price this dated control with the earlier NFL rate and correction and a historical year-six share. No exact historical archive of production boards exists. Player metadata, league settings, the Week 14 coefficients and model design are today's. Dashboard class holdouts use some later classes and are a separate sensitivity labeled “prior”.

| Dated draft input | RMSE linear → staged | Paired change 95% | Bias | Change in close dollars [95%] |
|---|---:|---:|---:|---:|
| SF five | 6.466 → 6.430 | −.129 to +.055 | +.239 → +.118 | +6.37 [+.75, +12.78] |
| 1QB five | 6.186 → 6.134 | −.147 to +.039 | +.103 → +.008 | +4.12 [−.79, +9.02] |
| SF ten | 8.255 → 8.190 | −.138 to +.029 | +.046 → −.053 | +4.89 [−4.62, +13.32] |
| 1QB ten | 7.639 → 7.550 | −.172 to +.052 | +.071 → −.021 | +3.40 [−1.41, +9.65] |

Five complete seasons after each cut cover 677 rookies in 2012–20, ten cover 292 in 2012–15. The 2017–20 check begins after all training outcomes matured. Five-year error then rises .037 SF and .025 1QB, with dollar changes +5.76 and +4.01. All four intervals cross zero. The ten-year test cannot also wait for training outcomes to mature. Treat the results as cohort comparisons. On the published class-holdout priors, five-year error moves 6.676 → 6.617 and 6.403 → 6.341 and dollars improve 7.03 and 4.76. Week 4 gives the clearest gain. Monitor QB sitters and late WR development.

| Dated bias, NFL season after the cut onward | QB | RB | WR | TE |
|---|---:|---:|---:|---:|
| SF five | −.66 → −.88 | +.18 → +.14 | +.38 → +.25 | +.77 → +.63 |
| 1QB five | −1.01 → −1.12 | +.18 → +.14 | +.31 → +.19 | +.47 → +.35 |
| SF ten | −1.34 → −1.33 | +1.76 → +1.63 | −.67 → −.77 | +.07 → −.08 |
| 1QB ten | −1.07 → −1.07 | +1.85 → +1.72 | −.70 → −.79 | −.07 → −.19 |

Bias is forecast minus realized replay payouts in $37 units. Match within class, week and format on the original price within the larger of one point or 25%. Dollars columns show the signed gain relative to a coin flip, averaged over eligible peers then rookie checkpoints. Differences give the actual change in chosen-side dollars including ties and unchanged calls. Paired 95% ranges resample whole classes with all weeks together. Also show the secondary player-within-class-and-round range in each CSV. Overlapping calendar outcomes and fixed peers limit independence. Recheck on new classes before claiming a lasting edge.
