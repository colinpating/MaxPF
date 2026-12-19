# December 19, 2026 · archetype registration

Freeze before joining any v3 outcomes. The [three-claim design](DESIGN.md) supplies the release gates. The [earlier results](RESULTS.md) are known, including relative age, disagreement and momentum. Nothing in this study upgrades those results. Test two claims only. No execution claim, KTC inference, reverse-direction promotion, or exploration of additional cuts.

## Twelve tests per claim

Each entry below is a positive purchase hypothesis relative to an average market player. Two formats count twice. A–E use August. Numbering here is independent of v2.

|Code|Buy|Format|Reason|Reuse|
|---|---|---|---|---|
|A|WR age 21–23, NFL rounds 1–2|both|Investment can extend the development window.|New draft interaction|
|B|RB age 25–26|both|Aging fears could precede a workload drop.|Provisional, old age search|
|C|TE in NFL season 2 or 3|both|Delayed receiving roles.|New experience contrast|
|D|QB age 30+|SF|Incumbent starter longevity.|Provisional, age search|
|E|WR age ≤24, rounds 4+ or undrafted, market ranks 85–180|1QB|Inexpensive routes to upside.|Provisional, old WR lead|
|F|Next first-round pick bought in November|both|Upcoming draft attention.|Provisional, pick search|
|G|Same first round bought at April draft time|both|A known slot may cost less than its rookie.|Provisional, pick search|

A and C change the predictor relative to the 1,176-cell search. Neither draft round within youth nor NFL years 2–3 was that search's rule. Neither uses new NFL outcomes. Keep this historical reuse caveat even for a passing estimate. No season chosen from these effects.

## Panel and dating

