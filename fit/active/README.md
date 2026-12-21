# Active 12-team leagues and cash prizes

> Historical level comparison. “Live” below refers to the baseline used in this study. Use the [current payout levels and rates](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) for pricing.

Local research only. See the [protocol and owner correction](plan.md), [aggregate results](results.md) and [previous payout study](../payout/README.md). This branch inherits an earlier title-level proposal. Do not publish its inherited snapshots.

**Keep the published December 17 started-point thresholds for veterans, rookies and picks.** The cleaned simulation improves the estimate of player contributions in active leagues. That supports using it as a research yardstick. It still overstates the SF dollar slope, and switching prices fails the close-trade rule in SF. No change to live values, exports, page, hub or either locked scoring milestone.

## Decision evidence

* On actual weekly rosters choosing starters by projection, the matched old-style simulation's player-level cash RMSE falls from $132.53 to $126.23 with the cleanup. The paired history interval on the change is −$10.84 to −$1.89. The title error falls from 3.679 to 3.551 percentage points. These comparisons estimate incremental outcomes conditional on one real schedule per league-season. The real counterfactual remains noisy.
* With the sample's own rules, pooled dollar slopes per PAR are $1.81 on actual rosters, $2.65 on matched snake rosters and $2.27 after cleanup. Repeating with Colin's skill scoring and slots gives $2.85, $4.08 and $3.34 respectively. The SF difference in this second check is still +$1.07 per PAR [+$0.30,+$1.76]. These are cross-checks at the previous payout thresholds. The fits below use Colin's league formats and jointly estimate new thresholds and slopes.
* The conversion is $3,700 per equivalent title, or $37 per price point. The new 2015–25 estimates imply 7.586 SF and 8.652 1QB value points per 100 PAR. The interpolated SF TE threshold from 2028 is 8.125. The annual rookie rates at those levels are 9.110 and 10.322 per 100 forecast PAR. Prices are five discounted annual amounts. A direct outcome is the incremental cash from adding a player, including possible negative outcomes.
* Veteran RMSE improves clearly in recent 1QB. It ties in both SF windows and early 1QB. Recent signed biases become more negative, from −0.008 to −0.068 SF and −0.043 to −0.091 1QB. Results isolate the thresholds by refitting every comparator on the same cash target. They are not comparisons with unchanged nominal title prices.
* Relearning all thresholds before each forecast improves 2021–24 veteran error from 3.318 to 3.308 SF [−0.024,−0.002] and 2.973 to 2.959 1QB [−0.016,−0.011]. Both earlier comparisons and direct one-season comparisons tie. This check concerns veterans. The seven-class test uses the four fixed threshold families.
* All 531 rookie forecasts, 336 slots, both combined price pools and both manager draft seeds tie by whole class. On seven classes the equal-rookie close-trade result also ties, though the SF interval barely crosses zero. With the five complete forward-priced veteran bases aligned to classes 2017–21, SF loses 0.46 percentage point [−0.82,−0.17] across 69,311 close pairs. The sign is negative in each class. Using either the live or the clean method alone to select peers preserves the loss. The player interval crosses zero. Follow the whole-class rule.
* On 150 new deals, the SF forward loss is 0.30 percentage point and inconclusive. A further 600 independent deals per year with prices frozen give 53.89% to 53.55%, a change of −0.345 percentage point [−0.639,−0.022]. Four of five classes lose. Peer selection by either board individually still gives a loss. These are additional simulations of the same historical seasons. The effect is small, and alternative peer definitions and repeated testing limit confidence. The predeclared aggregate close-trade gate prevents a universal switch. Revisit with a new fully observed class and more half-PPR SF leagues.

|Format and replay objective|QB|RB|WR|TE|Dollars per PAR|
|---|---:|---:|---:|---:|---:|
|SF started, live|13.43|7.93|8.36|8.00|—|
|SF title, previous|15.15|9.26|9.85|9.34|—|
|SF payout, previous|14.68|8.94|9.46|8.99|3.686|
|SF payout, cleaned|14.12|8.18|8.97|8.42|2.807|
|1QB started, live|17.72|8.54|9.05|7.48|—|
|1QB title, previous|18.91|9.92|10.48|8.75|—|
|1QB payout, previous|18.60|9.46|10.05|8.33|4.422|
|1QB payout, cleaned|17.64|9.11|9.87|7.54|3.201|

## What the tighter screen left

The original 1,500 league-seasons yielded only 17 SF and four 1QB histories after matching and renewal. Two additional membership hops took discovery to 8,607 distinct league-seasons (4,832 observed histories). Of these, 748 seasons matched the narrower format, 437 were complete and renewed and 215 from 110 histories matched supported playoff and lineup rules. This included 88 SF and 22 1QB histories. No fifth hop was needed. The predeclared sampling cap gave 36 SF and all 22 1QB histories, 70 seasons including extra validation seasons. Only these 70 were screened, so the pass rate does not apply to all discovered leagues.

