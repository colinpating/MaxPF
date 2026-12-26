# Updating the draft forecast as NFL evidence arrives

**December 26, 2026 · receivers and tight ends, waiting for Colin.** Both now mix in the draft price the rookie board shows, instead of the older one these weights were fitted on, and a receiver's NFL evidence counts a third as fast. After a full rookie season his draft price counts 12% where it was 5%. The receiver rates in [frozen.json](frozen.json) are the fitted ones minus ln 3.

Scored on lifetime discounted dollars from every season end 2012–24, in two set-ups: forecasts as they would have been then, and today's equations with the player left out. SF / 1QB.

The ranges are 95% over whole draft classes.

| | Close trades, then | Close trades, today | Typical miss, 2012–18 | Typical miss, 2019–24 |
|---|---:|---:|---:|---:|
| Receivers, 1,503 and 1,690 player-seasons | +$0.70 [−2.0, 3.3] / +$3.00 [0.1, 5.9] | +$1.60 [−2.7, 5.2] / +$3.30 [−0.5, 7.1] | −$0.40 to −$0.90 | −$0.80 to −$1.10 |
| Tight ends, 741 and 864 | +$2.10 [0.1, 3.7] / +$1.20 [−0.3, 3.1] | +$2.10 [0.1, 3.9] / +$0.90 [−1.4, 2.8] | −$0.20 to −$0.50 | −$0.90 to −$1.20 |

Leaving out the draft class being scored picks the same receiver setting in 65 of 66 folds. The tight ends' speed stays as fitted, because a tuned one didn't hold up that way. Backs keep the older draft price, which misses by less in 6 of 8 cells. For quarterbacks the current one is slightly worse. The test covers season ends only, so check the weekly path before September.

Largest moves on the rosters: Kenyon Sadiq $325 → $299 SF and $208 → $186 1QB. Everyone else moves $14 or less.

[December 19 · early rookie checkpoints](../blend/CHECKPOINTS.md). Local `codex/blend-early` stages the bounded Week 1, 4 and 8 update. Week 14 and draft quotes are unchanged. Five-year close decisions improve $6.37 SF and $4.12 1QB with dated priors. Only SF clears zero. Monitor low QB forecasts and retest on new classes.

**Recommendation for review.** Use the selected blend in both formats. It passes the [decision rule](PLAN.md). The surplus on low-game receivers falls by about four fifths. Some overpricing remains. Overall forecast differences are small relative to uncertainty. The SF dollar gain is sensitive to the earliest comparison year.

See the [review of quarterback sitters and running back comparisons](MOVERS.md) before interpreting the largest Week 14 movements.

## What changes

The same player used to have a draft forecast at three statistical games and an unrelated price at four. The new price uses both estimates on the same future season. Career games count player weeks in the regular-season stats, including earlier complete seasons under the same fantasy-week limits as the NFL model. A player can dress without recording a statistical game. Reaching December without playing also conveys information.

At Week 14, write G for career games, E for previous NFL seasons plus 14/17, and a and b for the position's fitted log rates. The draft weight is 1 / (1 + exp(a) × G/16 + exp(b) × E). Both formats use the same parameters. They have separate dollar forecasts. This is a predictive credibility weight, not a literal posterior probability. The NFL side already uses draft slot. The new weight measures remaining evidence in the draft forecast conditional on that NFL model.

|Position|0 games, year 1|8 games, year 1|17 games, year 2|34 games, year 3|
|---|---:|---:|---:|---:|
|QB|8.15%|8.12%|3.84%|2.51%|
|RB|53.90%|52.62%|33.45%|24.25%|
|WR, as fitted|5.43%|5.41%|2.52%|1.64%|
|WR, since December 26|14.69%|14.65%|7.19%|4.76%|
|TE|35.42%|34.75%|19.41%|13.37%|

Most of the decline is from **time since the draft**. At the draft the prior has 100% weight. We connected that anchor linearly to the first observed Week 14 weight at each game count. This implementation choice limits the first-week change. The December 19 checkpoint study above supersedes that interpolation for year one. After that, elapsed time advances by 1/17 per week. The active week and completed-season count meet at the season boundary.

