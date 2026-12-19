# Pricing the seasons after year five

**Stage the hybrid with the individual age limit.** One-year aging predicts who has more left. Completed careers set the overall weight. The approach improves pooled ten-season error in both formats, including the calendar check that reversed the earlier result. The close-trade dollar tests are ties. This is a recommendation for review. Three aligned starts and five complete rookie classes give little independent evidence.

## What went wrong at the edges

The [age table](multipliers.csv) reproduces the ratio proposal on `codex/longrun-money`. In the rows ending at ages 21 through 41 the price rose with age 39 times in SF and 42 times in 1QB. One SF step and five 1QB steps exceeded 5% in either direction. Some are real differences between adjacent cohorts. The late rebound is unreliable. SF QB went from 0.961 at 35 to 1.132 at 41. The latter cell has three players and five active player-seasons. The SF TE cell at 38 has four players and zero active seasons ahead, yet the curve rises to 1.012. The local five-year payout mass runs out and the prior pulls the curve back toward the position average. Users would see a longevity premium return just before retirement.

* Filter `source=all` for the actual pooled fit. Age is the integer September age entering the first season. There are 8,715 starts by 2,071 players. `players` counts distinct players, `starts` counts forecast windows, `player_seasons` counts unique player-years in those windows including inactive years and `active_player_seasons` requires a stat row. A player can contribute at several ages. Never sum unique counts across cells.
* `raw_ratio` divides total discounted ten-year payout by total five-year payout in that exact cell. Blank indicates no positive denominator. `raw_relative` divides by the league ratio. `local_mass5` is the pooled kernel's discounted five-year weight before the prior. `smoothed_ratio` uses a one-year Gaussian width and 50 points of prior mass in each shrinkage step. `multiplier` is the original relative price factor. The flags are for an increase or an absolute change above 5% compared with one age younger. The table shows the population fit before excluding individual histories.
* `veteran` and `rookie_pick` break down exact-cell support and raw ratios. Both use the same fitted curve. Each rookie entry age appears for each of the five price contributions. `season_age` advances, `active_in_career_year` counts actual participants that year and the entry adjustment is held fixed. Do not apply or count it five times. Draft slots average these players before the discount for the year of the draft.
* `constrained` is the repaired empirical ratio. `hybrid_fixed_state` illustrates the staged age effect for a common ten-point quote and 30 projected year-five PAR. It is not a production lookup. Veterans in this comparison have 80% survival, 12 games when active, 62.5% above-level share and a five-point margin. Prospects use the PAR-only initialization. Both use .08 per PAR and no small-season correction for this illustration. [All fixed profiles](profiles.csv) show the other approaches.

## What the chain learns

The [current fit](transitions.csv) uses 10,501 one-year transitions from 2,357 players per format across 2010→11 through 2024→25. Of those, 8,355 start in active seasons and 2,146 follow one missed season. This is 20% more rows and 14% more players than the ratio fit, with far more recent endpoints. There are only 257 QBs versus 264 in the old panel. Adjacent transitions overlap too.

1. Keep the Week 14 forecasts through year five fixed. Fit the same four logistic targets, age knots and nonpositive age coefficients as one_method to consecutive completed seasons. Inputs are age, games, scoring shrunk by four games and a missed-season indicator with prior above-level status. Do not invent future catches or weekly trends. A missed year can supply a recovery observation. Choose among allowing one comeback and treating non-return as permanent when propagating expectations.
2. [Survival calibration](survival.csv) starts in 2004–06, validating one through five seasons ahead through 2011. The lowest average Brier score was .17473 with .4 times the usual penalties, zero log-odds shift and no return after dropping out. Mean participation bias was +.0011. These are early calibration results. Dropping out is a modeling approximation, not a claim of certain retirement.
3. Propagate probabilities over games and scoring margin, with missing probability worth zero. Veterans start with the complete projected fifth-season distribution. Prospects have only expected PAR. Split it into active above-level, active below-level and absent probability using the position's historical productive-season mean and typical games. The initialization preserves expected PAR. The ability to return to above replacement from an active down season is retained. Integrate all five steps, applying the original annual price conversion, small-season correction and 8% time discount. There is no direct fit at horizons six to ten.
4. Let B be the discounted first five, T the discounted chain tail, R the ratio of aggregate predicted T to predicted B on reference forecasts and E the excess of the observed ten/five ratio over one. Pure chain uses (B+T)/(1+R). Hybrid uses (B+T×E/R)/(1+E). The unnormalized hybrid matches the reference population's observed tail share. The final quote takes 75% of the difference from B, keeping the familiar price scale. This represents relative career value, not a dollar guarantee. The current SF and 1QB E are .1893 and .1751, against R of .2053 and .1826. The reference uses available mature forecasts, with a wider pool of completed starts for the observed share. The observed ratio omits the subject in tests and for overlapping current veterans.
5. Each annual price contribution receives the same final factor. Only the first five appear as weights on the page. No tail is added again to the total. Production stores `tail_points` for the calibrated extra seasons at integer age before normalization and smoothing. Future unpriced drafts apply the same projection to their historical player draws. The draft manager and Redux use the same prospect prices.

