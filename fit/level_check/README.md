# Which replacement levels belong on the trade page?

> Historical level comparison. “Live” below refers to the baseline used in this study. Use the [current payout levels and rates](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) for pricing.

[Protocol](plan.md) · [Paired results by position, class and year](results.md) · [Frozen tables](thresholds.py)

**Update.** [The league-specific comparison](own.md) supersedes this aligned proposal. Reproduction instructions for the follow-up are below. The original review used aligned waiver title levels for Redux, prospect trade prices, picks and the MaxPF manager's rookie board. The veteran simulator forecasts lineup scoring and availability separately. It has no matching title PAR threshold to change. The consensus draft order stays fixed. The annual rookie conversion remains distinct from the conversion on observed player-seasons.

## What the aging study measured

**Started lineup points with waiver pickups.** All twelve aging-study constants reproduce to eight decimal places. Waivers were already enabled. The change was the target and the pooling across leagues. The December 17 import in `ab65d4d` has no run manifest. The SF levels match the engine parameters in `d799d47` at 1.25 and 1.00 per reception. The 1QB levels match the December 8 simulator in `09c5c2d` and [archived estimates](../leagues/1qb_levels.json).

Use [calibrate_levels.py](../calibrate_levels.py) with the November 29 rosters, 2015–25, 150 drafts and 40 schedules per draft, through fantasy Week 16 to 2020 and Week 17 thereafter. Each format has 6,318 player-seasons. The weekly waiver ranks in QB/RB/WR/TE order are 4/8/5/12 SF and 5/7/6/8 1QB. Managers can start the corresponding free agent when that improves the projected lineup. The simulator uses untagged Sleeper projections in 2020–25. Started points measure the difference in points scored by those lineups. MaxPF asks for the best possible lineup in hindsight in the regular season. Titles measure the player's change in championship probability across the simulated schedules.

|Started points fit|QB|RB|WR|TE|
|---|---:|---:|---:|---:|
|SF at 1.25, Dec 8 archive|13.36963|7.95891|8.38623|8.05618|
|SF at 1.25, Dec 17 and reconstructed|13.43019|7.92815|8.35969|8.00361|
|SF at 1.25, current positions|13.43027|7.92848|8.35978|8.00434|
|SF at 1.00, Dec 17 and reconstructed|13.43072|7.84349|8.28817|7.73679|
|SF at 1.00, current positions|13.42869|7.84382|8.28802|7.74109|
|1QB, archive and Dec 17|17.71895|8.53863|9.05270|7.47759|

The December 18 nflverse cache lists Justin Shorter as a WR. The original replay exports have him at TE in both 2024 and 2025. With current positions, 5,936 SF and 5,918 1QB title outcomes match the archived December 8 runs. Restoring only that designation in memory for those two seasons restores all 6,318 in **each** format and reproduces the aging levels. He scored zero, but his position affects simulated rosters. The scratch change applies only to the provenance test. All forecast comparisons keep the Week 14 data and score against the archived title outcomes.

On the same reconstructed SF 1.25 run, MaxPF yields 11.06/5.56/5.84/5.41 and titles 14.97/9.14/9.64/9.19. The engine parameters changed after the original December 8 replay.

## Why the title numbers are higher

The started fit minimizes squared error between additional lineup points and positive season PAR, separately by position. The title fit estimates four thresholds **and one shared slope** so that positive season PAR times that slope best predicts additional title odds. Depth can contribute points during absences yet add little to championship probability. A higher threshold and a steeper rate concentrate value on high-production seasons. The best threshold on observed production need not minimize error when forecasting the same production years ahead.

The prior Redux levels are also normalized. Starting from each league's title levels rounded to .001, average RB and WR across the two leagues. Shift QB and TE by the mean of the two offsets in that league. For instance, the Dec 8 SF raw title cutoffs 15.151/9.257/9.851/9.338 become 15.47375/9.5895/10.164/9.66075. [origin.py](origin.py) recovers both old tables from the original archived title rows before and after `09c5c2d`. The cross-league offset accounts for about .32 in SF. The 1.00 SF TE threshold 9.24825 is an interpolation between the published .50 and 1.25 levels. Neither title table has a separate 1.00 entry. The [historical premium check](results.md#sf-calendar-check) removes this interpolation.

## Test with both thresholds and rates refitted each year

