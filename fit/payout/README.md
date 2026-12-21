# Does payout weighting improve trade and draft prices?

> Historical level comparison. “Live” below refers to the baseline used in this study. Use the [current payout levels and rates](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) for pricing.

**Keep the December 17 started-point levels across veterans, prospects and picks for now.** Dollar value is the relevant objective for cash prizes. The payout thresholds fit realized production well, but the proposed switch fails the [frozen rule](plan.md) on recent Super Dynasty veteran error and Die Nasty close trades. Both losses are small and sensitive to design. The league-specific title-only proposal also loses to started levels on recent SF veteran error when measured against dollars. This result concerns the new yardstick. It does not invalidate the earlier title-only comparisons. No release, dashboard, export or hub update.

[All paired results and position diagnostics](results.md) · [Replay audit](../replay_audit/README.md) · [Level protocol](../level_check/plan.md)

## What is known

The [public Sleeper API](https://api.sleeper.app/v1) settings and winners brackets for Super Dynasty 2025–26 and Die Nasty 2023–26 show 12 teams, six qualifiers and two first-round byes. Weeks 15–17 end with both a championship and a third-place game between semifinal losers. Division winners get the byes in Die Nasty. Super Dynasty has no divisions. Replaying actual starts matches the winners, runners-up and third-place finishes of all four completed seasons. The 2026 bracket is incomplete and contributes no outcomes.

Public settings and metadata did not establish either league's cash payouts or weekly prize cutoff. Apply Colin's amounts to both. A player adds the difference between the same recipient's outcomes with and without him. Over the draws, dP is the change in probability of **finishing exactly** in the specified place. Include every eligible player, allowing negative changes. Keep cash before discount in the scratch CSV.

    dollars = 3700 × dP(first) + 1250 × dP(second) + 500 × dP(third) + 40 × dE(weekly highs)
    equivalent titles = dollars / 3700
    price points = dollars / 37

A weekly high counts all 12 teams. Compare points rounded to cents and split ties equally. Assume regular season only, weeks 1–13 through 2020 and 1–14 thereafter. Extending to the fantasy final with all 12 teams still eligible increases the fitted rate from 9.961 to 10.109 SF and 11.952 to 12.120 1QB per 100 PAR. No cutoff shifts by more than 0.011 point per game. Playoff qualification has no separate cash prize in the calculation. The app's non-playoff draft order runs from lowest to highest MaxPF. A player can worsen the value of an owned pick even when he never starts. That is a separate asset channel depending on traded pick ownership. It is excluded here.

## What the replays say

For each of 6,318 player-seasons per format, use the [audited](../replay_audit/plan.md) 150 snake drafts and 40 schedules per draft from 2015–25. The insertion, donor, free agents, weekly projections, stat-line availability mask, scoring and bracket remain fixed. All championship increments agree with the audit to 1e-10. Add the game between the two semifinal losers on the final week. The synthetic payouts inherit the audit's unusually even teams, retrospective eligibility and nonexclusive wire. The separate standings check uses actual starters. The actual-roster player experiments use projected starts on those weekly rosters with the actual donor and all 12 potential recipients, plus 256 assignments of the original fixtures. They retain transactions in both worlds. The interpretation is conditional on those rosters and NFL outcomes.

Fit four thresholds and one nonnegative common rate within each league by the original linear least-squares criterion. PAR is positive season points above games times that position's threshold. Use weeks through the fantasy final except for playoff qualification, which uses regular-season performance. The results file also gives qualification on full-season production and **separate** rate and threshold fits by position as checks.

|League and objective|QB|RB|WR|TE|
|---|---:|---:|---:|---:|
|SF started, December 17|13.43|7.93|8.36|8.00|
|SF title|15.15|9.26|9.85|9.34|
|SF payout|14.68|8.94|9.46|8.99|
|SF playoffs|12.73|7.49|8.02|7.66|
|1QB started, December 17|17.72|8.54|9.05|7.48|
|1QB title|18.91|9.92|10.48|8.75|
|1QB payout|18.60|9.46|10.05|8.33|
|1QB playoffs|17.47|8.05|8.70|7.21|

Dollar slopes through zero at the payout thresholds add across components. The first-place contribution at these cutoffs differs from the rate fitted at the higher title cutoffs. First place accounts for 71% and 73% of the resulting marginal value. Including the smaller prizes lowers the replacement bar at every position. Rates per 100 PAR correspond to $368.55 and $442.22 in incremental payout.

|Dollars per PAR|1st|2nd|3rd|Weekly|Total|
|---|---:|---:|---:|---:|---:|
|SF|2.632|0.615|0.208|0.231|3.686|
|1QB|3.218|0.687|0.249|0.269|4.422|

The tables use base or all for synthetic draws and overlap for synthetic teams in the same seasons as real teams. Exact uses real rosters and their fixtures. Mix varies fixture assignments. League and mixleague add the actual kicker and defense points plus division byes in 1QB. Premium is SF 2025 at 1.50 per TE catch. The main comparison reprices both synthetic and real at 1.25 in SF and omits K/DEF in 1QB.

At the fixed payout thresholds the matching snake → actual roster → shuffled fixture rates are $3.71 → $4.03 → $4.48 SF in 2025 and $4.46 → $3.97 → $3.78 1QB in 2023–25. Using 1.50 per SF TE catch gives $3.48 → $4.82 → $3.71. Including K/DEF and division byes on actual 1QB rosters gives $3.49, then $3.94 reassigned. Jointly estimated levels vary sharply with one playoff draw. Direct prediction using earlier synthetic rates on the real rosters gives mixed results. Four brackets are too few to set the scale.

## Decision and robustness

Use the same dollars as truth for **every** price. For each of the three fixed level tables, fit the payout rate on earlier seasons and relearn the low-price adjustment. Refit all four veteran equations per position, Week 14 inputs, same availability method, groups, discount of 1/1.08 per additional year and outcome availability. Preserve the 2027 SF scoring of 1.25 per TE catch and 1.00 thereafter, interpolating the latter level to 8.77 for payout and 9.14 for title. Started uses its own 1.00 fit. The 2016–20 test has all five seasons, while 2021–24 has four through one. Error and bias are measured on the observed discounted totals. Positive bias means too expensive.

* On observed PAR in 2016–25 with preceding rates, payout improves error versus started from 1.098 to 1.049 SF and 1.125 to 1.085 1QB. Only SF clears the paired range. With all thresholds also estimated before the test year the improvement versus started is inconclusive in both leagues. Payout beats title on this fully dated direct comparison.
* In 2021–24 SF, payout raises forecast RMSE by 0.0131 points, about $0.48, against payout-calibrated started levels. The largest position losses are QB and TE. A second independent set of 150 drafts per year gives +0.0164 with the forecasts frozen. Counting weekly awards through the final or keeping the TE premium constant preserves the loss. Relearning **all** thresholds before every origin instead gives +0.0075 with a range of −0.0017 to +0.0168. The 1QB gain survives this check. Both earlier fixed-table comparisons are unresolved.
* Rookie price, slot price and first and four-pick returns tie against started by whole class. The pooled results also tie against started. The close-trade test loses 1.03 percentage points in 1QB. Exact enumeration confirms the loss with the prespecified common peer set. Its range includes zero if the title or payout board alone selects peers. SF's tiny apparent gain against title in the 50,000 draws also crosses zero with exact enumeration. Prefer exact results at these boundaries.
* Keeping the old title-only prices numerically unchanged makes them systematically low for the more generous yardstick. Repricing at payout levels beats those unchanged prices on veteran RMSE in both eras and both leagues. That comparison bundles changing units, rate and thresholds. The refitted comparison isolates the threshold decision. Even against unchanged started prices, 1QB close trades still decline.

Full-sample threshold estimates are retrospective. The dated sensitivity refits all three from preceding seasons, including reconstructed started labels from the level study. Repeated holdouts, overlapping career windows and small numbers of years limit certainty. The independent-draw sensitivity changes the outcome simulations only. The all-weeks forecast sensitivity changes the evaluation target only. The extended fit in the joint table estimates both thresholds and rate afresh.

Use paired whole-base or whole-class intervals, enumerated through five years, otherwise 50,000 draws. The private sibling's annual models omit the entire outer class from all five fits, then omit one more class in turn to set the common rookie rate on the remaining classes. Veteran calibration also excludes the outer entrants and return years. The balanced rookie rates per 100 forecast PAR at payout thresholds are 11.935 SF and 14.087 1QB. Tests use historical NFL draft picks and may train on later classes. The 531 players span 2015–21. The 336 slots score individual occupancy outcomes on 4,000 matched boards per class. One manager drafts from a random seat for four rounds on identical draws, seeds 18 and 71. Player-within-round intervals use 10,000 draws and are secondary.

Pool_veteran combines 4,055 aligned veterans, rookies and slots. Pool_forward uses preceding-rate veteran bases with all five years and only corresponding classes. Fairness compares the higher forecast against the higher realized return on same-year pairs within the larger of one point and 25% of the mean rookie price, using the three forecasts' mean to select both sides. Exclude tied outcomes, credit half for tied predictions and weight each rookie equally. Fairness_forward uses the smaller forward pool.

Revisit after the 2026 playoffs add a second SF bracket and the 2022 class completes five seasons. Confirm the weekly cutoff before any release. This research branch inherits a prior title-level proposal. Do not publish its inherited snapshots.

## Reproduction

Use the local scratch and software from the [replay audit](../replay_audit/README.md#reproduction). S must contain the frozen pools, compiled kernel, league and public API subsets and the per-mode replay control files. RAW is the Week 14 nflverse directory. STARTED holds the original and archive-corrected started-point CSVs from the [level reconstruction](../level_check/README.md#reproduce). PRIOR holds the original league-specific forward and nested level study results for unchanged-price controls. Use absolute paths and keep private work, outcomes and generated rows outside git. The private sibling needs its level study work files. The script settings.py rechecks the public configuration with no sign-in. The numerical work uses the frozen responses.

```bash
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
unset LEVEL_STUDY PAYOUT_OUT
D=fit/payout
OUT="$(mktemp -d)"
mkdir -p "$OUT/constant"
python "$D/settings.py"
for lg in sf 1qb premium; do python "$D/replay.py" "$OUT" "$lg"; done
export PAYOUT_OUT="$OUT"
python fit/level_check/forward.py "$OUT"
python "$D/compare.py"
python "$D/compare.py" new
python "$D/compare.py" "$PRIOR"
python "$D/dated.py" "$STARTED"
for step in positions real_prices stress; do python "$D/$step.py"; done
(
  cd ../nfl-prospect-model
  python explore/level_check/refit.py "$OUT"
  python explore/level_check/evaluate.py "$OUT"
  for lg in sf 1qb; do python explore/payout/pair.py "$lg" "$PRIOR"; done
  python explore/payout/fair.py
)
python "$D/tables.py" > "$OUT/aggregate.md"
python "$D/tables.py" --private > "$OUT/class-aggregates.md"
unset PAYOUT_OUT
python -m pytest -q tests fit/level_check fit/replay_audit fit/payout
python -I tests/test_lineup.py
```

In scratch, each league and mode CSV has one row per player-season. First, second, third and playoffs are incremental probabilities. High and post_high are expected additional high-score weeks. Prize1, prize2, prize3 and weekly are dollar changes. Cash is their sum, payout is cash divided by 3700 and extended adds the playoff-week highs in equivalent titles. Only aggregate tables are tracked.