* Five seasons had a vacant roster, one had too few trades, seven had too many inactive starters, one had too many empty starts and two had incomplete or inconsistent starter arrays. One more failed bracket replication. The remaining **53 seasons from 46 histories** had 69 empty and 1,249 inactive starts among 84,732 regular-season skill slots. Every scored skill start linked. All 271,261 official linked player-week scores agreed with rescoring within 0.025 point.
* SF contributed 32 seasons from 29 histories (2023–25). Skill starts ranged 9–11, bench 9–12, taxi 3–8 and reserve 0–6. All were full PPR. One used DEF and two had divisions.
* 1QB contributed 21 seasons from 17 histories (2020, 2022–25). Twenty had nine skill starters, one had eight. Bench 9–13, taxi 0–5 and reserve 2–5. Thirteen were full PPR, eight half. Six used K, eight DEF and five divisions. Median taxi and IR were four and three in each format, compared with Colin's five and two.
* Training used 21 SF and 10 1QB histories, one season each. The selected allocation used a 0.10 common team coefficient and 0.20/0.30 weekly rentals per team. Training means for SD, gap, concentration and new waiver starts were 229, 341, 38.7% and 1.64. Simulated means were 223, 361, 40.1% and 1.41.
* Validation used 11 seasons in each format, from eight SF and seven 1QB histories. Projected lineups matched 88.5% and 87.7% of managers' skill starts. All eight clean shape averages were inside the respective empirical 10–90% ranges. Mean season PF was still 33 points low and fresh waiver starts 0.51 per league-week low. The old synthetic waiver number counts starts of shared free agents, which can include multiple copies in a week.
* A single point rarely changes the bracket. A higher seed can even yield a harder opponent. Negative empirical changes with fixed fixtures are possible. Use the ten-point check and the all-player PAR experiment alongside the one-point result. The transfer sensitivity repeats the projected-roster and synthetic experiments with Colin's skill slots and scoring, holding each auxiliary K/DEF contribution, division structure, roster and schedule fixed.

## Sample

Use the public Sleeper API with one collector, at least 380 ms between request starts and a compressed, owner-only external cache. Start from members of the two leagues, exclude the seed league-seasons, and follow NFL membership links for 2020–26. Deduplicate by league-season and group by following previous-league links as far as observed. A history can be split if links are missing. Users with many memberships have more influence on discovery. Connections between managers also limit independence. This is a network sample of sustained activity.

Only consider dynasty, exactly 12 teams, 0.5–1 PPR. Super Dynasty has ten skill starts, ten bench, five taxi and two reserve places. Die Nasty has eight skill starts, kicker, defense, eleven bench, five taxi and two reserve. Allow ±2 bench in the matching format, ±1 skill start and ±1 ordinary flex. Require one QB, 2–3 RB, 2–3 WR, 1–2 TE, zero or one superflex, and at most one of each K and DEF. Require six playoff teams, three single-week rounds, zero or two divisions and conventional flex slots. Omit median games, best ball, reseeding and unsupported playoff rules.

Use the activity definition frozen before outcome collection. A trade counts once and a pickup counts per player added by free agency or waiver. Both tests are league totals through the regular season. A roster must have an owner on the historical roster endpoint and a populated matchup every week. This cannot prove uninterrupted ownership. Classify a nonempty skill start with no Sleeper game played as inactive or bye, a conservative proxy that can include dressed backups. Require complete brackets and an observed renewal. Reconstruct official points from actual starters. Verify both opening playoff matchups and first, second and third before accepting a league. With two divisions the division winners get the byes. Regular games count ties as half a win, then break remaining ties on total points. Extremely rare exact ties can depend on other rules.

## Simulation

Keep each league's exact scoring and slots offline. Score weekly stats with its weights and prefer official points for rostered players. Rescore available projected fields, including TE and position bonuses. Some custom bonuses lack projected inputs. Hold real K and DEF scores fixed in every arm. In each actual team-week, choose skill starters by projection from that matchup's players. Keep transactions, roster sizes and exact fixtures conditional on what happened. A manager might have changed transactions, traded or tanked differently. Check the overlap with submitted starts. IR and taxi eligibility histories cannot be recovered separately from those weekly player lists.

Assign the observed opening position counts to synthetic teams in random order. Fit preseason concentration on training histories only. The grid contains snake, random within position with common team strength of 0–0.50, one or two systematically weak rosters, and one or two rebuilding snake teams exchanging two, four or six expensive players for same-position depth. No season results determine the swaps. Reuse the same draw seeds. Match league-wide fresh starters from waivers or free agency per week after week one. A player must be new to that team since the previous matchup with a verified transaction in the adjoining windows. Synthetic replacements are one-week rentals with exclusive ownership. Randomly distribute a subset of the best available players by projected points to individual teams. Bid intensity is tuned separately by format. This approximates roster flexibility without modeling FAAB or multiweek retention.

Use unmasked Sleeper weekly projections for 2020–25. For 2015–19 use the archived level model with previous weeks only, scheduled teams, weekly roster and pregame injury designations. Estimate the starting QB using prior appearances and projected level. In 2015 the archive has unreliable status labels, so ignore them and after week three require a prior stat line in the preceding three weeks. Archived projections and roster snapshots lack independently verifiable publication timestamps. This fixes direct conditioning on a player's eventual stat line. It does not reconstruct every injury announcement. Keep the original NFL scoring cohort separately for pricing. Allow negative game scores. Audit the old kernel against the frozen binary and invert participation and perturb scores after projections to verify identical deals, claims and starts.

