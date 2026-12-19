# Does continuous draft position improve trades for young backs?

**Keep the current prices.** The live estimates run high for productive late picks and low for earlier picks in these classes. The extra correction moves prices only slightly. It misses the 1QB dollar requirement and reduces five-season SF rank accuracy. Allowing the effect to vary with rookie production loses money in SF. Neither setting earned a release.

[Registration](PLAN4.md) at 5e34bc4 · [Selection](SELECTION4.md) and [freeze](frozen4.json) at 893e21b · [Full comparisons](checks4.csv) · [Original seven-class check](guard4.csv).

This is the fourth family on overlapping holdouts. The later one-season windows also contain previously studied players. Observations stop in 2025. Results use the same historical live reconstruction, with $37 per value point, 8% discount, regular-season high scores and the payout-weighted levels in each league. SF TEs earn one point per reception throughout. The class range comes first and determines the conclusion. The second resamples players within round and class, keeping checkpoints together. Both are paired 95% percentile intervals with 10,000 draws. Uncertainty is conditional on the observed peer books. Adjacent classes have overlapping payout years.

## What is mispriced?

Signed price less realized dollars at Week 14 of year one, for years two and three. Strong means eight statistical games and positive PAR in the format. Values average players within class, then classes. See [direct checks](direct4.csv).

|Group|SF players|SF live bias [class] [player]|1QB players|1QB live bias [class] [player]|
|---|---:|---|---:|---|
|Strong late|11|+64 [−57,182] [2,122]|7|+149 [17,290] [118,180]|
|Other late|149|−4 [−21,11] [−20,9]|153|−6 [−24,10] [−22,7]|
|Rounds 1–3|55|−87 [−160,−12] [−134,−41]|55|−85 [−166,−5] [−141,−31]|
|Round 1|12|−163 [−369,37] [−272,−55]|12|−150 [−378,61] [−292,−9]|
|Rounds 2–3|43|−47 [−111,23] [−95,−1]|43|−47 [−119,33] [−103,6]|

A [same-class diagnostic](contrast4.csv) restricts both groups to the same years and stratifies secondary draws by subgroup within round. Strong late minus other late was +$68 [−44,180] [4,128] SF and +$148 [12,286] [111,187] 1QB. Dropping any one represented class leaves +$26 to +$106 and +$91 to +$205 respectively. Against strong Rounds 1–3 the gap was +$103 [18,186] [12,194] and +$105 [1,231] [41,169]. These comparisons have six SF and five 1QB classes. The strong groups differ across formats. This is a descriptive association with considerable uncertainty.

## How much does the new book add?

244 different anchors, 459 checkpoints, 2016–23 entrants. Every matched player contributes equally within class after averaging his eligible checkpoints. A first-round back with one alternative receives as much weight as a classmate with hundreds. Round 1 represents 0.40% of SF pairs and 0.34% of 1QB pairs, but 12 backs across seven classes. The expanded choice set adds alternatives without adding independent first-round players.

|Round group|SF established / young / picks|1QB established / young / picks|
|---|---:|---:|
|1|267 / 353 / 53|219 / 324 / 48|
|2–3|5,416 / 6,463 / 1,408|5,315 / 6,298 / 1,347|
|4+ and undrafted|65,409 / 75,362 / 14,477|68,507 / 77,455 / 14,655|
|Total|169,208|174,168|

[Counts by checkpoint](pairs4.csv) use zero for both checkpoints together. A year-one comparison purchases the next two seasons, a year-two comparison purchases only year three. The peer uses that same horizon, even if its NFL experience differs. Reprice both sides together. The original vet-only counts and counterfactual sign calculations were checked separately.

Historical December prospect boards in today's methodology were unavailable. The slot forecast uses the live unknown-class fallback with dated historical drafts, including position conversion and the hybrid when estimable. This estimates the historical opportunity set. Applying the specific current 2027 board to earlier seasons would expose future information. Realization follows the actual player in the next consensus order. It is a proxy for the league's individual draft selections. Fantasy Football Calculator 12-team rookie ADP supplies 43 slots for 2017 and 38 for 2018, shared across formats. One duplicate and one deleted row leave their ranks empty. For 2019–20 use August DynastyProcess, then the archived format-specific FantasyPros rankings for 2021–25, 60 slots each. Pre-2014 training drafts lack orders. Match ranks only where observed. No private rows are exported.

## Results per decision in dollars

