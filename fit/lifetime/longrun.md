# A longer price for the same five seasons

**Keep the five-season prices.** RBs earn less of their value late. Across the aligned starts in SF, the next five seasons add 8% to realized five-year RB value, 24% for WR, 29% for QB and 17% for TE. The corresponding 1QB additions are 8%, 24%, 24% and 15%. Applying those differences to forecasts has a catch. SF veteran quarterbacks already run 1.84 points high against their first five seasons. Their actual remaining five add only 0.90 points. Giving them another 0.88 raises their ten-year bias from +0.93 to +1.81.

The [decision rule](longrun-plan.md) requires both RB bias gaps to move closer to zero in each league, alongside no clear whole-year loss on rookies or veterans. The early winner tied on errors. It narrowed the WR gap in each league but more than reversed the SF QB gap. No dashboard or engine change. Recheck when the 2016 base and 2017 class have ten complete outcomes. A useful next test would first address QB overpricing on the five-season forecast.

## Matched test

Positive bias means forecast above replay outcome. Each interval is for the paired RMSE change, adjusted minus current. Use exact resampling of whole bases or draft classes with replacement and empirical 2.5% and 97.5% quantiles. Three veteran bases give just 27 ordered resamples and five rookie classes 3,125. Repeated players and overlapping seasons limit what these ranges say about other eras. This is a reused research holdout. A range spanning zero is unresolved.

| Asset | n | Ten-season RMSE | 95% | Ten-season bias | Five-season RMSE | Five-season bias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SF Veterans | 1692 | 5.313 → 5.328 | [-0.0400, +0.0840] | +0.895 → +0.934 | 4.674 → 4.739 | +1.153 → +1.192 |
| SF Rookies | 366 | 7.700 → 7.739 | [-0.0133, +0.1108] | -0.319 → -0.189 | 5.732 → 5.831 | +0.558 → +0.689 |
| SF Picks | 240 | 8.910 → 8.914 | [-0.0430, +0.0710] | -0.411 → -0.223 | 6.439 → 6.497 | +0.797 → +0.985 |
| SF Pool | 2053 | 5.773 → 5.792 | [-0.0013, +0.0489] | +0.689 → +0.751 | 4.882 → 4.953 | +1.069 → +1.131 |
| 1QB Veterans | 1692 | 4.726 → 4.712 | [-0.0617, +0.0354] | +0.514 → +0.536 | 4.173 → 4.187 | +0.688 → +0.710 |
| 1QB Rookies | 366 | 7.295 → 7.299 | [-0.0532, +0.0727] | -0.376 → -0.224 | 5.772 → 5.817 | +0.284 → +0.435 |
| 1QB Picks | 240 | 8.773 → 8.746 | [-0.0688, +0.0455] | -0.510 → -0.289 | 7.029 → 7.046 | +0.390 → +0.612 |
| 1QB Pool | 2053 | 5.544 → 5.521 | [-0.0555, +0.0040] | +0.323 → +0.374 | 4.707 → 4.714 | +0.603 → +0.655 |

Discount each annual contribution by 1/1.08 for each year after the first in the forecast and both outcome totals. A missing replay season contributes zero. Negative additions stay in the totals. Use the identical ten-year cohort for the five-year comparison. The aligned pool scores 1,692 Week 14 veteran forecasts from bases 2013–15, 217 incoming rookies and 144 picks, all starting in 2014–16. The separate rookie and slot tests also include 2012 and 2013. All ten seasons are observed through 2025.

## Position bias on ten seasons

The aligned column groups include the players in the pool. A slot can yield several positions and has no fixed position for this calculation. Gaps subtract the other position’s signed bias from RB bias.

