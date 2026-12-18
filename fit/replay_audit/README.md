# How realistic are the title replays?

**Keep the existing replay estimates pending another completed season.** The snake drafts make all six observed league-seasons too even. Improving roster realism lowered the estimated return on points, yet the independently measured return on real rosters did not consistently fall. The change helped Die Nasty and hurt Super Dynasty on the one common completed holdout. Treat the absolute title scale as uncertain, especially for Super Dynasty. This is research on top of the league-specific thresholds in the [level study](../level_check/own.md). Nothing was published.

[Plan before fitting](plan.md) · [Season results, point effects, levels, sensitivity checks and holdout scores](tables.md) · [Original calibration](../calibrate_levels.py)

## What the replay actually does

* **Draft.** In each NFL season from 2015 through 2025, the calibration shuffles 12 whole position-count vectors from the November 29, 2026 league snapshot without replacement. It runs 150 snake drafts. One noisy consensus order per draft uses projected points per game over the QB24 (QB12 in 1QB), RB36, WR42 or TE14 preseason score plus independent Gaussian noise with SD 1.5 per player. Every team takes the best remaining eligible player. No startup auction, trading, intentional rebuilding, position-specific strategy, roster churn or taxi lock. Each roster stays fixed except for temporary pickups. A snake distributes the elite players and limits both tails of team strength. More games stay close and points can buy more wins. The measured size of this effect depends on how talent is redistributed.
* **Player pool.** Preseason levels use up to three previous years, prior position averages, age, experience and draft information. The candidate list also includes players who surface later that season and excludes past players whose eventual last season is earlier. Historical position and current metadata can disagree. This gives the draft hindsight about who exists, likely strengthens depth and may raise replacement levels. The underlying forecast parameters were fitted retrospectively. These are simulations of point value with known NFL results.
* **Lineup.** The level update uses strictly earlier games. Beginning in 2020 the archived Sleeper projection above 0.5 is blended by position when untagged, with a rescaling using that week's eligible pool. The replay knows which players recorded a stat line that week. It uses that mask for the rescaling, lineup and free agents. It can dodge surprise scratches and even active players with no stats. Byes are excluded by the same mask. A real zero with a stat line can still start. No direct use of this week's achieved score to select starters was found. MaxPF explicitly optimizes actual scores on the regular-season roster including the projected pickup, without a search for the best hindsight pickup.
* **Scoring.** NFL regular-season fantasy points plus 0.5 per reception, 1.25 total per TE catch in the SF calibration. Pass TD scores four, interceptions cost two. Weekly negatives are clipped to zero. Both formats start QB, two RBs, two WRs and TE. Add two flex in 1QB or three flex and one superflex in SF. The 1QB calibration omits K and DEF and divisions. Historical SF in 2025 paid 1.50 per TE catch. The omitted independent points and format changes can alter seedings and playoff leverage. See historical checks below.
* **Insertion.** Test everyone with a stat line through the fantasy final. Each player gets one uniform random recipient per draft. Remove him from his owner, if any, and refill that spot with the highest preseason free agent at his position. Compare that world with the same donor and recipient plus the player. If the owner receives him, compare against the original team. No required cut at the recipient. This is the marginal value of a free additional slot. It can overstate depth value relative to a trade with a real drop. The donor can change the playoff field in both worlds. Random recipient weights include weak teams and differ from the circumstances of a contender.
* **Waivers.** The Dec 8 run turns waivers on and uses ranks QB/RB/WR/TE 4/8/5/12 SF and 5/7/6/8 1QB. The script by itself defaults to waivers off. Every week including Week 1, every team can use the identical kth projected undrafted player per position. No FAAB, exclusivity, drop or carryover. This can boost depth and induce correlated scoring. The free agent list is fixed through insertions. A recipient or donor can count the same player twice. Removing within-team duplicates changes fitted title levels by under 0.005 and rates from 7.575 to 7.578 SF and 9.397 to 9.400 1QB. A separate lottery assigns unique free agents from up to 12 adjacent ranks beginning at max(1, k−5), one opportunity per position per team each week. Rates become 7.566 and 9.296. This changes rank quality as well as exclusivity and still lacks retention. It does not explain the large pricing shift below.
* **Fixtures.** Each draft has 40 shuffled circle schedules. Play everyone once, then repeat the first two rounds through 2020 or three thereafter. Regular weeks 1–13 then playoffs 14–16 through 2020, regular 1–14 then playoffs 15–17 after. Six teams by wins then points. No median game. Seeds 1 and 2 rest, then face the 4/5 and 3/6 winners respectively, with no reseeding. A regular tie gives neither a win, even against the same record with losses. A playoff tie goes to the first argument, potentially the lower seed in the final. Raw floating-point sums can also break nominal ties. Our real-league run allows half-wins and 1QB division winners with byes in the historical rules check. The mean sixth seed changes by under four points in each league when replacing circle fixtures with the observed schedule on the same synthetic rosters.
* **Other replay paths.** [contender.py](../contender.py) reuses the calibration machinery for a rank adjustment with aligned thresholds. [title_value.py](../title_value.py) is the earlier three-year prospect study with 26-player caps and no weekly wire. [backtest_league.py](../backtest_league.py) uses a separate simulated SF setup, fixed 14+3 calendar even before 2021, half PPR and preseason levels among eventual participants. Its final falls in the NFL finale in the earlier era. None supplies the two calibration CSVs. [replay.py](../replay.py) banks real scores through the checkpoint, zeroes later scores, takes the next week's final roster list including reserve/taxi where listed and uses late-week injury information. It can know transactions or injury reports a Tuesday forecaster lacks. It ranks non-playoff picks by MaxPF and playoff teams by finish with a configurable fifth-place swap. Traded pick ownership is outside that slot test. Those draft rules do not enter the marginal-title calculation.