* Use the annual draft contribution corresponding to the actual calendar year. For a second-year player the first forecast uses career year three. Years six and seven retain the position shares from the existing method. If only the NFL model covers a year, use the NFL forecast for that entire year. The career scale is already in both inputs. Apply the 8% discount once after mixing.
* Match actual NFL draft class and pick to the public player identifier. Cover the classes with at least one of their original five forecasts still ahead, currently 2023–26. Even a player with no stats gets a prediction row. The regular NFL training population, price conversion and low-season fit stay fixed. Estimating below four games therefore extrapolates. The wider training alternative did less well early. Players without a prior still have the existing four-game eligibility rule. KTC's separate veteran comparison sample is unchanged.
* Draft-day boards and generic picks get no NFL update. No changes to the saved simulation, the prospect dashboard's meaning, the December 17 lock or January scoring. The Week 14 comparison file had an old 1QB position for an unrostered player, Justin Shorter. Aligned it to WR as in nflverse, SF and the rebuild from fresh inputs. No effect on the page.

## Evidence

[Plan](PLAN.md) committed at 24b1e60 before computing outcomes. An optional small-sample NFL calibration was added after the early diagnostic. [Selection](early.csv) and [coefficients](frozen.json) were frozen at c8482b0 before confirmation. The [weekly interpolation](PLAN.md#timing-outside-the-fitted-week-14-cut) was specified separately before the later comparison.

Leave one of four early 2008–11 classes out at a time for the blend. The prior for those examples also excludes its own class. Fit both formats together. The squared-error objective pools log rates across positions and shrinks them toward their mean. The 212 versions include games alone, elapsed time, capital, offensive snaps, exponential and reciprocal forms, training with short or missing seasons, and a possible small-sample adjustment. No early first-year snap data exist. Only 224 of 1,200 early observations per format have snap coverage, all from 2013–14. The games-and-time fit wins without that term or the extra adjustment.

Confirm on complete windows only, at Week 14 of NFL years one through four for 2012 and later classes. This gives 677 distinct players over 2012–20 bases for the next five years and 292 over 2012–15 bases for ten years. Keep multiple forecasts per player, including zeros. Unpriced assets count as zero in the old decision. Restricting to those already priced gives the same direction. The overall panel includes unchanged eligible veterans. Prices and realized payouts are in $37 units, signed bias is price minus outcome. Negative realized incremental payouts are retained.

Paired 95% changes in RMSE resample whole draft classes for transition and whole bases overall. The secondary column resamples players within NFL rounds 1, 2–3 and 4–7, keeping their repeated observations together. Exact resampling through five classes, 50,000 draws thereafter, 10,000 for player checks. Intervals spanning zero count as ties under the plan. Overlapping outcome years and reused classes limit independence.

|Years and group|Format|n|RMSE old → new|Class or base range|Player range|Bias old → new|
|---|---|---:|---|---|---|---|
|5 transition|SF|2242|5.567 → 5.509|−.206 to +.071|−.204 to +.082|+.467 → +.386|
|5 transition|1QB|2242|5.293 → 5.233|−.231 to +.079|−.228 to +.101|+.315 → +.254|
|10 transition|SF|733|7.470 → 7.405|−.493 to +.162|−.318 to +.141|+.415 → +.331|
|10 transition|1QB|733|6.592 → 6.537|−.622 to +.184|−.337 to +.198|+.407 → +.361|
|5 overall|SF|5903|4.488 → 4.461|−.082 to +.032| |+.405 → +.374|
|5 overall|1QB|5903|4.221 → 4.192|−.088 to +.036| |+.281 → +.258|
|10 overall|SF|2494|5.492 → 5.466|−.104 to +.080| |+.256 → +.231|
|10 overall|1QB|2494|4.952 → 4.931|−.118 to +.081| |+.229 → +.215|

[Every position, games band, class check and year](errors.csv). Five-year transition RMSE improves in six of nine SF bases and seven of nine 1QB bases. The simple games curve scores 5.536 / 5.266 and 7.449 / 6.595. A separate calibrated challenger scores 5.513 / 5.236 and 7.408 / 6.538. We kept the early winner.

* For the 80 first-year WRs below four games, five-year mean price moves 1.054 → .224 against .050 earned in SF and .820 → .179 against .020 in 1QB. Games alone leaves .812 / .631. The extra calibration leaves .093 / .074. The selected blend cuts RMSE 1.911 → .499 and 1.628 → .387. Both whole-class intervals exclude zero.
* On the original 67 WRs across 2015–21 and only their remaining four draft seasons, SF .832 → .179 against .027 earned. The earlier .65 figure predates the hybrid and uses the old study prior. Second-year WRs in those classes with under four games over two seasons fall .431 → .041 against .011, n=41. The four-game switch disappears. The difference from earnings does not vanish.
* Monitor TEs with 4–8 games, n=55, five-year RMSE 2.219 → 2.429 / 1.638 → 1.790, and RBs at 17+ games, n=72, ten-year RMSE 5.332 → 5.863 / 5.539 → 6.222. Both losses exclude zero by class in both formats. For the 251 backs at 17+ games with five-year outcomes both point estimates improve slightly. These exploratory cells have no multiplicity correction.
* The underlying published historical prospect forecasts leave out the player's whole class but include other later classes. NFL fits use only completed outcomes before the forecast season. The common career anchor, the historical shares and the price scale use the previous research design. These are retrospective tests. [Training prospect PAR only on 2008–11](earlier.csv) still improves five-year errors and [cash](earlier-trades.csv). Ten-year point estimates reverse to 7.432 → 7.486 and 6.567 → 6.674 with wide ranges spanning zero. The earliest classes have overlapping labels even here.

## Decisions and fairness

[Decision results](decisions.csv) use identical alternatives, forecast ties split, no filtering on whether a call changed. Take half the change in forecast sign times the discounted realized dollar spread under the same 3700/1250/500 playoff prizes and 40 per regular-season weekly high. Average by rookie after averaging peers. Dollar columns are gains relative to a coin flip and their paired differences. Resample whole common start years. The historical test reproduces the [previous signed result](../longrun/guard-dollars.csv) before changing either price. Draft-day rookie prices stay fixed. Only young players on the veteran side change.

|Comparison|SF change per decision|1QB change per decision|
|---|---|---|
|Original 529 rookies, 2015–21|+$1.60 [+.03,+3.32]|+$.59 [−1.52,+2.76]|
|2016 onward, 455 rookies|+$1.50 [−.33,+3.49]|+$.62 [−1.88,+3.04]|
|Updated vs established, matched to old prices|+$2.64 [−.71,+5.94]|+$2.33 [+.21,+4.48]|
|Already priced subset|+$2.93 [−.97,+6.71]|+$2.60 [+.08,+5.08]|

The earliest historical comparison can include year-four veterans from the 2011 tuning class. From 2016 on that overlap disappears. In the original sample, the model changes 3,664 of 116,509 SF and 3,749 of 130,056 1QB calls. Rookie-minus-veteran bias narrows +.227 → +.182 / +.235 → +.196. Hits rise 52.31% → 52.80% / 53.51% → 53.95%. SF WR rookie against QB2 calls are unchanged. The parallel 1QB subset loses $2.08 [−3.67,−.27] across 72 rookies with seven changes.

The second comparison pairs eligible young players with NFL year five and later within one point or 25% of the old young price, whichever is greater. Hits increase 53.86% → 54.28% / 53.60% → 54.36%. Relative bias worsens −.077 → −.140 / −.157 → −.190. This evidence favors better decisions on average while showing that relative calibration still has room to improve.

## Weekly behavior and delivery

[Historical game counts](steps.csv) hold the two Week 14 estimates fixed across the actual weekly counts. The old four-game rule can produce a 25.46 / 23.65 point move. Under the blend, adding one game alone moves at most .035 / .036, or .025 / .027 at the old fourth-game threshold. With elapsed time too, the largest move is 1.17 / 1.06 points. Individual changes due to new NFL performance can be much larger. [2026 weekly refits](weekly.csv) separate those effects using fresh NFL forecasts at each cut and fixed draft and position metadata. Among 316 current draft forecasts per league over Weeks 1–14, the largest pure game-count step is .013 in either league. Of 63 players reaching game four, that game moves the mix at most .0038 SF and .0028 1QB. With time, the largest weekly weight-induced change is .879 / .825 across all players. The largest actual price changes are 7.483 / 6.137 when NFL forecasts are also refreshed. All Week 14 predictions agree with the staged CSVs. Run `python fit/blend/week.py` with the Week 14 RAW archive. [Tests](test_update.py) sweep either side of integer game counts and verify season alignment.

The 2027 draft quotes are unchanged at 1.01, 1.06, 1.12 and 2.06. SF 19.32, 8.32, 6.29, 4.73 and 1QB 18.60, 7.24, 4.72, 3.50. All 393 previously projected players without a prior retain their annual prices. The Week 14 refresh imports 316 players per format and applies that evidence to 174 SF and 170 1QB roster prices. Jeremiyah Love moves 11.5 → 19.9 SF and 11.4 → 20.5 1QB. Ty Simpson moves 5.4 → .8 and 3.3 → .5. Jonah Coleman moves 10.6 → 6.4 and 10.6 → 6.3. The optional low-participation calibration was left out after early selection. The private model contains the study drivers and reproduction notes. Only aggregates and the regular public exports belong here.