## Comparison

See the [plan](PLAN.md), [early scores](selection.csv) and [frozen selections](frozen.json). Early comparisons use veteran bases 2009–12 and classes 2008–11. The original ratio had the lowest early error, followed by its repair. Both fail the calendar-restricted SF pooled check. Hybrid narrowly beat the pure chain early. The two have very similar confirmation scores. The decision favors the hybrid for keeping the measured population anchor. No model is selected by the smallest late error.

Ten-season RMSE and change in dollars per eligible close decision, SF / 1QB. All rows use the same players, outcomes and random draft seats.

|Price|Veterans|Rookies|Picks|Pool|Pool with dated labels|Dollars|
|---|---|---|---|---|---|---|
|Published five|5.589 / 5.034|8.410 / 7.986|9.788 / 9.441|6.208 / 5.842|6.208 / 5.842|0 / 0|
|Ratio|5.549 / 4.991|8.430 / 8.000|9.747 / 9.403|6.169 / 5.797|6.243 / 5.854|+.94 / −.39|
|Repaired ratio|5.547 / 4.990|8.441 / 8.003|9.748 / 9.401|6.170 / 5.796|6.253 / 5.858|+1.08 / −.46|
|Chain|5.532 / 4.984|8.366 / 7.955|9.718 / 9.390|6.140 / 5.780|6.140 / 5.780|−.12 / −.88|
|Hybrid|5.534 / 4.985|8.366 / 7.956|9.720 / 9.391|6.142 / 5.782|6.147 / 5.784|−.06 / −.83|
|Hybrid with age limit|5.529 / 4.981|8.354 / 7.938|9.720 / 9.389|6.138 / 5.778|6.143 / 5.781|−.15 / −.10|

For the staged version relative to published prices, signed bias is price minus realized replay value. Ranges are paired 95% changes in RMSE, resampling whole bases or classes.

|Group|SF range|1QB range|SF bias|1QB bias|
|---|---|---|---|---|
|1,692 veterans|−.098 to −.023|−.086 to −.021|+.372 → +.329|+.346 → +.300|
|366 rookies|−.127 to +.030|−.119 to +.065|−.585 → −.235|−.427 → −.160|
|240 slots|−.143 to +.026|−.115 to +.057|−.786 → −.310|−.572 → −.202|
|2,053 aligned observations|−.079 to −.057|−.077 to −.050|+.192 → +.230|+.181 → +.198|

The secondary 10,000 player resamples within draft rounds give rookie ranges [−.134,+.031] and [−.142,+.053], pick ranges [−.157,+.035] and [−.152,+.062]. The class ranges decide. The aligned pool counts a pick and its players, so its rows are correlated. It contains just three common starts in 2014–16. Each simulated slot receives one unit, averaging over 4,000 draws with the within-slot variance retained. Positional slot and pool splits condition on the player ultimately drawn. Tilt excludes picks.

* RB-minus-WR bias shrinks +.576 → +.376 and +.595 → +.447. RB-minus-QB shrinks +1.548 → +1.231 and +1.202 → +1.112. The original ratio corrected more of the QB gap. SF veteran QB bias moves −.854 → −.718. The price is still low. Rookie RB bias rises to +.175 and +.350.
* Matched rookie-minus-veteran bias narrows −1.026 → −.612 and −.910 → −.580, based on 217 rookies and fixed peers at similar prices. Hit rates are 54.13% → 55.73% and 51.73% → 52.07%, ties versus live. Against the original ratio the 1QB hit rate falls from 53.09% with a change interval of −1.25 to −.87 percentage points. Relative bias improves.
* The [cash protocol](../money/plan.md) uses 529 rookies per format in seven classes and realized five-season dollar stakes. Equal-weight rookie averages change −$0.15 [−4.26,+4.24] and −$0.10 [−4.55,+4.59]. These intervals also span zero against the original ratio. The 1QB 7–15 tier loses $26.41 [−46.40,−3.70] versus live on 45 rookies. SF loses $10.99 [−39.49,+20.87] on 63. These are diagnostic subsets, not the primary decision. A tie does not establish equivalence.