The [main comparison](results.md#direct-calibration) tests the three specified tables at fixed values. As a sensitivity check, [dated.py](dated.py) estimates even the cutoffs from earlier seasons alone, predicting each of 2016–25 on the same 5,771 player-seasons per league. The SF started fit uses the reconstructed December 17 engine and the 1QB started fit uses December 8. Each title recipe uses its own original replay history, with the same cross-league adjustment. Only the threshold and slope fitting windows roll. The simulator parameters and scoring rules remain retrospective. Both paired ranges include zero for both alternatives.

|League|Started RMSE|Nov title and 95% change|Dec title and 95% change|
|---|---:|---:|---:|
|SF|1.152|1.127 [−.065, +.016]|1.140 [−.062, +.040]|
|1QB|1.173|1.160 [−.044, +.017]|1.153 [−.066, +.029]|

## Forecast comparison

Use production one_method.project for every origin and format with the chosen levels. All four regressions refit separately, including the two level-dependent targets. For base t use outcomes strictly before t. Fit the zero-intercept slope on realized PAR at that format's replay scoring. Estimate each low-value correction from forecasts for completed seasons only. The [shared code](../gains/redux.py) clusters repeated residuals by player. Match all inputs, players, low-price calibration procedure, scoring schedules and annual 8% discounts. Count absent players' subsequent contributions as zero. Compare fresh live-control projections with the previous study, then verify the staged production CSVs.

|Full 2015–25 rate per 100 PAR|Veteran SF|Veteran 1QB|Rookie SF|Rookie 1QB|
|---|---:|---:|---:|---:|
|Dec 17 started|5.914|7.327|6.711|8.210|
|Nov title|7.301|8.079|8.785|9.264|
|Dec title|7.995|8.866|10.042|10.410|

The private comparison refits the four existing prospect models for each of five annual targets at the same levels. Use the 2008–21 training archive. For a test draft class, refit without that class. For each of the six other calibration classes, also omit that inner class. Balance aggregate projected and realized five-year discounted title points on those nested forecasts after applying the veteran small-season adjustment. For that adjustment remove the test class from veteran fitting and its five calendar seasons from the rate and adjustment labels. This is the existing annual whole-class design. It can use later classes and known NFL picks. The historical draft-order proxy uses a separate set of rankings. Keep player-level inputs and results private.

Use paired changes throughout. Enumerate whole-base resamples for at most five bases. For larger series draw 50,000 whole-year samples. The seven-class tests hold players, picks and veteran peers with the same first season together. Supplement with 10,000 paired within-round player draws. Take the empirical 2.5 and 97.5 percentiles. A range covering zero is unresolved. Few independent classes, repeated players, overlapping seasons and previously examined holdouts limit inference. Historical level tables were themselves estimated using the replay span. This is a retrospective comparison of those fixed tables.

## On the Week 14 page

2027 picks use the same simulated orders and draft capital. Correction to the original review numbers. Slot files contain undiscounted annual values. Apply the page's 1/1.08^h weights once to report the discounted five-season total. The previous analysis summed before discounting. The page itself already applied the weights correctly. The [comparison](page.py) now verifies all 12 displayed 2027 tiers per format. This table compares live with the aligned December 8 proposal. The historical fallback for unmodeled picks already used the December 8 title levels.

|Pick|SF|1QB|
|---|---:|---:|
|1.01|17.30 → 15.70|17.49 → 16.15|
|1.06|7.31 → 6.57|5.87 → 5.52|
|1.12|5.36 → 4.95|3.56 → 3.42|
|2.06|3.85 → 3.67|2.49 → 2.43|

|Rostered position|SF largest absolute move|1QB largest absolute move|
|---|---|---|
|QB|Cam Ward 8.7 → 6.2|Josh Allen 10.4 → 9.5|
|RB|Jahmyr Gibbs 22.7 → 24.3|Jahmyr Gibbs 25.7 → 26.9|
|WR|Luther Burden III 7.6 → 5.2|Luther Burden III 7.6 → 5.7|
|TE|Brock Bowers 19.4 → 20.9|Brock Bowers 13.9 → 12.9|

Jeremiah Smith has the largest absolute 2027 board move in both formats, 19.76 → 17.80 and 19.67 → 18.03. Refitting the usual KTC relation on the same 367 veterans gives mean absolute KTC gaps 528.03 → 524.15 SF and 603.26 → 602.50 1QB. Spearman rank correlations .835 → .868 and .809 → .836. KTC is a comparison only.

## Release checks

The saved Week 14 inputs recreated the previous roster JSON before substitution, apart from build date. Refit the two one_method files starting from the stored baseline columns. Recompute prospect exports, pick values, KTC comparisons, roster totals, page and summary. No KTC scrape or new simulation. All original baseline season values match by player. The December 16 simulation is preserved, with only the joined tank values refreshed. The static prospect page retains all 22 datasets and changes only public title and PAR values. Node trade checks and Chromium at 390 and 1280 pixels cover both formats. Keep the December 17 lock and January 6 scoring separate.

For draft #27 the historical local patch (omitted here) targeted five calendar-aware source files at `391861d`. Apply it on the draft side in scratch and keep the branch’s board, recent prospects and raw share exports. Regenerate output files. When starting from the same master CSVs, the Week 14 veteran tables, pick JSON and HTML matched byte for byte. The 2028–32 fixture showed 9.14 for TE and passed Node trade checks. The draft branch itself is unchanged.

## Reproduce

Set RAW to the December Week 14 nflverse cache and OUT to an absolute scratch directory. Have the two commits `09c5c2d` and its parent, along with `d799d47` and the data branch snapshot `374fbca`, available locally. The private sibling checkout contains the class and trade scripts. Only aggregates are included here.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
P=fit/level_check
mkdir -p "$OUT/old"
git archive 374fbca sleeper_players.csv.gz sleeper_projections.csv.gz | tar -x -C "$OUT"
git archive 09c5c2d maxpf fit/history.py fit/calibrate_levels.py fit/leagues | tar -x -C "$OUT/old"
sed 's/"te_bonus": 0.75/"te_bonus": 0.5/' fit/leagues/superflex.json > "$OUT/sf100.json"
python -I "$P/replay.py" "$PWD" "$OUT" fit/leagues/superflex.json now125 1
python -I "$P/replay.py" "$PWD" "$OUT" "$OUT/sf100.json" now100 1
for cfg in superflex 1qb; do
  python -I "$P/replay.py" "$OUT/old" "$OUT" "fit/leagues/$cfg.json" "old$cfg" 1
done
# Second run of 2024–25 only, using the position in the archived exports.
python -I "$P/replay.py" "$PWD" "$OUT" fit/leagues/superflex.json now125_archive 1
python -I "$P/replay.py" "$PWD" "$OUT" "$OUT/sf100.json" now100_archive 1
for cfg in superflex 1qb; do
  python -I "$P/replay.py" "$OUT/old" "$OUT" "fit/leagues/$cfg.json" "old${cfg}_archive" 1
done
python "$P/origin.py" "$OUT"
python "$P/dated.py" "$OUT"
python "$P/forward.py" "$OUT"
python "$P/score_levels.py" "$OUT"
python "$P/page.py"
python -m pytest -q tests fit/lifetime fit/level_check
python -I tests/test_lineup.py
node fit/ktc/page/test_window.cjs
```

## Reproduce the league-specific follow-up

Use the Week 14 RAW directory, an empty absolute OUT directory and the same single-threaded settings as above. The [market check](market.py) uses the frozen live and aligned commits `d799d47` and `a4c4005`, the proposed Week 14 snapshot, and hub `7a1c7c5` for roster identities. The matched class evaluation runs inside the private checkout. Never commit scratch rows.

```sh
export LEVEL_STUDY=own
python fit/level_check/forward.py "$OUT"
python fit/level_check/correction.py "$OUT"
for ref in own own-aligned; do
  LEVEL_STUDY=$ref python fit/level_check/score_levels.py "$OUT"
  mv "$OUT/scores.csv" "$OUT/$ref.csv"
done
# Now run the sibling model's explore/level_check README follow-up commands.
python fit/level_check/market.py "$OUT"
python fit/level_check/page.py
unset LEVEL_STUDY
```

The two settings change the reference column of the paired intervals. Omitting LEVEL_STUDY retains the initial comparison with November. The full rerun checks the actual staged one_method rows for both leagues. The [tests](test_levels.py) also check raw lookup, interpolation and all 60 spots in both formats against the tank engine. Keep earlier results attached to their own snapshots.
