# Superflex payouts and close calls

> Historical level comparison. “Live” below refers to the baseline used in this study. Use the [current payout levels and rates](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) for pricing.

Local follow-up to the [active league study](README.md). See the [design](sf-plan.md) and [aggregate tables](sf-results.md). Colin's payouts are $3,700, $1,250, $500 and $40 per regular-season weekly high. All price tests refit both sides in the same units, discounted added prize dollars divided by 37. “Live” here means the published replacement thresholds with the other parameters refitted. These are simulated cross-player comparisons, not transactions observed on Sleeper. A negative realization can result from starting the wrong player, losing a matchup or playoff seeding, or simulation noise.

## Why close trades slipped

The old four-board rule compares the 2017–21 class with the preceding Week 14 forecasts. The absolute price gap must be at most one value point or 25% of the rookie price, whichever is larger. Each reference price is the mean of the same four original methods. Drop equal outcomes. Average over opponents before averaging over rookies. The 69,311 pairs represent 381 rookies in five classes. The cost was 0.464 percentage point, 53.814% to 53.351%, with a paired class interval of −0.82 to −0.17. Individual matchups are highly dependent.

* Of 3,417 flips, the veteran delivered more 1,816 times. The original call was right 1,814 times and the clean call 1,603. Of 2,815 switches to a rookie, 1,514 were wrong. Those switches cost 0.417 point. The remaining 602 went to veterans, 300 wrongly.
* WR rookies accounted for 2,033 flips and −0.310 point. Against a veteran QB the WR switches cost 0.112 point, against a TE 0.070, RB 0.067 and WR 0.060. Under the 1.25 premium, all TE veterans together cost 0.074. QBs ranked 13–24 by original positional price contributed −0.137 across 56 flips, with 37 misses. Other QB veterans added 0.048. A QB2 is a price rank here, not a claim about a player's depth chart.
* 2,171 calls under one point cost 0.182 point. Just 227 in the 7–15 tier cost 0.224. The tier averages the two reference prices. Veterans under 25 at the forecast season's September 1 accounted for −0.284, ages 25–28 for −0.011 and ages 29+ for −0.169. These breakdowns overlap. Raw counts and the equal-rookie contribution can differ in sign.
* A separate pick check compared 239 priced slots to veterans on 18,728 pairs. Judging against the mean return of 4,000 boards per slot gives 55.61% to 59.23% with 1,180 flips. Judging against each draw's actual individual outcome gives a much smaller 52.55% to 53.13%, class change [−0.30,+1.74] points. The loss is concentrated in comparisons involving particular prospects.

The complete grouped ledgers are written outside both repositories by the private prospect scripts. The public tables include the position-by-tier counts. A few anonymized examples follow in rookie / veteran order.

|Pair|Started levels|Clean payout levels|Realized|Winning side|
|---|---|---|---|---|
|WR / QB2|7.26 / 7.33|6.86 / 6.57|−0.70 / 16.27|Veteran|
|WR / RB|2.14 / 2.32|2.33 / 2.20|−0.05 / 1.42|Veteran|
|WR / TE|3.04 / 3.27|3.16 / 3.14|7.24 / 0.20|Rookie|
|WR / WR|15.43 / 15.35|14.20 / 14.35|31.07 / 15.76|Rookie|

I separated three price inputs and averaged over all six orders of switching them, including changes to the four regression fits with the PAR input. Holding rates and low-value corrections fixed and changing only PAR first cost 0.221 point. Averaged over orders, the PAR refit accounted for −0.005, the conversion rates −0.215 and the small-season corrections −0.244. These are accounting shares with interactions. A higher cutoff reduces the margin on a useful second QB. Simultaneously, a milder low-price adjustment restores value to streams of modest forecast WR seasons. Among WR rookies on flipped pairs the mean went 1.059 → 0.822 after changing PAR, then 0.939 after rates, then 1.123 after discounts. For the WR / RB miss above the WR price went 2.14 → 1.64 → 1.89 → 2.33. Freezing the conversion would miss the last two steps.

## The position fix

Compare all 14 partial reversions and both endpoints. Select the best partial reversion on 2017–18 using only NFL results through 2018, including earlier replacement fits. That permits two years of the first class and only one of the second. This short selection target is noisy. Refit the full five-season model on the standard historical folds and confirm on 2019–21. No exclusion of later classes from the usual nested class training. See the private companion for details.

