# Can five-season QB calibration prevent the career factor overshoot?

**Keep current prices.** The early data gave no basis for a QB markdown. Giving the [long-run factor](longrun.md) the best downward correction available before the first test leaves the factor unchanged. SF veteran QBs still cost 1.81 points too much on ten seasons, and five-season SF pool error rises in every whole-base resample. A freely fitted correction raises prices and makes this worse. Neither package qualifies for page preparation.

## Fit before the multiplier

The [protocol](qb-plan.md) uses only QB forecast outcomes through 2012. The 2009–11 expanding forecast search tested 36 recipes, each with a continuous correction strength from zero to one. Compare total balance, least-squares slope and their mean, alongside separate slopes by horizon or price band. Vary pooling toward the league and position. Score the weighted sum of available years by league-relative squared error, weighting each league equally. The downward-only optimum is zero. A rolling implementation of the previous half-strength blend, recalculating rates only through each previous completed season, independently returns exactly the live values for every 2013–15 base. We show the rolling recipe separately in later production eras because its parameters do update.

A second fit holds out player careers from the PAR projection in five groups on 2001–11 bases. Conversion to annual title points uses the common pre-2013 scale. Fit calibration on the other four groups and evaluate discounted sums on the fifth. The two stages share the early archive. This is development only. Among 760 QB forecasts the bias was −.524 SF and −.688 1QB. Even restricting to the 482 complete five-season forecasts through base 2007 yields realized-to-predicted ratios 1.077 and 1.837, with zero-intercept slopes 1.090 and 1.644. The early SF shortfall is concentrated in the final two full bases.

The downward fit again chooses zero. Permitting either direction reduces early relative squared error by 4.48%. This diagnostic selects annual bands ending at 0.5, 2, 5 and infinity with 500 units of squared-price shrinkage to the QB slope. The frozen SF factors are 1.260, 1.219, 1.400 and 1.159. All 1QB bands hit the 1.4 ceiling. Apply the correction only to veteran QBs before discounting and applying the frozen relative position and age factor. Incoming rookies have their own model. Pick prices use the same 4,000 orders per class as the earlier test.

## Later Week 14 production forecasts

The rolling half-blend reproduces the gains that motivated the test. The first era covers five full seasons, the second uses four through one realized seasons, all through 2025. Paired 95% intervals below are for changes in RMSE. Bias is forecast minus outcome. The later rolling estimates use data available before each base and serve as a diagnostic only. The frozen price bands never update.

|QB only|n|Live → rolling [95%]|Bias|Live → frozen [95%]|Bias|
|---|---:|---|---|---|---|
|SF 2013–2017|185|5.280 → 5.280 [+0.0000,+0.0000]|+1.837 → +1.837|5.280 → 6.762 [+1.1107,+1.8469]|+1.837 → +3.467|
|SF 2016–2020|317|6.247 → 6.222 [-0.0843,+0.0377]|+0.591 → +0.234|6.247 → 7.076 [+0.4420,+1.1759]|+0.591 → +2.113|
|SF 2021–2024|282|3.656 → 3.633 [-0.0420,-0.0068]|+0.126 → -0.158|3.656 → 4.045 [+0.1852,+0.5554]|+0.126 → +0.879|
|1QB 2013–2017|185|2.544 → 2.544 [+0.0000,+0.0000]|+0.565 → +0.565|2.544 → 3.154 [+0.4157,+0.8576]|+0.565 → +1.332|
|1QB 2016–2020|317|3.432 → 3.417 [-0.0361,+0.0108]|+0.159 → +0.018|3.432 → 3.747 [+0.1663,+0.4757]|+0.159 → +0.859|
|1QB 2021–2024|282|2.032 → 1.980 [-0.0771,-0.0221]|+0.207 → +0.129|2.032 → 2.513 [+0.2758,+0.6313]|+0.207 → +0.620|

## Same assets, five and ten observed years

Compare each column to live. Down + factor also gives the rolling package here. Bands alone isolate the freely fitted QB change. Each cell gives RMSE and its paired change interval. Whole-base or class resampling enumerates every ordered bootstrap draw across the three bases (2013–15) or five classes (2012–16). The pool links 1,692 veterans, 217 incoming rookies and 144 slots by common first season 2014–16. Slot errors include within-slot variance. Earlier and later cohorts share NFL seasons and these research holdouts have been reused. See the [primary test](longrun.md) for split limits, picks and additional controls.

