# RB workload retention · December 19, 2026

**Keep the live blend.** The correction improved five-season forecast RMSE and captured more of the historical draft-capital gap. The registered trade test was inconclusive in both formats. The fresh, shorter comparison was negative in each format and each entry class.

[Plan](PLAN.md) · [Early selection](SELECTION.md) · [Frozen choices](frozen.json) · [All comparisons](checks.csv) · [Annual errors](annual.csv) · [Original trade pairs](guard.csv) · [Original gap](gap.csv)

## Primary decision

Additional expected dollars per close trade, including unchanged calls, from switching to the challenger. First range resamples whole classes. Second resamples players within class and draft tier. Only the selected residual rule could qualify. Positive numbers favor the change.

|Rule|SF gain [class] [player]|1QB gain [class] [player]|
|---|---:|---:|
|Slower prior decay|−1.18 [−2.84,0.48] [−2.93,0.15]|+0.07 [−1.08,1.50] [−1.34,1.45]|
|Selected draft-tier residual|+6.40 [−0.85,14.47] [−0.65,14.37]|+1.73 [−4.86,9.69] [−5.63,8.66]|
|Workload forecast|+1.19 [−1.69,5.16] [−1.76,4.18]|+0.77 [−1.41,2.80] [−1.34,2.60]|

At Week 14 of year one (2016–20 classes) or year two (2016–19), 154 backs had 269 player checkpoints with all five future seasons complete. In each format 152 players had at least one comparable established player. The selected rule changed 1,188 of 25,644 SF decisions and 1,109 of 26,725 in 1QB. Average over fixed peers within one live value point or 25% of live price, whichever is larger. Then average over available checkpoints, players and entry classes in order. Pay the difference between the sides selected, with ties split. Use the same simulated team payouts, years and peers for both arms. Marginal payouts cover first, second, third and regular-season high scores ($3,700/$1,250/$500/$40). Discount once at 8%, starting with weight one next season.

|Draft class|2016|2017|2018|2019|2020|
|---|---:|---:|---:|---:|---:|
|SF|19.88|0.42|−4.46|3.84|12.31|
|1QB|16.19|−2.38|1.15|2.27|−8.58|

The 2016 class carries much of the gain. Omitting a class gives +$3.02 to +$9.11 SF and −$1.88 to +$4.31 1QB. An independent 1,200-deal replay gives +$6.44 [−0.69,14.56] / +$1.96 [−3.55,10.05]. The exported historical prospect prices give +$5.75 [0.92,10.65] / −$2.91 [−16.74,9.00]. Those prices can include training information unavailable at the time. This sensitivity still fails the two-format rule.

## The later check reverses the result

The earlier [capital study](../market/rb_capital/RESULTS.md) already used 2016–22. Even with all 2016–22 classes included at the shorter two-season horizon, gains were +$3.02 [0.46,5.39] SF and +$1.62 [−0.64,3.88] 1QB. At one season the gains were +$0.24 / +$0.56. On the original seven-class simultaneous-start trade book the gains were +$0.47 [−0.58,1.58] / +$0.69 [−0.26,1.78]. Starts from 2018 alone were positive with class intervals above zero. That subset cannot replace the primary comparison. All 198 SF and 329 1QB WR-rookie versus QB2 calls stayed identical.

The 2023–24 backs were outside that original gap test. Other research used some of the same seasons. Fifty backs contributed 75 player checkpoints with a complete next season. The 2023 class covers two checkpoints, the 2024 class only one. A 2025 rookie's first forecast here would purchase 2026, which is incomplete.

|Fresh one-season decisions|2023|2024|Mean [class] [player]|Dollar RMSE, live → selected|
|---|---:|---:|---:|---:|
|SF|−2.68|−0.42|−1.55 [−2.68,−0.42] [−2.96,−0.20]|77.47 → 79.99|
|1QB|−0.61|−0.07|−0.34 [−0.61,−0.07] [−0.72,0.02]|78.64 → 80.84|

With only two classes the class limits reduce to the two endpoints. Do not infer precise harm. For the single complete two-season forward cohort (2023 rookies buying 2024–25), the change was −$14.04 SF and −$0.68 1QB. Its player ranges include zero. No whole-class range is possible. The forward checks compare matched annual windows, with no invented tail outcomes.

## Why the idea still looks plausible

The selected rule raised predicted payouts on rounds 2–3. It trimmed first-round prices in a sample where those players were already too cheap. Only eight first-rounders enter the five-season error check. The 2023–24 one-season trade result for rounds 2–3 alone was also negative in both formats.

|Five-season check|SF live → selected|1QB live → selected|
|---|---:|---:|
|Dollar RMSE|239.76 → 237.15|243.18 → 240.75|
|Overall signed bias|−19.35 → −17.45|−8.21 → −6.53|
|Round 1 bias|−136 → −180|−92 → −131|
|Rounds 2–3 bias|−162 → −126|−144 → −108|
|Later and undrafted bias|+13 → +9|+19 → +14|
|Realized on predicted slope|1.135 → 1.140|1.048 → 1.053|
|Nominal 80% coverage|78.1% → 79.1%|75.4% → 77.1%|
|Mean interval width, dollars|228 → 238|222 → 217|
|Mean within-class Spearman|.571 → .565|.630 → .632|