Only WR kept the higher threshold. On 40,845 original confirmation comparisons, live, clean, restoring QB alone, restoring TE alone and the selected mix scored 53.82%, 53.20%, 53.67%, 53.42% and 54.01%. The selected change's interval is −0.45 to +0.55 point. The mix raised 2016–20 veteran error from 5.109 to 5.126 [+0.002,+0.031] and forward pooled error from 5.581 to 5.595. On the corrected simulator the corresponding veteran error goes 4.884 to 4.917. The position exception fails the combined test.

## The dollar gap

The initial comparison had only eight independent SF histories, 11 league-seasons from 2023–25. Real slopes on the original payout PAR denominator ranged from $0.93 to $3.73. In 1QB there were seven histories, 11 seasons from 2020–25, $1.87–6.40. Simulated minus real was +$1.07 [0.30,1.76] in SF and −$0.17 [−0.99,0.66] in 1QB. The original difference between formats was +$1.24 [0.12,2.32].

Using the same cached discovery index and strict 12-team active test, 41 of 52 remaining SF histories qualified. Five vacancies, three inactive, two empty-lineup and one duplicate-ownership failure were excluded. Use one season apiece from 2021–25. The original and extension samples have independent league histories but share NFL years and may share managers. Roster ownership throughout is still a proxy. All data collection used the existing cache and a single throttled public client. No league keys or raw rows are part of these reports.

The fresh measured range was $0.78–6.04, mean $2.76 versus $3.06 simulated. Across all 49 validation histories (52 seasons) the real mean is $2.64 versus $3.07. The SF premium in the simulation error over 1QB falls to $0.60 [−0.33,1.49]. A large part of the original contrast is sample composition. Resample whole histories, 20,000 draws. These intervals condition on the historical NFL outcomes.

* Keep the same players, marginal scoring rule, fixtures and recipient rotation. Change the simulation in stages. Switching off rentals, using the actual Week 1 pool, restoring actual assignment and restoring all movements takes the original $3.09 → $3.12 → $2.96 → $2.47 → $2.02. In the extension this is $3.06 → $3.04 → $2.89 → $3.61 → $2.76. The effect of opening ownership changes sign. The extension loses $0.85 with in-season movement, about $0.51 on the traded-player leg, or $0.48 with 64 fixture permutations. This leg freezes consecutive ownership for players in completed trade logs until a drop. It can also change the effect of unrelated transactions. There is no causal decomposition from these league histories.
* In the original SF holdout, real and simulated season PF SD were 192 and 207, leader gaps 342 and 337, top-three shares of top-24 players 42.7% and 39.1%. The extension has 191 vs 206, 303 vs 339 and 41.4% vs 40.0%. Real teams are a little more concentrated at the top despite lower overall spread. The underlying season totals include the active study's fixed K/DEF where present.
* Actual SF managers started about 22.1 mapped QBs per league-week. Best-projected real rosters started 22.4 and synthetic teams 19.8 in the original sample. Positional labels can differ from legal lineup slots. Real and simulated QB inventories matched at 3.92 per team. Bench, taxi and IR ranges were 9–12, 3–8, 1–6 originally and 10–12, 0–6, 1–6 in the extension. Simulations match actual opening skill counts. Sleeper history cannot fully reconstruct weekly taxi eligibility. Changing synthetic depth by three skill players either way moves extension slopes by about ten cents. This sensitivity does not change eligibility for inclusion.
* All original SF leagues were full PPR. The extension adds five half-PPR and 36 full-PPR histories. Rescore every league at Colin's half PPR plus 0.75 TE, then full PPR with the same bonus, then half PPR with no bonus. Change projected ranks too. The extension gaps are $0.30, $0.14 and $0.07. Retain common thresholds for this diagnostic. Eliminating the bonus appears to close the first gap as well but one history rises to $8.60. With shuffled schedules the no-bonus gap is $0.54 originally and $0.21 in the extension. Dropping Colin's premium is unsupported.
* On native slots and scoring, about 89% of projected SF starters matched submissions. Keeping the marginal substitution fixed and changing the background scores to managers' actual totals moves the original real slope from $1.259 to $1.261. Allowing the player to compete against actual submitted starters, with donor vacancy filled by projection, raises it to $1.784. At Colin's points on native slots the corresponding projected and submitted-offer slopes are $1.865 and $2.866. That last comparison favors the offer because the incoming player gets a different decision rule. The extension moves only $2.714 → $2.968. All submitted-lineup tests are retrospective. They never set synthetic starters.
* For equal treatment, calibrate random errors in weekly ranks on the training overlap alone. Gaussian SD 1.8 points gives 89.8% versus 89.4% agreement and preserves the active projection mask. Apply the same perturbations to every lineup decision including the added player. Corrected versus real-roster results become $2.97 versus $2.38 originally and $2.71 versus $2.77 on the extension. This approximates disagreement. It cannot recover information managers had at kickoff.