For the matched snake control, keep the old participation mask, projected order adapted to the league's scoring and shared pickup rule on the same opening universe, fixtures and K/DEF. The prior payout table in the price comparison is the unmodified original fit. Season PF is regular-season total. SD is the population SD across teams, gap is leader minus median. Stars are the top 24 season totals after subtracting the season total of the positional starter at QB12 or 24, RB36, WR42 and TE14. Measure their average weekly ownership by the three highest-PF teams. Sixth and champ are regular-season PF of the corresponding finishers.

For a one-point intervention add one point to one team in one week. Average over every team and week, with a ten-point sensitivity divided by ten. For PAR insert a player for the whole season on each of the twelve possible recipients. When owned elsewhere, replace him on the donor by the highest preseason-ranked available same-position player in both worlds. Allow a spare slot on the recipient. Keep all other weekly rosters unchanged. Synthetic arms use 48 allocations and four balanced rotations across all recipients per player. Estimate the slope through zero at the prior payout cutoffs on common player-seasons. Use Colin's dollar schedule for all leagues, $40 weekly high in the regular season only, shared on ties, $3,700 first, $1,250 second and $500 third. The payout rules of the sample leagues themselves are irrelevant to this counterfactual. Give each linked history equal weight and resample whole histories 20,000 times. Report between-history ranges separately from intervals on paired differences.

## Price comparison

For Colin's 2015–25 NFL outcomes use the same trained allocation rule, Colin's actual position counts, 150 drafts per year and 40 schedules each. Use divisional schedule permutations in 1QB and the prior round robin in SF. Include 1QB kicker and defense by independently allocating twelve distinct projected choices per slot each week. Before 2020 use scheduled teams and decayed preceding results. Price the same 6,318 player-seasons in each format on the marginal expected dollars divided by 37, or 100 times the added title-equivalents. Relearn the four veteran equations, preceding-season conversion rate, low-price corrections and nested rookie rates separately per threshold family. Use SF TE scoring of 1.25 per catch in 2027 and 1.00 later, interpolating later TE thresholds as in the prior study.

For clarity the main four-way comparison holds threshold tables fixed, including their full-sample estimation. Check rolling thresholds separately. The simulator parameters describe independent leagues but are retrospective relative to historical forecast years. Repeat veteran scoring with new draws and unchanged forecasts. Bases 2016–20 have five outcomes, 2021–24 have four through one. Resample whole bases. The prospect comparison holds out each of seven classes and fits the rookie rate with another class left out inside the outer loop. Other training classes can be later. Use class intervals for decisions, showing within-round player intervals as a sensitivity. Match the [previous](../payout/README.md) 4,000 boards, two draft seeds and pooled peer rule, now choosing peers using the common mean across four prices. Five-year discount is 8% annually. Overlap and multiple historical tests limit precision.

## Reproduction

The matching private prospect research is committed locally at `b0f462b`. Use an isolated directory for all panels, raw data and output files. Start with the [replay audit prerequisites](../replay_audit/README.md) in S, the historical NFL archive in RAW, the original payout run in OLD_PAYOUT and the archived started-point inputs in STARTED. Set C to an owner-only external Sleeper cache, O to a fresh external result directory, P to the private prospect checkout. Use absolute paths. Only aggregate tables from the final reporting step belong in the repositories. No credentials or manual exports are required for public discovery. Reuse the frozen discovery index for replication, as new network searches change membership.

```bash
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
unset LEVEL_STUDY PAYOUT_OUT
D=fit/active
mkdir -p "$O"
g++ -O3 -std=c++17 -shared -fPIC fit/replay_audit/replay.cpp -o "$O/custom.so"
# First discovery only. Never run multiple network collectors concurrently.
if ! test -e "$C/discovery.json"; then
    python "$D/discover.py"
    python "$D/widen.py"
fi
python "$D/collect.py" stats
if ! test -e "$C/strict-complete"; then
    python "$D/collect.py" 100
    touch "$C/strict-complete"
fi
for lg in sf 1qb; do python "$D/pre.py" "$lg"; done
python "$D/audit.py"
python "$D/tune.py"
python "$D/validate.py"
python "$D/transfer.py"
for lg in sf 1qb; do
    python "$D/colin.py" "$lg"
    python "$D/colin.py" "$lg" 8000
done
python "$D/colin.py" sf 16000 600
export PAYOUT_OUT="$O"
python fit/level_check/forward.py "$O"
python "$D/scores.py"
python fit/payout/dated.py "$STARTED"
(
    cd "$P"
    python explore/level_check/refit.py "$O"
    python explore/payout/active.py
    python explore/payout/fair.py
    python explore/payout/active_close.py
)
python "$D/tables.py" > "$O/results.md"
unset PAYOUT_OUT OLD_PAYOUT
python -m pytest -q tests fit/level_check fit/replay_audit fit/payout fit/active
python -I tests/test_lineup.py
```
