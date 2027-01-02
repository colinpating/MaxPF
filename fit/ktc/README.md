# Dynasty Desk · Lifetime prices for players, rosters, picks and trades

[December 24 candidate](../ev/RESULTS.md) · For first through third NFL seasons, adjust RB workload for situational rushing and estimated receiving opportunities before blending. The weekly job downloads public play data, Next Gen Stats rushing and PFR advanced rushing via nflverse. The next three annual prices can move. At the end of the regular season accept Week 18 evidence once all games and weekly stats are final. Keep Week 17 fantasy scoring. Archive schema 3 stores previous-method annual differences for the [rollback review](../SCORING.md).

[Current replacement levels and conversions](#one-price-for-trades-and-the-rookie-draft) · [Career adjustment](#career-pricing--december-19-2026) · [Season PAR](#when-does-a-bust-count)

[Third draft, prices and timing](futures/RESULTS.md) · The publisher exports 180 rights per league. The third draft uses the second draft's historical class curve with equal slot probabilities per round. `pick_values.json` carries annual inputs before timing discounts. Use the sum of `t` and `extra` in `roster_titles.json` for trade prices. `extra` includes both 2032 and 2033 for 2029 picks. The lineup only uses `t`.

[December 20 · provisional QB retention and TE evidence](../young_qb/SECOND.md). Only a player-specific risk withholds a recommendation. See [weekly review](REVIEW.md) before treating a gap as an opportunity.

[December 19 · early rookie checkpoints](../blend/CHECKPOINTS.md). Local `codex/blend-early` stages the bounded Week 1, 4 and 8 update. Week 14 and draft quotes are unchanged. Five-year close decisions improve $6.37 SF and $4.12 1QB with dated priors. Only SF clears zero. Monitor low QB forecasts and retest on new classes.

[Dynasty Desk](https://colinpating.github.io/vibe-projects-hub/dynasty/#trades/packages) hosts the trade calculator, automatic packages and recent league trades. The December 27 migration retired the separate Redux page. Older development notes below describe the historical interface. See [trade exports](page/README.md) for the live workflow.

## Super Dynasty scoring · December 18, 2026

Use the 2028 rule from the first year of every forecast, including 2027. A TE reception scores 1.00 total,
and other catches score 0.50. Since December 25 KTC's side uses its TE+ setting (`compare_ktc.SETTING`), because its
[guide](https://keeptradecut.com/about/tight-end-premium) puts a bonus of half a point a catch there. Die Nasty has no bonus. The historical experiments below
describe their original inputs. See [the rerun](SF_100.md) for calibration, the independent payout check and the draft rollover.

## Career pricing · December 19, 2026

The [one-year review](../longrun/README.md) keeps the five annual PAR forecasts and adds an estimate for years six through ten. From the fifth forecast, `career_model.py` follows the annual distribution of scoring and playing time. An aggregate share from completed careers scales the later years. Apply three quarters of the relative price change, then limit the age effect at a fixed state to a 5% annual decline. The total is allocated over the five price weights. The raw calibrated `tail_points` at the integer age is for diagnostics only.

Keep `adjacent.json` and `career_model.py` paired with the prospect version. Imports require `career-adjacent-2025`. Never apply another multiplier to those rows. Scale historical fallback players before averaging draft slots. The old `career.json` remains for the ratio study only.

## Updating the draft forecast · December 19

[The update study](../blend/README.md) replaces the change of source at game four. Run `prospect_recent.py` after downloading players.parquet and supply its file through PROSPECTS_FILE to both `one_method.py` runs. The merge uses actual NFL draft year and pick. In the price CSV, `prior_weight` applies to annual contributions where both estimates exist, `career_games` counts statistical games and `career_factor` and `tail_points` describe the NFL side before blending. Players without a prior retain the existing NFL eligibility rule. The separate four-game sample for drawing the KTC comparison curve stays fixed.

## Which values reach the page

The same published player and pick streams drive the Desk and Redux. Sum the annual amounts and any later pick years before rounding for display. The KTC dollar equivalent uses the ratio of lifetime dollars to total KTC quotes for assets with both. It conveys relative market demand. The gap subtracts the usual quote at a given model price, estimated from veterans. The trade minimum still uses the original package calculation before display conversion.

The [weekly job](SCHEDULE.md#weekly-price-inputs) runs `player_metadata.py` once, then `one_method.py` once per league.
For rows marked `method=one`, use `t2027` through `t2031`. They include the low-value and relative career adjustments.
The historical `method=old` marker identifies unpriced players. Their annual fields stay blank. A zero is a valid price.
`price_rows.read` validates the same annual amounts for the archive, market and rosters.
`recal.discount` divides by 1.08 per year after 2027 for comparison and roster totals. The roster JSON already contains discounted values.
The trade box reports discounted lifetime prices in dollars. Its separate lineup change covers 2027–31. Expected 2030–31 rookies compete for lineup spots but carry no trade price. MaxPF's simulated title percentages appear separately.

## One price for trades and the rookie draft

Both sides of the blend use the same money-weighted replacement levels in fantasy points per game played. The [cleaned 2015–25 replays](../money/README.md) count $3,700, $1,250 and $500 plus $40 per regular-season high. The display uses dollars throughout. Internally, convert the annual roster fields to dollars by multiplying by 37.

| League | QB | RB | WR | TE | Dollars per PAR | Rookie projections raised by |
|---|---:|---:|---:|---:|---:|---:|
| Super Dynasty | 15.31 | 8.44 | 9.08 | 8.22 | $2.83 | 10% |
| Die Nasty | 17.64 | 9.11 | 9.87 | 7.54 | $3.20 | 10% |

Use full precision from [one_method.LV and RULE](one_method.py) and the prospect model’s `tools/trade_par.py`. SF uses `100` and 1QB uses `50` throughout. The `125` row is historical. On the Desk, the signed points gap subtracts that bar for each game played. Trade PAR floors the season total at zero. The original prospect production grade uses its own research target.

The rate is before the shared small-season correction and career adjustment. It fits replay dollars to observed PAR and applies to every point, played or projected, rookie or veteran. Rookie projections are raised 10% first, about what they ran short by on classes the fit hadn't seen. Rookie receivers get no small-season discount, since theirs had been learned from veterans. Backs taken around the fourth round are then cut up to 30%. [Evidence](../rookie_bias/RESULTS.md). Receivers taken early move by up to 30% for whether their last college season beat their best earlier one, and a sudden jump at an older age is cut by up to 40%. Tight end forecasts count the average of their best and last college seasons, where other positions average every season. Players already in the NFL (classes 2023–26) still mix in draft prices with the earlier 15.9% / 19.3% raise and receiver discount and with tight ends on the pick alone, plus the new cut, because the mixing weights were fitted on those. Refit the weights before the 2027 class plays. The annual blend combines contributions in the same dollar units. The manager’s rookie picks use these prices, while other simulated managers follow consensus. MaxPF simulates title probabilities separately.

- Use `title_tep_sf` for SF with 1.00 per TE catch, and `title_1qb` for 1QB with 0.50. The CSV keeps the column names for compatibility. When `price_unit=payout37`, the two columns are discounted career-adjusted prices in $3,700 units. Multiply by 3,700 for dollars. For internal use only, the `prospect_recent.csv` totals and the ten undiscounted annual fields in both exports use the $37 conversion.
- `pick_values.py` draws the same NFL capital and consensus shifts and averages the annual forecasts of those available. Historical position shares still cover unmodeled players and old exports. Generic 2028 and 2029 picks use historical estimates. Only the forecast seasons still ahead contribute to an updated draft price. Years six and seven use the existing tail estimates. Discount to the start of the page's horizon once.

### Earlier annual title study, before the payout proposal

The private study used 531 players across seven overlapping 2015–21 classes. Each supervised stage held out the test draft class. For the draft return test one manager picked by projected price against eleven managers following a reconstructed order with random scatter, four rounds, 4,000 paired seats per class. These are simulated choices. Signed bias is forecast minus observed. Intervals are paired changes resampling players within rounds or whole classes. Whole classes govern.

|Test|Current → annual|Player 95%|Class 95%|
|---|---|---|---|
|SF trade RMSE|5.685 → 5.584|−.284 to +.047|−.249 to +.038|
|1QB trade RMSE|5.740 → 5.524|−.747 to +.104|−.696 to +.075|
|SF first / all returns|14.52 → 13.53 / 6.51 → 6.25|−3.61 to +1.33 / −1.06 to +.44|−2.27 to +.13 / −.69 to +.12|
|1QB first / all returns|14.22 → 13.89 / 5.85 → 5.71|−1.67 to +.50 / −.65 to +.29|−1.34 to +.37 / −.37 to +.14|

Bias fell +.063 → +.012 and +.047 → +.016. Accuracy versus similar veterans rose 51.35 → 51.90% and 50.19 → 52.21%. Individual yearly PAR is noisier than a typical career profile at the same total. The timing of title points ties. Three RB deletions erased the annual model's SF first-round deficit. The 1QB RMSE gain depends on 2018. This is a consistency decision with uncertain draft downside. Check again after the 2022 class completes five seasons.

### December 18 Week 14 handoff

The comparison holds the December 16 rosters and December 17 KTC and veteran inputs fixed. The main 2027 price averages possible draft outcomes. The second view holds today’s consensus order as the starting point. Each figure discounts the annual values once.

|View|1.01|1.06|1.12|2.06|
|---|---|---|---|---|
|SF main|17.18 → 17.30|6.56 → 7.31|4.91 → 5.36|3.66 → 3.85|
|1QB main|18.80 → 17.49|5.25 → 5.87|3.23 → 3.56|2.27 → 2.49|
|SF current order|19.13 → 19.14|6.32 → 7.01|4.93 → 5.47|4.05 → 4.39|
|1QB current order|19.40 → 17.97|4.54 → 5.26|3.60 → 3.95|2.09 → 2.29|

Ty Simpson moves from 4.2 to 6.1 SF and 0.9 to 1.6 1QB on the roster page. De'Zhaun Stribling loses 0.7 in each. The biggest 2027 board changes are CJ Carr 5.99 → 7.70 and Ryan Wingo 2.31 → 1.57 SF, Trey'Dez Green 1.77 → 3.42 and Jeremiah Smith 21.49 → 19.67 1QB. The same 4,000 simulated drafts per league on the 2027 consensus board changed about 22% and 9% of the manager’s first choices. Generic 2028 picks and veteran quotes match the prior snapshot.

The full seven-class comparison gives no clear draft loss under the whole-class rule. In the more demanding check that removes one class from training and evaluation each time, all seven SF first-round ranges include zero. 1QB four-round returns are lower on two such runs, omitting 2018 or 2020. With export rounding instead of full precision, the 1QB changes are −.95 first and −.29 overall, still inconclusive. Revisit after the next complete class.

## Historical title scale (retired from pricing)

A player-season's title odds: the percentage points it adds to a team's chance of winning the title, from replays of
Colin's leagues (fit/title_value.py and fit/calibrate_levels.py, 2015-2025, 150 drafts x 40 schedules a season). The
same unit as the prospect model and MaxPF: points above the measured level, a season at least zero, at the replays'
straight-line rate (since Dec 8, 2026, replays with weekly waiver pickups: Super Dynasty QB 15.47, RB 9.59, WR 10.16, TE
9.66 with the TE premium, 0.0757 per 100 points; Die Nasty QB 18.59, RB 9.59, WR 10.16, TE 8.42, 0.0940; before, without
pickups: 14.80, 9.02, 9.78, 9.09, 0.0712; 18.02, 9.02, 9.78, 7.77, 0.0862). The projections are then recalibrated to the title odds the
replays measured (`replay_title_odds_<league>.csv`: each player-season's d_title), the yardstick the prospect model's
title odds are fitted to, so veterans, past rookies and 2027 prospects are all in the same unit. Against it the straight
line runs about 10% low in Super Dynasty and about 10% high in Die Nasty (backs and receivers). Five-season title odds
add up 2027-31, each season after 2027 counted 8% less a year (2028 0.93, 2029 0.86, 2030 0.79, 2031 0.74; Colin, Nov
30: a title sooner is worth more, and everything is less certain further out). The rate is a choice, not a fit: KTC's
values follow the five-season totals about as well at any rate from 0% to 20% (R2 0.425 at 0%, 0.422 at 8%, 0.415 at
20%, with the top pulled in, touchdowns at usage and the Marcel-style projection), so the market doesn't pin it down either. Totals fall about 12% for players under 23 and 9% past 30: the
projections already fade older players, so the discount moves young against old only a little.

`curve.py` holds the replays' big-season curve (100 x k x (v / 100) ^ g above lower levels, g 1.72 and 1.77), which
rises faster than points for big seasons. On Nov 29 night the page briefly used it (Colin asked for the stud premium),
then went back: the same curve was tested as the prospect model's target that afternoon (its NEXT_STEPS.md,
"Big-season target") and ranked players' title odds over three seasons slightly worse than the line at the measured
levels (0.660 against 0.685 superflex), because the higher bar already rewards big seasons. `--curve` keeps it.

## When does a bust count?

[December 21 replay and trade checks](../par_floor/RESULTS.md). In the current NFL model, add each game's nonnegative fantasy score, subtract games times the money-weighted bar, then floor that season at zero. A 20 followed by a 4 at a bar of 10 earns 4 PAR. The third fit in one_method measures the game-weighted chance that a **season average** clears that bar. Actual replay payouts can be negative. The 5% limit applies only to changes in the career multiplier when age alone advances.

## One aging method for every position (Dec 17; `one_method.py`; Colin: "every position should age differently but should use a consistent method of evaluating/forecasting that age curve")
- Original Dec 17, 2026 specification. The live levels, rates and prospect updates are described above. Earlier builds kept the old projections in `old_t*` for comparison. The December 27 refresh removed that step. The sections on Marcel, boosted projections, season-by-age correction and the top pull-in describe historical studies.
  The original release left picks and rookies under four games unchanged. The smooth blend now updates the draft contribution.
- The method: four logistic fits a position (plays at all; games; game-weighted probability of season PPG above replacement; margin when
  above), multiplied into points above replacement (PAR). Same inputs and rules everywhere, each position fitted on its own
  players, age only able to lower a fit, no peak age set by hand. The original [started-lineup comparison](../level_check/README.md) and its title-odds slope were superseded by the [payout calibration](#one-price-for-trades-and-the-rookie-draft). The results below retain their historical units.
- (Before the low-value discount, below.) Rebuilt forecasts from base years 2021-24, each fitted on earlier seasons only with the PAR rate also refitted on earlier
  seasons, scored on the 4, 3, 2 and 1 seasons since (discounted), RMSE in value points against the replays, old -> new:
  Super Dynasty 3.298 -> 3.124, Die Nasty 3.183 -> 3.008, better in all four years in both. With the full 2015-25 rate, 3.125
  and 3.006 (95% range of the difference -0.32 to -0.01 and -0.34 to 0.00); on that rate by position in Super Dynasty: QB 4.09 -> 3.67,
  RB 4.43 -> 4.22, WR 2.34 -> 2.35, TE 2.69 -> 2.45; first two seasons 3.77 -> 3.63; mean projection 1.07 -> 1.42 against 1.29
  real. Veterans rise against picks (Super Dynasty's rostered QBs, RBs and WRs +14% to +29%).
- Points a game first, then PAR (Colin, Dec 17: "Would that make more sense"): no change. Points a game fitted on the same inputs,
  with the spread of past misses round it carried over the replacement level, times the same play and games fits: 2021-24 RMSE
  3.126 -> 3.177 and 3.012 -> 3.067, better in 1 and 3 of the nine base years 2016-24; players' order nearly the same (rank
  correlation 0.997). Converting the plain forecast with no spread: 3.217 and 3.079, and 24-32% too little PAR in total over 2021-24, as a
  player forecast just under the level counts for nothing.
- Caveats: the design was picked after seeing these seasons. On 2026 through week 14 it beat the old projections (PAR RMSE
  20.83 against 22.80 and 17.55 against 19.24) and a plain regression did slightly better than either (20.08, 16.77). Locked
  forecasts of Dec 17 are to be scored after week 17. It barely lowers a QB's scoring with age (survivors).
- Low-value seasons (Dec 17, `discounts`; Colin asked for a fix for cheap receivers): WRs projected 0.25 to 1 value point a
  season went on to 0.48 (2016-20) and 0.29 (2021-24) of it in Super Dynasty, 0.43 and 0.29 in Die Nasty. PAR came in under its
  projection, and the replays pay less per point of PAR in small seasons. Under that fit a season worth f < 2 counted
  f x (1 + b(1 - f/2)), b by position from past rolling misses, zero unless two standard errors from zero: Dec 17, WR -0.92 and
  -0.91, TE -0.18 and -0.37, QB and RB none. Chosen on 2016-20, confirmed on 2021-24. All players' RMSE: Super Dynasty 4.624 -> 4.609 and
  3.126 -> 3.114, Die Nasty 4.271 -> 4.239 and 3.012 -> 2.998, better in all nine base years in both; cheap WRs 2021-24 1.91 -> 1.55
  and 1.77 -> 1.35. They still ran high (0.62 and 0.63 of the corrected projection). Rookies drafted in rounds 1-2 fell well short even
  so; the few third-rounders beat theirs (Godwin, Collins; 13 forecasts), so no exception was made. Super Dynasty TEs got slightly worse (2.452 -> 2.456).
- Tried for the same problem and left out: each position's bar refitted from the replays (better in 12 of 18 league-years),
  a convex points-to-value curve, one rate a position, refitted age and draft factors (worse), expected points (-0.1% to -0.4%),
  contracts (worse), snap shares (Super Dynasty 2021-24 cheap WRs 1.91 -> 1.80, everyone slightly worse), and a blend with boosted trees.
- Pure machine learning (Dec 17; Colin asked): 60 boosted-tree versions, chosen on 2016-20, Super Dynasty. The best missed by 4.674
  against 4.609 there and 3.152 against 3.114 on 2021-24, behind in all four years. Averaged half and half with this method: 3.119.
- To go back: remove the two `one_method.py` lines from `refresh.sh` and rebuild. For the discount alone, drop `b = discounts(...)` in `main` and the line after it.

## Archived research from before the current pricing method

The dated experiments below retain their original units and methods. For current prices use the [live table](#one-price-for-trades-and-the-rookie-draft) above. Tree weights describe earlier comparisons only.

## Replays with waiver pickups (Dec 8; Colin: "Hmm ok rebuild but make sure this makes sense")
- MaxPF's replays now give every team a weekly waiver pickup at each position, set so replay teams start pickups as often
  as the real leagues' teams (fit/README.md, "Replacement levels with waiver pickups"). Rebuilt on them: the levels and
  rates above (`dynasty_title.py`, `pick_values.py`), `replay_title_odds_<league>.csv` (each player-season's title odds
  from the new replays), the contender edge (`fit/leagues/<league>_contender.json`, unchanged within its ranges),
  `rookie_shares_<league>.json` (within 0.01) and, through `refresh.sh`, the season-by-age correction and the top
  pull-in (five-season totals above 15: x 0.426 -> 0.362 in Super Dynasty, 0.557 -> 0.508 in Die Nasty).
- Why numbers fall: with the wire there, a middling season adds less (in the replays a 1QB QB at 18-20 a game 1.65 ->
  1.25 points of title odds, an RB at 10-12 1.92 -> 1.53 in superflex) while a top season adds the same (RBs at 16+ 11.1
  -> 11.1). Before the pull-in a star barely moves (Jahmyr Gibbs 30.6 -> 30.1); the stronger pull-in, fitted on the new
  replays, takes 5-10% off the top (Gibbs 22.5 -> 20.7 on the page). 1QB QBs near the line move most (Mahomes 6.9 -> 5.2,
  Lawrence 5.5 -> 3.7, Goff 4.0 -> 2.3). Picks fall 3-15%, later picks most (Super Dynasty 2027 1.01 23.3 -> 22.5, 1.06
  8.2 -> 7.5, 3.06 3.0 -> 2.6). Colin's: Jeanty 18.5 -> 17.5, Jonah Coleman 12.3 -> 11.1, Olave 8.8 -> 7.6 (Super
  Dynasty); Mahomes 6.9 -> 5.2 (Die Nasty).

## The prospect model on five seasons (Dec 8; Colin, of the prospect model's five-season numbers: "Everywhere?")
- The NFL prospect model's target became a player's first five NFL seasons, each after the first counting 8% less (the
  discount here), on Dec 7 (its NEXT_STEPS.md). Its title odds cover that window now, so the page takes them as they
  are. A 2027 pick spreads its player's five-season number over 2027-31 by how past rookies' value ran season by season
  at his position (first four rounds of the rebuilt drafts: each season against the five together, discounted, so the
  discounted seasons add back up to the model's number), in place of three seasons plus seasons 4 and 5 from past
  rookies. 2025-26 rookies with fewer than 4 NFL games spread theirs by `rookie_shares_<league>.json`, each season now
  against the first five together, discounted (refitted; the old shares rescaled, to within 0.0001).
- MaxPF's data/prospect_model_2027.csv was re-exported with them (five-season values and title odds, and the prospect
  model's Dec 7 board: 95 prospects, real birth dates), and data/rookies_2027.csv with its NFL slots (the consensus
  order is unchanged and matches the prospect model's 2027 class tab).
- The Dec 8 build (which also adds week 13's games): 2027 picks in discounted five-season title odds, Super Dynasty
  1.01 19.0 -> 19.8, 1.02 10.7 -> 10.8, the rest of round 1 up 0.2 to 0.6, all 48 spots +4.7%; Die Nasty 1.01 18.1 ->
  19.8, 1.03 9.4 -> 10.7, all +5.9%. 2028 picks don't change. The rookies valued from the prospect model moved under a
  point (Ty Simpson 4.0 -> 5.0 in Super Dynasty; most others down 0.1 to 0.4).
- Past classes on five seasons (2015-21 in the replays), the model's title odds against what the replays measured:
  about right on average (1.00 in both leagues), but by position its 20 highest projections ran high for WRs (they
  went on to 0.75 of theirs in both leagues) and TEs (0.78 Super Dynasty, 0.85 Die Nasty) and low for QBs (1.25,
  1.73); RBs about right (1.07, 1.03). Over three seasons (2015-23) the WR and TE tilt was smaller (WR 0.90, 0.82; TE
  0.97, 1.06) and the QB one the same (1.24, 1.76). The prospect model turns value into title odds with one curve per
  league for every position. A factor per position on that curve, tested the same day (its explore/title_position.py),
  evens the positions out held out but makes players' title odds less accurate (squared error +5% in both leagues), so
  it stays out; the page notes the gap.

## MaxPF's season weights (Dec 1; `weights_test.py`, `dynasty_title.py --weights=321` for the old)

Colin asked whether MaxPF weights past seasons differently from the trade check and whether that's justified (MaxPF's
fit/README.md, "Past seasons' weights": for next season MaxPF's fitted decay beats 3:2:1 held out; further out no
weighting wins), then: "I think we should use the maxpf weights everywhere for consistency if it doesn't make things
worse." The Marcel-style level, the level the boosted model sees and the QBs' recent seasons held flat now weight the
base season and the two before 1 : d : d^2 by games, d by position from MaxPF's next-season model for the week the base
seasons are cut at (at week 12: QB 0.40, RB 0.34, WR 0.46, TE 0.39; 3:2:1 is 0.67 and 0.33). The pull toward the
typical level stays four games of the latest season. Held out (base seasons 2014-2020, players in ten groups, the
page's whole chain refitted a base season at a time), against 3:2:1:

| League | Trade accuracy | Squared error | Rank |
| --- | --- | --- | --- |
| Super Dynasty | 86.67% to 86.84% (+0.17pp, -0.05 to +0.40; better in 90% of resamples) | -0.5% (-1.6 to +0.8) | 0.559 to 0.562 |
| Die Nasty | 86.73% to 86.96% (+0.24pp, -0.01 to +0.50; 94%) | -0.6% (-1.9 to +0.8) | 0.492 to 0.498 |

By position, backs gain most (trade accuracy +0.5pp and +0.7pp), tight ends a little, receivers even, quarterbacks lose
a little (-0.5pp and -0.3pp). The boosted model's other inputs (usage, games, contract) still see each season
separately; MaxPF's own boosted models sum usage 3:2:1 as inputs, which they learn to weigh themselves.

## Ten seeds, and older quarterbacks (Dec 2; `seeds_test.py`, `qbflat_test.py`)

Colin, on Antonio Williams, Jeanty and Dak looking high: "Yes what's the seeds again? Ok test both. I feel like 17ppg for
dak not as good as this value suggests."

**Ten seeds (in the page since Dec 2).** The boosted model grows each of its 500 trees on a random 80% of past
player-seasons and of its inputs; the seed fixes those draws, and one draw can move a player by a point or two. The
page's boosted half is now the average of ten fits (seeds 7-16; `--seeds`). Held out, through the whole chain
(`seeds_test.txt`): Super Dynasty trade accuracy 86.80% to 86.82%, squared error -0.3%; Die Nasty 87.02% to 87.07%,
+0.1%. The held-out check behind the chain stays one fit (`--check-seeds`): the chain fitted on it and applied to
ten-seed projections scored the same (+0.03pp both leagues), and a refresh takes about as long as before. On the page:
Antonio Williams 14.8 to 12.4, Jeanty 18.4 to 18.1, Dak 16.9 to 16.8, Coleman 11.0 to 11.3 (Super Dynasty).
(The seed spreads first quoted to Colin for Williams, Jeanty and Dak came from fits that didn't treat position as a
category, so they were off; Coleman's were right.)

**Older quarterbacks (no change).** A quarterback's projection is 70% the blend and 30% his recent level held flat, and
the flat part doesn't age him. Held out, through the chain (`qbflat_test.txt`), none of these beat it: the flat level
aged with MaxPF's quarterback curve (which is nearly flat: -0.7% a year to 33, then even, for quarterbacks who keep
playing), the same with its share re-chosen, the share fading with age, the flat part shrinking each season ahead, no
flat part (Super Dynasty -0.19pp trade accuracy, +1.4% squared error), and every season of quarterbacks past an age
trimmed (the best: 34 and older times 0.8, chosen in every season, -0.1% squared error and even on trade accuracy; with
a wider grid the age wandered from 33 to 36 and the gain went). Quarterbacks 34 and older did come in under their
projections (Super Dynasty: projected 6.56, measured 5.34), but trimming them didn't rank anyone better, and Dak is 33.
His value rests on his season: 21.9 points a game through week 12, third among quarterbacks (2025: 18.5, with 30
touchdowns where his usage predicted 41).

## The boosted share through the season (Dec 2; `cut_test.py`, `dynasty_title.py --week=N`)

Colin, on the weekly refresh: "And it's calibrated specifically on week 12? Is that logical for something we'll continue
to update every week?" The fitted parts already follow the week: each refresh cuts every past base season at 2026's
latest week (`nflweek.py`) and refits the boosted model, the held-out check and the calibration chain there. What had
been chosen once, at week 12 on Nov 30, was the boosted share (0.5), the quarterbacks' 70:30 and the tree settings. Then,
on the first result: "I guess I could imagine a more dynamic blend between the boosted and the marcel as Marcel gets
more data ... Instead of fixed 50/50."

`dynasty_title.py --week=N --boost=0|1` writes the held-out check (base seasons 2014-2020, players in ten groups) with
every base season cut at week N, for the Marcel-style half alone and the boosted half alone; any share in between is the
straight mix of the two (checked: the page's own run at week 12 matches the mix exactly). `cut_test.py` puts every
version through the whole chain, refitted a base season at a time, at weeks 3, 6, 9, 12, 15 and 17 (17 is the whole
fantasy season, where the page sits from late December until the next season starts). Trade accuracy (`cut_test.txt`):

| Week | 3 | 6 | 9 | 12 | 15 | 17 |
|---|---|---|---|---|---|---|
| Super Dynasty, 50/50 | 85.65 | 85.76 | 86.31 | 86.80 | 87.20 | 87.27 |
| Marcel-style alone | 85.42 | 85.49 | 85.92 | 86.39 | 87.05 | 87.39 |
| Best share | 0.3 | 0.4 | 0.4 | 0.5 | 0.3 | 0.1 |
| Die Nasty, 50/50 | 85.74 | 85.75 | 86.64 | 87.02 | 87.13 | 87.41 |
| Marcel-style alone | 85.48 | 85.35 | 86.02 | 86.49 | 86.85 | 87.33 |
| Best share | 0.3 | 0.5 | 0.6 | 0.4 | 0.5 | 0.2 |

- The boosted half adds most mid-season (+0.4 and +0.6 points over Marcel alone at weeks 9-12) and fades as the season
  completes (+0.15 and +0.28 at week 15, -0.13 and +0.07 at week 17): from week 12 on the boosted model alone stops
  improving while Marcel keeps going. Its usage inputs know more than a partial season of points; a whole season of
  points knows about as much.
- Through week 15 the best share is flat around 0.4-0.5 (the best within 0.05 points of half and half), and choosing it
  from the data, week by week or as one line through the season, only added noise (-0.01 to -0.08 points held out).
- At week 17, 0.2-0.3 beat 0.5 in both leagues, squared error -0.7% in both. Chosen on the other base seasons, a line
  from 0.5 at week 12 to a share at week 17 picked 0.2 or 0.3 for every held-out season: trade accuracy +0.17 and +0.04
  points at week 17 (week 15: +0.02 and -0.05), nothing before. With 0.25 (chosen on all seasons, so a little
  flattering): +0.20 (+0.03 to +0.37, better in 98% of resamples) and +0.10 (-0.10 to +0.30, 80%), squared error -0.8% and
  -0.7%.
- By player (Colin's "as Marcel gets more data", inside a week): one share for players with less data behind their level
  (weighted games below the week's median among the tested), another for the rest. The choices leaned the way expected
  (0.5-0.75 for less data, 0.25-0.5 for more), but held out it did nothing reliable: +0.05 points on average over the six
  weeks in Super Dynasty, -0.02 in Die Nasty, no week better in both. The boosted model already sees games, seasons and
  availability.
- Quarterbacks' 70:30 holds at weeks 12 and 17 (chosen on the other seasons: -0.02 to -0.06).
- Tree settings at week 17 (`boosted.ALT`): smaller trees +0.02 and +0.12 at 50/50, bigger +0.03 and -0.13; with the
  share at 0.2-0.3 both tie the page's trees in Super Dynasty. Not changed.

**In the page since Dec 2** (`boosted.share_at`): half and half through week 12, then a straight line to a quarter at
week 17 (0.45, 0.4, 0.35, 0.3 for weeks 13-16) and a quarter through the offseason; `--boost=w` still fixes it. Nothing
changes through week 12, so today's values stand. Every week now says its share on the page. Week 17 also takes MaxPF's
whole-season decay for the season weights (before, two thirds of it and a third of week 15's; `maxpf_decay`).

## Young players' calibration eased at the top, and smaller trees (Dec 2; `calib_test.py`): no change

Colin, on Antonio Williams (a 3rd-round rookie WR at 7.3 points a game; 12.8 in Super Dynasty, 13.3 in Die Nasty): "I'm
still thinking something about Antonio Williams boost seems wrong." His inputs check out against nflverse (11 of 11
games, pick 71, 16% of Washington's targets, 49 air yards a game, a rookie deal 24% guaranteed). Marcel gives him 2.5
over five seasons, the boosted half 14.2, mostly for playing every game (at a typical rookie's 9 of 11: 5.6), his
scoring for a rookie (a typical rookie's 4 points a game: 2.8) and his usage (typical: 7.8), with some noise (22%
guaranteed instead of 24%: 11.5; the ten seeds 11.0-18.8). Playing every game is a real signal: held out, rookie WRs at
6-9 points a game who had played every game by week 12 averaged 5.5 over the next five seasons, those who hadn't 0.6.
But held out at week 12 the young players (first two NFL seasons, picks 33-140) the 50/50 rated highest came in under
their calibrated values (top quarter: Super Dynasty 17.0, actual 13.3; Die Nasty 16.8, 15.2) and the lowest over:
`recal.factors` scales every young player in a draft round by one ratio of sums. Then Colin: "Yes" to testing "an
adjustment that eases off for young players already projected high, plus the steadier trees".

Held out (base seasons 2014-2020, players in ten groups, each version's whole chain refitted a base season at a time,
its setting chosen on the other seasons; `calib_test.txt`), trade accuracy against the page in points, Super Dynasty at
weeks 12 and 17, then Die Nasty:
- the round factor fading as a young player's projection grows, refitted so each round's total still matches: -0.05,
  -0.07; -0.10, -0.09
- the same without the refit (the round factor only faded at the top): -0.01, -0.03; -0.01, -0.04
- young players' own top pull-in (a knee of 4 chosen nearly every time): +0.02, -0.02; +0.05, +0.15, squared error +0.6%
  in Super Dynasty
- both: -0.05, -0.02; -0.12, +0.09
- smaller trees (`boosted.ALT['small']`, the page's chain): -0.05, -0.02; -0.06, +0.08; with the taper -0.13, -0.07;
  -0.21, 0.00

None is better in both leagues. Pulling the top young players down also moves players who were right (the young top
pull-in lifts the second quarter past what it produced), and the top quarter is about 50 player-seasons a league, a few
big careers either way. Williams under them: Super Dynasty 10.6-11.9 (page 12.8), Die Nasty 11.5-12.3 (13.3). The page
stays.

## A monotone boosted half (Dec 2; `mono_test.py`): no change

Colin, on Antonio Williams (14.2 in the boosted half) and Malachi Fields (3.7), near twins (3rd round, every game, 7.5
and 7.3 points a game, the same rookie contract): "But like so has Malachi fields right". The gap is small differences
multiplied by the trees: Williams 0.9 years younger (x1.3), 16.3% of Washington's targets against Fields' 14.7% of the
Giants' (x1.3), 49 air yards a game against 72, which counted against Fields (x1.34), and noise (half a point of
guaranteed money and one pass attempt, x1.15). Williams' boosted half is more than double every other rookie WR's,
Carnell Tate's (4th overall, 10.2 a game: 6.3) included. Monotone constraints (more production, usage, availability,
guaranteed money or team scoring never lowers a projection; an older age or a later pick never raises it) took him to
7.7 (seeds 7.3-8.2), Fields to 4.4 and the first- and second-round rookies to 7.5-8.2. Held out at week 12
(`mono_test.txt`), trade accuracy against the page (Super Dynasty, Die Nasty): all those constraints -0.44 and -0.33
points, squared error +2.3% and +2.9%; production, receiving usage, age and pick only -0.36 and -0.34; receiving usage
only -0.07 and -0.16 (+0.5%, +1.4%); none better with its own share. What they forbid carries signal on average. And
when the boosted half runs far above Marcel for a young player, it has been the closer of the two: held out, young
players whose boosted half was 2-3 times Marcel's went on to 12.7 in Super Dynasty (boosted 8.1, Marcel 3.3, the page
9.6) and 10.1 in Die Nasty (7.4, 3.0, 6.8), 24 players each; 3 times or more, 11.2 (9.2, 2.3, 10.1) and 6.2 (6.0, 1.2,
4.5), 6 and 8 players. The page stays: near twins can land far apart on it, but the boosted half's big calls on young
players have held up, and the page has run below them.

## Antonio Williams' precedents (Dec 2)

Colin: "Who are the precedents that are skewing the boost up by so much for players with Antonio Williams profile". Rookie
WRs at week 12 who had played every game at 6-9 points a game: 32 from 2013-2024 base seasons. Most did little (median
0.6 a season in title odds, the line); the top five made 58% of the group's total: Tyreek Hill 2016 (6.5 a season),
Jaxon Smith-Njigba 2023 (6.3, two seasons so far), DeAndre Hopkins 2013 (5.6), A.J. Brown 2019 (4.5), Jarvis Landry 2014
(2.9); then George Pickens, DJ Moore and Rashee Rice (2.1-2.7). The boosted half refitted without them: Williams 14.2 ->
12.4 (without Hill, Smith-Njigba, Hopkins), 11.2 (the top five), 9.0 (the top eight); Malachi Fields 3.7 -> 3.0-3.4. The
hits were mostly 21 to 22 1/2 with 25-55 air yards a game; the misses lean older deep threats (Valdes-Scantling,
Callaway, Mooney, Gabriel, John Brown: 64-90): Williams (22.1, 49) looks like the hits, Fields (23.0, 72) the misses.

## Snap shares (Dec 2; `snap_test.py`): no change

Colin: "What data are we using for playing time": games with a stat line (a target, carry or pass attempt) in nflverse's
weekly player stats and the usage in them; no snaps, routes or injury reports. Then "Ok" to adding snap share.
`boosted.SNAP_FEATS` (`dynasty_title.py --snaps`): Pro Football Reference's offensive snaps (nflverse snap counts, 2013
on, mapped by pfr_id; `download.py` fetches them now): his share of his team's offensive snaps in the games he played,
this season and 3:2:1 over three like the usage, and his games with a snap this season. Held out (`snap_test.txt`),
trade accuracy against the page: Super Dynasty -0.12 and -0.07 points at weeks 12 and 17, Die Nasty -0.02 and -0.02;
squared error +0.3% to +0.4% (Die Nasty week 17 -0.1%); with its own share no better. Targets, shares and air yards
already carry it. This year's rookie WRs barely move: Williams 14.2 -> 13.7 in the boosted half at 67% of Washington's
snaps, Fields 3.7 -> 3.4 at 79% of the Giants'. The page stays.

## Contracts in the boosted half (Dec 2; `contract_test.py`, `dynasty_title.py --drop=contract`): dropped

Colin: "I don't get why contracts helps if they're all basically on rookie contracts when this model is being used". The
page values everyone: of the 733 players it projects now, 485 are on veteran deals (57% of the page's value, 79 of its
top 150). Held out again on today's page (`contract_test.txt`; trade accuracy against the page, Super Dynasty weeks 12
and 17, then Die Nasty):
- without the contract inputs: -0.02, -0.08; -0.08, -0.06 (squared error 0.0% to +0.8%);
- the contract's type only (rookie deal, veteran deal or none on file; no cap share, years left or guaranteed share):
  -0.04, -0.01; +0.09, -0.02 (squared error 0.0% to +0.2%). A tie.
The terms add nothing now (on Nov 30, against the page then, the group was worth +0.19 and +0.08). What matters is
whether a player has an NFL contract on file at all: without that, the few who don't (40-62 held-out player-seasons a
league, fringe players) come out far too high (their squared error +40% to +175%). Dropping the terms would move the
boosted half (five seasons, Super Dynasty) for some veterans: Brock Purdy 14.7 -> 10.4, Ashton Jeanty 17.0 -> 14.1,
George Pickens 15.6 -> 20.5, Trey McBride 12.9 -> 16.9, Joe Burrow 8.0 -> 12.0, Puka Nacua 21.3 -> 25.0; Antonio
Williams 14.2 -> 13.4.

Colin: "Why would they not have a contract at all? Every player has a contract". Right: "none on file" is a gap in the
data. OverTheCap's history (nflverse) misses 24-29% of 2013-2014 player-seasons' contracts, 17% of 2015's, 9% of
2016's, 1-2% after and none since 2022, mostly undrafted and minimum deals (Jonas Gray, Branden Oliver, Larry Donnell,
Matt Asiata: their first deal on file is a later one); and 7% of its rows lack the NFL id it is joined on though they
carry OverTheCap's own (Kerryon Johnson, Dwayne Haskins, Tarik Cohen, Preston Williams). In the early seasons a missing
contract mostly marks a fringe player, which is all that flag was doing; no player on the page today is without one.
Scored only on player-seasons with a contract on file (`contract_test.py --on-file`), against the page: without the
contract inputs +0.10, -0.05; +0.04, -0.02 (squared error -0.6% to +0.3%); the type only -0.04, -0.00; +0.10, -0.02. A
tie either way: the contract inputs add nothing for players like today's. Dropped from the boosted half on Dec 2
(Colin: "Ok"; `boosted.CONTRACT_FEATS`, `dynasty_title.py --contracts` puts them back). Page values on the same data,
before -> after (`switch_compare.py`): Super Dynasty, players worth 1+ change 0.32 on average; up Parker Washington 6.8
-> 9.1, Isaiah Likely 8.4 -> 10.0, George Pickens 16.2 -> 17.7, Puka Nacua 20.3 -> 21.8, Sam LaPorta 9.1 -> 10.4, Trey
McBride 20.5 -> 21.6; down Omarion Hampton 12.2 -> 10.4, Quinshon Judkins 13.6 -> 12.4, Kenneth Walker III 13.4 -> 12.3,
Jonah Coleman 11.3 -> 10.3, Ashton Jeanty 18.1 -> 17.1, Antonio Williams 12.4 -> 11.6, Brock Purdy 15.0 -> 14.3. Die
Nasty alike (0.36 on average; Washington 6.8 -> 10.2, Pickens 16.0 -> 17.6, Hampton 11.4 -> 9.6, Purdy 8.0 -> 7.0).
Young backs on first- and second-round deals come down, cheap productive receivers and tight ends go up.

## The old projection, the baseline since Dec 17 (Nov 30, evening: Marcel-style and a boosted model, every position; the share by week since Dec 2)

Colin: "Yes put the mix in"; "if rb is a tie I'd rather keep everything on the same basis". Every position, RBs too,
is half the Marcel-style projection (below) and half a boosted tree model (`boosted.py`: LightGBM, tweedie loss, one
model for every position and season ahead, fitted on base seasons 2013-2024 cut at the week 2026 is at; since Dec 2 the
boosted share falls after week 12, above). The boosted model sees the
levels, this season's and the two before's points a game, games, availability, age, NFL seasons, draft pick, usage
(expected points, targets, carries, air yards, rushing and passing, his shares of his team's) and his team's scoring
(until Dec 2 also the contract in force: cap share, years left, rookie deal, guaranteed share; dropped, below). QBs still
mix in 30% recent seasons held flat; players hurt all of 2026 so far keep the Marcel-style projection alone (the
boosted model never saw a base season without games). `dynasty_title.py` now writes its held-out check in the fair
tests' design (base seasons 2014-2020 held out one at a time, players in ten groups) and fits the season-by-age
correction and the top pull-in on it (`recal.fit_chain` -> `season_age_<league>.json`), so the calibration is always
the projection's own and the one that was tested; backs get their own age multiplier (below, "Fair tests"). Held out
against the page before (Marcel-style with comparable backs): trade accuracy 85.8% to 86.7% in Super Dynasty and 85.9%
to 86.7% in Die Nasty, squared error -3.9% and -4.3%. Biggest moves from the change, Super Dynasty: Antonio Williams 4.6
to 13.1, Omarion Hampton 10.4 to 14.7, Christian McCaffrey 8.5 to 6.2 (backs near 30, below), Bijan Robinson 16.5 to 20.0, Patrick Mahomes
12.2 to 15.6; De'Von Achane 15.1 to 9.9, Trey McBride 24.3 to 20.7, Jonathan Taylor 11.1 to 7.6, Bucky Irving 15.5 to
12.1, Jaxon Smith-Njigba 21.7 to 19.4 (Die Nasty: Puka Nacua 20.4 to 25.9, Bijan 16.4 to 22.4; Achane 15.3 to 9.2). 23
of 279 players valued from NFL play moved 2 or more, the median 0.3. The rebuild also took in week-12 games that the
morning's data lacked for some teams (nflverse's 2026 file): a few 2026 rookies reached 4 games and went from the
prospect model to their NFL play (Jordyn Tyson 12.0 to 2.1, Fernando Mendoza 7.4 to 3.1), Carnell Tate 7.2 to 9.7,
Tyler Shough 8.6 to 8.2.

## Before: Marcel-style for QBs, WRs and TEs, comparables for RBs (Nov 30, morning)

Colin: "is Marcel style projection better than the comp style we use?", then "Ok yes please". QBs, WRs and TEs are
projected Marcel-style (`dynasty_title.marcel_fit`, `marcel`): for each season ahead, least-squares fits on every
player at the position, base seasons 2013-2024 with the outcome season complete, turn his level (3:2:1, pulled toward
the typical level by 12 weighted games, touchdowns at usage) and age into points a game (seasons of 6+ games), and his
availability, age, age squared and level into games (0 for those out of the league); title odds are games x the line's
title odds a game above the level, points a game spread normally by the fit's residual. RBs stay on the comparables
(below), which ranked them better. QBs still mix in 30% recent seasons held flat. Held out (`marcel_check.py`,
`horizon_check.py`), 2016-2020, five seasons after recalibration: 0.590 against 0.573 for comparables everywhere in
Super Dynasty, 0.526 against 0.515 in Die Nasty; squared error with the top pulled in 63.1 against 68.0 (54.2 against
57.0). Three seasons over 2016-2022 against the measured title odds before recalibration, a tie (0.566 against 0.562;
0.498 against 0.497): QBs better (0.610 against 0.596; 0.541 against 0.495), WRs and TEs the same. Marcel for RBs too
ranked them worse in every test (five seasons 0.523 against 0.528, 0.490 against 0.503; three seasons 0.493 against
0.521, 0.456 against 0.492). `--comps` runs the comparables for everyone. Biggest moves in Super Dynasty: Trey McBride
19.2 to 24.2, Brock Bowers 16.5 to 20.2, Jaxon Smith-Njigba 17.8 to 21.3, Amon-Ra St. Brown 13.8 to 16.2; young WRs
and TEs down (Kenyon Sadiq 7.6 to 4.3, KC Concepcion Jr. 7.2 to 4.9, Emeka Egbuka 8.0 to 6.0).

## Files

- `curve.py`: the curve above.
- `one_method.py`: current veteran values and low-value adjustment.
- `price_steps.py`: what builds each price, for the Desk's player pages (December 26). It asks the live forecast about a typical
  player at the position who scores what he does, then puts back his own age, draft pick, catches, games and this season
  against last, then the starting job, usage and draft estimate added after the forecast. The last step has to be the published
  price. The refresh runs it after `one_method.py`, and a failure only leaves the chart out. `tools/copy_redux.py` puts the
  steps in the basis files.
- `boosted.py`: the boosted part of the earlier projection (above): features, settings, player groups, its share by week
  (`share_at`); shared by `dynasty_title.py` and `fair_test.py`.
- `calib_test.py [weeks]`: young players' calibration eased at the top and smaller trees, held out (above, "Young
  players' calibration eased at the top"); results in `calib_test.txt`.
- `mono_test.py [weeks] [--gbm=mono|mono_core|mono_usage] [--disagree]`: the boosted half with monotone constraints,
  held out (above, "A monotone boosted half"); results in `mono_test.txt`.
- `qb_test.py`: his team's quarterback in the boosted half (now; and the next season's week-1 passer), held out (above,
  "His team's quarterback"); results in `qb_test.txt`.
- `qbjob_test.py`: a quarterback's own job (his role now; next season's week-1 starter) as boosted inputs and as a
  multiplier, held out (above, "A quarterback's own job"); results in `qbjob_test.txt`. `dynasty_title.py
  --starters=<csv>` put the multiplier in the old page. `next_starters.py` replaced it on December 27.
- `qbstart.py <sf|1qb> <week>`: each QB's chance of starting week 1 next season (above); `qbstart_test.py` puts it in the
  trade check, held out (no gain); `qb_start_chance_2027.csv`, today's chances, to start the offseason starters list.
- `ktc_history.py <sf|1qb> --base=Y --week=N --ktc0=<ktc.csv> --ktc1=<ktc.csv> --check=<check.csv> [--starters|--startprob]`: the page rebuilt as
  of a past date against KTC that day and a year later, from the KTC scraper's git history (above, "KTC a year
  later"); results in `ktc_history.txt`.
- `snap_test.py [weeks] [--now]`: snap shares in the boosted half, held out (above, "Snap shares"); results in
  `snap_test.txt`.
- `contract_test.py [weeks] [--now] [--on-file]`: the boosted half without its contract inputs and with the contract type
  only, held out, overall and by contract type (above, "Contracts in the boosted half"); results in `contract_test.txt`.
  `switch_compare.py`: page values with and without them on the same data (after `dynasty_title.py sf|1qb` and
  `dynasty_title.py sf|1qb --contracts`).
- `cut_test.py [weeks]`: the boosted share, the QBs' mix and the tree settings with every base season cut at weeks 3-17
  (above, "The boosted share through the season"), from `dynasty_title.py --week=N --boost=0|1 --seeds=1` runs (and
  `--gbm=small|big`); results in `cut_test.txt`.
- `dynasty_title.py [sf|1qb] [--boost=w] [--comps] [--tdreg=w] [--tdskip=RB,...] [--curve] [--week=N]`: since Nov 30,
  evening, Marcel-style for every position mixed with `boosted.py` (above; half and half through week 12, a quarter
  boosted by week 17, since Dec 2); writes its held-out check (2014-2020, players in
  ten groups) and `season_age_<league>.json`. From Nov 30 morning to evening, Marcel-style for QBs, WRs and TEs; before,
  and for RBs until the evening: each player's title odds 1-5 seasons ahead from comparable players at his
  position, seasons 2013-2025, weighted by closeness in points a game (last three seasons, 3:2:1), age and share of games
  played. Since Nov 30 (Colin: Jonah Coleman, a 4th-round rookie with six games at 14.9 a game, came out the No. 2 back
  at 20.5): every past base season is cut at week 12, where 2026 is, so comparables have as many games behind their
  numbers; and each player's points a game are pulled toward the position's typical level by 12 weighted games (four
  games of the latest season), so Coleman's 14.9 counts as 12.0. Tested held out (2016-22, the same players, against
  the replays' measured title odds): ranking accuracy unchanged (0.558 Super Dynasty with or without the pull, 0.485
  against 0.487 Die Nasty), while players with short runs and high levels (few of them), over-projected by a fifth to a
  third against everyone else before, come out within about a tenth in Super Dynasty and a fifth in Die Nasty; a heavier
  pull ranked no better. Touchdowns at what usage predicts (Nov 30, Colin: "look at available research"): touchdowns
  are the noisiest part of fantasy scoring and expected touchdowns from usage hold up better year to year (PFF found
  them stickier than actual touchdowns; Mike Clay's yearly touchdown-regression lists at ESPN), so for QBs, WRs and TEs
  the level counts touchdowns at ffopportunity's expected touchdowns (outcomes stay actual; `--tdreg`, `--tdskip`).
  Held out on the same players (selected on actual points, `level_sel`): three seasons 2016-2022 0.659 to 0.663 in
  Super Dynasty and 0.632 to 0.639 in Die Nasty (QB 0.619 to 0.629 and 0.484 to 0.535, TE 0.601 to 0.621 and 0.542 to
  0.555, WR 0.707 to 0.710); five seasons 2016-2020 after recalibration 0.567 to 0.573 and 0.504 to 0.515, above zero
  in 96% and 98% of resamples. RBs lost with it (0.653 to 0.634), so they keep actual touchdowns. Biggest moves in Super
  Dynasty: Matthew Golden 8.7 to 14.3, Malik Nabers 9.4 to 11.9, Jayden Daniels 11.5 to 13.7; Tee Higgins 8.0 to 4.9,
  George Kittle 8.4 to 5.8, Joe Burrow 14.9 to 12.4. KTC follows our totals less closely with it (R2 0.48 to 0.42).
  Marcel-style against the comparables (Nov 30, Colin: "is Marcel style projection better than the comp style we
  use?"; `marcel_check.py`): his level plus an age adjustment for points a game (Mr: the level's coefficient fitted
  too, i.e. pulled further toward the middle), games from his availability, age and level, title odds from those,
  every piece fitted by position on the other base seasons. Held out 2016-2020, after recalibration: five seasons Mr
  0.587 against 0.573 for the comparables in Super Dynasty, 0.525 against 0.515 in Die Nasty (better in 100% and 97% of
  resamples), three seasons 0.557 against 0.549 and 0.495 against 0.490; most of it at QB and TE, RBs a little worse.
  It puts the top too high (top 6 a season at 0.66 of projection), but with the top pull-in refitted for it its
  squared error is 62.7 against 68.0 (53.6 against 57.0) and the top 6 come in at 0.97 (0.95). Adopted Nov 30 for
  QBs, WRs and TEs, RBs on the comparables (see "The projection" above).
  Tried and dropped: expected points from usage in the level, and draft pick or games played as
  comparable dimensions (none ranked better). Quarterbacks mix the comparables with their recent seasons held flat,
  70:30 (Nov 30, Colin: "suggest and test more improvements"): against the replays' title odds QBs ranked 0.561
  (comparables) and 0.543 (recent form) in Super Dynasty, 0.574 mixed; 0.411, 0.435 and 0.440 in Die Nasty; no gain at
  other positions. Held out by base season 2016-2022, the three-season projection ranks players at 0.66 against 0.57
  for holding the last seasons flat in Super Dynasty (QB 0.62 and 0.59, RB 0.65 and 0.55, WR 0.71 and 0.61, TE 0.61 and
  0.54) and 0.63 against 0.55 in Die Nasty. Outputs: `dynasty_title_2026-11-30.csv`, `dynasty_title_1qb_2026-11-30.csv`.
- `recal.py`: recalibrates each position, and each age band within it, on that held-out check, to the title odds the
  replays measured for those seasons (it under-projected players under 24 and over-projected backs and receivers past
  30). Since Nov 30, players in their first two NFL seasons go by draft round instead of age band, all positions
  together: tested a season at a time, the age bands left young players from rounds 1-3 about a sixth too low and young
  day-3 and undrafted players about a quarter too high; by round both come out right and young players rank better
  (0.538 against 0.528 Super Dynasty, 0.467 against 0.459 Die Nasty). Super Dynasty factors: QB 1.08, RB 1.05, TE
  1.14, WR 1.16; in a player's first two seasons, that times 1.29 for a 1st-round pick, 1.27 for rounds 2-3 and 0.84
  for later and undrafted. `discount()` applies the 8% a year. On the mix's check (Nov 30, evening): QB 1.04, RB 1.16, TE 1.21,
  WR 1.15 in Super Dynasty (Die Nasty 1.03, 1.04, 0.90, 1.00); first two seasons x 1.32, 1.30 and 1.04 by round (1.29,
  1.28, 0.95). `fit_chain()` fits the season-by-age correction (RBs their own multiplier) and the top pull-in on the
  same held-out rows; `apply()` reads them from `season_age_<league>.json`.
- Age (Nov 30, Colin: "are we not building actual age curves?"): age works through the comparables, an age curve
  taken from real careers at each position and production level, not a fitted curve. Their slope adjustment, made in
  points a game since the start, is made in age too since Nov 30: an older player's comparables lean younger (there
  are more of them), and their later seasons fade less. Held out, players 28 and up went from 0.79 to 0.82 of their
  five-season projection in Super Dynasty (0.77 to 0.81 Die Nasty), rankings unchanged. Most of the gap is something
  else: players past 28 fade faster than their comparables did, mostly in seasons 3-5, which the season-by-age
  correction below takes (refitted on top of the age slope: past 28, seasons 3-5 at 0.86, 0.82 and 0.64).
- `horizon_check.py [sf|1qb]`: are seasons 4 and 5 right? Base seasons 2016-2020 held out, five seasons each: the
  five-season totals ran about right under 25 and about a quarter too high past 28, mostly in seasons 3-5. A correction
  by season and age band fixes it held out (28 and up, actual over projected: 0.79 to 0.94 Super Dynasty, 0.77 to 0.93
  Die Nasty) while players rank the same; recal.apply uses it (`season_age_sf.json`, `season_age_1qb.json`). Refitted
  Nov 30 with the Marcel-style projection: past 28 it cuts seasons 3-5 to 0.84, 0.78 and 0.61 of the projection in
  Super Dynasty (0.77, 0.73, 0.57 in Die Nasty).
  The top pulled in (Nov 30, Colin: "ok to fix the top projections"): held out, after recal and the season-by-age
  correction, five-season projections above about 15 ran high (the six highest each base season produced 0.81 of
  their projection in Super Dynasty, 0.77 in Die Nasty; projected 20-25 at 0.69 and 0.85, 25+ at 0.76 and 0.70) and
  those from 2 to 20 a little low (actual over projected 1.02-1.19). One line with a knee, fitted by least squares on
  the held-out rows (`top_fit`): the part of a five-season total above 15 counts at 0.428 (Die Nasty 0.487), the rest
  at 1.095 (1.097); every season of a player scaled alike, order unchanged. Tested a base season at a time: squared
  error 69.8 to 68.3 (57.9 to 57.0); by rank a season, the top 6 at 1.07 (0.95), 7-12 0.76 (1.04), 13-24 1.10 (1.03),
  25-48 1.06 (0.98), 49-96 0.96 (1.03); knees from 10 to 18 did about as well. Refitted with touchdowns at usage: x
  1.096 below, 0.431 above (Die Nasty 1.104, 0.472); the top 6 from 0.82 to 1.06 (0.73 to 0.89), squared error 69.6
  to 68.0 (58.0 to 57.0). Refitted for the Marcel-style projection: x 1.161 below, 0.330 above (1.146, 0.343); the
  top 6 from 0.61 to 0.86 (0.69 to 0.95), squared error 66.8 to 63.1 (57.2 to 54.2). recal.apply uses it (`season_age_<league>.json`,
  "top"). JSN 22.9 to 18.7, Nacua 21.8 to 18.3, Gibbs 21.4 to 18.0 in Super Dynasty; the middle about 10% up.
  Since Nov 30, evening, `dynasty_title.py` fits the page's season-by-age correction and top pull-in on its own held-out
  rows (`recal.fit_chain`, 2014-2020): x 1.101 below 15 and 0.411 above (Die Nasty 1.038, 0.611), the top six a season
  from 0.71 to 0.95 of what they produced (0.83 to 1.00). This script now writes its fit to
  /tmp/nfl/ktc/season_age_<league>_horizon_check.json.
- `curve_blend_check.py [sf|1qb] [--strict]`: how much of the projection to take from the age curves, by weighted
  games behind a player's level; `pergame_check.py [sf|1qb]`: points a game and games played projected apart, curve
  against comparables, by seasons of playing time and attendance (both below, under explicit age curves; not used).
- Rookies (Nov 30, Colin: "fix Mendoza and rookie problems... blend in prospect profile, draft capital, rookie draft
  slot and then blend in actual perf so far over time"): 2025 and 2026 draftees with fewer than 4 NFL games take the
  prospect model's projection (`prospect_recent.py` -> `prospect_recent_2026-11-30.csv`: college production, age and
  NFL draft slot, title odds over the first three seasons; five, discounted, since Dec 8), spread over 2027-31 by how players drafted 2010-2018 at
  the position spread their value over their first seven seasons (`rookie_shares.py` -> `rookie_shares_<league>.json`).
  25 players in Super Dynasty and 18 in Die Nasty (Mendoza 7.4, Jordyn Tyson 12.0). From 4 games on, NFL play: a
  blend fading from the prospect model as games pile up (its weight k / (k + weighted games)) was tested held out on
  players' first two seasons: no better ranking in Super Dynasty (0.529 at k 0, 6 and 12, worse beyond), worse in Die
  Nasty (0.447 to 0.437 at k 12), lower squared error at small k; it raised early picks and dropped later ones that had
  already produced. Draft capital still counts through the draft-round recalibration. Rookie-draft slots can't be
  tested yet: FantasyPros' rookie rankings in hand start with the 2021 class.
- Explicit age curves (Nov 30, Colin: "why shouldn't we use this for the trade check? Isn't this just better"):
  smooth curves by position (year-to-year change in points a game for players who kept playing, local linear over
  ages; players who never had another 6-game season counted at the position's bench level) show the shape: QBs +4
  points a game from 21 to 25 and flat to about 30; WRs and TEs +2 from 21 to 24-25; RBs +1.5 from 21 to 24, then
  -1.8 by 27, -4.4 by 29, -9.6 by 32; WRs a year behind; TEs gentle. A projection built on them (his shrunk level
  moved along the curve, the chance of a 6-game season from age and level, a normal spread around it, title odds
  above the level) lost to the comparables held out: three-season rank 0.544 against 0.553 in Super Dynasty, 0.483
  against 0.492 in Die Nasty; five seasons 0.559 against 0.567, 0.501 against 0.506, players 28 and up included.
  It was a little better calibrated past 28 (0.86 against 0.82 of the projection, 0.85 against 0.81), which the
  season-by-age correction already covers; a 50/50 mix tied the comparables. One curve a position misses how
  aging and dropping out differ with how good a player is; the comparables take that from players at his level.
  By how much is known about a player (Colin: "use age curve or blend in age curve when we have more data on who a
  player is"), `curve_blend_check.py --strict`: 2016-2020 held out, five seasons, the curves fitted without the
  projected players' own later seasons. For players with about three full seasons behind their level (81 weighted games
  as of week 12, near-perfect attendance; 105 player-seasons), half from the curves ranked them better (Super Dynasty
  0.627 to 0.648, Die Nasty 0.427 to 0.477) and everyone the same (0.567; 0.504 to 0.506); starting at 60 or 70 games
  lost overall. It went on the page on Nov 30 and came off the same day: half of Super Dynasty's gain was Travis Kelce
  and Tom Brady, and the curves carry a player's level forward with little pull back toward the pack, so they lifted
  the very best (Jahmyr Gibbs 21.5 to 27.7; his comparables 25.7 against the curve's 41.0 before recalibration).
  Points a game and games apart (Colin: "per game projection with an age curve should stabilize after like 2
  seasons... are durable players projecting better because they were durable?"), `pergame_check.py`, about 1,000
  player-seasons a league with two or three seasons of real playing time: the curve's points a game were no better
  than the comparables' (durable players: error 3.68 against 3.56 points a game, rank 0.733 against 0.739; players who
  had missed games: 3.93 against 3.55, 0.608 against 0.645, the curve too high by 0.45). Its games, the position's
  average for everyone, undercounted durable players (8.8 a season against 10.2 played). Durable players rank better
  under every method (0.61 against 0.49 in Super Dynasty). With games and spread shared, the comparables' points a game
  beat the curve's in every group. The comparables split into points a game times games ranked everyone slightly
  better (0.571 against 0.567; 0.513 against 0.504; three seasons over 2016-2022, a tie) but put the top players far
  too high: held out, the six projected highest each season came in at 0.62 of their five-season projection, against
  0.81 for the comparables whole (Die Nasty 0.61 against 0.77). The comparables, whole, stay.
- Tested on Nov 30 and dropped (held out, against the replays' title odds): the prospect model's projection blended
  into players' first two seasons (0.541 against 0.538 for young players in Super Dynasty, 0.457 against 0.467 in Die
  Nasty; on top of the draft-round factors, worse in both: the round already carries what the model adds once NFL games
  exist); recency weights 4:2:1, 2:2:1 and 1:1 against 3:2:1, and wider or narrower bandwidths in points a game and age
  (all within 0.004 of the current 0.558). A correction by weighted games for veterans (`horizon_check.py`, its last
  scheme): after recal and the season-by-age correction, veterans with 40-60 weighted games (a lot of missed time) came
  out at 0.62 of their five-season projection and those with 81 or more at 1.18 (Die Nasty 0.64, 1.10). Correcting for
  it ranked players about the same (0.570 against 0.567; 0.509 against 0.506, above zero in 86% of resamples) but
  neither gap holds up: the first swings from 0.25 to 1.11 season to season (Odell Beckham Jr., Tyler Eifert and Jordan
  Reed the big misses), the second is mostly Travis Kelce (projected 10-13 in 2016-17, produced 63-69 in Super
  Dynasty). Left out.
- `fair_test.py [sf|1qb] build|gbm|eval|blend|chrono|now|unit`: the fair tests (below, "Fair tests"); caches in
  /tmp/nfl/ktc, needs lightgbm and nflverse's contracts file beside the rest of /tmp/nfl/raw. Outputs:
  `fair_now_sf_2026-11-30.csv`, `fair_now_1qb_2026-11-30.csv` (today's values under the page and the mix).
- `replay_title_odds_sf.csv`, `replay_title_odds_1qb.csv`: the replays' player-seasons, 2015-2025 (from MaxPF's
  fit/title_value.py runs of Nov 29: pid, name, pos, season, points, games, d_title).
- `compare_ktc.py [--league sf|1qb] [--tep 1|0]`: sets KTC against the recalibrated, discounted projections, fits
  what KTC pays at each level of title odds (below, "KTC's full lists"), and finds the discount rate KTC's values
  follow best. Outputs, every veteran in the fit with his gap: `ktc_vs_dynasty_title_tep_2026-11-30.csv` (Super
  Dynasty, TE+, the base); `ktc_vs_dynasty_title_2026-11-30.csv` without the premium;
  `ktc_vs_dynasty_title_1qb_2026-11-30.csv` (Die Nasty, KTC 1QB).
- `rookie_ranks.py`: FantasyPros' post-draft consensus rookie rankings of the 2021-2025 classes (from DynastyProcess's
  archive, files/db_fpecr.parquet) matched to NFL draft slots: `rookie_ranks_2021-2025.csv`. Dec 1, 2026: two names FantasyPros spells differently had gone unmatched and so unranked (Ken Walker III, its 3rd rookie in 2022, and D'Wayne Eskridge); `FP_ALIAS` matches them, and the rebuild with the current nflverse players file also matched a few more late-round rookies. The 2028 1.01 moves from 21.4 to 23.1 in Die Nasty and 23.1 to 23.5 in Super Dynasty, every other spot by under 1; the weekly refresh picks it up. The NFL prospect model's class switch reads the same file (its `boards/rookie_rankings_2021_2025.csv`).
- `pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt] [--curve]`: every 2027 and 2028 pick in
  both leagues (below). Outputs: `pick_values_2026-11-29.json`, `pick_examples_2026-11-29.txt` (who goes at each 2027
  spot, and the past rookies behind each spot of the rebuilt drafts).
- `roster_titles.py <latest.json> <out.json>`: every rostered player and pick in both leagues (rosters from the MaxPF
  page's latest.json, which tools/publish.py writes), with each one's KTC value in the league's format (standard superflex in Super
  Dynasty, 1QB in Die Nasty) and his gap to what KTC pays, and each league's lineup, players and picks discounted
  alike. A player needs 4 games over 2025-26 to be valued. Output: `roster_titles_2026-11-30.json`, the page's data
  (`python3 page/build.py roster_titles_2026-11-30.json index.html`). `pick_values_2026-11-29.json` holds the picks
  undiscounted.
- `ktc_lists.py <ktc_sf.csv> <ktc_1qb.csv> <out.csv>`: KTC's full lists in one file, `ktc_2026-11-30.csv`: 464 players
  and 36 picks with their superflex and 1QB values (no TE premium) and ranks, from a public scrape of all ten pages of
  both of KTC's lists (flamjammy/dynastykit-ktc-scraper, docs/ktc_sf.csv and docs/ktc_1qb.csv, Nov 30, 2026, 6:46 PM
  UTC). Until then the page had only the top 47 superflex players and three picks a page fetch of KTC shows
  (ktc_sf_top47_2026-11-29.csv, ktc_sf_picks_2026-11-30.csv, now retired). Since the weekly refresh, compare_ktc.py
  reads the latest list, `current/ktc.csv`.
- `refresh.sh`, `nflweek.py`, `refresh_summary.py`, `current/`: the weekly refresh (below).

## Weekly refresh (Nov 30, night; Colin: "add a regular refresh with the rest")

`bash fit/ktc/refresh.sh` downloads NFL data with `--skip-ep`, reads rosters and draft-slot odds from the hub's
`latest.json` and keeps the last good KTC list if the scrape fails or is over four days old. The four latest draft classes supply priors.
The [rookie refresh guide](../../tools/ROOKIE_SYNC.md) covers sibling discovery, `PROSPECT_ROOT` and the paired release.

`nflweek.evidence_week` uses the latest week through Week 17 with at least half its games final. Week 18 only contributes
after all games and player stats are in. The fantasy scoring window still ends in Week 17. The job rebuilds prices,
picks, KTC curves, reviews and [trade reports](page/README.md#shared-trade-finder). `refresh_summary.py`
checks coverage and totals before publication and reports the data dates, price moves and roster changes.

The [calendar guard](../inseason/ARCHIVE.md#weekly-mover-attribution--schema-2)
adds news, calendar and release dollars to the summary and records all
assets in current/calendar.json. An uncovered jump above the greater
of $25 and 10% at fixed information stops publication. For a changed
pricing hash supply the trusted prior checkout via REDUX_PRIOR_ROOT.

The [release archive](archive/README.md) holds the manifest and the unrounded
annual vectors together. Stage the three reviewed [rookie inputs](../../README.md#layout)
alongside any matching changes in `fit/ktc/current/` and `fit/ktc/archive/`.
Leave the archive out of the public page copy.
Prices changed between refreshes need [their own record](archive/README.md) in the same commit.

The weekly refresh writes prices, roster_titles.json, calendar information, the review and Desk reports to current/. Keep Tuesday's MaxPF and Wednesday's prospect and trade refreshes in order. Prepare the matching prospect boards in the hub before copying the Desk reports. The static redirect remains unchanged. A new season requires an updated horizon and draft class.

## Earlier KTC TE+ comparison (superseded December 18)

KTC applies its TE premium in the browser (a cookie picks the tier), so a page fetch only gets the no-premium values.
`compare_ktc.tep_value` applies the formula in KTC's own site script (processTEPLab): TE+ = 1.1 x base + 250 x (rank /
list length) + 50, capped at 9,998; other positions keep their values. Bowers 7,955 -> 8,804, McBride 7,025 -> 7,786,
Loveland 5,612 -> 6,244. Not yet checked against the live TE+ numbers (that needs the page in a browser).

The page plots it too (Nov 30, Colin, after a Fantasy Points scatter): a "KTC chart" switch beside the players table
(and a link under the title) shows KTC's values at their title odds, picks at their tier's average, what KTC pays, the
middle of each axis dashed; the position buttons filter it and a team or search highlights. A dot's height off the
curve is the table's "vs KTC". Until the full lists (next section) it showed KTC's top 50 in Super Dynasty only, with a
straight line through 43 veterans.

## KTC's full lists, both leagues (Nov 30, night)

Colin: "A lot of players don't show a ktc value and not showing up on the scatter. Also no scatter for die nasty?" The
page had only what a page fetch of keeptradecut.com serves, its first page of superflex rankings (47 players, three
picks), and the shell can't reach the site; its 1QB values weren't there at all. A public GitHub repo scrapes all ten
pages of both lists twice a day (flamjammy/dynastykit-ktc-scraper; `ktc_lists.py` turns its Nov 30, 6:46 PM UTC files
into `ktc_2026-11-30.csv`): KTC's 1QB top 500 with each player's superflex value beside it, 464 players down to about
200 in 1QB and 450 in superflex, and all 36 picks (2027-29, rounds 1-4, early, mid, late). Its values match a page
fetch of KTC's first page the same day to within 41 points (median 0; they move during the day).

- Coverage: Super Dynasty 309 of 315 rostered players and all 96 picks; Die Nasty 292 of 293 and all 96. Not on KTC's
  list: Haynes King, Max Bredeson, Andrew Beck, Dean Connors, Camden Brown and Jaydn Ott (Camden Brown in Die Nasty),
  all with no value or under 0.5 here. KTC, nflverse and Sleeper spell a few players differently (Chig/Chigoziem
  Okonkwo, Kenny/Kenneth Gainwell, Josh/Joshua Palmer, Gabe/Gabriel Davis, Matt/Matthew Hibner, Zonovan/Bam Knight):
  `compare_ktc.ALIAS`.
- What KTC pays isn't a straight line across the whole list: a line through the 364 veterans with 4+ games fits R2 0.78
  in Super Dynasty and 0.66 in Die Nasty: KTC runs 550-700 below it for players with no title odds, 600-1,200 above it
  for 1-10 points and 750-1,100 below it for the stars, so the gap would flag the line's misfit, not real
  disagreements. Against the square root of title
  odds it is close to straight. `compare_ktc.pays` fits it there: at each point a straight-line fit through the quarter
  of the veterans nearest in title odds (lowess, tricube weights), then made to only rise. R2 0.860 and 0.874, rank
  correlation 0.90 and 0.91; mean misses by range of title odds within about 100 (the top six sit 372 and 291 above
  it). A power curve (R2 0.858, 0.862) and a quadratic in the square root (0.857, 0.861) miss more at the top (top six
  +574 and +545 in Super Dynasty) and the power curve in Die Nasty's 1-4 range (+246); a cubic in the square root does
  about as well as the lowess (0.860, 0.870; +176 over Super Dynasty's top six) and would serve equally. Rookies are
  measured against the curve, not used to fit it.
- The curve at 0, 1, 5, 10 and 20 points of five-season title odds: Super Dynasty (TE+) 836, 2,647, 4,474, 5,725,
  7,957; Die Nasty (1QB) 994, 3,590, 5,417, 6,308, 7,975. So three 1-point players add up to about one 20-point player
  in KTC, which is the two-for-one problem below.
- By position (mean gap to the curve): Super Dynasty WR +316, QB -201 (median -469), RB -167, TE -325; Die Nasty WR
  +315, QB -240, RB -242, TE -122. By age: under 24 -259 and -198, 24-27 +42 and +24, 27-30 +109 and +100, past 30 -140
  and -65. KTC pays most for receivers in their prime, and least for the young, against these projections.
- Furthest above (dearest for their title odds), Super Dynasty: Justin Jefferson +2,748, Josh Allen +2,331, Joe Burrow
  +2,250, Jaxon Smith-Njigba +2,164, Ja'Marr Chase +1,980, Jahmyr Gibbs +1,921, Tee Higgins +1,682, Caleb Williams
  +1,480. Furthest below: Jacoby Brissett -2,610, Dak Prescott -2,046, Omarion Hampton -2,031, Quinshon Judkins -1,940,
  Mason Taylor -1,917, Tyler Warren -1,814, Ashton Jeanty -1,760, Devin Neal -1,755, Matthew Stafford -1,713, Harold
  Fannin Jr. -1,696. Die Nasty above: Jefferson +2,151, Chase +2,033, Smith-Njigba +1,960, Lamar Jackson +1,903, Gibbs
  +1,659, Mike Evans +1,581; below: Prescott -2,481, Neal -2,367, Judkins -1,777, Jawhar Jordan -1,651, Brissett
  -1,525, Mason Taylor -1,504, Trey Benson -1,504, RJ Harvey -1,488, Puka Nacua -1,455.
- TE+ against no premium in Super Dynasty: R2 0.860 against 0.840, rank correlation 0.901 against 0.883; TEs' mean gap
  -325 against -656. TE+ still fits better.
- The discount rate KTC follows: its values track faster discounting very slightly better (Super Dynasty R2 0.857 at 0%
  to 0.866 at 50%, rank correlation 0.899 to 0.904; Die Nasty 0.872 to 0.878), too little to matter; the page keeps 8%,
  Colin's choice.
- Picks, at their tier's average: the 2027 firsts sit above the curve (Super Dynasty early +521, mid +664, late +259;
  Die Nasty +354, +580, +203), the 2028 firsts below (-717, -208, -232; -649, -228, -127), and every second below
  (-127 to -910; -284 to -896).
- The page: the KTC column, vs KTC, the trade box's KTC totals and the chart for both leagues (KTC TE+ in Super
  Dynasty, KTC 1QB in Die Nasty). The chart's title odds axis is a square-root scale, since most players sit near zero;
  with nothing highlighted it names the 40 widest gaps (18 on a phone), with a team or search every highlighted point
  there's room for.
- KTC refreshes with everything else every week (refresh.sh, "Weekly refresh" above); `ktc_lists.py` alone redoes the
  list from a scrape.

Results on KTC's top 47 only, before the full lists: 43 veterans (rookies left out), Nov 30 (after the Coleman fix,
the QB mix, the season-by-age correction, the discount, the top pulled in, touchdowns at usage and the Marcel-style
projection):
- One line for all four positions: KTC = 4,911 + 159 x five-season title odds, R2 0.42 (0.54 before the top was
  pulled in, 0.48 before touchdowns at usage). At the same title odds, against WRs: QBs +224 (se 377), RBs -263 (se
  419), TEs -411 (se 683), all within noise. KTC per point of five-season title odds: WR 604, QB 588, RB 512, TE 401.
- Furthest below the line (cheapest): De'Von Achane (-1,762), Ashton Jeanty, George Pickens, Bucky Irving, Tetairoa
  McMillan, Puka Nacua, Trey McBride, Christian McCaffrey, Colston Loveland, Jayden Daniels (-606). Furthest above
  (dearest): Josh Allen (+2,378), Jahmyr Gibbs, Jaxon Smith-Njigba, Bijan Robinson, Ja'Marr Chase, Joe Burrow, Justin
  Jefferson, Caleb Williams, Brock Bowers, Christian Watson (+335). Some star premium is fair (see two-for-ones).
- Rookies (not in the line): Jonah Coleman 13.5 at KTC 5,576 (20.5 before the fix), Carnell Tate 7.2 at 5,663,
  Jeremiyah Love 7.1 at 6,108, Fernando Mendoza 1.8 at 5,934 (three games, so the page values him from the prospect
  model).
- KTC's three picks in its top 50, at their tier's average here: 2027 Early 1st 11.3 (KTC 6,584), 2027 Mid 1st 6.3
  (5,495), 2028 Early 1st 12.2 (5,552).
- TE+ against no premium (straight-line run, before the measured recalibration): TEs against WRs went from -867 to
  -126; McBride's gap from -1,481 to -860, Bowers' from 0 to +737.
- The one-season version (current form only) priced backs about 1,100 below receivers; five seasons with aging close
  most of that gap.

## Draft picks

Each pick now counts five annual inputs from draft day. Discount each season once to 2027 at 8%.
A 2028 pick has a leading zero in the raw series. Its discounted 2032 value is stored separately
as `extra` alongside the 2027–31 lineup columns. The price already includes that amount in `t5`.
Use either the total or the annual sum plus the extra amount. The shorter tier sensitivity
`through2031` is excluded from the year preference. A 10% advantage over the market exchange
rate is still required to prefer one year.

A pick follows the original team’s slot probabilities from MaxPF. When repairing the odds on
an otherwise identical roster release, run `python3 -I ../reprice_picks.py /path/to/latest.json`
from `current/` before rebuilding display metadata, the page and the Desk reports. This uses
the saved slot curves. Use the regular refresh for a new week or a different roster.

- 2027 picks use career-adjusted prospect payout points and consensus as described above.
  The simulated NFL draft can move each player from today's projection. Modeled players use
  their own five annual forecasts. Missing estimates use historical results by position and slot.
- 2028 picks (no class to project yet): past rookie drafts rebuilt from the NFL classes of 2013-2021. Each class's QBs,
  RBs, WRs and TEs, at the position they were drafted at (nflverse draft_picks; the players file lists today's, so
  Cordarrelle Patterson shows as an RB there), go in the order real rookie drafts give their position and NFL draft
  slot: a kernel in log pick, by position, fitted to `rookie_ranks_2021-2025.csv` (1QB rookie rankings for Die Nasty,
  rookies within the superflex dynasty rankings for Super Dynasty). Values by spot are averaged over the nine classes,
  smoothed over neighbouring spots (locally linear, so the first spots aren't pulled toward the middle) and kept from
  rising down the board. The rebuilt Super Dynasty 1.01s: Tavon Austin, Sammy Watkins, Todd Gurley, Ezekiel Elliott,
  Leonard Fournette, Saquon Barkley, Kyler Murray, Joe Burrow, Trevor Lawrence. (The first version ordered each class by
  what its position and NFL slot were worth on average, which put Eric Ebron, Kyle Pitts, Daniel Jones and Patterson at
  1.01; Colin caught it.)

Five-season title odds by spot:
- Super Dynasty, 2027 class: 22.2 12.4 9.5 8.9 8.3 7.7 7.0 6.7 6.5 6.4 6.3 6.3; round 2 6.3 to 3.3; round 3 3.1 to 2.4;
  round 4 2.3 to 1.6. Past classes: 23.1 19.1 16.1 13.8 12.2 11.1 10.4 10.0 9.6 9.2 8.7 8.1; round 2 7.4 to 3.0; round 3
  3.0 to 1.6; round 4 1.6 to 0.2.
- Die Nasty, 2027 class: 21.3 13.9 11.0 6.4 5.9 5.7 5.6 5.5 5.4 5.2 5.1 4.7; round 2 4.3 to 2.2; round 3 2.1 to 1.7;
  round 4 1.7 to 1.2. Past classes: 21.4 17.9 15.1 12.9 11.2 9.9 8.9 8.1 7.3 6.6 6.0 5.6; round 2 5.4 to 2.5; round 3
  2.3 to 1.5; round 4 1.5 to 0.4.
- Past rookies' straight-line title odds are scaled by position to what the replays measured for their seasons
  (2015-2025): Super Dynasty QB 1.09, RB 1.09, TE 1.12, WR 1.08; Die Nasty QB 1.02, RB 0.92, TE 1.16, WR 0.88.

So the prospect model sees the 2027 class as Jeremiah Smith (22.9 in Super Dynasty, about Jahmyr Gibbs's 22.7)
and then a thinner group than an average class, partly because the mocks have no back in the NFL's first 25 picks (five
of the nine past classes had one in the top 15). After 1.01, a 2028 1st is worth more than a 2027 1st at the same spot.
Against what KTC pays for veterans (its full lists, above), its 2027 firsts sit above the curve and its 2028 firsts and
every second below it; the curve was fitted on veterans, so read it loosely. (Through its top 50 alone, the first
version: a 2027 mid 1st (7.4) at 5,495 against the TE+ line's 5,903, a 2028 early 1st (14.7) at 5,552 against 7,089.)
Limits: April's NFL draft will move the 2027 values; nine past classes, so the top spots rest on a few stars;
FantasyPros' rankings start with the 2021 class; the 2028 order rests on a projected 2027 season.

### 2027 picks after the NFL draft, and 2027 or 2028 (Dec 12; Colin: yes to a 2027-vs-2028 comparison that corrects for 2027 picks being valued before the NFL draft)
2027 picks were valued in today's consensus order, set before April's NFL draft, while 2028 picks come from past drafts
held after it. `pick_draft_test.py` (`pick_draft_test.txt`) measured how much that matters, and `pick_values.py` now
values 2027 picks as the draft will go after the NFL draft:
- A prospect's NFL pick against his big-board rank (MDD's consensus boards 2016-26, QBs/RBs/WRs/TEs in the top 100):
  median pick = rank, sd of log pick / rank QB 0.78, RB 0.40, WR 0.42, TE 0.35. Of the gap in projected value between
  players drafted at different picks, about two thirds follows one player who moves (prospect model held-out
  projections: elasticity to the pick 0.64-0.72 of the cross-player one, holding the production-only projection fixed).
- In each simulated 2027 draft every prospect's NFL pick is drawn around his rank, his title odds move with it (scaled so
  his average stays his value now: summed over the class, the values match today's), and he keeps his place in today's
  consensus moved by what that pick does to a player's place in post-draft rookie drafts (the 2028 picks' kernel), with
  the same managers' spread. By KTC tier (five seasons of a career) it moved the 2027 values by -13% to +12%: Super
  Dynasty round 1 11.1/6.2/5.2 -> 11.3/6.6/5.4, Die Nasty 11.8/4.8/4.3 -> 11.8/5.4/3.9 (early/mid/late). On past
  classes the same holds: drafts ordered by the final pre-draft board (ESPN 2013-21, MDD 2016-21) instead of the real
  picks lost little in round 1 (real/board 0.91-1.11) and more in rounds 3-4 (up to 1.67). So the gap I flagged was
  small; what separates the years is the class: in the model's own order the 2027 class is 0.72 of a typical class's best
  player at its best (Jeremiah Smith), 0.77-0.84 at ranks 2-4, about 0.90 at 5-12, and deeper after that in Super Dynasty
  (1.08-1.16).
- The 2028 picks' rebuilt drafts now take the same managers' spread as the 2027 picks. Without it the late rounds ran
  low against 2027 (Super Dynasty mid 4th 0.6 v 1.0 with it); with it, the prospect model's held-out projections of
  2015-21 match what those players did by tier within about 10% (0.84-1.12), so the two years are in the same units.
  Super Dynasty 2028 round 1 15.1/8.4/6.6 -> 14.5/8.5/6.3 (career five seasons), Die Nasty 15.0/7.3/4.5 -> 14.5/7.4/4.7.
- Page: a "2027 or 2028 picks" card under Needs, each KTC tier's title odds both years (2027-31, as everywhere on the
  page, so a 2028 pick counts four seasons), how many 2028 picks one 2027 pick is worth, the same counting the 2028
  pick's fifth season (2032), KTC's prices and rate, and which year to end up with where the rates differ by more than
  10%; tiers where the team picked owns a pick are shaded. Dec 12: Super Dynasty round 1, a 2027 pick is worth 1.00-1.13
  of a 2028 one (0.84-0.93 counting 2032) while KTC charges 1.06-1.17: early and mid 2027 1sts are worth more as 2028
  1sts plus something; rounds 2-4, 2027 picks are worth 1.18-2.00 of 2028's at KTC rates of 1.03-1.19: get 2027 picks.
  Die Nasty round 1 0.98-1.08 (0.79-0.91 with 2032) at KTC 1.07-1.16; rounds 2-4 close, 2027 3rds and 4ths cheap.

## Two-for-ones: trades scored through both lineups

Colin asked whether KTC-style two-for-one adjustments make sense here. Mostly they patch KTC's own scale: its values
don't fall to zero at a waiver-level player and climb steeply from there (through its full lists: about 840 at zero
title odds, 2,650 at 1 point and 7,950 at 20 in superflex; 990, 3,600 and 8,000 in 1QB; at first, through its top 47
alone, the TE+ line crossed zero title odds at 4,700), so adding up KTC values overrates quantity. Title odds already
discount depth. What adding up
misses is the lineup: whether each incoming player would start for the team getting him, and who fills the spot a
departing starter leaves.

So the page scores a trade through each team's lineup (`page/template.html`, teamValue and lineupDelta): every season
2027-31, the best lineup the league's slots allow (Super Dynasty QB, 2 RB, 2 WR, TE, 3 flex, superflex; Die Nasty QB, 2
RB, 2 WR, TE, 2 flex; picks fill flex spots), before and after the trade; the four best backups count a quarter of
their value for the weeks they fill in, deeper backups nothing. The headline is your lineup's change; the plain sum and
the partner's lineup change (one partner only) sit beside it. Super Dynasty example (sum, your lineup, theirs; Nov
30): Jeanty + Olave for Nacua -3.6, -0.4, -0.9. Rosters stay as they are for all five seasons; the bench shares are a judgment, not a fit. A
contender's edge from the same points is measured since Nov 30 (MaxPF's fit/contender.py, below) and shown as a
line under the trade, not in the headline.

