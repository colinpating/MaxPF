# Can older classes improve RB workload pricing?

**Keep live prices.** Earlier picks tend to keep more of the backfield. How much extra value to put on a first-round pick beyond the current price changes sharply across eras. The ordered fit learns a zero correction. Even forcing the change that earned the most in early trading loses a little in SF, and it makes the SF Rounds 2–3 five-season error worse.

[Plan](PLAN2.md) committed at 1ed06a4 · [Audit and selection](SELECTION2.md) · [Frozen parameters](winner2.json) committed at ea6aae1 · [All held-out comparisons](checks2.csv) · [Original seven-class benchmark](guard2.csv)

## More history

The [input audit](audit2.csv) passed. Of 168 historical drafted RBs, 160 have resolved IDs and 146 have some regular-season stats. Of those, 140 have RB stats and 121 have them as rookies. Five recorded only FB stats and one only LS stats. Apply the live RB position filter, including zero RB production for draft picks without an RB line. Excluding those six altogether in an extra historical sensitivity still gives zero active fits passing the early gates. The 2008+ forecasts and held-out cohort are unchanged throughout.

Below, a gap is Rounds 1–3 minus Rounds 4+ and undrafted, adjusted for age, Week 14 rookie production, volume and class. Require eight statistical games. Measure share change as year-2 share of team RB carries and receptions minus rookie share. Use the weeks the player had a line, with zero for season exits. Production is positive annual PAR over the following two seasons at that season's replacement, discounted once at 8%. Scoring for backs is identical in both formats. Brackets give paired 95% ranges, **whole classes first** and players within class and round group second. The first range decides.

|Entry era|Backs|Team RB share retained, pp|Years 2–3 PAR|
|---|---:|---:|---:|
|1999–2007|99|+27.8 [13.7,40.7] [18.4,37.2]|+43.2 [27.9,72.4] [9.6,73.4]|
|2008–14|92|+9.1 [2.0,19.8] [0.4,17.5]|+21.2 [1.2,50.7] [1.8,40.0]|
|2016–23|112|+18.4 [9.5,29.1] [9.8,26.1]|+34.4 [−3.7,73.2] [8.3,54.0]|

The complete 2014 two-season outcome includes 2016, so the training gate used 2008–13 for this contrast (+34.4 [18.2,59.5] [11.8,58.2]). The ranges overlap across eras and neither mechanism reversed. In the later eight classes the adjusted share difference was positive eight times, the PAR difference six. Relative to late picks, firsts retained 15.8 pp and Rounds 2–3 retained 18.8 pp. Their respective production gaps were +77.8 and +26.5 PAR. Only 11 firsts qualified in that matched sample. The direct firsts versus Rounds 2–3 contrast of +51.3 PAR has a class interval of [−32.8,155.9] and a player interval of [0.9,100.2]. A strict premium for firsts is hard to estimate from those data.

[Early contrasts](era2_train.csv) · [Completed contrasts](era2_confirm.csv) · [Early trend](trend2_train.csv) · [Complete modern trend](trend2_confirm.csv). [Separate early tier trends](tiers2_train.csv) and [completed tier trends](tiers2_confirm.csv) leave unsupported contrasts blank. Use the completed 2008–14 rows for description, the early rows for selection.

## What the extra signal buys

The registered early choice is modern only. All three selected specifications, including full pooling and 10% weight on older classes, give the same numbers as live. All 48 settings with a nonzero final correction used full pooling and failed early guardrails. The 2016–23 primary includes 215 eligible RBs, 214 with SF peers and 213 with 1QB peers. Each comparison fixes peers by Week 14 live prices within one point or 25%, whichever is larger. Pay the realized difference between the selected sides, half on ties, including zero on unchanged calls. The payout replay uses $3,700/$1,250/$500 and $40 regular-season weekly highs. Apply 8% annual discount starting at one next season, and convert value points at $37 each. Average peers, checkpoints per player, players and classes in that order. Ten thousand paired draws use seed 191219.

|Years 2–3, dollars per decision|SF, 28,893 pairs|1QB, 30,129 pairs|
|---|---:|---:|
|Selected, full and down-weighted|0 [0,0] [0,0]|0 [0,0] [0,0]|
|Forced minimum early R1 harm|−0.086 [−0.194,0] [−0.211,0]|+0.054 [−0.012,0.116] [−0.003,0.109]|
|Forced maximum early dollars|−0.012 [−0.347,0.425] [−0.364,0.330]|+0.315 [−0.117,0.739] [−0.066,0.753]|