| Group | QB | RB | WR | TE | RB less WR | RB less QB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SF vet | +0.934 → +1.814 | +1.228 → +1.010 | +0.913 → +0.894 | +0.421 → +0.469 | +0.316 → +0.116 | +0.294 → -0.804 |
| SF rook | -0.600 → -0.157 | +0.097 → +0.067 | -0.583 → -0.487 | -0.106 → +0.069 | +0.680 → +0.554 | +0.697 → +0.224 |
| SF aligned | +0.849 → +1.663 | +1.051 → +0.852 | +0.684 → +0.680 | +0.485 → +0.545 | +0.367 → +0.172 | +0.202 → -0.811 |
| 1QB vet | +0.282 → +0.589 | +0.777 → +0.634 | +0.517 → +0.561 | +0.294 → +0.340 | +0.260 → +0.073 | +0.496 → +0.045 |
| 1QB rook | +0.329 → +0.538 | -0.277 → -0.128 | -0.909 → -0.746 | +0.050 → +0.131 | +0.632 → +0.618 | -0.606 → -0.666 |
| 1QB aligned | +0.358 → +0.655 | +0.589 → +0.476 | +0.303 → +0.362 | +0.350 → +0.399 | +0.286 → +0.114 | +0.231 → -0.179 |

## Alternatives chosen on development only

Each recipe uses the same five-season input. The first four divide the empirical ratio by its league counterpart to preserve relative prices without automatically inflating the whole market. The last four multiply by the literal ratio. Width is the Gaussian standard deviation in years. Prior weight is measured in realized five-season points.

| Scale and features | Width | Prior | Early loss / live | SF vet | SF rookie | 1QB vet | 1QB rookie |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| relative position × age | 1 | 200 | 0.98838 | 5.328 | 7.739 | 4.712 | 7.299 |
| relative position × age | 2 | 0 | 0.99176 | 5.337 | 7.752 | 4.715 | 7.306 |
| relative position | – | 0 | 0.99237 | 5.323 | 7.735 | 4.734 | 7.323 |
| relative position | – | 50 | 0.99245 | 5.322 | 7.735 | 4.734 | 7.322 |
| raw position × age | 1 | 200 | 1.02084 | 5.730 | 7.911 | 4.913 | 7.372 |
| raw position | – | 0 | 1.02184 | 5.713 | 7.867 | 4.930 | 7.353 |
| raw position | – | 50 | 1.02192 | 5.711 | 7.866 | 4.928 | 7.352 |
| raw position × age | 4 | 0 | 1.02399 | 5.729 | 7.917 | 4.924 | 7.371 |

The best literal multiplier raises veteran RMSE by 0.416 SF [0.394, 0.438] and 0.187 1QB [0.179, 0.194]. The same factor is informative when given the **actual** first five seasons. In that hindsight check ten-season RMSE on aligned players falls from 1.934 to 1.626 SF and 1.735 to 1.554 1QB. The practical obstacle is applying the multiplier to five-season prices that already run high for veterans. For rookies the relative version reduces the overall shortfall, from −.319 to −.189 SF and −.376 to −.224 1QB. Their point errors still rise slightly.

## Fitting the ratios

Use completed fantasy seasons as in the [previous horizon research](horizon.md). The ratio is the sum of discounted ten-season contributions divided by the sum of discounted five-season contributions. Subtract every earlier state of the player being priced from every level of the calculation. Include 6,282 eligible veteran states from Week 14 bases 2001–12 and 300 rookies from the 2008–11 classes. Omit 2012 entrants from the final veteran training base so no confirmation rookie supplies a training label. The historical forecasts and annual conversion code remain the same in both arms.

The selected recipe uses position and integer age entering the first priced season. Use September 1 age for rookies and add one year to the veteran base age. Weight the same position's earlier records with a Gaussian kernel one year wide. For the position ratio, add 200 points to the denominator and 200 times the league ratio to the numerator. Repeat for age using the shrunken position ratio as the prior. Use the parent ratio if the local denominator is nonpositive. Divide by the league ratio for the relative version. This removes common inflation without forcing the test prices to sum to a particular total. Use the same formula for rookies and veterans, then average adjusted rookie prices into slots. No new annual values or modeled tail outcomes enter the ratio.

Select from 40 combinations on Week 14 bases 2009–12 and nested held-out classes 2008–11, with earlier first seasons only in each ratio. Give equal weight to relative mean squared error in each source and format. The winning recipe lowered this development score by 1.16%. A subsequent diagnostic optimized the fraction of this adjustment on the same early forecasts. The best fraction between zero and one was one. Choosing a smaller fraction specifically to correct the SF overshoot would use the confirmation results.

## What the dates change

