# Does development risk justify flatter prices?

**Keep the shape of the forecasts.** Players with similar prices have very different careers. Their average returns generally support the gaps between price tiers. At the league-specific title thresholds SF veteran prices actually look a little too flat. Cheap rookies have a few large positive surprises. Spreading their upside across all cheap players makes forecasts worse in the direct market test. This research makes no page, board or market blend change.

[Pre-analysis decisions](plan.md) · [Deciles, slopes, bands and power tests](tables.md) · [Market tests, coverage and sources](markets.md)

## The direct check

For the same players on five December dates in 2020–24, sort Redux prices and KTC prices separately. Give our highest-ranked player the largest KTC share of our predicted total, the second the next largest, and so on. This keeps our player order and our total forecast value. Only the distribution changes. This diagnostic was added after inspecting market concentration.

|Starting prices|RMSE → KTC shape|Change, 95% dates|Change, 95% careers|Dates worse|
|---|---|---|---|---|
|SF live|4.911 → 5.171|[+.171, +.344]|[+.054, +.464]|5/5|
|SF own title|4.935 → 5.243|[+.220, +.395]|[+.077, +.539]|5/5|
|1QB live|4.756 → 5.139|[+.297, +.443]|[+.055, +.695]|5/5|
|1QB own title|4.729 → 5.187|[+.353, +.534]|[+.095, +.808]|5/5|

This also holds within players in NFL seasons one and two, including 463 matched SF and 450 matched 1QB forecasts. Live RMSE goes 4.985 → 5.249 and 5.123 → 5.490. Excluding zero KTC quotes also preserves the main result. On the one date with five full future seasons, December 2020, the live increases are .416 SF and .437 1QB. These tests concern replay championship value. They cannot explain how the market values liquidity, trading opportunities or years after five.

KTC's top 12 accounted for 13.1% of quoted SF value and earned 18.1% of realized value. In 1QB it was 12.7% versus 26.0%. Depth below 150 absorbed 16.2% and 14.8% of the prices and earned 6.0% and 4.3%. The DynastyProcess curve goes too far in the other direction in SF. With player order held fixed its steepness increases live RMSE from 4.911 to 5.051. The historical KTC file is a later fixed list and excludes some retired players. It lacks SF TE premium. The broader expert sample gives similar rank comparisons.

With scales from earlier completed seasons only, next-season 2022–24 slopes in SF / 1QB are .953 / 1.084 live, .916 / 1.060 own, .687 / .868 expert and 1.348 / 1.398 KTC. Only three dates qualify. Adding KTC to an earlier-fitted live regression changes SF error 2.474 → 2.473 and 1QB 2.525 → 2.529. It slightly narrows the predicted top-to-bottom quartile gap in SF and widens it in 1QB. The expert indicator has positive partial slopes, but both paired error ranges include zero. Neither has a reliable advantage.

## Price calibration and uncertainty

Use the previous [replacement-level study](../level_check/own.md), including both fixed historical threshold sets, its Week 14 cohorts, veteran fits, conversion rates and small-season corrections. Live means the December 17 lineup levels, own means league-specific waiver title levels (raw in code). Truth is each player's incremental title probability from the 2015–25 waiver-enabled lineup replays, in percentage points. Negative increments stay signed, missing player-seasons count zero and year h gets weight 1/1.08^(h−1). These are simulated contributions with sampling noise. The price forecasts use the prospective SF TE transition after year one. The SF replay benchmark retains its historical premium. The thresholds and model specification are fixed retrospectively. These are reused holdouts.

* Veterans are eligible for the one_method panel with at least four games across the current cut and previous year. This includes developing players. Refit using completed seasons before the origin. All 5,307 player-bases match the previous prices and outcomes. Full means 2,920 bases in 2016–20 with all five future seasons. Recent means 2,387 bases in 2021–24 with matched prefixes of four, three, two and one seasons through 2025. All combines them. Rank5 still scores matched prefixes but selects deciles using all five projected years. Young means NFL experience 0 or 1, older means 2+. The experience split is exploratory.
* Rookies are 531 matched 2015–21 draftees with five seasons each. Known NFL slots and college features, separate annual fits and price calibration exclude the held-out class. Other classes can be later. This is a class holdout. A separate early-only development fit tests adjustment. No private player data are included here.
* A slope of one means the average return spread matches prices. Estimate realized on forecast with an intercept for each base or class. Check pooled too. Whole-year resampling retains paired prices. Enumerate through five clusters, otherwise use 50,000 draws. Use 10,000 paired player draws within NFL round groups 1, 2–3 and 4–7 as a second rookie check. Whole-class ranges govern. Career ranges above use 10,000 player draws keeping all their dates, conditional on the observed price maps. Shared NFL outcomes and small sample counts remain limitations.