### KTC's own trade calculator (Dec 4; Colin, after asking what KTC over- and undervalues: "What about factoring in
that ktcs trade calc adjusts for 3 to 1 trades", then "Sure" to showing it in the trade box)

The trade box now shows KTC's calculator beside the plain KTC sum: a "KTC calculator, net" row in its KTC column and a
line under the headline ("KTC's trade calculator: +N for you, after its value adjustment adds X to what you get", and
"even by KTC's 5% rule" when it is). `ktcCalc` in the template is KTC's value adjustment as its site code ran in Nov
2026 (processVNew / solveForX / adjustPackageNew, ALGOTOUSE=2), from a public league site's line-for-line port
(github.com/Oliverwkw/LOTG-Stats, site/app.js, PRs #626 and #640, the second checked against keeptradecut.com: a 2,698
v 2,801 trade gets +483 on the 2,801 side, which ours reproduces). Each asset scores (0.1 (v/(top+100))^1.4 + 0.7
(v/(1.05 x best in the trade))^1.25 + 0.2) x v; the gap between the sides' scores becomes "a player worth X" (Newton's
method) and goes to the side getting more. top is the league's highest KTC value (9,999). Checked headless on both
example trades against a Python copy (Super Dynasty Jeanty + Olave for Nacua: plain -4,868, calculator -4,590;
Die Nasty McMillan + Skattebo for Chase: plain -2,109, calculator +3,977).

