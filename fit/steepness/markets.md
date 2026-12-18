# Archived prices and realized championship value

[Study](README.md) · [Analysis](markets.py)

## Coverage

These are post-Week-14 calendar dates. Use both market archives and both Redux variants on their intersection. DP means FantasyPros dynasty ECR with the [DynastyProcess basic curve](https://dynastyprocess.com/values/). [DynastyProcess data](https://github.com/dynastyprocess/data/tree/master/files) supply do and dsf ranks, with player identifiers for matching. Use 10500 exp(−0.0235 × ECR) without rounding or any subsequent customizations. This reconstructs the curve on that day’s ranks. The [KTC community archive](https://docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs/edit) supplies standard SF and 1QB prices. The SF archive lacks TE premium.

|Date|Eligible|DP SF / 1QB|KTC either|Intersection SF / 1QB|
|---|---|---|---|---|
|2020-12-17|578|313 / 334|192|169 / 172|
|2021-12-17|604|421 / 358|251|236 / 216|
|2022-12-16|613|430 / 399|305|295 / 283|
|2023-12-15|597|344 / 347|386|322 / 324|
|2024-12-13|573|365 / 334|384|327 / 312|

Recompute Redux from games ending before the snapshot day. Thursday's Week 15 game is included on the four Friday dates. There is no time-of-day information on when experts updated their rankings. Use a FantasyPros-to-GSIS crosswalk, then unique standardized names among eligible players for KTC. Drop missing quotes and draft picks. Keep observed zeros. Reject ambiguous identifiers. No backfill. The KTC sheet tracks a fixed list of 464 player columns and omits some players who retired. The intersection can favor survivors, especially in 2020. Also check all matched ECR players without requiring KTC coverage, drop zero KTC prices, and restrict to years one and two of NFL experience. The latter two checks and the shape swaps below are exploratory.

## Rank and concentration

Average individual-year Spearman rank correlations and percentages, giving each date equal weight. Order is top 12 / 13–36 / 37–72 / 73–150 / rest. Each measure ranks its own players on exactly the same cohort. Share of return uses signed discounted replay value, including negative contributions. Split ties fractionally at cutoffs. Observed horizons are 5/4/3/2/1 years. Live and own use price for the observed window. Live5 and own5 use full five-year prices to select names even where only part of the window can be scored.

|Sample|Format|Measure|ρ|% of price|% of realized value|
|---|---|---|---|---|---|
|common|SF|live|0.520|20.3 / 26.4 / 26.1 / 22.2 / 4.9|19.4 / 27.4 / 26.4 / 20.7 / 6.1|
|common|SF|own|0.514|22.0 / 27.6 / 25.3 / 20.1 / 4.9|18.5 / 27.4 / 26.1 / 21.9 / 6.1|
|common|SF|dp|0.510|25.7 / 33.7 / 25.0 / 13.7 / 1.9|18.1 / 28.0 / 25.9 / 21.6 / 6.3|
|common|SF|ktc|0.497|13.1 / 19.4 / 22.4 / 28.8 / 16.2|18.1 / 28.0 / 24.7 / 23.2 / 6.0|
|common|SF|live5|0.517|22.0 / 27.0 / 25.5 / 20.8 / 4.6|19.9 / 25.2 / 27.9 / 21.2 / 5.8|
|common|SF|own5|0.511|23.6 / 28.0 / 24.5 / 19.1 / 4.7|19.3 / 25.2 / 28.2 / 21.4 / 5.8|
|broader|SF|live|0.448|18.8 / 24.5 / 24.7 / 23.6 / 8.4|19.2 / 26.9 / 25.2 / 20.5 / 8.2|
|broader|SF|own|0.441|20.5 / 25.7 / 24.0 / 21.4 / 8.4|18.3 / 27.0 / 24.8 / 22.1 / 7.7|
|broader|SF|dp|0.437|24.6 / 32.3 / 24.4 / 15.4 / 3.3|17.9 / 26.8 / 25.6 / 20.5 / 9.3|
|broader|SF|live5|0.445|20.5 / 25.2 / 24.1 / 22.3 / 8.0|19.7 / 24.8 / 26.5 / 20.3 / 8.6|
|broader|SF|own5|0.439|22.1 / 26.1 / 23.3 / 20.4 / 8.1|19.1 / 25.0 / 26.8 / 21.3 / 7.7|
|common|1QB|live|0.476|23.3 / 29.7 / 26.4 / 17.0 / 3.6|27.0 / 25.7 / 25.7 / 16.7 / 4.8|
|common|1QB|own|0.472|25.7 / 30.2 / 24.6 / 15.7 / 3.8|27.8 / 28.8 / 21.9 / 16.7 / 4.9|
|common|1QB|dp|0.470|26.4 / 34.3 / 24.8 / 13.1 / 1.3|28.8 / 27.6 / 23.2 / 16.7 / 3.7|
|common|1QB|ktc|0.468|12.7 / 20.1 / 23.4 / 29.0 / 14.8|26.0 / 27.4 / 24.0 / 18.3 / 4.3|
|common|1QB|live5|0.476|24.4 / 30.6 / 25.2 / 16.4 / 3.5|27.3 / 24.2 / 27.2 / 16.8 / 4.6|
|common|1QB|own5|0.472|26.6 / 30.7 / 23.7 / 15.4 / 3.7|26.8 / 26.5 / 25.3 / 16.5 / 4.9|
|broader|1QB|live|0.413|21.8 / 27.9 / 25.4 / 18.4 / 6.5|26.8 / 25.4 / 24.9 / 16.1 / 6.8|
|broader|1QB|own|0.410|24.1 / 28.4 / 24.0 / 16.8 / 6.7|27.3 / 28.4 / 21.1 / 15.8 / 7.4|
|broader|1QB|dp|0.400|25.3 / 32.9 / 24.4 / 15.0 / 2.4|28.6 / 27.1 / 22.4 / 14.3 / 7.6|
|broader|1QB|live5|0.414|22.9 / 28.7 / 24.3 / 17.7 / 6.3|27.1 / 23.8 / 26.5 / 16.1 / 6.5|
|broader|1QB|own5|0.410|25.0 / 28.9 / 23.0 / 16.5 / 6.6|26.7 / 25.6 / 25.7 / 14.6 / 7.4|

## Holding ranks fixed

For each date keep the selected Redux version's total forecast value. Swap in only the other distribution of prices, assigned by Redux rank (shape), only the other ranking keeping the original price distribution (rankonly), or both. This diagnostic needs no outcomes for scaling. The paired 95% ranges resample whole dates for the change in RMSE. The full-only check is December 2020, the single date with five realized returns. Report no interval for that one date. Young includes the first two NFL seasons only, with the swap entirely inside that group.

|Sample|Format|Set|Market|Change|Window|n|RMSE|Δ range|Bias both|New slope|
|---|---|---|---|---|---|---|---|---|---|---|
|common|SF|live|dp|shape|all|1349|4.911 → 5.051|[0.071, 0.207]|-0.235|0.791|
|common|SF|live|dp|rankonly|all|1349|4.911 → 4.885|[-0.081, 0.034]|-0.235|1.030|
|common|SF|live|dp|both|all|1349|4.911 → 4.984|[0.027, 0.127]|-0.235|0.806|
|common|SF|live|ktc|shape|all|1349|4.911 → 5.171|[0.171, 0.344]|-0.235|1.557|
|common|SF|live|ktc|shape|full|169|7.763 → 8.179|—|-0.901|1.479|
|common|SF|live|ktc|shape|recent|1180|4.352 → 4.581|[0.147, 0.294]|-0.140|1.599|
|common|SF|live|ktc|rankonly|all|1349|4.911 → 4.924|[-0.066, 0.075]|-0.235|1.016|
|common|SF|live|ktc|both|all|1349|4.911 → 5.177|[0.203, 0.326]|-0.235|1.551|
|common|SF|own|dp|shape|all|1349|4.935 → 4.995|[0.033, 0.086]|-0.486|0.869|
|common|SF|own|dp|rankonly|all|1349|4.935 → 4.921|[-0.074, 0.056]|-0.486|1.068|
|common|SF|own|dp|both|all|1349|4.935 → 4.952|[-0.040, 0.086]|-0.486|0.881|
|common|SF|own|ktc|shape|all|1349|4.935 → 5.243|[0.220, 0.395]|-0.486|1.703|
|common|SF|own|ktc|shape|full|169|7.809 → 8.276|—|-1.354|1.619|
|common|SF|own|ktc|shape|recent|1180|4.372 → 4.649|[0.187, 0.345]|-0.362|1.749|
|common|SF|own|ktc|rankonly|all|1349|4.935 → 4.946|[-0.072, 0.095]|-0.486|1.058|
|common|SF|own|ktc|both|all|1349|4.935 → 5.253|[0.244, 0.377]|-0.486|1.691|
|positive|SF|live|ktc|shape|all|1327|4.947 → 5.211|[0.174, 0.351]|-0.237|1.585|
|positive|SF|own|ktc|shape|all|1327|4.971 → 5.282|[0.220, 0.399]|-0.492|1.734|
|young|SF|live|ktc|shape|all|463|4.985 → 5.249|[0.173, 0.356]|-0.115|1.523|
|young|SF|own|ktc|shape|all|463|5.006 → 5.313|[0.185, 0.446]|-0.327|1.611|
|common|1QB|live|dp|shape|all|1307|4.756 → 4.793|[0.000, 0.070]|-0.014|0.889|
|common|1QB|live|dp|rankonly|all|1307|4.756 → 4.680|[-0.178, 0.009]|-0.014|1.053|
|common|1QB|live|dp|both|all|1307|4.756 → 4.693|[-0.139, 0.013]|-0.014|0.917|
|common|1QB|live|ktc|shape|all|1307|4.756 → 5.139|[0.297, 0.443]|-0.014|1.596|
|common|1QB|live|ktc|shape|full|172|7.081 → 7.518|—|-0.312|1.431|
|common|1QB|live|ktc|shape|recent|1135|4.296 → 4.674|[0.268, 0.447]|0.031|1.716|
|common|1QB|live|ktc|rankonly|all|1307|4.756 → 4.825|[0.009, 0.125]|-0.014|0.999|
|common|1QB|live|ktc|both|all|1307|4.756 → 5.151|[0.310, 0.455]|-0.014|1.583|
|common|1QB|own|dp|shape|all|1307|4.729 → 4.729|[-0.034, 0.023]|-0.245|0.993|
|common|1QB|own|dp|rankonly|all|1307|4.729 → 4.661|[-0.191, 0.037]|-0.245|1.107|
|common|1QB|own|dp|both|all|1307|4.729 → 4.689|[-0.121, 0.036]|-0.245|1.006|
|common|1QB|own|ktc|shape|all|1307|4.729 → 5.187|[0.353, 0.534]|-0.245|1.759|
|common|1QB|own|ktc|shape|full|172|7.057 → 7.601|—|-0.731|1.569|
|common|1QB|own|ktc|shape|recent|1135|4.267 → 4.715|[0.317, 0.529]|-0.171|1.899|
|common|1QB|own|ktc|rankonly|all|1307|4.729 → 4.820|[0.039, 0.145]|-0.245|1.044|
|common|1QB|own|ktc|both|all|1307|4.729 → 5.206|[0.378, 0.551]|-0.245|1.732|
|positive|1QB|live|ktc|shape|all|1298|4.773 → 5.157|[0.297, 0.445]|-0.015|1.609|
|positive|1QB|own|ktc|shape|all|1298|4.746 → 5.205|[0.353, 0.537]|-0.248|1.773|
|young|1QB|live|ktc|shape|all|450|5.123 → 5.490|[0.200, 0.581]|0.064|1.577|
|young|1QB|own|ktc|shape|all|450|5.089 → 5.536|[0.266, 0.693]|-0.144|1.688|

## Time-safe market scale

Scale each measure by the ratio of aggregate actual value to its aggregate quote on **earlier** matched windows of the same length that ended before the forecast season. This preserves relative prices. No additive intercept is used to put prices on the same scale. For next-season predictions in 2022, 2023 and 2024 training origins end at 2020, 2021 and 2022 respectively. The prefix sensitivity uses the entire available window in 2023 (two seasons, train on 2020 only) and 2024 (one season, train on 2020–22). No earlier completed matched five-year panel exists, so there is no five-year estimate with a fitted historical market scale. We use 2020 and 2021 for rank and concentration and as training data when outcomes mature.

Measure return on scaled price with date intercepts. Brackets resample the two or three complete dates together, so the endpoints often equal the best and worst individual result. They capture very little information about sampling uncertainty. Δ RMSE is relative to live with the same scale convention.

|Sample|Format|Window|Measure|n|Slope [year]|RMSE|Bias|Δ RMSE range|
|---|---|---|---|---|---|---|---|---|
|common|SF|next|live|944|0.953 [0.939, 0.965]|2.475|0.045|[0.000, 0.000]|
|common|SF|next|own|944|0.916 [0.897, 0.938]|2.475|0.010|[-0.013, 0.022]|
|common|SF|next|dp|944|0.687 [0.612, 0.737]|2.606|0.022|[0.063, 0.246]|
|common|SF|next|ktc|944|1.348 [1.258, 1.546]|2.570|0.165|[0.047, 0.123]|
|common|SF|prefix|live|649|0.931 [0.929, 0.939]|3.341|0.195|[0.000, 0.000]|
|common|SF|prefix|own|649|0.909 [0.909, 0.910]|3.323|0.138|[-0.021, -0.013]|
|common|SF|prefix|dp|649|0.720 [0.612, 0.753]|3.486|0.133|[0.083, 0.246]|
|common|SF|prefix|ktc|649|1.321 [1.258, 1.340]|3.509|0.367|[0.123, 0.204]|
|broader|SF|next|live|1139|1.079 [1.040, 1.114]|2.261|-0.058|[0.000, 0.000]|
|broader|SF|next|own|1139|1.036 [1.005, 1.057]|2.257|-0.078|[-0.014, 0.013]|
|broader|SF|next|dp|1139|0.734 [0.644, 0.800]|2.358|-0.017|[0.030, 0.217]|
|positive|SF|next|live|933|0.952 [0.939, 0.967]|2.489|0.043|[0.000, 0.000]|
|positive|SF|next|own|933|0.915 [0.890, 0.940]|2.489|0.008|[-0.013, 0.023]|
|positive|SF|next|dp|933|0.687 [0.613, 0.740]|2.620|0.020|[0.061, 0.245]|
|positive|SF|next|ktc|933|1.356 [1.261, 1.582]|2.585|0.164|[0.048, 0.123]|
|young|SF|next|live|309|1.103 [0.910, 1.179]|2.411|0.006|[0.000, 0.000]|
|young|SF|next|own|309|1.095 [0.891, 1.152]|2.366|-0.024|[-0.073, 0.003]|
|young|SF|next|dp|309|0.848 [0.633, 0.964]|2.466|0.045|[-0.031, 0.139]|
|young|SF|next|ktc|309|1.833 [1.475, 2.127]|2.589|0.079|[-0.001, 0.296]|
|common|1QB|next|live|919|1.084 [1.005, 1.156]|2.507|-0.002|[0.000, 0.000]|
|common|1QB|next|own|919|1.060 [0.959, 1.133]|2.487|-0.026|[-0.034, 0.006]|
|common|1QB|next|dp|919|0.868 [0.834, 0.923]|2.544|0.041|[-0.035, 0.105]|
|common|1QB|next|ktc|919|1.398 [1.285, 1.515]|2.674|0.312|[0.104, 0.207]|
|common|1QB|prefix|live|636|1.112 [1.101, 1.156]|3.388|0.028|[0.000, 0.000]|
|common|1QB|prefix|own|636|1.104 [1.096, 1.133]|3.335|-0.010|[-0.066, -0.034]|
|common|1QB|prefix|dp|636|0.935 [0.834, 0.963]|3.382|0.097|[-0.081, 0.105]|
|common|1QB|prefix|ktc|636|1.320 [1.284, 1.515]|3.705|0.562|[0.207, 0.398]|
|broader|1QB|next|live|1080|1.228 [1.172, 1.278]|2.331|-0.086|[0.000, 0.000]|
|broader|1QB|next|own|1080|1.195 [1.115, 1.248]|2.311|-0.100|[-0.033, 0.000]|
|broader|1QB|next|dp|1080|0.929 [0.874, 0.982]|2.342|-0.011|[-0.054, 0.077]|
|positive|1QB|next|live|914|1.084 [1.005, 1.156]|2.514|-0.002|[0.000, 0.000]|
|positive|1QB|next|own|914|1.060 [0.958, 1.133]|2.494|-0.027|[-0.034, 0.006]|
|positive|1QB|next|dp|914|0.868 [0.834, 0.924]|2.551|0.041|[-0.035, 0.105]|
|positive|1QB|next|ktc|914|1.404 [1.286, 1.516]|2.682|0.313|[0.105, 0.207]|
|young|1QB|next|live|298|1.488 [0.929, 1.747]|2.651|-0.137|[0.000, 0.000]|
|young|1QB|next|own|298|1.505 [0.929, 1.729]|2.583|-0.156|[-0.101, -0.011]|
|young|1QB|next|dp|298|1.049 [0.632, 1.295]|2.705|-0.003|[-0.020, 0.111]|
|young|1QB|next|ktc|298|1.897 [1.255, 2.712]|2.924|0.138|[0.041, 0.412]|

## Does market value add information?

Compare OLS with intercept and Redux alone against the same fit plus one market measure. Both regressions are re-estimated using only the same earlier completed outcomes as the scale. Spread is the average prediction gap between the top and bottom Redux quartiles, holding player selection fixed. A smaller gap means flatter. Also show descriptive partial coefficients (Redux, market) estimated on the scaled evaluation observations with date intercepts. These descriptive coefficients do not produce the test forecasts. No model goes onto the page.

|Sample|Format|Window|Base + market|Partial slopes|RMSE|Δ range|Bias|Spread|
|---|---|---|---|---|---|---|---|---|
|common|SF|next|live + dp|0.748, 0.178|2.474 → 2.470|[-0.020, 0.015]|0.078 → 0.095|3.350 → 3.283|
|common|SF|next|live + ktc|0.828, 0.212|2.474 → 2.473|[-0.012, 0.008]|0.078 → 0.047|3.350 → 3.327|
|common|SF|next|own + dp|0.705, 0.194|2.472 → 2.466|[-0.022, 0.021]|0.083 → 0.104|3.124 → 3.093|
|common|SF|next|own + ktc|0.746, 0.309|2.472 → 2.468|[-0.022, 0.012]|0.083 → 0.039|3.124 → 3.156|
|common|SF|prefix|live + dp|0.613, 0.284|3.341 → 3.316|[-0.054, 0.015]|0.254 → 0.295|4.965 → 4.757|
|common|SF|prefix|live + ktc|0.912, 0.033|3.341 → 3.347|[0.003, 0.008]|0.254 → 0.147|4.965 → 4.900|
|common|SF|prefix|own + dp|0.631, 0.261|3.325 → 3.304|[-0.048, 0.021]|0.259 → 0.300|4.655 → 4.539|
|common|SF|prefix|own + ktc|0.849, 0.109|3.325 → 3.332|[0.004, 0.012]|0.259 → 0.138|4.655 → 4.740|
|broader|SF|next|live + dp|0.837, 0.197|2.259 → 2.253|[-0.023, 0.018]|-0.060 → -0.042|3.023 → 2.971|
|positive|SF|next|live + dp|0.746, 0.179|2.488 → 2.484|[-0.019, 0.015]|0.074 → 0.092|3.370 → 3.303|
|positive|SF|next|live + ktc|0.831, 0.207|2.488 → 2.487|[-0.012, 0.008]|0.074 → 0.044|3.370 → 3.341|
|young|SF|next|live + dp|0.790, 0.288|2.437 → 2.431|[-0.040, 0.050]|0.056 → 0.093|2.675 → 2.632|
|young|SF|next|live + ktc|1.044, 0.124|2.437 → 2.469|[-0.021, 0.058]|0.056 → -0.031|2.675 → 2.589|
|common|1QB|next|live + dp|0.755, 0.298|2.525 → 2.515|[-0.037, 0.014]|0.074 → 0.097|2.586 → 2.619|
|common|1QB|next|live + ktc|1.106, -0.040|2.525 → 2.529|[0.001, 0.007]|0.074 → 0.096|2.586 → 2.646|
|common|1QB|next|own + dp|0.832, 0.216|2.516 → 2.509|[-0.032, 0.024]|0.086 → 0.107|2.366 → 2.499|
|common|1QB|next|own + ktc|1.057, 0.005|2.516 → 2.522|[-0.004, 0.014]|0.086 → 0.116|2.366 → 2.554|
|common|1QB|prefix|live + dp|0.568, 0.493|3.427 → 3.387|[-0.077, 0.014]|0.147 → 0.185|3.852 → 3.912|
|common|1QB|prefix|live + ktc|1.231, -0.191|3.427 → 3.459|[0.007, 0.048]|0.147 → 0.214|3.852 → 4.108|
|common|1QB|prefix|own + dp|0.756, 0.328|3.403 → 3.372|[-0.069, 0.024]|0.169 → 0.198|3.537 → 3.762|
|common|1QB|prefix|own + ktc|1.207, -0.177|3.403 → 3.442|[0.014, 0.056]|0.169 → 0.238|3.537 → 4.007|
|broader|1QB|next|live + dp|0.836, 0.333|2.334 → 2.321|[-0.039, 0.011]|-0.076 → -0.045|2.331 → 2.385|
|positive|1QB|next|live + dp|0.755, 0.298|2.532 → 2.522|[-0.037, 0.014]|0.075 → 0.098|2.589 → 2.621|
|positive|1QB|next|live + ktc|1.107, -0.040|2.532 → 2.536|[0.001, 0.007]|0.075 → 0.096|2.589 → 2.648|
|young|1QB|next|live + dp|1.703, -0.184|2.717 → 2.711|[-0.040, 0.029]|-0.063 → -0.001|1.980 → 2.210|
|young|1QB|next|live + ktc|1.961, -0.954|2.717 → 2.747|[-0.005, 0.046]|-0.063 → -0.018|1.980 → 2.106|