## Which correction transferred

The [training rule](sf-plan.md) uses 21 SF histories from the original training panel. Training rate was $3.005 simulated versus $2.725 observed. The first squared-relative-error objective favored full spare-QB redistribution. It overshot validation QB starts to 23.27 and yielded $3.17. The constrained dollar objective chose a common team strength coefficient of 0.20 instead of 0.10 and a 40% weekly opportunity for a short team to exchange a reserve QB for a spare projected at 10+ on a team with three such QBs. Keep positional counts, ownership and pickups exclusive, and make changes persistent. Training rate became $2.77. Both objectives and validation sequence are recorded in the design.

The primary correction reproduced 22.0 starts in the original holdout but left $3.06 versus $2.02. On the extension it reproduced 22.1 versus 22.2 starts and $2.81 versus $2.76. Averaging both orders of switching the two parameters attributes $0.253 of that $0.256 reduction to team strength and only $0.003 to QB redistribution. Across the 49 histories, this shrinks the dollar gap from $0.426 to $0.207. The extra QB availability offsets some of the increased PF dispersion from concentrating talent.

An additional transfer model uses adjacent changes of ownership matched to a completed trade in the surrounding weeks. Training leagues supplied 22.6 matched player transfers per season on average. For each simulated season sample one training pattern from a different NFL year. Approximate the seller and buyer by their PF ranks through the previous week, match position and current pregame projection plus preseason quality, and exchange for a reserve. This keeps quotas fixed. It cannot model packages, picks or negotiation. It reduces the extension slope by another $0.136. Training $2.67, first validation $2.78, extension $2.67. Pooled $2.69 versus $2.64, residual +$0.046 [−0.350,+0.424]. The first eight still show a $0.75 gap. Simulated SD now reaches 219 versus 191 in the extension, leader gap 358 versus 303. The dollar match can partly reflect overly uneven teams.

## Price decision

The history comparison uses one common **previous** payout cutoff on signed weekly totals. Separately, estimate all four thresholds and a joint cash rate on Colin's 2015–25 formats, 6,318 outcomes per format. The PAR regressor follows the historical model's nonnegative weekly points. Actual scores used to award money stay signed. The two slope estimates answer different questions.

|SF simulation|QB|RB|WR|TE 1.25|TE 1.00|Dollars per PAR|
|---|---:|---:|---:|---:|---:|---:|
|Original clean|14.12|8.18|8.97|8.42|8.12|2.81|
|Primary correction|15.31|8.53|9.19|8.75|8.35|2.80|
|With transfers|15.13|8.60|9.23|8.68|8.30|2.72|
|With lineup noise instead of transfers|15.58|8.74|9.45|8.85|8.41|2.84|
|With transfers, 600 independent deals|14.97|8.61|9.27|8.64|8.28|2.69|

1QB remains the frozen control, 17.64 / 9.11 / 9.87 / 7.54 at $3.20. The later SF TE threshold interpolates two thirds of the way from 1QB to current SF. Every comparison refits all four veteran equations, earlier-season rate and small-season discount, nested annual rookie rates and the two draft seeds on the same outcome labels. The 2016–20 bases have five seasons, 2021–24 have four through one. Threshold tables are retrospective. The rolling sensitivity also estimates thresholds entirely before each veteran base. The underlying simulator is trained on independent leagues, not strictly earlier calendar years.

**Keep the published started-point levels for all prices.** The evidence favors payout levels for aggregate dollar error. The primary correction improves veteran RMSE 4.884 → 4.804 and 3.244 → 3.221. The transfer alternative gives 4.694 → 4.626 and 3.064 → 3.047. On real extension rosters the direct annual cash RMSE goes $115.97 → $115.40 at primary thresholds and $115.39 with transfer thresholds. For this direct check every rate uses preceding seasons of the same primary corrected simulation. The 1QB recent veteran error improves 2.970 → 2.963. Rookie and pick errors and both four-round returns tie by class. The SF first-round gain on one primary seed does not hold clearly across seeds and redraws. The subgroup results, signed biases and both ranges are in the tables.