What it does to consolidation, priced in title odds off each league's KTC curve (Dec 2 build): the equal pieces the
calculator calls even for one star add up to, for a 20-point star, 19.0 (2-for-1) and 15.0 (3-for-1) in Super
Dynasty and 12.7 and 7.0 in Die Nasty; for a 10-point star 6.5 and 5.8, and 4.2 and 2.9. Adding up raw values would
take 6.6 and 3.5 for the 20-point star in Super Dynasty. So it closes most of the gap for 2-for-1s at the very top in
Super Dynasty, little of it in Die Nasty, where KTC's 1QB curve is flatter. These sums assume every piece would start
for the side giving it up, so they overstate what a package is worth.

### Trade finder (Dec 4; Colin: "Yes" to "a trade finder: for each team, search for deals KTC's calculator calls fair (so they'd likely accept) where your lineup-adjusted title odds rise most, filtered to the partner's weak spots")

Under the trade box (`page/template.html`, tfStart and renderFinder). For the team you trade as, every 1-for-1, 2-for-1
and 1-for-2 with each other team, among players and picks with a KTC value and title odds, rosters as they are now.
A deal is kept when KTC's calculator (ktcCalc) says the other side doesn't lose: even by its 5% rule, or ahead for them
by at most 20% (TF_FAIR; past that you'd be giving away value KTC sees). In a side of two each piece is at least 15%
of the bigger one's KTC value (TF_THROW), so throw-ins don't multiply the list. Each kept deal is scored through both
lineups exactly as the trade box scores a trade (teamValue, every season 2027-31, four best backups a quarter) and
listed by your lineup's gain; by default only deals that also raise the partner's lineup (their weak spot), with a
switch to see the ones a manager going by KTC alone would take. Variety: at most two deals for the same piece you'd
get, three for the same piece you'd give, and three with each team when the list is across all teams. Filters: one
team, the shape. A tap loads the deal into the trade box. The search runs a team at a time, yielding between teams:
about 1.3 seconds in headless Chrome for Super Dynasty.

First run (Dec 4 build, as cpdodger): Super Dynasty, 22 deals that help both lineups (33 without that filter), led by
2028 mid 1st + Rashee Rice for Jayden Daniels (yours +4.4, theirs +0.7, even by KTC) and Olave + a 2027 mid 3rd for
Daniels (+4.3, +1.2); without the filter the top is Mendoza + Terrance Ferguson for Puka Nacua (+15.9 for you, -17.3
for them, even by KTC), where this page and KTC disagree most. Die Nasty, 20 deals (33), led by Matthew Golden + Eli
Raridon for Josh Allen (+2.4, +0.2) and Golden + Luther Burden for Ja'Marr Chase (+2.3, +0.9). The finder follows the
page's values, so its biggest finds are its biggest disagreements with KTC (below, "KTC a year later").

## KTC a year later (Dec 4; `ktc_history.py`, `ktc_history.txt`; Colin: "Yes" to testing whether KTC moves toward the page)

The KTC scraper's git history holds every scrape since April 26, 2025, so the page can be rebuilt as it stood on a past
date and set against KTC that day and a year later (`history/` keeps the four lists used). The page is rebuilt with
only what was known then: every fit (Marcel-style pieces, the boosted model) on outcome seasons through 2024, the last
complete one at both dates; the recalibration comes from today's held-out check at the same week (fitted on outcomes
through 2025: a small leak, the same for everyone). Gap: KTC's value minus what KTC pays for the page's title odds that
day (compare_ktc.pays). 369 and 337 veterans matched; the fifth KTC undervalues most by the page are its buys.

