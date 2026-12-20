# Which player profiles beat their price?

[December 19 amendment and current Desk results](no_cost/README.md). The original 3% analysis follows.

**December 19, 2026. No new Medium or High claim.** Pooling players helped prediction a little. It did not produce a reliable buy rule. The most interesting split is first-round picks. On average, their rookies gained resale value but earned fewer prize dollars than the cost implied for year one. The largest apparent winning advantage was for running backs aged 25–26. That extends an earlier age search, so keep it exploratory.

[Registration](ARCHETYPES.md) committed at `577476c` before computing the new outcomes. The [earlier study](RESULTS.md) was known. We tested 12 directed comparisons per outcome with Holm correction across all 12, including reused or sparse groups. No exploratory slice got a separate vote. The two reasons to consider a trade can point in different directions. The dollar result covers the next full season, so a negative result for a young asset cannot establish lifetime overpricing.

## Predictive value

For each format and claim, one ridge model combines position, age, experience, continuous draft slot, an undrafted indicator, continuous market rank, calendar and pick features. The baseline uses only market rank and month. Both train on identical rows with one purchased NFL season held out at a time, including all its earlier November, spring and summer observations. The fitted relationships are shared across the board. No model was fit to a single archetype. The later-only check requires two prior training seasons and skips the immediately preceding block because some labels would still be pending in November.

|Outcome|Format|Leave-one-season-out RMSE, baseline → surface|Paired change, season 95%|Seasons better|Earlier seasons only, baseline → surface|
|---|---|---:|---:|---:|---:|
|One-year mark, pp|SF|144.50 → 140.69|−7.00 to −0.65|5/5|114.29 → 114.71|
|One-year mark, pp|1QB|187.12 → 179.34|−12.39 to −2.76|6/7|191.68 → 187.35|
|Next-season surplus, $|SF|115.24 → 112.75|−5.94 to +1.42|4/5|125.40 → 121.71|
|Next-season surplus, $|1QB|111.10 → 109.04|−3.90 to −0.24|5/7|109.68 → 107.63|

The full cross-validation can train on later seasons, making it a generalization test. Only the earlier-only comparison is chronological. It covers 2024–25 SF and 2022–25 1QB. SF mark improvement does not replicate there. The [accuracy intervals](archetype_accuracy.csv) resample paired annual errors conditional on the predictions and are descriptive. Low starting prices can produce very large percentage moves. No return cap was applied.

## How to read the contrasts

**Net** measures the group's own change after a 3% purchase allowance. **Fit** is the difference implied by the held-out surface versus the average gross result among that month's top 180 players. **Observed** adds back the difference in held-out forecast errors, giving the actual group advantage over that benchmark, with exactly one concession. Positive relative performance can coexist with an absolute loss. A prediction alone cannot establish an edge. Both 95% ranges and adjusted p-values concern the observed contrast. The benchmark includes the focal players. The intervals share their observations on both sides.

A is WR age 21–23 in NFL draft rounds 1–2. B is RB age 25–26. C is TE in NFL years 2–3. D is SF QB age 30+. E is 1QB WR age 24 or younger, fourth round or later including undrafted, market rank 85–180. A–E use August. F is a first-round rookie pick purchased the previous November. G is a first-round rookie pick purchased in April. Both pick groups use the same first June rookie order. N counts scored player or slot observations. The 48 November slots represent 12 band prices across four classes, each band spread uniformly over four rookies. The annual and player ranges account for reuse separately.

### Market value, percentage points of opening price