|Years|Group|n|Live|Down + factor|Bands alone|Bands + factor|Bias live → down + factor → bands + factor|
|---|---|---:|---:|---|---|---|---|
|10|SF vet|1692|5.313|5.328 [-0.0400,+0.0840]|5.430 [+0.0713,+0.1645]|5.557 [+0.1191,+0.3725]|+0.895 → +0.934 → +1.141|
|10|SF QB|185|6.193|6.736 [+0.4223,+0.7596]|7.058 [+0.5550,+1.3146]|8.257 [+1.5374,+2.7699]|+0.934 → +1.814 → +3.706|
|10|SF rook|366|7.700|7.739 [-0.0133,+0.1108]|same|7.739 [-0.0133,+0.1108]|-0.319 → -0.189 → -0.189|
|10|SF pick|240|8.910|8.914 [-0.0430,+0.0710]|same|8.914 [-0.0430,+0.0710]|-0.411 → -0.223 → -0.223|
|10|SF pool|2053|5.773|5.792 [-0.0013,+0.0489]|5.862 [+0.0586,+0.1211]|5.967 [+0.1288,+0.2636]|+0.689 → +0.751 → +0.921|
|5|SF vet|1692|4.674|4.739 [+0.0108,+0.1400]|4.878 [+0.1502,+0.2516]|5.075 [+0.2706,+0.5331]|+1.153 → +1.192 → +1.399|
|5|SF QB|185|5.280|6.145 [+0.7379,+1.0247]|6.762 [+1.1108,+1.8468]|8.242 [+2.3910,+3.4893]|+1.837 → +2.716 → +4.609|
|5|SF rook|366|5.732|5.831 [+0.0405,+0.1765]|same|5.831 [+0.0405,+0.1765]|+0.558 → +0.689 → +0.689|
|5|SF pick|240|6.439|6.497 [+0.0021,+0.1263]|same|6.497 [+0.0021,+0.1263]|+0.797 → +0.985 → +0.985|
|5|SF pool|2053|4.882|4.953 [+0.0494,+0.1126]|5.044 [+0.1207,+0.2018]|5.220 [+0.2584,+0.4306]|+1.069 → +1.131 → +1.301|
|10|1QB vet|1692|4.726|4.712 [-0.0617,+0.0354]|4.754 [+0.0135,+0.0468]|4.767 [-0.0262,+0.1124]|+0.514 → +0.536 → +0.633|
|10|1QB QB|185|2.893|3.053 [+0.0539,+0.3049]|3.291 [+0.1944,+0.7040]|3.754 [+0.5277,+1.3225]|+0.282 → +0.589 → +1.479|
|10|1QB rook|366|7.295|7.299 [-0.0532,+0.0727]|same|7.299 [-0.0532,+0.0727]|-0.376 → -0.224 → -0.224|
|10|1QB pick|240|8.773|8.746 [-0.0688,+0.0455]|same|8.746 [-0.0688,+0.0455]|-0.510 → -0.289 → -0.289|
|10|1QB pool|2053|5.544|5.521 [-0.0555,+0.0040]|5.564 [+0.0100,+0.0336]|5.560 [-0.0292,+0.0596]|+0.323 → +0.374 → +0.455|
|5|1QB vet|1692|4.173|4.187 [-0.0293,+0.0692]|4.218 [+0.0305,+0.0643]|4.264 [+0.0294,+0.1685]|+0.688 → +0.710 → +0.808|
|5|1QB QB|185|2.544|2.800 [+0.1479,+0.3819]|3.154 [+0.4157,+0.8576]|3.714 [+0.8624,+1.5346]|+0.565 → +0.872 → +1.762|
|5|1QB rook|366|5.772|5.817 [-0.0235,+0.1155]|same|5.817 [-0.0235,+0.1155]|+0.284 → +0.435 → +0.435|
|5|1QB pick|240|7.029|7.046 [-0.0320,+0.0939]|same|7.046 [-0.0320,+0.0939]|+0.390 → +0.612 → +0.612|
|5|1QB pool|2053|4.707|4.714 [-0.0204,+0.0397]|4.740 [+0.0217,+0.0494]|4.771 [+0.0213,+0.1167]|+0.603 → +0.655 → +0.735|

## Calendar sensitivity

With factors trained only on ten-season labels complete before each forecast and rookies fitted on earlier classes, SF still fails. The relative factor recipe remains the retrospective early selection.