| | April 27, 2025 (week 17 of 2024); 2025 season | Dec 4, 2025 (week 12); 2026 through week 12 |
|---|---|---|
| Next season, rank correlation: page (season 1), KTC, 50/50 | SD 0.634, 0.609, 0.631; DN 0.594, 0.573, 0.592 | SD 0.584, 0.591, 0.595; DN 0.554, 0.567, 0.565 |
| Page minus KTC (90% range) | SD +0.026 (+0.005 to +0.047); DN +0.021 (+0.002 to +0.041) | SD -0.008 (-0.030 to +0.013); DN -0.013 (-0.035 to +0.007) |
| Pairs ordered differently, page right (weighted) | 66%, 66% | 47%, 50% |
| Buys / sells, next season against players KTC priced alike | SD 1.60 vs 1.03 / 1.25 vs 1.93; DN 1.05 vs 0.68 / 1.14 vs 1.64 | SD 0.84 vs 1.00 / 1.69 vs 1.66; DN 0.86 vs 0.71 / 1.46 vs 1.44 |
| KTC's change over the year against the gap (with KTC's level held fixed) | SD +0.075 (+0.065); DN +0.085 (+0.046) | SD +0.021 (-0.016); DN +0.071 (+0.027) |

So: in the offseason test the page beat KTC on the next season and its buys and sells were right by a wide margin; in
December it tied. KTC hardly moved toward the page in either year once its own level is held fixed. By position, KTC
moved toward the page's backs (+0.19 and +0.14, April) and receivers, and away from its quarterbacks and tight ends
(level fixed -0.17 to -0.26 for QBs in three of the four runs; -0.11 to -0.19 for TEs). The page's worst buys are quarterbacks without a job the
next season (Russell Wilson, Carson Wentz, Joshua Dobbs, Jacoby Brissett, Davis Mills): it values the games they started
and can't see that they won't start; KTC can. Its sells KTC was right about are mostly stars (Jaxon Smith-Njigba, Josh
Allen, Jahmyr Gibbs in December). Read the "vs KTC" gaps with that in mind: trust them most for backs and receivers,
least for quarterbacks who may not start and for tight ends. A 50/50 blend with KTC never did much worse than the better
of the two, but two dates are too few to adopt one. Tested next: a quarterback's own job (below).