* **Earlier split.** Select separately on Week 14 bases 2006–08. The winner used relative position and age with one-year smoothing and no prior. The ratio archive ends with first priced season 2009. Test 1,069 veteran forecasts from 2009–10 and 147 rookies from 2010–11. Veteran RMSE fell 6.128 → 6.032 SF and 5.327 → 5.293 1QB, rookie RMSE 8.300 → 8.192 and 7.088 → 7.026. Pooled error fell 6.697 → 6.603 and 5.770 → 5.728. The two test years are also part of primary development. These results cannot serve as independent confirmation of the main choice.
* **Calendar check.** The primary split holds out cohorts, but their actual NFL seasons overlap older training careers. Its blocked rookie forecasts also use other classes after the test block. Here use earlier-class rookie forecasts and only ratios from complete ten-season outcomes ending before each forecast. No rookie class in this archive had ten known seasons then. Veterans had two to four completed training bases. The recipe was still selected retrospectively. SF veterans worsened 5.313 → 5.395 [+.023, +.154] and the SF pool 5.793 → 5.865 [+.039, +.111]. In 1QB, 4.726 → 4.749 and 5.606 → 5.625 were unresolved. A plain position-only relative ratio with no tuned shrinkage also raised SF veteran RMSE to 5.379 [+.025, +.140].
* **Stability.** Removing any one training start left the adjusted aligned SF RB minus QB gap between −.878 and −.740. Removing any one test career left it between −1.072 and −.609. Counting careers equally within source reduced the overshoot but still changed +.202 to −.367. Limiting veteran ratio training to 2009–12 yielded −.525. Even the top 300 veterans by live price per year plus the incoming rookies moved from +.606 to −.639. Resampling the early starts too gave paired 95% ranges of −.023 to +.068 SF and −.060 to +.016 1QB for the pooled RMSE change.

## Trade comparisons

Average the 4,000 fixed draft orders per class into 48 expected slot prices. Score against individual outcomes in those orders, retaining the within-slot variance. Use one observation per slot and resample rookies and picks together with veterans by first priced season. Orders use the existing position and NFL draft-slot proxy, with seed 18. The post-draft rookie inputs include actual draft capital. This compares the same first priced seasons across assets. Rookie forecasts have the benefit of draft information unavailable at Week 14.

For 217 rookies, select the same similar-price veterans for both methods using midpoint prices within one point or 25% of the rookie midpoint, whichever is larger. Exclude actual ties, count forecast ties as half and average first within rookie. The signed gap measures the predicted rookie advantage less its realized advantage. A negative value means the rookie was comparatively cheap.

| Format | Pairs | Correct | Change in percentage points [95%] | Signed gap |
| --- | ---: | ---: | ---: | ---: |
| SF | 36,849 | 49.95% → 50.81% | +0.86 [+0.55, +1.36] | −1.17 → −1.05 |
| 1QB | 41,868 | 48.45% → 48.86% | +0.41 [−0.35, +1.07] | −.97 → −.83 |

The SF gain in close comparisons does not overcome the positional reversal. There is no proposed page, pick, board or simulation update. The locked forecasts and scoring code remain intact.

## Uncertainty and checks

Resampling 10,000 times within draft-round groups gives ten-season RMSE changes of [−.0254, +.1203] SF and [−.0898, +.1070] 1QB for rookies, [−.0366, +.0524] and [−.1099, +.0693] for picks. Use the whole-class ranges in the table for decisions. Against five, SF pooled RMSE rises by .071 [+.049, +.113] and 1QB by .007 [−.020, +.040].

[Ratio calculation and veteran control](longrun.py) · [Unit tests](test_longrun.py). The joint comparison ran in the private prospect checkout. This repository contains aggregate results only. The standalone check excludes rookies from ratio training and reproduces the veteran-only training sensitivity, 5.313 → 5.336 SF and 4.726 → 4.719 1QB on ten years. Use the [extended archive](horizon.md#reproduction) including the 2002–04 title replays and the same historical inputs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
python fit/lifetime/longrun.py "$D"
python -m pytest -q tests fit/lifetime
python -I tests/test_lineup.py
```

The veteran control gave identical results on a scratch checkout using the season rollover draft at `391861d` with the earlier best-two research files present. The eight combined feature and factor tests passed. This checks the historical inputs. No production integration or page rebuild was needed.