Bias is forecast less replay dollars. RMSE changes were −$2.61 [−4.81,−0.20] [−6.34,1.55] SF and −$2.44 [−4.95,−0.76] [−6.17,1.77] 1QB. The higher SF coverage came with wider intervals. The paired class ranges on absolute calibration and coverage errors and rank differences include zero.

We also reproduced the prior end-of-season comparison byte for byte before applying the frozen correction. On the same 116 players with eight games in 2016–22, the adjusted rounds 1–3 advantage in years 2–3 was $127 SF and $143 1QB. The live reconstruction captured $47/$50, increasing to $64/$69. That leaves $63 [−1,133] / $74 [3,176] unexplained. After year two, the next two years' predicted gap rose from $58/$61 to $84/$90 versus $113/$122 observed. This diagnostic uses the original end-of-season cut, observed production controls and annual forecasts without career extensions. It cannot establish profitable trades.

## Protocol and checks

* The plan was committed as dc2bb44 before fitting. The early-only selection was committed as c907550 before confirmation. The [grid](early.csv) has 138 settings per league. Each fold leaves out a whole entry class, combining both checkpoints and using only labels through 2015. Slower decay scales the evidence rate. The other methods fit ridge models on time, age, games, production, current volume and share, and price. Subtract expected capital given these same controls from observed capital before applying its fitted coefficient. The dollar residual targets the live error in annual value points. Workload targets carries plus targets, including zero for exits, converted by the early through-origin rate. Weight duplicate annual outcomes inversely by appearances. The selected residual uses tier indicators and interactions with career games and square root of price, penalty 200 and 75% strength. Bound each adjustment at half the annual quote plus 0.25 points, with floor zero. One point represents $37.
* Use dated draft fits from earlier realized labels, with an early pick-only fallback. Use the long historical panel for early model fitting. Use live NFL features from 2008 and training bases from 2010 on confirmation. The current feature definitions, replacement levels, decay parameters, college inputs and career specification can reflect later research. Two unlinked 2010 prospect rows receive no prior. Refit the annual payout scale and low-value correction with earlier completed outcomes. Use the deployed hybrid with dated transitions and historical mature cohorts where available, normalizing the tail on that base's NFL forecasts. Before mature history exists use factor one. The shifted prior uses the same price conversion, its own career adjustment and the live year-six and seven shares. Calendar reconstructions approximate the deployed specification and do not recreate a historical live quote. Archived prospect prices replace that channel only in the sensitivity.
* During verification after the initial comparison, we found extra prediction-only players in the low-value calibration and a longer NFL history than deployed in confirmation. We restored ordinary training eligibility and the production start dates. Early data and frozen choices were identical. The initial dollar changes of +$5.89 and +$2.08 became +$6.40 and +$1.73. Neither run passes. Direct comparison against the live annual fitter, rate, discount and weekly weights passed at 2016, 2020 and 2024 in both leagues. We also verified the original trade means before substitution. No other position can move. The research scope preserves the draft endpoint and follows the deployed early path at fixed inputs. The trade evidence is at Week 14. No other weekly cut is claimed as a validated improvement.
* Resample 10,000 times with seed 191219. Keep both checkpoints of a player together, preserve fixed peers and refit no parameters on later data. Within each class and checkpoint, rank each player once regardless of appearances at other checkpoints. Use midranks and recompute them for each player draw. Conditional uncertainty does not include model selection or repeated use of these seasons. Intervals for the coverage diagnostic use the [early errors](SELECTION.md). They describe conditional historical dispersion. The five-year yardstick cannot adjudicate the lifetime target and both arms retain the hybrid.

## Reproduction

Use the paired private prospect scripts described in `explore/payout/retention.md` with private scratch folder E. The [previous study](../market/rb_capital/README.md) documents the NFL data and payout archives. Run the following in a disposable checkout with the early panel present. Preserve the early freeze and supply the later panel only after selection.

```bash
python study.py
python evaluate_retention.py
python audit.py
python -m pytest -q test_retention.py
```

In checks.csv, p denotes the calendar prior and a the exported prior. The decision column uses live as the zero reference for incremental payout. All forecast metrics retain their natural units. Empty class limits denote a single class. Rows by tier, eight games, checkpoint and class are diagnostics. The audit independently reproduces the calls by selecting the realized side on a merged pair table, checks that replacing held-out labels cannot alter predictions and verifies censoring. The [guard table](guard.csv) uses the original benchmark's averaging by draft entrant.

**Revisit** after 2026 finishes for the 2024 class's full two-season outcome and the first 2025 result. A serious repeat of the five-season test needs additional mature classes. The first complete year-one 2023 horizon ends in 2028. Keep this rule frozen for a new comparison or pre-register a different mechanism separately. Require a positive class lower bound in both formats, no deterioration on the registered checks and support outside the original sample. Do not promote the favorable SF subset alone.