## His own team moved on

[team_signs.py](team_signs.py) marks a player down for two things our forecast can't see, all year. It reads NFL rosters, the
draft and OverTheCap's contracts, so there's no list to keep.

- **He isn't with the team he started with.** Every position. He keeps 86% / 85% of next season and 63% / 61% of the four after it (Super Dynasty / Die Nasty).
- **His team has drafted another back or quarterback early since he came into the league** and still has that player. After a first-rounder he
  keeps 69% / 58% of next season and 41% / 38% of the four after it. The cut shrinks with every later pick, to half at pick 64 and nothing from
  pick 96. It holds for the new player's first two seasons and is gone by the end of his fourth, so it never ends on a date. It doesn't count
  once the team has extended his own contract, in the year of the pick or later. Receivers and tight ends don't get it. The study couldn't
  find a cost there that held up.

`one_method.py` applies both after the draft blend and writes `first_team`, `team`, `moved`, `rival`, `extended`, `keep_next` and `keep_later`. `reprice.py` does
the same for the calendar check, `price_steps.py` adds the step to his chart, and the prize test and the hub's resale season scale both
parts of his price by it. `NFL_SCALE` gives everyone back what the two take out, fixed once, so the total hasn't changed and one player's
trade never moves another's price. The weekly summary names whoever has a new team, a new rival or an extension that cancels one, at $20 or more.