These two extra comparisons were specified after early fitting and frozen before confirmation for diagnosis only. Neither clears the SF point-estimate requirement. The stronger trading rule changed 139/238 decisions, going positive in three of eight SF classes and five of eight 1QB classes. A separate replay draw gives −$0.008/+$0.280. Switching to historical exported prospect priors gives +$0.184/−$0.135. Exported prices can use information unavailable at the time and cannot decide the result.

## Guardrails

Selected forecasts and calls are identical to live, so every paired difference is zero. To show what a change would cost, the following tables compare live with the **forced maximum early dollars** rule. Bias is forecast minus payout. Dollar guard ranges for both rules and both kinds of bootstrap are in the linked tables.

|Metric|Years 2–3 SF|Years 2–3 1QB|Five seasons SF|Five seasons 1QB|
|---|---:|---:|---:|---:|
|RMSE|160.13 → 160.03|171.56 → 171.39|239.76 → 239.87|243.18 → 243.29|
|Bias|−23.21 → −23.51|−21.22 → −21.71|−19.35 → −19.90|−8.21 → −9.11|
|Firsts|−163.50 → −160.47|−150.41 → −145.48|−136.42 → −132.38|−92.22 → −85.64|
|Rounds 2–3|−46.52 → −47.58|−46.56 → −48.28|−161.61 → −163.36|−143.82 → −146.68|
|Later|−2.17 → −2.53|−0.17 → −0.76|+13.12 → +12.57|+18.52 → +17.63|
|Calibration slope|1.331 → 1.329|1.260 → 1.258|1.135 → 1.134|1.048 → 1.047|
|80% interval coverage|76.4 → 76.0%|79.4 → 79.4%|78.2 → 78.4%|75.4 → 76.0%|
|Within-checkpoint Spearman|.496 → .501|.479 → .484|.571 → .571|.630 → .628|

The first-round change helps later, but the corresponding early overprediction was already $140.91/$127.55. The SF Rounds 2–3 five-season RMSE rises $434.73 → $435.42, a change of +$0.69 [0.09,1.20] [0.11,1.13]. The whole-class ranges for overall RMSE, absolute bias, calibration error, coverage error and rank all include zero. Intervals use the registered out-of-fold 80th percentile of absolute dollar errors scaled by forecast size. Within each class and checkpoint the rank bootstrap uses only multiplicities. The #38 fix changed 42 previous Spearman rows and no other metrics.

|Incremental dollars|SF|1QB|
|---|---:|---:|
|Five seasons, 2016–20 bases|+0.359 [−0.781,1.546] [−0.578,1.622]|−1.084 [−3.540,1.108] [−2.945,0.621]|
|Original seven classes|+0.019 [−0.036,0.078] [−0.040,0.092]|+0.123 [−0.118,0.398] [−0.064,0.364]|
|2023–25 single-season payouts|−0.001 [−0.019,0.016] [−0.026,0.027]|+0.110 [−0.051,0.295] [−0.079,0.304]|
|2023–24 entrants, one season ahead|+0.008 [−0.006,0.023] [−0.027,0.051]|+0.063 [−0.018,0.144] [−0.019,0.177]|

The five-season sample covers year-one checkpoints for 2016–20 entrants and year-two checkpoints for 2016–19 entrants. The seven-class book preserves its original weighting by entrant. No WR rookie versus QB2 calls changed out of 198/329. The forward comparison covers 105 players buying 2023–25 and separately 50 from 2023–24 drafts. Calendar slices reweight players and classes within each slice, so their simple average can differ from the pooled result. The earlier studies already saw 2016–22 and 2023–24. These are held out from this selection but are not independent replications. No 2026 outcomes enter the test.

## Retest and reproduction

In January 2027, after the regular season and payout replay are complete, score the 2024 draft's year 3 and the 2025 draft's year 2. Keep the frozen peer definition and coefficients, report those incremental observations separately and require a real price change, nonnegative dollars in each league, no wholly negative class range, no clear deterioration on any guard, no worse point absolute first-round bias and no negative forward comparison in both leagues. A new candidate needs a new plan before seeing those results.

Follow the private prospect instructions in `explore/payout/retention.md` for E, RAW and the original price caches. Run `era2.py`, then `ordered.py` with only early inputs. Verify the frozen files against ea6aae1 before running `confirm2.py` and the private `retention_guard2.py`. The price reconstruction checks 2016, 2020 and 2024 against the live annual forecasts, career factors and blend weights. The primary also independently reconstructs payouts by selecting each side of every trade. Run `python -m pytest -q fit/rb_retention` from the MaxPF root.