|Group|Format|N|Net|Fit|Observed|Season 95%|Player 95%|Holm p|Grade|Desk lead|
|---|---|---:|---:|---:|---:|---|---|---:|---|---|
|A|SF|102|+15.6|+24.5|+14.2|-14.8 to 43.2|-8.0 to 37.4|1.000|Provisional|—|
|A|1QB|143|+27.0|+29.3|+21.8|-0.4 to 41.9|-1.8 to 47.3|0.908|Provisional|—|
|B|SF|71|-10.4|-17.6|-11.9|-41.4 to 17.8|-39.1 to 19.3|1.000|Provisional|—|
|B|1QB|100|-15.9|-26.4|-21.1|-42.3 to 0.7|-45.0 to 4.7|0.908|Provisional|—|
|C|SF|27|+28.3|+27.6|+26.9|-21.6 to 77.0|-37.9 to 112.1|1.000|Provisional|—|
|C|1QB|47|+24.8|+28.8|+19.5|-18.0 to 60.0|-29.9 to 81.4|1.000|Provisional|—|
|D|SF|41|-30.8|-25.9|-32.2|-46.7 to -17.7|-56.0 to -9.5|0.176|Provisional|—|
|E|1QB|26|+16.7|+47.4|+11.5|-61.1 to 103.3|-26.9 to 54.3|1.000|Provisional|—|
|F|SF|48|+27.3|+40.7|+39.7|15.3 to 63.7|14.3 to 67.3|0.723|Provisional|Yes|
|F|1QB|48|+68.3|+74.4|+75.5|57.3 to 96.9|39.7 to 115.7|0.084|Provisional|Yes|
|G|SF|60|+54.6|+72.8|+64.7|16.6 to 143.7|29.2 to 104.3|1.000|Provisional|Yes|
|G|1QB|84|+68.2|+80.9|+79.9|55.7 to 101.7|50.7 to 110.5|0.009|Provisional|Yes|

### Winning, replay dollars above price

|Group|Format|N|Net|Fit|Observed|Season 95%|Player 95%|Holm p|Grade|Desk lead|
|---|---|---:|---:|---:|---:|---|---|---:|---|---|
|A|SF|101|-25.8|-25.9|-41.3|-64.0 to -23.0|-59.0 to -23.0|0.250|Low|Yes|
|A|1QB|142|-41.7|-38.3|-51.3|-65.4 to -38.7|-67.7 to -35.5|0.005|Low|Yes|
|B|SF|73|+54.2|+39.6|+38.7|1.4 to 83.5|13.3 to 66.1|0.847|Provisional|Yes|
|B|1QB|102|+38.1|+26.2|+28.6|1.3 to 54.8|9.1 to 48.6|0.847|Provisional|Yes|
|C|SF|27|-3.1|+9.5|-18.6|-44.9 to -0.8|-63.5 to 22.1|0.847|Provisional|—|
|C|1QB|47|-17.0|-7.6|-26.6|-53.3 to -5.0|-57.1 to -2.1|0.847|Provisional|—|
|D|SF|46|+4.4|-6.7|-11.0|-28.8 to 4.5|-28.2 to 6.0|0.847|Provisional|—|
|E|1QB|27|-6.4|-14.7|-16.0|-29.3 to 1.8|-26.6 to 0.4|0.847|Provisional|—|
|F|SF|47|-27.8|-42.2|-42.1|-78.5 to -6.2|-70.1 to -12.5|0.847|Provisional|Yes|
|F|1QB|47|-7.9|-20.1|-20.0|-41.0 to 1.0|-46.5 to 7.8|0.847|Provisional|—|
|G|SF|59|-39.7|-47.9|-54.2|-102.5 to -3.6|-84.2 to -23.3|0.847|Provisional|Yes|
|G|1QB|83|-18.0|-24.0|-27.1|-50.2 to -4.1|-48.3 to -5.1|0.764|Provisional|Yes|

## Which findings deserve another look?