A new team shows up when nflverse's player file does, so a trade or signing reaches prices at the next refresh, in the offseason too. A free
agent keeps his last team until he signs. A rookie's draft team stands in until his first weekly roster. Contracts give a year and no date, so an
extension signed earlier in the year of the pick counts too. A raise or a new deal at free agency doesn't.

Held out on every end-of-season price since 2012, the two made close trades $5.20 / $5.50 better, nine of nine seasons, and $8.10 / $8.10 once
the next Week 1's teams are known. At the end of a season the first sign does most of it. [The study](../versus_ktc/RESULTS.md#his-own-team-moved-on) has the misses (McCaffrey, Adams), what didn't work, and the same blind spot in KTC's prices.

## A quarterback's own job

**How the list works since December 27.** Our price can't see a job change until he plays again, so a list tells it.
[next_starters.py](next_starters.py) runs right after `one_method.py`. A quarterback who won't start next season keeps a bit over a third of his
price: 31% / 30% of that season and 41% / 38% of the four after it. Nobody else moves, and without a list nothing changes.

1. After free agency and the draft, print the quarterbacks at $20 or more: `python3 fit/ktc/next_starters.py fit/ktc/current --sheet`.
2. Fill in `week1` from the news and put the reason in `note`. `no` is for a clear backup, a released player or a retirement. Everyone
   in an open competition is `open`. A starter who is only hurt or suspended is `yes`. Leave it blank if you don't know. Only a `no`
   moves a price.
3. `python3 fit/ktc/next_starters.py fit/ktc/current --try <file>` prints who would move and changes nothing. Show Colin. Then save the
   file as `fit/ktc/qb_starters.csv`.
4. The list is part of the pricing hash, so the next refresh needs `REDUX_PRIOR_ROOT` pointing at a checkout without the new list. It files the moves
   under release, and the summary names them. Change a row the same way when a job is won or lost.

The list stops counting by itself when prices roll past its season. A wrong name, id or answer stops the refresh.