|Comparison|SF change [class] [player]|1QB change [class] [player]|
|---|---|---|
|A, log pick|+.044 [−.125,.256] [−.064,.152]|−.059 [−.454,.286] [−.280,.127]|
|B, production interaction|−.970 [−3.146,.245] [−3.012,.193]|+.020 [−.401,.371] [−.208,.228]|
|A, first round|−.39 [−3.22,1.82] [−.68,−.10]|−2.26 [−8.85,1.96] [−3.03,−1.52]|
|A, original first checkpoint against vets|−.108 [−.437,.199] [−.307,.082]|−.582 [−1.947,.151] [−2.013,.322]|
|A, five seasons|+.288 [−.091,.738] [−.665,1.264]|+.240 [−.221,.756] [−.983,1.458]|
|A, original seven classes|+.078 [.0004,.227] [−.060,.235]|−.031 [−.146,.085] [−.146,.079]|
|A, payout seasons 2023–25|+.024 [−.022,.076] [−.013,.059]|+.068 [.009,.169] [.007,.129]|
|A, 2023–24 entrants only|−.015 [−.039,.009] [−.065,.021]|+.015 [.002,.029] [.004,.029]|

All 512 settings increased early pooled MSE. The minimum-error diagnostic A uses 25% strength, penalty 200, two-class half-life and a constant annual correction. [Annual fit records](history4.csv) show zero increments in 2016–17, a peak in 2020 and smaller increments later. Round groups never enter the fit. A changes 13 SF and 14 1QB first-round decisions. After the rookie year it moves first-round bias from −$163.5 to −$160.6 and −$150.4 to −$146.7. It changes only one and three calls respectively among the strong late picks, moving their biases to +$63 and +$148. B changes two and five calls there. The stronger early-dollar settings for A and B yield −$.024/−$.138 and +$.002/−$.123 in confirmation. Neither clears both point signs.

Removing all picks gives +$.042/−$.035 for A, restricting to format-specific orders +$.050/−$.078 and redrawing payouts +$.063/−$.096. In the [post-confirmation influence check](leverage4.csv), A gains in three classes, loses in four, ties one in each format. Omitting one class moves SF between −$.049 and +$.095 and 1QB between −$.181 and +$.103. B's SF loss is concentrated in 2018 (−$8.34 per decision). Dropping one anchor can reverse that result. The omission check holds peers and fits fixed.

## Forecast safeguards

|Metric across both checkpoints|SF live → A|1QB live → A|
|---|---:|---:|
|Remaining years 2–3 RMSE, dollars|121.84 → 121.75|130.70 → 130.68|
|Signed bias|−12.70 → −12.68|−11.66 → −11.63|
|R1 bias|−128.02 → −125.62|−119.92 → −116.88|
|R2–3 bias|−27.86 → −26.87|−28.09 → −26.84|
|Late bias|−.86 → −1.27|+.25 → −.25|
|Calibration slope|1.322 → 1.312|1.269 → 1.256|
|80% coverage|81.72% → 81.72%|82.73% → 82.91%|
|Within-class and checkpoint rank|.5208 → .5195|.4770 → .4769|
|Five-season RMSE, dollars|239.76 → 239.45|243.18 → 243.23|
|Five-season rank|.5714 → .5691|.6304 → .6300|

The SF five-season rank change is −.00234 [−.00415,−.00054] [−.00950,.00388]. It fails the signed whole-class safeguard. Forecast diagnostics include all eligible anchors even when a book has no match. The 527 WR rookie versus QB2 decisions were unchanged. [Continuity checks](continuity4.csv) verify monotonicity over 0.01-pick steps, the early progress knots, zero change at draft and untouched years outside 2–5. The largest weekly movement attributable to A at fixed quotes was .066/.078 value points in historical checkpoints and .193/.172 on the 49 eligible current backs. Only the continuity audit uses current quotes. No 2026 outcomes enter the evaluation.

## Revisit in January 2027

Keep the specification fixed. Add 2024 year three and 2025 year two when the full 2026 payout replays are available. Report those incremental decisions separately and then extend the complete-window analysis through 2024. Refresh consensus outcomes and dated historical slot inputs only as they become available. Reconsider only with nonnegative dollars in both formats, no clearly adverse class interval, better first-round bias, intact rank and other safeguards, and independent additional support among strong late picks. A new release decision needs a fresh registered confirmation because the original early MSE screen failed.

The private prospect source documents the preparation in explore/payout/retention.md. Run continuous.py on early inputs, verify the frozen files, then confirm4.py, audit4.py and leverage4.py with later panels. The seven-class check runs separately in the prospect worktree. Tests in test_continuous.py cover time isolation, the undrafted boundary, monotonicity, self exclusion, discounted horizons and repricing an affected counterparty.
