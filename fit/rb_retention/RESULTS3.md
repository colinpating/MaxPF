# Does opportunity tell us when to move on from a prospect?

**Keep the current blend.** Higher picks often do better after limited rookie usage. The live prices already anticipate much of that gap. A faster switch to NFL evidence after just a few targets made TE trades worse. The constrained fits found essentially zero extra reason to slow the update for better picks.

[Plan](PLAN3.md) b26d828 · [Early selection](SELECTION3.md) · [Frozen fits](frozen3.json) 432a606 · [Every comparison](checks3.csv) · [Seven-class guard](guard3.csv) · [Continuity](continuity3.csv)

This is the third study using overlapping holdouts. The 2016–22 cohorts and the recent 2023–24 entrants had appeared in earlier work. These seasons were sealed for this selection but cannot supply a fully independent confirmation. No outcomes after 2025 entered. The earlier [audit and pooling gate](SELECTION2.md) determined how to use older history. All fitting examples come from 2008–14 classes with labels completed by 2015. Cross-validation leaves one draft class out at a time.

## The blocked-player hypothesis

Compare R1–3 picks with R4+ and undrafted players in the same draft class. Restrict to under one quarter of the fixed full-season opportunity unit by Week 14. This allows at most 62 rookie carries plus targets for RB, 24 for TE and 32 for WR. Adjust for opportunity units, age and statistical games using class fixed effects. Report the discounted years 2–3 payout difference in dollars. First 95% range resamples entire classes and governs conclusions. Second resamples players within class and round group. The [mechanism table](mechanism3.csv) also contains the early estimates, unadjusted comparisons and live signed bias gaps.

|2016–23|Earlier / later picks|SF dollars [class] [player]|1QB dollars [class] [player]|Live forecast gap SF / 1QB|
|---|---:|---:|---:|---:|
|RB|16 / 116|+52.9 [−26.7,133.5] [−5.8,106.6]|+67.0 [−17.1,152.3] [10.1,121.7]|37.2 / 39.3|
|TE|23 / 74|+28.1 [1.6,74.5] [3.4,54.1]|+12.9 [1.3,35.2] [−0.8,26.6]|23.4 / 16.8|
|WR control|40 / 169|+8.5 [−0.7,20.1] [5.2,12.3]|+7.1 [0.2,15.2] [4.2,10.2]|6.4 / 5.1|

Without those controls the RB gap is +$68.6/+$82.7. With controls the class ranges cross zero. The WR pattern is smaller and still detectable in 1QB. These data do not identify who was blocked by a teammate, injured or ineffective.

Summing weekly offensive snap percentages through Week 14 and dividing by 16 gives a separate check on low playing time. Only include matched snap records, never substitute zero for an absent crosswalk. Coverage was 192/215 RB, 115/130 TE and 263/303 WR in confirmation. The 2012 archive was empty. For low snaps the adjusted RB gap is +$79 [41,119] [6,152] SF and +$82 [43,125] [10,154] 1QB. Live already anticipates about $48/$51. TE differences shrink to +$6/+$2 and WR to +$10/+$8, with all four class ranges including zero. This is a diagnostic with different player coverage.

## Trading results

A uses cumulative carries plus targets and elapsed time. B adds nonnegative log-slot gradients on both rates. C uses the same capital terms on games and time. Fit both formats jointly with separate coefficients by position. No family met the early error condition at RB. The registered lowest-error fallback A therefore runs for information only. B's selected slot gradients are below 1e−10 and lead to the same calls. The gentler TE check is an extra sensitivity within A's grid, specified after seeing early results and frozen before confirmation.

Use the exact study 2 peer book and calendar priors. Both arms include the same annual career adjustment, discount 8% starting at one, and use $37 per point under $3,700/$1,250/$500 and $40 regular-season weekly highs. Compare every eligible established player within one point or 25% of the live quote, whichever is larger. Split ties and count unchanged decisions. Average first within player, then class, then across classes. With multiple checkpoints, give each player one vote. The pooled sample has 345 young players, with at least one peer for 344 SF and 343 1QB. Use 10,000 paired draws and seed 191219. Numbers are incremental dollars per decision.

|Years 2–3|SF [class] [player]|1QB [class] [player]|
|---|---:|---:|
|A and B, 48,306 / 52,353 pairs|−1.54 [−2.59,−0.65] [−2.87,−0.38]|−1.18 [−2.08,−0.19] [−2.37,−0.15]|
|A, RB alone|−0.03 [−0.14,0.05] [−0.14,0.04]|−0.31 [−1.10,0.11] [−1.08,0.10]|
|A, TE alone|−3.89 [−6.42,−1.71] [−6.94,−1.16]|−2.56 [−4.48,−0.39] [−5.18,−0.18]|
|C|−1.27 [−2.30,−0.35] [−2.55,−0.16]|−0.91 [−1.71,0.001] [−2.03,0.06]|
|Gentler A|−1.27 [−1.95,−0.61] [−2.45,−0.27]|−1.15 [−2.07,−0.18] [−2.33,−0.17]|