Tested on every end-of-season price since 2012 with each year's cut learned only from what had happened by then ([fixes.py](../versus_ktc/fixes.py)):
close quarterback trades came out $7 / $4 better, ahead in eight of nine seasons in both leagues, and $4.10 / $2.50 without the two
quarterbacks who helped most. One in ten of the players it cuts went on to beat our old price. The test knows who started each team's
first game, so the gain is a best case and the list needs another look in late August. A gentler cut for quarterbacks in years one to three came out even, and one for
first-rounders among them worse, so everyone gets the same cut. Raising the ones who won a job or got it back added $2 / $1, all of
it from Joe Burrow and Dak Prescott returning from injuries, so a `yes` doesn't move a price.

The rest of this section is the December 4 research on the old method (`qbjob_test.py`, `qbjob_test.txt`).

The page's worst buys against KTC were quarterbacks without a job the next season (above). Two kinds of information,
each built as boosted inputs (`boosted.QB_ROLE_FEATS`, `QB_START_FEATS`; `dynasty_title.py --qbjob=role|role,start`) and
as a targeted multiplier, held out as every test (trade accuracy against the page; Super Dynasty, then Die Nasty):
- **Role, known in season**: his share of his team's pass attempts in its last four games through the cut, and over the
  season. Boosted inputs at week 12: -0.12 [-0.25, -0.01] and -0.15 [-0.27, -0.03]; a multiplier for QBs under half
  their team's recent attempts: -0.11 and -0.01 at week 12, -0.02 and -0.01 at week 17. Nothing: the page already sees a
  benched or hurt QB in his games and production, and a QB out of the lineup now (Jalen Hurts or Lamar Jackson hurt) is
  often next season's starter anyway.
- **Start, known before the next season**: he threw the most passes for his team (any team) in its first game the next
  season; an upper bound on what the offseason page can know, since jobs settle through the spring and summer. As
  boosted inputs at week 17, a tie (+0.02 and +0.03). As a multiplier on QBs who won't start, each season ahead times
  its own factor from the other base seasons (pulled toward 1 by 20 QB-seasons): season 1 about 0.4, seasons 2-5 about
  0.4-0.8. Week 17: +0.15 points [+0.02, +0.28], better in 96% of resamples, squared error -0.8%, and +0.11 [+0.03,
  +0.19], better in 99%; QBs alone 85.2% -> 86.2% and 81.4% -> 83.4% (rank 0.660 -> 0.680 and 0.547 -> 0.589). The
  flagged QBs: projected 3.25 over five seasons, 1.96 with the factor, actual 1.30 (Super Dynasty). Pulled toward 1 by
  5 instead of 20: +0.19 and +0.15; by 50: +0.12 and +0.07.
- Rechecked on KTC's April 2025 lists (`ktc_history.py --starters`): the gap to KTC on QBs, with KTC's level held fixed,
  -0.20 -> -0.08 (Super Dynasty) and -0.26 -> -0.14 (Die Nasty); next season +0.003 and +0.001 in rank correlation.
  Joshua Dobbs drops off the buys; Russell Wilson stays (he did start week 1 of 2025, then lost the job).

`dynasty_title.py --starters=<csv>` still scales the old method's seasons for research. The refresh no longer passes it.

### Predicting next season's starter instead (Dec 4; `qbstart.py`, `qbstart_test.py`, `qbstart_test.txt`; Colin: "Would be better to have something that sorta predicts next year starter like combo of age contract performance of season"): no change