|Years|Group|n|Live|Down + factor|Bands alone|Bands + factor|Bias live → down + factor → bands + factor|
|---|---|---:|---:|---|---|---|---|
|10|SF pool|2053|5.793|5.865 [+0.0393,+0.1109]|5.881 [+0.0581,+0.1197]|6.052 [+0.1986,+0.3557]|+0.640 → +0.751 → +0.925|
|10|1QB pool|2053|5.606|5.625 [-0.0053,+0.0575]|5.625 [+0.0098,+0.0331]|5.661 [+0.0208,+0.1146]|+0.261 → +0.320 → +0.399|

## Direction of the bias

Aligned player bias excludes slots. Each cell shows live → down + factor → bands + factor.

|Years|Group|QB|RB|WR|TE|RB minus WR|RB minus QB|
|---|---|---|---|---|---|---|---|
|10|SF vet|+0.934 → +1.814 → +3.706|+1.228 → +1.010 → +1.010|+0.913 → +0.894 → +0.894|+0.421 → +0.469 → +0.469|+0.316 → +0.116 → +0.116|+0.294 → -0.804 → -2.696|
|10|SF players|+0.849 → +1.663 → +3.255|+1.051 → +0.852 → +0.852|+0.684 → +0.680 → +0.680|+0.485 → +0.545 → +0.545|+0.367 → +0.172 → +0.172|+0.202 → -0.811 → -2.403|
|5|SF vet|+1.837 → +2.716 → +4.609|+1.287 → +1.069 → +1.069|+1.146 → +1.127 → +1.127|+0.649 → +0.697 → +0.697|+0.142 → -0.059 → -0.059|-0.550 → -1.648 → -3.540|
|5|SF players|+1.799 → +2.613 → +4.205|+1.177 → +0.977 → +0.977|+1.020 → +1.015 → +1.015|+0.709 → +0.769 → +0.769|+0.157 → -0.038 → -0.038|-0.622 → -1.636 → -3.227|
|10|1QB vet|+0.282 → +0.589 → +1.479|+0.777 → +0.634 → +0.634|+0.517 → +0.561 → +0.561|+0.294 → +0.340 → +0.340|+0.260 → +0.073 → +0.073|+0.496 → +0.045 → -0.845|
|10|1QB players|+0.358 → +0.655 → +1.403|+0.589 → +0.476 → +0.476|+0.303 → +0.362 → +0.362|+0.350 → +0.399 → +0.399|+0.286 → +0.114 → +0.114|+0.231 → -0.179 → -0.927|
|5|1QB vet|+0.565 → +0.872 → +1.762|+0.839 → +0.695 → +0.695|+0.769 → +0.813 → +0.813|+0.411 → +0.456 → +0.456|+0.070 → -0.117 → -0.117|+0.274 → -0.177 → -1.066|
|5|1QB players|+0.654 → +0.950 → +1.698|+0.726 → +0.613 → +0.613|+0.653 → +0.711 → +0.711|+0.453 → +0.502 → +0.502|+0.074 → -0.098 → -0.098|+0.073 → -0.337 → -1.085|

## Rookie uncertainty

The supplementary within-round player resamples (10,000 draws) below apply to both packages. Use the whole-class intervals above to judge the result.

|Years|Group|Player 95%|Whole-class 95%|
|---|---|---|---|
|10|SF rook|[-0.0254,+0.1203]|[-0.0133,+0.1108]|
|10|SF pick|[-0.0366,+0.0524]|[-0.0430,+0.0710]|
|5|SF rook|[+0.0183,+0.1957]|[+0.0405,+0.1765]|
|5|SF pick|[+0.0053,+0.1192]|[+0.0021,+0.1263]|
|10|1QB rook|[-0.0898,+0.1070]|[-0.0532,+0.0727]|
|10|1QB pick|[-0.1099,+0.0693]|[-0.0688,+0.0455]|
|5|1QB rook|[-0.0724,+0.1697]|[-0.0235,+0.1155]|
|5|1QB pick|[-0.0859,+0.1457]|[-0.0320,+0.0939]|

The five-season SF rookie loss alone would block this package even with an effective veteran correction. Revisit if a later, independently trained adjustment holds up across a change of QB scoring era and the rookie factor also clears the shorter test. No changes to forecasts, scoring, boards, engine or page.

## Reproduction

Use the [same archive](longrun.md) with both checkouts on local `codex/qb-longrun`. Keep all inputs and intermediate files outside version control. Set D to the joint archive and OUT to an empty scratch directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
python fit/lifetime/qb_adjust.py select "$D" "$OUT/down-rolling.json"
python fit/lifetime/qb_early.py "$D" "$OUT"
cmp "$OUT/both.json" fit/lifetime/qb-frozen.json
python fit/lifetime/qb_adjust.py test "$D"
```