A lost in seven of eight SF classes and six of eight 1QB classes. Every single-class omission left both estimates negative. The independent redraw gives −$1.52/−$1.12 and the archived exported prior −$1.47/−$1.31. The latter can incorporate information unavailable at the time. Hypothetical WR changes were under one cent per trade in both leagues. No actual WR or QB prices were changed.

An [after-the-fact decomposition](trace3.csv) attributes −$1.18/−$0.91 per pooled decision to the 33 TEs with **at least** 25 opportunities, about 77% of each loss. At 25 targets in year one A retains about 3.5% prospect weight, compared with about 34% live at ten games. It puts almost the entire price on the NFL forecast. At zero targets it keeps 78%, then drops to 42% on the first target. The data did not support moving so far toward either endpoint.

## Checks on A

|Guard|SF live → A|1QB live → A|
|---|---:|---:|
|Years 2–3 RMSE|136.95 → 137.41|139.91 → 140.16|
|Signed bias, overall|−5.96 → −5.70|−6.67 → −6.47|
|R1|−41.35 → −43.67|−34.57 → −35.53|
|R2–3|−16.85 → −16.99|−21.66 → −21.83|
|R4+ and undrafted|1.41 → 2.10|2.00 → 2.47|
|Slope / 80% coverage / rank|1.186 / .793 / .519 → 1.164 / .791 / .513|1.190 / .786 / .473 → 1.177 / .789 / .468|
|Five-season RMSE|209.92 → 208.98|203.00 → 202.73|
|Five-season bias, overall|−4.79 → −5.61|0.31 → −0.43|
|R1|17.55 → 9.60|34.25 → 28.37|
|R2–3|−87.18 → −90.34|−78.97 → −81.71|
|R4+ and undrafted|11.25 → 12.02|13.68 → 14.21|
|Slope / 80% coverage / rank|1.099 / .775 / .575 → 1.104 / .783 / .567|1.020 / .764 / .619 → 1.020 / .757 / .610|

Overall RMSE changes include zero. The first-round point bias guard fails for years 2–3. Five-season Rounds 2–3 absolute bias worsens in both leagues, and 1QB rank falls with class range [−.017,−.002]. The corrected rank gives each player equal weight per checkpoint before bootstrap multiplicities. Both ranges for each metric are in checks3.csv, with p for calendar priors and a for archived exports.

|Additional dollars per decision|SF [class] [player]|1QB [class] [player]|
|---|---:|---:|
|Five seasons, 2016–20 bases|+1.55 [−0.60,5.04] [−0.94,5.54]|+1.62 [−0.28,3.60] [0.01,3.73]|
|Seven-class book|+0.11 [−0.23,0.48] [−0.23,0.48]|+0.51 [−0.04,1.13] [−0.02,1.05]|
|2023–25 one-season payouts|−0.06 [−0.20,0.03] [−0.24,0.11]|+0.15 [−0.15,0.45] [−0.06,0.39]|
|2023–24 entrants alone|−0.01 [−0.03,0.01] [−0.21,0.18]|+0.05 [−0.25,0.35] [−0.20,0.22]|

The original benchmark reweights all four linked cohorts and leaves missing prior seasons on the NFL endpoint. All 198 SF and 329 1QB WR-rookie versus QB2 decisions are identical. The early-season path still starts at the draft price, interpolates Weeks 1/4/8 and reaches the full update by Week 14. Current and historical paths are continuous and monotone at fixed endpoints. With actual weekly evidence and Week 14 endpoints held fixed, the largest current TE step rises from 0.52 to 2.19 points SF and 0.41 to 1.54 1QB. The gentler version limits those to 1.24 and 0.89. RB maxima move 1.07 → 1.07 and 1.16 → 1.16. Historical A maxima at TE were 3.65/2.85. These isolate the weight, excluding forecast and injury news.

## Reproduction and next check

Use the paired private prospect instructions in explore/payout/retention.md. Reproduce opportunity.py and compare the frozen settings to 432a606 before running confirm3.py, mechanism3.py, continuity3.py and trace3.py. Run the seven-class and endpoint verification in the private worktree. No live changes. In January 2027 keep the fits frozen and separately score 2024 year 3 and 2025 year 2 once regular-season payout replays finish. A new hypothesis must be registered before reviewing those outcomes. A direct measure of a healthy player's blocked role would need dated depth charts, injuries and evidence on the starter ahead of him. Low volume alone cannot distinguish those states.