`qbstart.py` gives each QB a chance of starting week 1 next season from what the page knows at the cut: his starts
(share of his team's games, of its last four, week 1 this season, last season's; starting QBs from nflverse's
schedules), his play (level, this season's level, EPA per dropback), age, years in the league, draft pick, his contract
(cap share, years left, rookie deal, guaranteed share), his team (win share, points a game, another first-round QB in
its last two drafts). Logistic regression, held out by base season: AUC 0.910, log loss 0.377 against 0.686 for the base
rate, well calibrated (0.9+ predicted: 94% started; under 0.1: 6%); a boosted classifier is no better (0.912, 0.364).
This season's level, recent starts, EPA, contract and age carry it.

In the trade check each QB's seasons ahead were scaled by p + (1 - p) x the factor for QBs who don't start, and in a
second version by a factor for each band of p (under 0.2, 0.2-0.5, 0.5-0.8, 0.8+), all from the other base seasons. A
tie at weeks 12 and 17 in both leagues (-0.03 to +0.03 points; by band -0.07 to +0.01), against +0.06 to +0.15 for
knowing the starters. The reason shows in the bands: QBs the model calls unlikely starters already produce at least what
the page projects for them (season-1 factor 0.9-2.2 for chances under 0.2), because their thin games and production
already have them low; the value of knowing the starters is in the surprises (a starter who loses his job, a backup who
wins one), which the season doesn't predict. On KTC's December 2025 lists it changed nothing (the same buys: Carson Wentz,
Russell Wilson, Jacoby Brissett, Davis Mills). Not in the page. Its use: the starters list for the offseason. 
`qb_start_chance_2027.csv` has every QB's chance today (19 at 0.8 and up, 23 between 0.2 and 0.8, 50 under 0.2); rerun
after free agency and the draft to see who to watch. Everyone's answer comes from the news (December 27). The model scores
each quarterback alone, so at Week 15 it gave J.J. McCarthy 82% and Jaxson Dart 68% for the same Giants job, and of the
quarterbacks it put at 30-50%, 28% started.

## His team's quarterback (Dec 4; `qb_test.py`, `qb_test.txt`; Colin: "Yes" to testing a QB link for receivers): no change

`boosted.QB_NOW_FEATS`, `QB_NEXT_FEATS` (`dynasty_title.py --qb=now|now,next`), for backs, receivers and tight ends:
his team's main passer through the week cut (level above the QB level, age), and next season's week-1 passer (level and
age at the base season, the same passer or not, a rookie or not; known before the season, so only for the offseason
page). Held out as every test (trade accuracy against the page, Super Dynasty then Die Nasty):
- now, week 12: -0.20 points [-0.36, -0.03] and -0.09 [-0.27, +0.09]; with its own boosted share no better;
- now and next, week 12: -0.18 and -0.25; week 17 (the offseason page): -0.12 and -0.04; the boosted half alone worse
  in every run (-0.18 to -0.53).
- Exploratory, built the targeted way instead: backs and receivers whose team starts a worse passer (a point a game or
  more, or a rookie) next season get seasons 1-2 times a factor fitted on the other base seasons. The effect is real
  but short: season 1 at 0.66-0.96 of what the rest get (about 0.9), season 2 back at 0.84-1.20. Trade accuracy -0.03
  and +0.01 points, a tie: five seasons wash a one-season dip out. The page stays. For MaxPF's one-season-ahead
  projection the season-1 dip is the part that matters: worth testing there once 2027's starters are known.
Fixing the slow runs on the way: two builds at once ran four to ten times slower than one because LightGBM's threads
spin while waiting; `OMP_WAIT_POLICY=PASSIVE` brings a full held-out build back to about two minutes.

## A starting QB first in the superflex spot (Dec 8; Colin: "How come in list view it shows Mendoza worth 2 and herber worth 2 but in graph view it only shows 2.4 title odds for my qb spots", then "Ok")
The lineup rule (teamValue and teamParts: the trade box, title odds by team and the trade finder) filled the superflex
spot with whoever had the most title odds left. Title odds are measured against each position's own line, so a second
QB just over the QB line lost the spot to a back or a pick, though in a real lineup he plays there (he scores more
points). Colin's Super Dynasty lineup: a pick took the superflex spot every season, so Herbert (2.0 on his own) and
Mendoza (2.1) counted 2.4 together. Now the spot goes first to the best QB left with at least 0.1 points of title odds
that season (SF_START; a backup's is about zero), else as before.
`sflex_test.py`, specified before running: on MaxPF's superflex replays with pickups (2015-2025, 440 drafts of 12
teams, 40 schedules each), each team scored by the rule from its players' measured title odds, against the team's
real title odds. 27% of teams had a non-QB in the superflex spot as built; 8% score differently. Rank correlation 0.6452
as built, 0.6454 with the QB first (+0.0002, -0.0004 to +0.0006); title odds at stake between pairs of teams on the right
side 0.9165 and 0.9164. A tie, which the rule set in advance gave to the QB, as lineups are set. On the page: Colin's
QBs 2.4 -> 4.1 and his total 81.3 -> 79.3 (8th -> 9th), since the picks it benches had counted for more; Team 3 99.1
-> 96.5, Team 12 76.0 -> 74.6, Team 8 65.3 -> 64.6; the rest unchanged.

## Contend or rebuild, Needs, and the finder by position (Dec 12; Colin: "1-4 and 6" from ideas to make the dashboards more actionable)
Two cards above the team view, both following the team picked as "you" in the trade box.
- Contend or rebuild: your lineup's title odds each season 2027-31 the way the trade box scores a trade (`teamValue`),
  your rank in the league, and the gap to 4th (or your margin over 5th): the top four is the contender line from the
  replays (Contenders, below). A one-line verdict: contend now, your window opens in YEAR, rebuild, or in the middle.
  With a trade in the box (not the example or a past trade), the same rows after it. Beside it, MaxPF's simulation of
  next season as rosters stand (playoffs, title, expected 2028 pick; `maxpf_next` in roster_titles.json, from
  MaxPF's latest.json, so it lags by up to a week). On Dec 12: Super Dynasty cpdodger 8th, 9th, 9th, 7th, 6th (in the
  middle, 7.2 behind 4th in 2027); Die Nasty 5th, 3rd, 2nd, 1st, 2nd (window opens 2028, 0.8 behind 4th in 2027).
- Needs: for each position, what a typical starter (the median of every team's starters there, `lu[pos]` deep) adds
  to your lineup in 2027 and over five seasons, and your rank at the position (`teamParts`), with a button that filters
  the trade finder to that position. Below, depth you could trade from: players whose loss costs your lineup at most
  60% of their own five-season value, each counted on his own (selling two can cost more). On Dec 12: Super Dynasty's
  need is QB (11th; a typical starter +2.8 in 2027, +9.9 over five), strength RB; Die Nasty's need RB (9th), strength WR.
- The trade finder has a position filter ("Getting"): deals where you get a player at that position (or a pick) worth
  at least half the five-season value of the best piece you get, so throw-ins don't count.
Checked against a Python port of the page's lineup rule on both leagues, and in screenshots on desktop and phone.

## Three cards in place of the switch (Dec 8; Colin: "I think we can have a list view also available in team view ... Maybe 3 separate cards")
The players table, title odds by team and the KTC chart are now three cards one after another under the trade, each with
its own heading, instead of one card switching between them, so the player list and the team view are both on the page.
The table and the chart share the Players filters (a position filters the chart; a team or search highlights its players);
title odds by team follows the league and its season buttons. The table shows the first 50 rows of what's filtered (25 on
a phone) with a button for the rest, so the two cards below stay a short scroll away; a team's roster or a search fits
under it. The "KTC vs. title odds chart" link at the top jumps to the chart card.

## Title odds by team (Dec 1; Colin: "Want a team level agg view comparison of each on total title odds in the ktc redux")
A "Teams" switch beside the players table and the KTC chart: each team's title odds the way the trade box scores a trade
(every season, the best lineup the league's slots allow from its players and picks, its four best backups a quarter),
2027-31 added up or one season at a time, as bars split by position (QB, RB, WR, TE, picks) and a table. Beside ours,
KTC's view: the same lineups with each player and pick at what its KTC value means in title odds (the KTC chart's curve
read backwards, spread over the seasons like ours; players KTC doesn't list at ours), with its rank and the difference.
The totals match the trade box's lineup rule exactly (checked in Python for Super Dynasty). Adding up every player and
pick instead would count deep benches in full.

## Recent trades (Nov 30; Colin: "bring in recent trades in both leagues as clickable trade examples")

MaxPF's `tools/publish.py` now writes each league's completed trades this season into latest.json (Sleeper's
transactions, newest first; the hub's weekly job runs it, since Sleeper isn't reachable from a Claude session), and
`roster_titles.py` maps them to the page's players and picks (`league_trades`). Under the trade box the page lists them
("Nov 14 · cpdodger gets F. Mendoza, J. Coleman, ... · Team 7 gets C. McCaffrey, J. Allen"); a tap loads one as it
happened: as your team if you were in it, else the first team, with the rosters as they were before it (its players
and picks count as their old teams', `S.over` in the page), so the lineups and the contender line read as on the day.
What the page can't value (a player since dropped, a pick from a draft already held or past 2028) is listed, not
counted. On Nov 30: 12 trades in Super Dynasty, 9 in Die Nasty.

## Contenders (Nov 30; Colin: "Sure run the replays too")

Is a point worth more to a team that's already strong? MaxPF's `fit/contender.py` reruns the replays (2015-2025, 100
drafts x 40 schedules a season, 631,800 player-season draws a league) recording each receiving team's strength before
the season: its best lineup on preseason levels, ranked 1-12. Title odds per 100 points above the level, against all
teams (95% ranges, resampling seasons):

| Preseason rank | Super Dynasty | Die Nasty |
| --- | --- | --- |
| 1-4 | 1.14 (1.11-1.17) | 1.08 (1.03-1.14) |
| 5-10 | 0.98 (0.97-1.00) | 1.02 (0.99-1.05) |
| 11 | 0.89 (0.82-0.97) | 0.85 (0.77-0.95) |
| 12 | 0.64 (0.56-0.71) | 0.72 (0.64-0.81) |

A modest contender edge, and much less for the weakest teams. No extra stud premium: by the size of the season, strong
and weak teams' rates have the same shape. Strength before a season predicts titles only loosely (the top-ranked team's
title odds average 13-14%, the 12th's 3-4%), which keeps the edge small; teams in the hunt once the season was known
(5-20% title odds) gained about twice the average rate, but that isn't known in advance. The page applies the multiplier to 2027 only, at the
viewing team's projected 2027 rank (its lineup on this page's values), as a line under the trade ("projects 1st of 12
... 14% more ... +32.5 for you"); the headline stays in an average team's terms, since strength two or more seasons out
is anyone's guess. The multipliers: `fit/leagues/<league>_contender.json`. With Colin's rosters on Nov 30 his 2027
lineups project 9th in Super Dynasty and 8th in Die Nasty, where the edge is about zero.

## Fair tests (Nov 30, evening; Colin: "we're being overly quick to reject potential improvements by comparing a half baked idea to an already optimized model")

`fair_test.py` re-tests every projection idea the way the page's own projection was built, so a challenger isn't a
first draft set against a tuned incumbent:
- One held-out design for all: base seasons 2014-2020 held out one at a time and players split into ten groups, so a
  player's own seasons never train his projection (the comparables already left him out; the fitted models didn't).
- Each method gets its own chain, refitted a base season at a time: recal, the season-by-age correction and the top
  pull-in. (Marcel got its own top pull-in on Nov 30; the points-a-game split, dropped for its top, didn't.)
- Measures that match a trade, on the discounted five-season title odds the page shows: trade accuracy (every pair of
  players in a base season, the share of the value at stake the projection puts on the right side; what a
  one-for-one swap needs), squared error (what packages add up) and the old rank correlation; ranges from resampling
  players (90%). The page's settings were tuned on these seasons and the challengers' mostly weren't, so a challenger's
  win is conservative. On this footing the Marcel switch (comparables everywhere -> the page) is worth +0.70 points of
  trade accuracy in Super Dynasty and +0.58 in Die Nasty: the yardstick for a worthwhile gain.

Page: trade accuracy 0.858 Super Dynasty, 0.859 Die Nasty; squared error 48.2, 42.7.

Found (Super Dynasty, Die Nasty; trade accuracy against the page in points, squared error in %):
- Half the page, half a boosted-tree model (LightGBM, tweedie, one model for all positions and seasons ahead; inputs:
  the levels, this season's and the two before's points a game, games, availability, age, NFL seasons, draft pick,
  usage from nflverse and ffopportunity (expected points, targets, carries, air yards, team shares, QB rushing and
  passing), the contract in force (nflverse's OverTheCap file: cap share, years left, rookie deal, guaranteed share) and
  the team's scoring): +0.75 (+0.29 to +1.15) and +0.58 (+0.12 to +1.06); squared error -2.9% and -3.0%; better in
  100% and 98% of resamples and in 6 of 7 base seasons each. The boosted model alone ties the page (+0.19, +0.39); the
  two miss in different places. Its share chosen on the other seasons: 0.5 in 6 of 7 (Super Dynasty), 0.6-0.75 in Die
  Nasty, which did no better than 0.5. Where it helps: players in their first two NFL seasons (squared error 91.6 to
  86.3; 90.9 to 84.6) and backs (54.8 to 51.8; 67.4 to 63.5); veterans flat (34.7 to 34.5; 27.8 to 28.0); the top 24
  by either projection or outcome 247 to 235 (234 to 230). When the two disagree most, outcomes land between them, near
  the mix. Without contracts +0.56 and +0.50, without team scoring +0.64 and +0.52, production, age and games only
  +0.35 and +0.44 (part of the gain is a second, different model; the rest the new inputs together). Chronological
  replay (2017-2022, each base season projected only from outcome seasons finished before it, within position, seasons
  1-3): page 0.864 and 0.871, mix 0.868 and 0.878. On the page since Nov 30, evening (Colin: "Yes put the mix in"), with
  Marcel-style backs (next) and backs' own age multiplier (below): trade accuracy 0.866 and 0.867 against the page's
  0.858 and 0.859, squared error -3.9% and -4.3%. `fair_now_<league>_2026-11-30.csv` holds today's values under the page
  before (`page`) and after (`mix_marcel_rb`, the page's within rounding), dated, to grade later.
- Marcel for backs too: alone +0.19 and +0.20 (not worse, as the Nov 30 rank test had it, a tie); inside the mix
  +0.10 and +0.18, but behind in the chronological replay (0.867 against 0.868; 0.876 against 0.878). A tie, so
  adopted with the mix to keep every position on the same basis (Colin).
- Backs' own age multiplier (after the switch, Christian McCaffrey went from 8.7 to 15.1): held out, every method had
  backs past 28 about a third too high (0.68 and 0.69 of projection), the shared season-by-age factors being mostly other
  positions'. One multiplier per age band for RBs on the shared season pattern (actual over projected, pulled toward 1
  with the same quarter weight): backs past 28 to 0.82 and 0.87 of projection, their squared error down 13% and 11%,
  everyone else unchanged (trade accuracy within 0.01). Factors by season instead did the same with 15 noisy numbers
  (0.54 in season 2, 0.82 in season 3). Adopted; McCaffrey 12.4, Derrick Henry 5.7 in Super Dynasty.
- Age, tested further the same evening (Colin: "Shouldn't every position have their own age adjustment?", "I do
  question the legitimacy of assuming QBs get better past 30", "Is that better than just one aging curve for each
  position?"). The layers: the projection ages each position by its own fits (Marcel's age terms, the boosted model's
  age); recal gives each position its own factor by age band over the first three seasons; a shared fade by age band
  and season ahead follows, backs with their own multiplier. Held out, each version with its chain refitted:
  - QBs, WRs and TEs their own fade too: every age band slightly worse in Super Dynasty (squared error +0.8%, trade
    accuracy lower in 94% of resamples), a tie in Die Nasty; only past 28, a tie, but backs 25-28 then 14-22% high
    (they fade from about 26); pulled harder toward the shared fade, by season, from 25 on, backs against everyone
    else: ties or slightly worse. Only backs' gap holds up. Kept.
  - The QB factor past 30 (x1.06 Super Dynasty, x1.30 Die Nasty) isn't growth: older QBs fall every season (Josh Allen
    5.4, 4.7, 4.1, 3.6, 2.4); it gives back part of a fade that ran too steep for them. In Super Dynasty it's Tom Brady
    (without him QBs past 30 came in at 1.00 of projection; without Brady, Brees and Rodgers 0.88); in Die Nasty it
    holds without him (1.44). Taking the age bands out of recal for everyone ties overall but leaves backs 27-30 a
    third to half too high, Die Nasty receivers past 30 75% too high and its QBs past 30 a third too low; shrinking
    each band by its noise (empirical Bayes) takes them all out, the same misses. Kept. In Die Nasty it matters: Allen
    15.1 with it, 12.2 without; Dak Prescott 13.0 and 9.9.
  - One aging curve per position in place of the recal age bands and the shared fade: a table by age band and season
    for each position tied (-0.02 and +0.04 points of trade accuracy); a smooth curve for each (the yearly change after
    the projection's aging linear in age) was worse in Die Nasty (-0.20 points, rank lower in 99% of resamples). Kept.
  - Backs near 30: held out, backs 29.5-31 at the base season produced about a quarter of their projection (Matt
    Forte, LeSean McCoy, DeMarco Murray, Arian Foster, Mark Ingram), backs past 31 two to three times theirs (Frank
    Gore, DeAngelo Williams, Adrian Peterson: survivors with near-zero projections); one band past 28 averaged them.
    Bending the projection's own age fits didn't help: Marcel's age as a broken line (slopes changing at 25, 28 and 31,
    every position) or the boosted model told each season's age left backs 29.5-31 where they were and did slightly
    worse (squared error +0.3% to +0.8%); the backs who fall apart at 30 look like other good backs in the data. Backs'
    multiplier by finer bands did: 28-29.5 and 29.5-31 their own, past 31 the multiplier of all backs past 28 (their
    own would have doubled Derrick Henry on survivors' numbers). Backs 29.5-31 from 0.27 to 0.53 of projection (0.19
    to 0.42), trade accuracy +0.03 and +0.05 points, rank better in 96% and 98% of resamples. Adopted: McCaffrey 12.4
    to 6.2 (Die Nasty 9.8 to 4.2), Saquon Barkley 1.5 to 0.8; Henry unchanged (5.7). Against the page before the mix,
    the page now: trade accuracy 0.867 and 0.867 against 0.858 and 0.859, squared error -3.9% and -4.3%.
  - Level and age together (night; Colin, on why older players ran high: "Yes" to building it;
    age_checks/age_level_persistence.py). In the fits, the Marcel half had star backs (3+ points a game above
    replacement) 28-30 at 1.6 times what they produced and star backs and receivers past 30 at 2.3 times, older
    non-stars at 0.65. Held out, three ways for a star's level to carry forward less as he ages: a level-by-age term in
    both Marcel fits, the same term from 27 on only, and the boosted model given level above replacement x age. All ties:
    Super Dynasty trade accuracy -0.02 to -0.12 points, squared error +0.2% to +0.7%; Die Nasty +0.00 to +0.05 points,
    +0.1% to +0.3%. Kept.
  - Old stars in the calibration (age_checks/age_old_stars.py): after the chain, held out, stars past 28 still produced
    0.88 of their projection in Super Dynasty (backs 0.48, receivers 0.68, QBs 0.92, TEs 1.09; 103 star-seasons) and
    0.93 in Die Nasty (QBs 0.42, backs 0.67, receivers 0.86, TEs 1.56; 48). A multiplier for them, fitted like the
    others on the other base seasons: by position -0.04 points of trade accuracy in Super Dynasty (squared error +0.2%)
    and a tie in Die Nasty, where its QB multiplier (0.52, from a handful of old star QBs) would take Josh Allen from
    15.1 to 8.3; one for everyone (0.97) ties in both. The cells are small and swing both ways from one set of seasons
    to another, so a fitted multiplier doesn't carry. Kept as it is.
- Explicit age curves: -0.15 (-0.74 to +0.40) and +0.06 (-0.54 to +0.60), worse at QB. Retired.
- Points a game and games apart, with its own top pull-in (its top six a season now come in at 1.05 and 0.97 of
  projection, not 0.62; the page's 0.93): -0.27 (-0.71 to +0.14) and +0.06 (-0.31 to +0.39). The top was fixable; it
  still only ties the comparables. Retired.
- The big-season curve: on actual seasons it fits the replays' measured title odds better than the line (R2 0.779
  against 0.759; 0.771 against 0.746; seasons worth 15-25 on the line measured 1.40 and 1.19 times it, near-replacement
  seasons 2.4 times), which a rank test can't see. Projected five seasons ahead and recalibrated, it ties the line
  (Marcel on the curve against Marcel: -0.07 and +0.11; comparables -0.06 and -0.02): five seasons out, projections
  regress too much for the shape to matter, and trades through the lineups already reward stars. Inconclusive, low
  priority.
- A ridge regression on the same inputs as the boosted model: -0.28 and -0.64. Usage, draft pick and contract pay
  only together and in a model that can bend; retired in a straight line.
- Stacks of every method with weights fitted by position (nested): no better than the plain half and half (best
  +0.51 in Super Dynasty).
- Not testable from here: a market blend (FantasyPros' dynasty rankings archive is blocked from this session) and the
  prospect model in players' first two seasons (its past projections live in the prospect repo).

## Limits

Production, age and games, draft pick, and since Nov 30 (evening) usage and team scoring through the boosted half (contracts
Nov 30 to Dec 2) (nothing on team or coaching changes, so Jefferson's down seasons count in full, and 2026 rookies rest on their
first games, pulled toward a typical player); the boosted model is a black box beyond what the fair tests show;
five seasons undersell the very young, quarterbacks most; KTC from the latest
weekly scrape of its lists. The top is pulled in by one fitted
line (above), not by position or age; picks and prospect-model rookies keep that model's calibration. The Marcel-style
fits are straight lines by position in level and age, so an unusual player (very young, very old, or far above the
rest) leans on the line's ends.

## Dynasty Desk reports

[Weekly disagreement review](REVIEW.md) runs before offers. The two flag files must match the fitted snapshot. For different prices rerun the refresh first. From Week 14, [provisional QB games](../young_qb/PROVISIONAL.md) use additional 1999–2007 weekly stats. Include `--qb-history` on fit/download.py for a clean build.

The weekly script runs `display.py` after fitting. It reads this engine's
`one_method.LV` and `RULE`. For recent prospects it matches NFL IDs to
actual draft year and overall pick, including players who switched positions.
It calls `recal.discount` on annual one_method prices and checks the total
against every matched roster quote. The fit CSV's own total is undiscounted.

The compact `current/display.json` lets Node rebuild offline. To regenerate
it from the same NFL cache, set `RAW` to the player and weekly parquet
directory and run `python3 -I fit/ktc/display.py fit/ktc/current`. Keep it in
the normal source commit. The six original reports contain RB cautions keyed by player name. The two disagreement reports use stable player IDs. Needs also contains
replacement levels and a current price per actual NFL class and pick.

[Study 4](https://github.com/colinpating/MaxPF/blob/ca41e5889898aacb2b92e93885afd8014dc7fb24/fit/rb_retention/RESULTS4.md)
measured years two and three from rookie Week 14. Flag those two entering
years only. Round 1–3 backs get the low caution. Later picks and undrafted
backs require eight statistical games and positive signed rookie PAR in
that league through Week 14. Floor each weekly score at zero before
subtracting replacement for every statistical game. These cautions leave prices and the full finder unchanged. They prevent recommendations in the weekly team plan. Applying this result to year three alone is less certain.

### Weekly team plan

[The generator](page/team_plan.cjs) runs inside the Wednesday Desk export. Both `trades-*.json` files carry a plan with local array indices into the paired values and finder. IR alone allows a [flagged trade](page/README.md#shared-trade-finder) without changing the watchlist. Other review holds, listed statuses, RB cautions and provisional QB roles still block the weekly shortlist. The copy step rejects a stale owner, flagged action or mismatched offer.

- Fill the starting slots by lifetime prize dollars, including the usual preference for a viable second QB in superflex. Count other players as bench. Count all owned picks separately. Rank each component across the 12 rosters. The first draft also gets its own rank.
- Use the established annual calculator with future drafts and four quarter-weight reserves for lineup ranks. Take the best three consecutive ranks on average, earliest on ties. Show the gain from adding a median starter at each position independently. A top-two QB value includes both players, while the upgrade column tests one addition.
- For veteran receivers outside the top 12, require at least $37 of value, a premium of at least $20 over KTC’s usual quote and a scaled KTC price above Desk. This is a conversation threshold, not a new backtest. Targets must help a below-median position in the best stretch, clear the $37 minimum, and cost no more on either comparison.
- Start from the original one-for-one finder. Keep nonnegative lifetime changes. Prefer gains of at least $1 in each lineup over five seasons. Otherwise require a sale or discounted need, with at least $1 gained both overall and in the best stretch. For those one-sided offers, protect thin positions and require at least one year of upside if the partner loses more in lineup value than the entire lifetime price received. These are display choices. Always show the cost to the other team. The counterparty might refuse even a deal that helps both.

`refresh.sh` needs Node 18 or newer. After the usual checks it generates eight
small JSON files under `current/desk/`. The Desk and report generator
share `page/lineup.cjs`. For an already fitted build use the exact MaxPF
snapshot that supplied the rosters. Run from the repository root with the
[matching public prospect files](../../tools/ROOKIE_SYNC.md) already in the hub.

```sh
hub=../vibe-projects-hub
node fit/ktc/page/desk.cjs fit/ktc/current/roster_titles.json "$hub/maxpf/data/latest.json" fit/ktc/current/desk
node fit/ktc/page/test_window.cjs
node fit/ktc/page/test_team_plan.cjs
node fit/ktc/page/test_finder.cjs
python3 -I tools/copy_redux.py "$hub"          # also rebuilds the hub's resale season and page stamp
(cd "$hub" && python3 tools/check_desk.py)
```

Use the copy command in the existing Wednesday publication step. It checks the
input run, teams, player identities, next-season results and report dates. It
copies the shared trade rules, evaluated packages and reports to `ktc-redux/` and rejoins price labels
to the hub's matching tank rows. It leaves simulated results and history
intact. A changed parent needs a new export against the newer run.
It also writes `ktc-redux/lineup.js` and `ktc-redux/finder.js` from the shared calculation sources and
`ktc-redux/values-{sf,1qb}.json` from the embedded price inputs, needs and
up to four prior local KTC quotes. The same command now emits
`ktc-redux/basis-{sf,1qb}.json`. These on-demand files carry stat games,
draft weights, missing-price reasons, dates, scoring levels and trade deadlines.
The join starts with the same two approved rosters as the price file. NFL keys
use the public player ID. Pick rights use league, season, round and original
roster. Current owner is checked independently. When staging individual files
include both basis files. Commit `current/` at source and stage all
of `ktc-redux/` with `maxpf/data/latest.json`, `dynasty/resale-play-data.mjs`
and `dynasty/index.html` in the hub.
Only Super Dynasty and Die Nasty publish Sleeper team names with owner display names. Use the display name alone when the team has no custom name. MaxPF joins on owner ID in memory and preserves sorted roster order for odds, earlier snapshots and draft rights. Keep raw profiles out of Git. The one-time label migration in tools/relabel_desk.py is separate from normal refreshes.

The values export includes cpdodger’s roster matches for each historical lead. Rank WRs by the full league-specific KTC board. Include players through the 180th price, ties included. Flag others as outside the comparison. For the April comparison include only the upcoming firsts owned now. Use only other rosters’ players in the comparison group within a 1.05 price ratio. The current gap subtracts their mean discounted career price from the asset’s discounted career price in dollars. No haircut or historical premium enters this calculation. The WR versus RB screen compares each asset with the opposite position. These projections do not reproduce realized historical outcomes.

The objective is risk-neutral discounted lifetime winnings. The only Desk
window setting is `HORIZON` in `page/desk.cjs`, currently five years. The
tests to date favor five over three or four and an estimated career tail.
Extending it needs new annual inputs and evidence. The one- and three-year
views truncate the already discounted 8% series. A lineup point is a proxy.
Payouts and rebuild timing need validation. MaxPF season simulations still
use nextmodel. Redux uses one_method for veteran values, annual prospect
PAR for rookies and pick forecasts, and 1.00 per SF TE catch each year.

The sole sale allowance is `HAIRCUT` in that file. The seller's minimum is
97% of the adjusted KTC outgoing price, rounded to the nearest point. The 3% is a small assumed
cost of finding a buyer, with no effect on the model or the other side's
price. Screen priced players worth at least one projected point. Apply the
Redux near-price test to adjusted one-for-one totals. Show the most expensive
relative to the model first and prefer a same-position return at a close price.

Needs adds each season's median starter by roster depth, including QB2 in SF,
then refills starters and four quarter-weight reserves. A player counts as
surplus if removing him costs at most 60% of his value and he projects for
at least one point in the window. Show the largest receiving gain net of
removal per incoming position and per outgoing player with a 0.05 minimum.
For actual swaps require both gains of at least 0.05 and a return above or
at the seller's minimum. Rank incoming fits by adjusted cost and reverse
matches by the partner's improvement. These screens are unvalidated comparisons.
The market notes are descriptive. See the earlier “KTC a year later” section
and the seven-class draft check near the top.