The decision turns on the [close-trade requirement](../payout/plan.md). Distinguish three checks.

1. On the corrected outcomes alone, the five-class comparison is inconclusive. Keeping the original price rule, leaving out tied outcomes, gives 53.80% → 53.08% [−2.52,+0.50] percentage points. With transfers it is 53.56% → 52.81% [−1.99,+0.21]. The latter's exact 40,845 later pairs including half-credit for new outcome ties lose 53.15% → 51.74% [−3.21,−0.08]. At 600 independent deals this is 53.60% → 52.09% [−4.08,+0.83]. Treat the apparent significance as fragile. The alternative with lineup noise loses on the seven-class test.
2. Changing both prices and their yardstick can hide a regression. With the original four-board peers and original clean payouts held fixed, the primary corrected rates lose 53.48% → 52.24% on five classes [−2.88,−0.15]. The new seven-class prices with transfers lose 53.81% → 52.42% [−2.37,−0.62] on the original target. They lose again with 600 new deals [−2.73,−0.24]. The prior simulation remains relevant because the correction misses some roster characteristics and original-sample dollars.
3. Only the 2021 class and 2020 veteran base have five seasons with actual held-out ownership. On the extension, primary prices go 55.30% → 54.12% and transfer prices 55.47% → 53.93%. Both improve rookie and veteran error on those same real fixtures. One 2021 history supplies year one. This check has no independent class interval.

A rule limited to a tie on the new simulator alone would allow the primary switch. I count the clear losses on the retained payout comparison against a universal switch. The real-roster evidence also points down. Revisit with another complete class and a replay that preserves observed concentration and PF spread together. No release outputs, locked forecasts or scoring files changed. Do not publish the inherited title-level proposal.

## Reproduction

Start with the frozen [active study](README.md) inputs and external directories. O holds that study's four-board results, OLD_PAYOUT the earlier payout replays, C the owner-only cache, RAW the NFL archive, S the replay audit, STARTED the started-level inputs and P the sibling private checkout at 31229c0. F must be a separate external scratch directory. Retain the discovery index, states and extra states for a fixed sample. Do not log cache keys. The only network step here is the initial expansion if its cache index is absent.

~~~bash
set -e
umask 077
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
unset LEVEL_STUDY PAYOUT_OUT
mkdir -p "$F"
D=fit/active
python "$D/sf_gap.py"
python "$D/sf_fit.py"
python "$D/sf_lineups.py" fit
for mode in rate precision shape movement movement-precision choice; do
    python "$D/sf_correct.py" "$mode"
done
if ! test -e "$C/extra_states.json"; then python "$D/sf_expand.py"; fi
for job in sf_mechanism sf_direct sf_human sf_trades; do
    python "$D/$job.py"
    python "$D/$job.py" extra
done
python "$D/sf_lineups.py" old
python "$D/sf_lineups.py" extra
python "$D/sf_actual.py"
python "$D/sf_factors.py"
PAYOUT_OUT="$F" python fit/payout/dated.py "$STARTED"
mkdir -p "$F/redraw"
cp "$F"/{sf.json,1qb.json,1qb_base.csv} "$F/redraw/"
cp "$F/sf_16000.csv" "$F/redraw/sf_base.csv"
(
    cd "$P"
    export PAYOUT_OUT="$O"
    for job in flips attribute position sf_slots; do python "explore/payout/$job.py"; done
    python explore/payout/sf_dollars.py baseline
    for path in "$F" "$F/redraw" "$F/movement" "$F/choice"; do
        PAYOUT_OUT="$path" F="$path" python explore/payout/sf_dollars.py corrected
    done
    cp "$F/mask.json" "$F/movement/"
    for path in "$F" "$F/movement"; do
        PAYOUT_OUT="$path" F="$path" python explore/payout/sf_dollars.py combo
    done
    for job in sf_peers sf_locked sf_actual_prices; do python "explore/payout/$job.py"; done
    python -m pytest -q explore/prospect_par/test_trade_par.py
)
PAYOUT_OUT="$F" python "$D/sf_report.py" > "$F/results.md"
python -m pytest -q tests fit/level_check fit/replay_audit fit/payout fit/active
python -I tests/test_lineup.py
~~~

The private scripts write rook_ledger.csv and slot_ledger.csv in F, sorted by pair, tier and age. Those scratch files must stay private. Only the aggregate report belongs in this checkout.