Use final dated [DP](https://github.com/dynastyprocess/data) releases in April, August, November (days 21–31), no rank-only boards. Top 180 identifiable players, no draft rights in the denominator. Use only pre-existing classes in April to avoid double listing a rookie as a pick and player, and through the current class in August and November. Same universe rule on exit. Use all quoted eligible ranks on exit. 1QB opening seasons 2019–25, SF 2021–25 after the native change. Group November of year y−1 with April and August y for payout season y. Earliest November 2019 for 1QB, 2020 for SF. Last November 2024, April and August 2025. The final April and August 2026 releases close positions only. Use v2 identities, integer age September 1 of the opening calendar year. Exclude ambiguous links. Document top-180 linkage and any missing receipts. No completed 2026 payout.

For picks include rounds one and two as separate model inputs. November Early/Mid/Late bands split equally over slots 1–4/5–8/9–12 within a round. Ignore duplicate generic quotes. April exact slots 1–24. The player is fixed by the first June DP rookie board with 24 linked names (fallback through August). Use no future picks or names in features or pricing. Count each November band once in the fit, average uniformly over its four possible assignees. The result is a public selection proxy. No hindsight selection among rookies. Link the player on the next same-month board. Cluster a player's appearances as a pick and as a player together. November compares the next full season only, with no credit for the in-progress season.

## Two targets and the pooled model

1. Market-value change in percentage points of purchase price. Use price q divided by that board's top-180 total. Gross = 100 × (q at exit / opening q − 1). Net subtracts 3 percentage points of the initial stake, also show actual net return beside excess return. No clipping. Complete cases first. Impute missing quotes at zero as a sensitivity. Bound each unknown at zero and the highest mark on its exit board in whichever direction hurts or helps the contrast. Treat unverified exits as missing.
2. Winning value = cleaned replay dollars for the purchased season minus 1.03 × market cost. Dollar cost per raw DP point is the sum of dated Redux annual quotes in $37 units divided by the sum of DP prices on common top-180 names. Same multiplier for picks. Use preceding Week 14 forecasts only, first annual contribution in April and August, second in November (forecast made before that November). No target-season training. Use the v2 calendar reconstruction with fixed retrospective structural choices. This is an annual allocation of dynasty cost. Use identical SF TE 1.00 and 1QB payouts and independent redraw as v2. No production = zero, unmeasured replay for a producer = missing.

One additive ridge per claim and format, fixed features and penalty, equal cohort weight then equal opening month then equal asset. Use position intercepts and age relative to fixed reference peaks QB 29, RB 24, WR 26, TE 27. Linear and squared centered age, NFL years since entry (rookie zero) and log years plus one, log overall NFL pick capped at 260, UDFA at cap plus separate indicator, continuous market rank (average ties) with linear, quadratic and log terms. For picks rank against player prices, player-only columns zero. Add calendar, round and round by timing indicators. Only player interactions are position by age, log capital and experience. Standardize columns on training data. Ridge penalty .05 on standardized coefficients for mean squared loss, free intercept. Baseline uses identical month and market rank terms alone. No tuning. Leave all observations for one purchased season out together. Also show strictly earlier-block performance after two training seasons. LOSO measures generalization, not the return from a literal historical trading algorithm. Report RMSE overall and by claim/format. No labeling in-sample predictions as evidence.

## Inference and release

Read off each surface on held-out archetype members versus the same month's average player. To avoid spuriously narrow uncertainty from shared training folds, test the realized contrast after adding back held-out prediction errors on both sides. This equals the held-out realized difference. The comparator is the average gross change or gross dollar surplus (before friction), charging one concession to the purchase only. Include the focal players in the board average. Equal seasons, uniform within group, same rows in model and baseline. Report fitted spread, observed spread and absolute net, positive seasons, leave-one-block extrema, a tighter check versus average player peers within 2.5% of raw price excluding self, and replay redraw direction. Never infer a gain from the surface alone. For market edges require actual positive appreciation as well as positive excess, for winning require positive absolute net dollars. No card against a worse LOSO surface or negative fitted direction.

Apply DESIGN.md to these twelve slots per claim. Two-sided season t on the realized differences, Holm per claim including empty slots at p=1. Paired percentile intervals from 20,000 draws seed 191219 resampling annual blocks and separately unique player IDs over the combined universe, common multiplicity on all appearances, renormalized per side and season. Require ≥4 blocks, ≥20 focal IDs and ≤1% missing player draws. Require both lower bounds positive, positive leave-any-year-out means, Holm ≤.05, no clearly adverse tighter check, no clearly adverse payout direction and favorable independent redraw for winning. For marks withhold if either side misses >5%, difference >2 pp or adverse bound reverses a positive effect. Reused or unsupported claims remain Provisional. Other failures Low. Passing one format is Medium. High requires both and confirmation unavailable at design time. Withdraw on contrary payouts, failed independent refresh, changed rules or broken archives.

Publish qualifying cards only. Below them, clearly separated leads may describe a still uncertain **observed** effect in either direction with both same-sign intervals excluding zero, at least four seasons and 20 focal IDs, consistent fitted sign and no sparse resampling. For resale require the zero-fill check to keep its sign. A negative result remains a warning, never a reversed recommendation. Show the earlier two requested leads separately in that section. Recheck winnings January 31, 2027 and resale August 31, 2027. No roster-specific execution promises.

## December 19, 2026 amendment · zero trading costs

Colin requested zero trading friction **after seeing the original results**. This is a post-results scoring change. Refit the registered surfaces and baseline with no concession. One-year marks retain the opening price denominator. Annual surplus still deducts 100% of the dated market cost. Use zero friction throughout redraws, comparisons, bounds and lead checks.

Keep all twelve slots per claim, prior-search caps, held-out seasons, Holm families, direction, season and player-cluster ranges, noncontrary payouts and all other gates in this registration and DESIGN.md unchanged. Medium requires one qualifying format. High requires both plus independent new confirmation. Label any new Medium card “Medium (no trading costs, rule changed after results)”. No new hypotheses or retuning.