- **First-round picks appreciated.** November purchases rose a net 27.3% SF and 68.3% 1QB. April purchases rose 54.6% and 68.2%. These are changes in normalized DP quotes. Only 1QB April cleared Holm, and the [exit bounds](archetype_effects.csv) allow its +79.9 pp advantage to fall to −11.2 pp. All first-round assignees had follow-up marks, but the comparator was missing 15 players in the first April cohort. The November advantage stayed positive under the adverse bounds in both formats. The earlier pick search, short history and absence of verified trades limit confidence.
- **Where the pick change came from.** A [post-score accounting check](archetype_bridge.csv) splits the return at the first June board. From the April price to June, the average change was −8.8 pp SF and −3.1 pp 1QB. June to the following April added 66.4 and 74.3 pp of the original price before the 3 pp cost. For November the two steps were −8.3 then +38.6 SF, and +16.9 then +54.4 1QB. The increase mostly came after June. The SF April mean includes an unusually large +214.5% class in 2021. An actual manager may choose a different rookie, and a quote is no guarantee of a sale. The two timings have different exits and different cohort coverage.
- **Next-season payouts favor some established backs.** B earned a net $54 SF and $38 1QB. Relative to the average player the gains were $39 and $29. Against only peers within 2.5% they were $43 and $34. The independent redraw was positive in each league. Neither positive result cleared Holm. A lost relative to the average player in every block, including a significant adverse 1QB contrast after correction. The registered direction was a purchase. Reversing it to a sell rule after scoring would need new data.
- **No other profile passed.** A's positive resale estimates reverse at the adverse missing-mark bound. C had thin player coverage in some years, with about 3% of resamples losing a season. D had only 19 payout and 17 resale identities. E was especially sparse. The remaining groups overlap prior searches. See [all years](archetype_years.csv) and [full estimates](archetype_effects.csv), including omission, coverage, 2.5% pricing and redraw checks.

## Data and implementation

[Coverage and rates](archetype_coverage.csv) cover 14 SF and 18 1QB boards. The first November releases meeting the registered late-month rule were in 2021. DP closed November through 2025, April and August through 2026. All original top 180s linked at least 179. April excludes the incoming class. Player and draft right features use no eventual rookie identity in the pick prediction. No active-season 2026 production enters. We dropped the missing 2025 replay of a two-way player where required, retaining the market observation. Missing marks are handled by complete cases plus zero fill and bounds in both directions. Bound weights net out any player on both sides. No KTC or actual execution claim is made.

The conversion used 145–180 common players SF and 144–180 in 1QB. One DP point cost $0.0300–$0.0366 SF and $0.0254–$0.0318 in 1QB on the annual scale. Each rate uses only the dated board and previous December model with the correct annual contribution. The same rate applies to picks. The calendar reconstruction uses fixed retrospective choices with dated fit outcomes, as in [v2](RESULTS.md). The dollar target subtracts 103% of this cost from the cleaned replay at $3,700/$1,250/$500 and $40 regular-season highs. Average gross dollar surplus is the average player payout minus its dollar cost. The primary benchmark is an average player, regardless of position or price. The separate matched-price check is a useful guard against high-priced groups dominating dollar comparisons.

The grading rule requires positive 95% lower bounds for both whole-season and player-identity resampling, annual omission stability, Holm ≤.05, no clear payout contradiction and the other registered gates. There were 20,000 paired draws per range with seed 191219. Only groups with adequate support, consistent fitted sign, both intervals on one side of zero and a consistent zero-fill direction for marks enter the exploratory feed. Negative effects are historical cautions. No Medium or High cards. The Desk adds the earlier 1QB disagreement and both age trade-offs as separate leads. Keep the prior 5%-matched comparisons distinct from the new board-average results. Recheck payouts January 31, 2027 and resale August 31, 2027 with frozen rules and complete new labels. These dates are review targets, not automatic grade changes.

## Reproduce

Use the same external caches and environment as [v2](RESULTS.md), including the DP Git history with April 30, 2026 revision `62eae34`. Regenerate the private calendar files at `2bf23de` for the second-year field. To preserve earlier scratch files, use the arch subfolder of D for this private step. The reader verifies the previous fields where both versions exist. The second contribution uses the prior Week 14 forecast for the season beginning after the November purchase. Use one BLAS thread.

```sh
nice -n 10 python archetypes.py
nice -n 10 python pick_bridge.py
nice -n 10 python -m pytest -q test_archetypes.py
nice -n 10 python export_leads.py  # archived feed at 51e48e2
```

Only aggregate research is exported. The weekly Redux and Desk feeds remain independent of the review dates and static research release. Keep changes to the research export paired with the corresponding hub payload.

See [the combined cards and dollar conversion](no_cost/CLEAR.md) for the old presentation. [Lifetime Insights](LIFETIME-RESULTS.md) now owns the export.