Live slopes are near one. SF own has a slope of 1.079 [1.019, 1.149], with the top decile priced at 9.60 against 10.82 realized. Full-only SF own gives 1.081 [.996, 1.178]. Live 1QB shows some overpricing of the upper 30% (+.362), which largely disappears with own levels (−.023). The SF and 1QB rookie slopes have wide ranges spanning one.

Individual results vary enormously. In the highest live rookie decile, predicted versus realized means are 13.41 → 13.24 SF and 12.40 → 13.14 1QB. Individual return standard deviations are 12.88 and 16.56. In the cheapest 30%, live is low by .210 and .183. Dropping just the three highest returns in each group reverses that bias to +.058 and +.085. The extremes belong in the primary test. The deletion only illustrates uncertainty. These are forecasts of means. They supply no predictive intervals whose coverage could establish whether an individual distribution is too narrow.

## Breakouts and adjustments

Top 24 means at least tied for 24th in total fantasy points at the position, using the model's weekly scoring and fantasy regular-season weeks 1–16 through 2020 and 1–17 later. Above replacement means strictly positive season PAR even in a short season. The veteran play probability times games-weighted hit share is shown separately because it gives short seasons less weight. Neither price model supplies both requested event probabilities.

Use separate binary fits for diagnostics only. Veterans use the same position designs, ridge logits with age constraints and earlier completed outcomes, weighting a repeated player-season once in training. Rookies use position and season-specific ridge logits on the native inputs, excluding the test class. For any occurrence in five full seasons fit one binary outcome per player and origin directly. Count missing seasons as misses. Bands refer to undiscounted annual forecasts, with separate checks by total five-year price. All pooled annual exposures count, including repeated player-seasons forecast at different horizons.

Under one point for the entire five years, the chance of at least one top-24 finish runs high for veterans (live SF 8.38% → 5.82%, 1QB 10.02% → 6.95%). Rookies show similar direction with wider uncertainty. A narrower issue to monitor is payoff size in young SF players. At own annual prices below one they earned .228 against .160 predicted, bias range [−.134, −.006]. Top-24 frequency was 6.09% versus 5.71% forecast. The young SF slope exceeds one and an early-selected adjustment fails to improve confirmation. With many slices, recheck on fresh seasons before acting.

For the power test, raise each annual price to an exponent from .35 to 2 including identity. Preserve the discounted training total per candidate. Choose the lowest early RMSE of matched discounted totals. For veterans recalibrate the budget only from prior completed outcomes, with usable development origins 2018–19 through 2020 and untouched 2021–24 confirmation. For rookies train through class 2017, with nested rate and normalization on development classes only. Confirm on classes 2018–21. These are disjoint players but overlap in calendar time. No power adjustment improved held-out RMSE conclusively. In 1QB the selected flattening made veteran errors worse at both levels.

## Reproduction

Use sibling checkouts on codex/steepness. Set RAW to the frozen Week 14 nflverse directory and OUT to the absolute private scratch directory from the [own-level run](../level_check/README.md#reproduce-the-league-specific-follow-up). Required inputs are the veteran ledgers and the matching class-held-out rookie forecasts and rate files. Keep all scratch files private. Set S to a new absolute scratch directory. Run from the MaxPF root.

```sh
export LEVEL_STUDY=own OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
mkdir -p "$S/dp" "$S/ktc"
base=https://raw.githubusercontent.com/dynastyprocess/data/master/files
curl -fLsS "$base/db_fpecr.parquet" -o "$S/dp/db_fpecr.parquet"
curl -fLsS "$base/db_playerids.csv" -o "$S/dp/ids.csv"
sheet=https://docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs/export
curl -fLsS "$sheet?format=csv&gid=991742784" -o "$S/ktc/sf.csv"
curl -fLsS "$sheet?format=csv&gid=699541356" -o "$S/ktc/1qb.csv"
python fit/steepness/annual.py "$S" "$OUT"
python ../nfl-prospect-model/explore/steepness/rookies.py "$S" "$OUT"
python fit/steepness/calibration.py "$S"
python fit/steepness/markets.py "$S"
python -m pytest -q tests fit/level_check fit/steepness
python -I tests/test_lineup.py
```

The sources update. The December 18 [hashes](archives.sha256) identify the inputs used here. Compare slopes.csv, tiers.csv, bands.csv and adjust.csv with the calibration tables and ranks.csv, market.csv and shape.csv with the market tables. Aggregate reports only. No release, rollover edits, lock changes or scoring changes.