[Original group and position tests](errors.csv) · [final group and position tests](guard-errors.csv) · [tilt](tilt.csv) · [fairness](fairness.csv) · [final fairness](guard-fairness.csv) · [cash](dollars.csv) · [final cash](guard-dollars.csv). A range suffixed live compares to published prices, original to the ratio proposal. All are changes, including the signed bias intervals. Units are $37 price points except for dollars and hit proportions.

## Robustness and the additional slope check

All three alternatives were frozen before the later comparison. The one-year fits use up to 15 adjacent pairs ending in the last season complete before the Week 14 base, reaching back to 1999 for early tests. The current 2010–25 fit never scores earlier origins. The primary ratio and hybrid use the earlier study's training starts through 2013 for veterans and 2011 for rookies. The dated test removes any long label not complete before the base. The reference magnitude of predicted tails comes from the early forecasts. With no completed label the hybrid defaults to five. The original SF pooled result reverses from 6.169 to 6.243, worse than live by [.021,.044]. The staged hybrid still improves on live by [−.073,−.054] and [−.073,−.048].

The [additional sensitivity](sensitivity.csv) also limits the underlying rookie PAR fit to 2008–11 classes and the reference to earlier starts. Pooled errors move 6.240 → 6.179 and 5.901 → 5.844. The main blocked rookie fit omits all 2012–16 classes together and uses earlier and later classes. The extra test limits classes, but even those earlier classes can have overlapping outcome years. League calibration uses a later replay archive. This is not a full time-machine forecast. The file also shows full adjustments without the selected 25% shrinkage. Do not choose them on the late scores.

The fixed reference curve hid abrupt declines on cheap players. After seeing the initial outcomes we added the [supplemental check](PLAN.md), using the 5% decline limit already selected on early data. The [early check](guard-early.txt) found no clear loss in either group. We retained all initial results. For each projected state the implementation computes a profile for integer ages, lowers any rebound, then lowers younger prices where necessary to bound declines. It interpolates log factors at fractional September ages. This constrains the age effect with other information held fixed. Actual performance, role and availability changes can still move a quote more.

The [Week 14 sweep](week14-smoothness.csv) checks 620 veterans and 87 prospects per format. With the original chain shape, 52 SF and 39 one-QB prices would fall over 5% if age alone advanced one year. All have starting prices below three points. With the limit there are zero rises or excessive declines in the next-year test or over 29,694 adjacent steps from 20 to 41. Changes in the adjustment are smooth even when the denominator is small. The final test used the same holdouts as the initial one. The fixed repair needs a fresh check as new seasons mature.

## Week 14 release candidate

The [five contributions](../ktc/current/pick_values.json) are discounted once, starting in 2027. Compare with published money-weighted pricing. No calendar, scoring or saved simulation update.

|Asset|SF|1QB|
|---|---|---|
|1.01|18.61 → 19.32|17.65 → 18.60|
|1.06|7.45 → 8.32|6.45 → 7.24|
|1.12|5.62 → 6.29|4.22 → 4.72|
|2.06|4.22 → 4.73|3.14 → 3.50|
|Ty Simpson|4.5 → 5.4|2.9 → 3.3|
|Bijan Robinson|25.1 → 23.2|25.7 → 23.9|
|Puka Nacua|22.8 → 20.9|23.0 → 21.1|
|Trey McBride|23.6 → 22.1|15.6 → 14.9|

Absolute KTC gaps move 646.3 → 649.9 on 304 SF matches and 686.0 → 698.6 on 289 in 1QB. Signed gaps move +110.0 → +88.4 and +200.2 → +191.2. KTC is a comparison only.

## Reproduction

Use the [payout study inputs](../money/extension.md#reproduction-and-limits), with the two worktrees side by side. Put this directory and the private explore/payout folder on the Python import path. Use the extended raw panel for backtests. In the private study run the following in order.

1. Run `adjacent_data.py` to reconstruct base and fifth-season forecasts. It checks each dollar benchmark price against the saved control. Keep its cache outside both repos.
2. Run `adjacent_study.py tune` only when intentionally fitting on early data. Then run `adjacent_compare.py`, `guard_check.py early`, `guard_check.py test`, `tilt_adjacent.py` and `calendar_adjacent.py`. The comparisons verify agreement with the earlier ratio results.
3. Run `freeze_adjacent.py` to write both sets of coefficients, then `curve_audit.py`. The portable [inference code](../ktc/career_model.py) must match the private exporter. Only the public version of the frozen coefficients belongs here. The independent private snapshot contains class exclusions.
4. Rebuild prospect prices, boards, Redux and the hub in that order. Run `audit_week.py` with the Week 14 inputs. It checks each exported price against its five annual weights before sweeping ages. The [unit tests](test_transition.py) check forward and backward propagation, zero states, the historical table and the continuous cap.