## Real-league checks

The public Sleeper history covers Die Nasty 2023–26 and Super Dynasty 2025–26. Week 14 of 2026 is complete. There are four completed championships. All 1,008 regular-season team-weeks reconcile to the starters' points, all 72 records and PF totals reconcile to standings, and all six bye pairs and wildcard matchups and all four champions agree. No 2026 playoff scores enter. With the archived player directory the app's separate [banked MaxPF check](../../maxpf/league.py) matches Sleeper exactly in 65/72 cases. Restoring offensive eligibility for Travis Hunter (DB/WR) and Hunter Luepke (FB/RB) from the [Sleeper player directory](https://api.sleeper.app/v1/players/nfl) gets 70/72. Residuals of +11.44 in 2024 and 0.01 absolute in 2025 are unresolved in 1QB. The live app takes official potential points when present.

To isolate roster construction, use the same fantasy scoring and projected-lineup algorithm on both sets of rosters. For real teams use that week's actual roster, including moves, without a second synthetic wire. The historical list cannot reliably identify reserve and taxi restrictions and may include players who could not be activated. Freeze subsequent moves in both worlds. We cannot know how a manager would have reacted. Actual skill starts repriced on this basis omit seven nonzero SF starts in 2025, five in 2026 and one 1QB start in 2026 due to missing or non-core positions. The full standings check retains every start. The late 2026 Sleeper projections in the frozen archive may predate kickoff by weeks.

Averages below weight each available season equally. SD is population standard deviation within the simulated or actual league. Top 24 means highest regular-season PAR at the fixed own thresholds. Average the share held by the three season PF leaders over roster weeks. Depth means outside the preseason rank cutoffs used to draft.

|Format and rosters|Weekly mean ± SD|10th–90th|Season mean ± SD|Leader over median|Best minus worst|Top 24|Depth starts/week|
|---|---:|---:|---:|---:|---:|---:|---:|
|SF snake|119.7 ± 25.2|88–152|1675 ± 154|264|532|36.5%|3.64|
|SF real projected|121.2 ± 28.1|85–156|1697 ± 239|386|896|40.6%|3.54|
|SF real starts repriced|118.7 ± 31.1|75–156|1662 ± 296|415|1100|39.4%|3.74|
|1QB snake|94.2 ± 21.6|67–122|1318 ± 126|228|443|36.9%|2.61|
|1QB real projected|95.1 ± 25.1|64–129|1331 ± 209|256|728|42.9%|2.53|
|1QB real starts repriced|89.3 ± 30.9|45–128|1250 ± 297|275|943|42.9%|2.86|

Each real projected season SD exceeds at least 145/150 corresponding snake draws. Real managers also leave weak lineups in. Die Nasty 2023 had 176 mapped skill starts without a stat line plus empty slots. Even excluding 2023 the 1QB repriced SD averages 238. SF concentration varies sharply, 31.5% projected in 2025 and 49.7% in 2026. By total points instead of PAR the corresponding overall shares are 36.7% versus 45.7% SF and 33.5% versus 36.9% 1QB, snake versus real projected. Matched regular MaxPF averages 1957 versus 1965 SF and 1597 versus 1580 1QB.

Restoring each season's actual TE premium and holding each team's historical K/DEF points fixed across arms leaves the gap intact. In order of snake, projected starts on real teams and actual starts, weekly SD is 25.4 / 28.3 / 31.1 SF and 23.0 / 27.3 / 33.3 1QB. Season PF SD is 156 / 239 / 292 SF and 132 / 238 / 326 1QB. The leader over median is 273 / 390 / 417 SF and 235 / 283 / 304 1QB.

The sixth seed and champion's regular PF are observed benchmarks, not thresholds that guarantee either result. Use the historical fixture list throughout. For SF the matched sixth seed averages 1693 snake versus 1695 real projected, champion PF 1832 versus 1808 and final winner 143 versus 110. For 1QB those numbers are 1325 versus 1380, 1443 versus 1545 and 118 versus 111. Sixth seeds include 2026. In original historical scoring, with K/DEF and divided seeding for 1QB, the snake versus actual managers gives 1547 versus 1580 at seed six and 1662 versus 1641 for champion PF in 1QB. In 2025 SF at 1.50 the figures are 1717 versus 1856 and 1840 versus 1761.

The waiver proxy counts actual skill starts with a projection over 0.5 during a stint that began after Week 1 with the player previously unrostered league-wide. It misses midweek churn. The transaction snapshot is incomplete at the end of 2026. Per team-week the snake used 0.503 pickups for 3.26 points versus 0.524 for 4.18 actual SF, and 0.399 for 2.62 versus 0.429 for 2.84 actual 1QB. Of those synthetic starts, 0.299 and 0.178 were uses beyond the first team that week. Allowing a positive projection for active offensive snap participants lacking a stat line reduces snake scores by 0.26 and 0.14 per week and real projected scores by 0.21 and 0.10. This only probes part of the availability leak. Keeping negative scores costs the snake 0.046 and 0.018 per week.

## Independent point and title measurements

An independent lineup and bracket implementation reproduces all 6,318 archived player-season championship increments per league and the full-sample fitted started and MaxPF levels within 0.0000001. It shares the frozen inputs and projection formula. On real weekly rosters repeat each player's insertion for **all 12 recipients**, with each week's actual donor and best preseason free replacement at that position. Use the original fixture list and then 256 permutations of its team labels. Real rosters, NFL performances and week order stay fixed. Report the target's championship probability with the player minus without, averaged over recipients. Regress percentage points on max(0, season points − games × level) through zero. The started rate instead uses the incremental points selected across all weeks. MaxPF levels fit the regular season alone. Fixed levels make rate comparisons interpretable when few titles identify four thresholds and one rate.

|League, roster, fixtures|Title pp per 100 started|Per 100 PAR at own levels|Joint fit QB / RB / WR / TE|Joint rate|
|---|---:|---:|---|---:|
|SF 2025 snake, circle|5.85|7.59|15.20 / 8.84 / 9.43 / 10.57|7.54|
|SF real, observed|6.56|9.18|15.38 / 12.34 / 14.51 / 9.42|14.06|
|SF real, shuffled|7.88|10.21|15.50 / 9.50 / 9.34 / 9.08|10.24|
|1QB 2023–25 snake, circle|7.21|9.49|18.48 / 9.88 / 10.11 / 8.52|9.16|
|1QB real, observed|8.02|9.72|18.88 / 6.95 / 8.88 / 10.63|7.09|
|1QB real, shuffled|7.29|9.06|18.90 / 9.36 / 9.37 / 8.67|8.06|

At fixed own levels, assigning the actual fixtures to the snake gives 7.12 SF and 9.28 1QB. Reassigning those fixtures gives 7.66 and 9.47. The middle 95% of single 2025 schedule assignments on real rosters spans 4.34–16.98 SF and 1.07–8.92 1QB. 1QB real projected rates on actual schedules fall from 15.86 to 9.85 to 4.62 over 2023–25. More permutations do not create more NFL seasons.

Adding a **literal point** to one team in one week, averaging over all teams and weeks, gives 0.054 versus 0.000 SF and 0.060 versus 0.163 1QB title percentage points for snake versus real projected. Reassigning fixtures on real rosters gives 0.075 and 0.040. With actual lineups and official scoring the observed fixture results are 0.000 and 0.327. Single-point flips are very discrete. A whole player's effects need not resemble a uniform point, especially in the playoffs.

At historical SF 1.50 scoring the matched fixture comparison is 6.87 snake versus 12.01 real projected, changing to 7.17 versus 7.89 with reassignment. Adding actual K/DEF and division byes gives 9.31 versus 8.11 in 1QB on observed fixtures. For a separate sensitivity start with the actual lineup totals, let an incoming player displace a starter on projection, replace a departing starter from the same-position bench and leave the other starts fixed. With historical scoring that gives 4.53 SF and 8.78 1QB, then 7.13 and 9.92 with fixture reassignment. These are approximate marginal substitutions. Managers' counterfactual choices and lineups of eliminated teams are unknown.

## Held-out adjustment and pick sensitivity

For each draft keep the same selected players, team position counts, free pool, recipient draws and fixtures. Within each position assign drafted players in preseason level order to slots sorted by w times team strength plus sqrt(1 − w²) times slot noise, using independent standard normals and the same team strength across positions. At zero retain the original snake. Nonzero weights also break the snake's alternating order, so this tests a complete reassignment rule.

Fit w on 2023–24 Die Nasty alone, 60 drafts per season. Minimize mean squared relative discrepancy from the real projected season SD, leader minus median and concentration averaged over those seasons. For weights 0.0 through 0.9 in steps of 0.1 the losses were .0695, .0114, .0060, .0073, .0400, .1073, .2286, .4314, .5977 and .9801. Freeze 0.2 before comparison. Over 2025–26 with 150 drafts per season, SF SD improves 154 → 216 versus 239 real projected and 1QB 132 → 187 versus 230. SF leader gap improves 264 → 386 versus 386, while 1QB overshoots 243 → 334 versus 255. Top-24 share moves 36.5 → 42.8% versus 40.6% SF and 37.0 → 43.8% versus 42.6% 1QB. The changed teams also need more waiver starts. The concentration improvement is partly offset by a new mismatch in usage.

Fit the four title thresholds and common linear slope on synthetic 2015–24, separately for each arm. Use 2025 realized PAR to predict the corresponding player title increment on real rosters, all 602 players on both sides. The exercise measures the pricing relation conditional on the realized scores. The held-out element is the proposed roster rule and refitted pricing, with the archived projection system and roster quotas held fixed. Positive bias means overpriced. Ranges draw the same players in both arms 3,000 times. Shared rosters, outcomes and one playoff bracket make these conditional sensitivity ranges too narrow for inference across seasons.

|2025 projected starts|RMSE in title pp|Mean signed error|95% change in RMSE|
|---|---:|---:|---:|
|SF observed fixtures|3.752 → 3.861|+.134 → −.047|−.006 to +.226|
|SF reassigned|1.578 → 1.909|−.267 → −.448|+.205 to +.446|
|SF historical 1.50 observed|3.760 → 3.997|−.299 → −.500|+.121 to +.353|
|SF historical 1.50 reassigned|1.274 → 1.453|−.000 → −.202|+.036 to +.302|
|1QB observed fixtures|2.053 → 1.840|+.297 → +.151|−.383 to −.007|
|1QB reassigned|1.655 → 1.391|+.286 → +.140|−.408 to −.084|
|1QB historical K/DEF and division byes|2.854 → 2.748|+.311 → +.165|−.230 to +.017|

A fresh 150 drafts per year with independent schedules confirms opposite directions on the primary observed-fixture test, 3.759 → 3.857 SF and 2.051 → 1.838 1QB. The substitution sensitivity on observed starters gives a small inconclusive improvement in both leagues on the observed fixtures. A second completed SF season is more informative than more synthetic draws.

### What applying the trial would do

Use full 2015–25 fits for this sensitivity only. The comparison starts from the league-specific Dec 8 waiver title proposal on this branch. The SF 1.00 TE threshold from 2028 remains interpolated. Refit the historical rookie annual rates and low-value corrections, rerun the model pick order with the same 4,000 draws and discount the five annual streams by 1/1.08 per additional year. The baseline reproduces the archived 60 × 5 annual pick entries in both formats within rounding. Amounts here use unrounded streams.

|Format|Title thresholds QB / RB / WR / TE|Veteran pp per 100 PAR|Rookie pp per 100 PAR|2027 1.01 / 1.06 / 1.12 / 2.06|
|---|---|---:|---:|---|
|SF baseline|15.15 / 9.26 / 9.85 / 9.34|7.57|9.36|16.07 / 6.70 / 4.99 / 3.68|
|SF clustered|15.23 / 9.28 / 9.96 / 9.46|5.61|6.70|11.01 / 4.52 / 3.41 / 2.53|
|1QB baseline|18.91 / 9.92 / 10.48 / 8.75|9.40|11.32|15.96 / 5.45 / 3.39 / 2.41|
|1QB clustered|19.17 / 10.67 / 10.90 / 8.75|7.50|9.51|11.60 / 3.85 / 2.42 / 1.72|

**Next check.** Freeze the rule and repeat after the 2026 brackets finish. Require credible spread and waiver usage together and lower real-roster prediction error across completed seasons. Investigate the 1QB 2024 MaxPF residual separately. No changes to release code, projections, the December 17 lock, January 6 scoring or the hub.

## Reproduction

From the repo root, use a private scratch directory and a Week 14 frozen nflverse directory as in [fit](../README.md), including snaps and expected points. The original calibration source and data snapshots are required. The current public Sleeper endpoints will advance. Preserve the December 18 response subset in scratch to reproduce final 2026 regular-season standings before the postseason. The collector queries only public league endpoints. Keep all scratch data outside git. The script restores the archived TE position for Justin Shorter in the 2024–25 season index and fixes two GSIS roster links in the historical matchup join. Banked checks are separate.

```bash
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset LEVEL_STUDY
export S="$(mktemp -d)"
export RAW=/path/to/week14/raw
D=fit/replay_audit
mkdir -p "$S"/{api,old,league}
git archive 09c5c2d maxpf fit/calibrate_levels.py fit/history.py fit/leagues | tar xf - -C "$S/old"
git archive 374fbca sleeper_players.csv.gz sleeper_projections.csv.gz | tar xf - -C "$S"
git archive 6ba363a leagues.csv transactions.csv.gz | tar xf - -C "$S/league"
python "$D/collect.py" "$S"
python -m fit.replay_audit.banked
g++ -std=c++17 -O3 -Wall -fPIC -shared "$D/replay.cpp" -o "$S/replay.so"
for lg in sf 1qb premium; do python "$D/pools.py" "$S" "$lg"; done
python "$D/parity.py" 1qb 2018 150
python "$D/parity.py" sf 2025 15
python "$D/drafts.py" grid
python "$D/real.py" train
python "$D/drafts.py" base 0
python "$D/drafts.py" fix "$(cat "$S/weight")"
python "$D/drafts.py" dedup 0
python "$D/real.py" check
for step in fixtures matched stress score wire historical sensitivity; do python "$D/$step.py"; done
python "$D/report.py" > "$S/tables.md"
python -m pytest -q tests fit/level_check fit/steepness fit/replay_audit
python -I tests/test_lineup.py
```

For pick sensitivity only, the prepared private sibling prospect checkout at 3d3b226 with the level study's local work and outputs is needed. Run `python "$D/picks.py" base` and `python "$D/picks.py" fix` in the same shell. The script redirects prospect outputs to scratch. No player-level league or prospect results belong in this directory.
