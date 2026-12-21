# Can Sunday move a QB's price without a Week 14 switch?

**Keep this in shadow.** A pooled job forecast improves the early season and
eliminates the December switch. Its most worrying mistake is that the first
few ordinary starts can make it *less* confident in a top pick. The fix for
that mistake lost real decision value in both formats. Keep the incumbent
visible and compare with the next fresh season before changing prices.

[Archive and release parity](ARCHIVE.md) · [Evaluation plan](PLAN.md) ·
[Original schedule labels](schedule/) · [Constrained follow-up](constrained/)

## What changed during the study

* The initial run used the league schedule's starter IDs, as the incumbent
  does. [Originally](schedule/decisions.csv) the estimated gain per close
  decision was $1.68 SF and $0.19 1QB. Games MAE fell from 2.701 to 2.511.
* The football review found 2024 Washington credited Marcus Mariota for
  five games in which Jayden Daniels played all the QB snaps. Bryce Young
  also appeared to lose his job a second time in Carolina. A week is
  corrected only if the credited starter had neither a snap nor a QB box
  line and a **single** other QB logged both offensive snaps and dropbacks.
  Never promote the player with the most snaps in a split game. The
  correction changes 4, 29 and 7 starts respectively in
  2022, 2024 and 2025, plus nine in the current input snapshot only.
  Two ambiguous splits remain in 2024 and two in today's inputs.
* Below, the challenger uses those reconciled starts. The incumbent retains
  its released inputs. Outcomes are common. Both this check and the
  subsequent shape constraint are post-hoc. The uncorrected results,
  January commitments, and the current prices remain intact.

## Forecast test

Pool after-draft preseason (W0) through the final regular slate (W17 before
2021, W18 since). All past cuts share coefficients. Predict five horizons
with shared effects and horizon interactions. Four ridge logits estimate
share of team games started, opening-week start, any fantasy game and
additional games if active. Games = survival × (1 + 16 × conditional fraction).
The first two probabilities are diagnostics. Neither multiplies PAR a second
time. Keep one_method's annual hit rate, positive margin, low-value correction,
hybrid and smooth prior handoff. Medical reserve including IR, PUP, RES,
RSR and RSN or Out in the latest team game keeps unmodified NFL exposure.
A missing injury file cannot establish health.

Train on earlier history, including zero games after exit. For origin t
require target year strictly before t, including within feature scaling,
weights, game calibration and inner selection. Validate from 2015 and
expand through the last complete label before each outer origin 2020–24.
Score completed seasons only through 2025. A rookie forecast made in 2025
has no scoreable following season. 2026 inputs are illustrations only.
There are 93 young QBs and 334 player-outcomes across 10,301 repeated
forecasts. Within each loss give each unique player and outcome year one
vote across cuts and horizons. Survival and games use QB stat lines through
the fantasy close, W16 or W17. Start share covers the regular schedule,
including the extra game. A bye adds no team game. Annual PAR is positive
season margin above 15.3054 SF or 17.6443 1QB per game under live scoring.

[Inner choices](choices.json) selected the opportunity fit with ridge 2 and
full trust each time. Inputs include remaining draft investment, age,
experience, prior and current starts, starts in four team games, decaying
starts (0.72 per game), games since first start, share since taking over,
appearances and points. Adding depth, dropbacks, starting and relief snaps,
feed coverage and medical history together lost in the inner folds. Retain
the medical exception independently. A time-only bridge from ordinary
games to the old starter estimate through W14 reached 2.667 MAE and
22.727/16.388 annual PAR RMSE. It still depends on knowing the week.

[Losses and subgroup checks](losses.csv). Bias means forecast minus outcome.
Probabilities and workloads are common to both leagues. Where the incumbent
has no native probability, use a rolling logistic calibration of expected
games, games squared and horizon on earlier out-of-origin forecasts. The
opener comparison uses the native W14+ output where issued. Start scores are
for a random team game using its season's realized start fraction.

| NFL years 1–3 | Incumbent | Shadow |
|---|---:|---:|
| Start log loss / Brier | .368 / .111 | .338 / .103 |
| Opener log loss / Brier | .308 / .090 | .252 / .073 |
| Next opener only, native comparator | .249 / .072 | .244 / .070 |
| Survival log loss / Brier | .490 / .163 | .455 / .150 |
| Games MAE / bias | 2.701 / +.024 | 2.512 / −.023 |
| Conditional games MAE | 3.190 | 3.128 |
| Annual PAR RMSE / bias, SF | 22.823 / −1.435 | 22.765 / −1.484 |
| Annual PAR RMSE / bias, 1QB | 16.430 / −1.154 | 16.434 / −1.201 |

Games MAE at W0/1/4/8/14 moves from 3.38/3.16/2.87/2.68/2.48 to
2.63/2.57/2.52/2.50/2.53. At W14 onward it worsens from 2.45 to 2.53.
For recent starters (at least 75% of up to four games) it rises from
3.49 to 3.56. The aggregate passes the planned 1% predictive tolerance.
The protected players have identical games in both arms.

[Calibration in 20-point bins](reliability.csv). In the top bin the challenger
predicts 88% starts vs 80% actual, 91% openers vs 92%, 93% survival vs 95%.
The incumbent gives 86% vs 81%, 89% vs 94%, 91% vs 95% respectively. Bin
members can differ. Among non-medical recent starters with four starts,
[also requiring 80% opener probability](screen.csv) cuts missed openers
from 42% to 13% and coverage from 78 to 40 player-seasons. This measures
opening-job risk only. Do not interpret it as a trade-success rate or
automatically clear a recommendation.

## Discounted close decisions

[Decision file](decisions.csv). At each dated in-season open board (W1–15 in
2020, W1–16 since), use players within the larger of $37 or 25% of the
incumbent's price. Keep eligibility, matches and both sides fixed, repricing
both QBs where applicable. Score half the change in sign times the difference
in earned marginal replay dollars plus an identical closing mark per asset.
Use every full following season through 2025, with the first forecast year at
weight one and 8% annual discount thereafter. Remaining value uses our
end-2025 reconstruction discounted to the same origin. No in-season 2026
mark. Exits get zero residual. Regret is money left on the table by picking
the lower eventual value, half on a tie. Average peers within player, players
within cut, cuts within season and seasons equally. Resample 5,000 whole
origin seasons and draft classes separately with seed 312.

| Format | Directed pairs | Mean regret | Gain | Season 95% | Class 95% | Earned only |
|---|---:|---:|---:|---:|---:|---:|
| SF | 886,497 | $54.67 → $52.95 | +$1.71 | −$1.61 to +$5.42 | −$1.26 to +$4.60 | +$0.72 |
| 1QB | 1,023,920 | $33.79 → $33.51 | +$0.27 | −$0.83 to +$1.33 | −$1.17 to +$1.81 | +$0.08 |

The large pair count repeats five origins. Both leagues lose in 2021 and
2022. The separate W14 book including picks adds $0.18/$0.22 per decision
with wide ranges (original schedules −$0.05/+$0.22). Exclude the preseason
and closed peer files from trade scoring to avoid stale or next-draft
entrants. The dated historical boards, prior legs, annual calibration and
career fits come from the previous trade and young-QB reconstructions.
Use the earlier-season W14 dollar calibration across cuts within a base.
These are simulated choices, not observed manager offers.

**Do not extend beyond year three.** Games MAE 3.10 → 3.14, annual
PAR RMSE 20.53 → 20.79 SF and 13.84 → 13.92 1QB. Changing only those
older QBs costs $2.80/$2.59 per decision. The 1QB class range is
−$4.69 to −$0.37.

## What moves a price?

[Every transition, including top-ten exits and changed rank slots](clock.csv).
Use the 38 linked young QBs at the released cut. Freeze health, stats, draft,
starts and depth. First move only the switch. Then relabel the same inputs
W0 through W18, also changing historical fit cuts, availability denominator,
recency, elapsed rookie blend, calibration and legacy job fitting. This is an
intentionally artificial test. A real preseason cannot already have 13 starts.

| Clock change | SF maximum / p95 | 1QB maximum / p95 |
|---|---:|---:|
| Job alone, W13→14 | $57.22 / $52.24 → $0 / $0 | $30.10 / $25.24 → $0 / $0 |
| Full quote, W13→14 | $48.30 / $46.70 → $5.50 / $3.59 | $22.78 / $20.87 → $7.98 / $4.39 |
| Full quote, all 18 steps pooled | $101.95 / $24.29 → $60.78 / $14.02 | $64.06 / $14.76 → $38.06 / $10.68 |

The new job alone changes no top-ten ranks. Across the full sweep top-ten
exits total 2 → 2 SF and 6 → 3 1QB. A remaining SF exit occurs at W14.
The largest remaining dollar jump is W0→1 for medically protected Maye,
where the NFL fit still uses the calendar. Do not claim continuity for the
rest of the engine.

[Information tests](news.csv) hold the NFL dollars per game, draft endpoint
and elapsed blend fixed on a first-pick rookie template. After nine quiet
team games add 32 dropbacks, 62 snaps and 16 points per start.
SF incumbent vs shadow, in order from zero to three starts, is
$149/$200, $149/$187, $145/$172 and $150/$160. The new fit removes
the three-start retention threshold but **rewards sitting too much**.
A benching then gives $145/$159, Out $112/$112 and a return $163/$153.
1QB shadow follows $108 → $102 → $94 → $88, then $87, $63 and $85.
This isolates the jobs channel. Real changes in points and blend also matter.

The [constrained follow-up](constrained/news.csv) softens extrapolation
at pick one and requires positive contributions from stronger role evidence.
SF goes $119 → $143 → $153 → $161, then $140, $112 and $162.
However [decision gains](constrained/decisions.csv) were −$4.68 SF
(season 95% −$8.99 to −$0.93) and −$4.13 1QB (−$8.56 to −$0.52).
Annual PAR RMSE worsens to 23.24 and 16.66. Reject that constraint.

## What a manager would notice

[Both formats and all individual checkpoints](players.csv). Dollars are
five future seasons with the hybrid career adjustment, discounted once.
The only 2026 use is a price illustration at the published input cut.

| Current W14 | SF | 1QB | Next games | Fifth games |
|---|---:|---:|---:|---:|
| Bo Nix | $330 → $308 | $198 → $186 | 12.8 → 12.9 | 11.9 → 10.0 |
| Fernando Mendoza | $156 → $147 | $86 → $82 | 11.1 → 11.4 | 6.7 → 5.3 |
| Joe Milton III | $18 → $18 | $12 → $12 | 3.8 → 3.7 | 1.1 → 1.1 |
| Jayden Daniels | $334 → $267 | $196 → $161 | 12.2 → 11.9 | 10.5 → 6.1 |
| Michael Penix Jr. | $62 → $62 | $35 → $35 | 7.7 → 7.7 | 3.6 → 3.6 |
| Jaxson Dart | $145 → $145 | $89 → $89 | 8.1 → 8.1 | 4.3 → 4.3 |
| Cam Ward | $312 → $264 | $165 → $142 | 14.0 → 13.3 | 13.5 → 9.7 |
| Ty Simpson | $52 → $67 | $33 → $42 | 5.5 → 6.6 | 2.2 → 3.4 |

Nix would be $273 SF with the W14 intervention off on the same inputs.
The extra $57 at activation has no new play behind it. The smoother estimate
recognizes 30 starts across the two seasons but gives less long-run credit.
A new starter shouldn't be sold because a calendar label changes.

**Five prices to challenge first**

1. **Daniels, $267 SF — suspected model flaw.** The feed gives him a start
   without a snap in W3. The alternate count is 11. Even with 89% next
   opener probability the long end almost halves his games. A limited prior
   season and prior absences need a different interpretation from benching.
2. **Mendoza, $147 — model flaw.** Four recent starts rightly outweigh
   earlier non-use. The controlled first-pick example shows excessive
   confidence in the same player sitting. Do not present this as a sell.
3. **Simpson, $67 — missing information.** A first-round investment and
   zero starts can mean planned development or lack of trust. With no new
   appearances, a jump in his opening odds from 38% to 51% needs evidence
   about the club's plan.
4. **Milton, $18 — plausible insight.** Five starts, pick 193 and only
   18% projected to open next year. A manager may buy a few usable SF
   starts. Check the incumbent's return and team investment before paying
   for a multi-year starter.
5. **Penix, $62 — missing medical information.** Ten starts and medical
   protection. The forecast keeps ordinary exposure. His unavailability
   says little about who starts once cleared. Dart has the same protection.

Haynes King has no eligible price row and remains an explicit thin-evidence
hold. Tommy Mellott is a positional identity conflict (WR metadata, QB
prior). Preserve his incumbent quote and exclude him from the job change.
The shadow audit uses the same exposure vector and unrounded opener risk
at every cut, with roster, status and handoff checks. The published screen
still follows the incumbent's single enable policy. Current comparisons do
not rerank market gaps or replace reviewed Desk calls.

**Actual changes across cuts** (SF incumbent/shadow, then the next cut).
These include changes in performance and blend too.

| Case | From | To | Reading |
|---|---:|---:|---|
| 2023 Stroud, W4 to W8 | $458/$467 | $433/$453 | Strong start retained. W14 quote $660/$561 shows long-run uncertainty. |
| 2023 Levis, W7 to W8 | $37/$60 | $169/$156 | Debut immediately matters. |
| 2023 Zach Wilson, W11 to W12 | $81/$85 | $73/$78 | A benching cuts the quote, but the long series softens the news. |
| 2024 Young, W2 to W3 | $90/$136 | $74/$120 | Real benching. W7 shadow already rises to $160 while sitting, a warning. |
| 2024 Nix, W13 to W14 | $480/$433 | $492/$434 | Much smaller move for a continuing starter. |
| 2024 Penix, W15 to W16 | $75/$97 | $66/$75 | The debut doesn't guarantee a better quote. Check the level and fading prior too. |
| 2025 Dart, W3 to W4 | $165/$178 | $185/$198 | First start recognized. W11–12 protection keeps prices identical. |
| 2025 Shough, W8 to W9 | $39/$60 | $41/$66 | Takes over, still uncertain. |
| 2025 Sanders, W11 to W12 | $20/$16 | $24/$24 | The job matters even for a late selection. |

2025 examples are illustrative reconstructions only. They use pre-2025 NFL
labels, the earlier 2024 calibration and career configuration and shifted
prior legs available by the 2025 draft, falling back to NFL when unavailable.
They are neither archived offers nor tests of 2026 outcomes.

## Reproduce and limits

Use Python with the repository's research dependencies and only trusted local
caches. Run from the repository root. The run regenerates research tables,
never current/ or hub exports. Provide separate scratch directories. No
private player inputs, credentials or external league identifiers go into Git.

```bash
export RAW=/home/claude/dynasty-work/pf/raw
export DEPTH=/tmp/roles EXTRA=/tmp/football_process
export SFQB=/home/claude/dynasty-work/sfqb Y=/tmp/yqb T=/tmp/sleeper_trade_case
export WORK=/home/claude/dynasty-work/inseason/reconciled
export LATEST=/home/claude/dynasty-work/inseason/latest.json
nice -n 10 bash fit/inseason/run.sh
SCHEDULE_ONLY=1 WORK="$WORK-schedule" nice -n 10 bash fit/inseason/run.sh
INSEASON_SHAPE=1 WORK="$WORK-shape" nice -n 10 bash fit/inseason/run.sh
INSEASON_REPLAY=1 REDUX_REFIT=1 REDUX_EXPECT_WEEK=14 REDUX_REPLAY=/home/claude/dynasty-work/inseason/full nice -n 10 python -m pytest tests
```

RAW contains the NFL history from the earlier studies. DEPTH and EXTRA hold
the complementary cached depth files. SFQB contains the historical paired
books from fit/sf_qb/base.py, Y/later.pkl comes from fit/young_qb/prepare.py,
and T contains the dated weekly files described in fit/market/v2/TRADES.md.
LATEST is the matching Dec 18 roster snapshot. REDUX_REPLAY is the separate
[offline rebuild](ARCHIVE.md). The clock and news diagnostics specifically
replay the Dec 20 release. Save that vintage before evaluating another.

Order observations by availability before constructing the feature rows.
For undated weekly data use 18:00 UTC the day after the last slate date.
Delay injury records with later modification times. Timestamped depth
releases enter at their first available cut. Earlier depth charts are
week-indexed and unavailable at W0. Occurrence of a draft, pick, date of
birth and player identity are treated as known by preseason. Weekly event
snapshots and historical draft priors are reconstructed. Original publication
clocks, subsequent corrections and missing historical reports cannot all be
recovered. Treat W0 as a pre-kickoff estimate on prior history and known
draft investment. The live weekly data loader's partial-Sunday timing and
multi-QB contradictions still need actual timestamped snapshots.

Regression tests delete or corrupt later labels, change future game IDs,
health, roster, depth and usage records and compare an earlier real cut,
including both dollar vectors. They also cover a delayed record, bye,
disputed starters, reserve and Out protections, and exact agreement of
the audit with five job horizons. The live Week 15 parity requirement
remains open. The pinned build and both hub files are Week 14. All eight
incumbent Desk exports matched byte for byte when replayed on that release.

**Next.** Archive the first actual Week 15 reference and recheck after
January scoring. Investigate protected sitters separately from healthy
non-use and avoid attributing a missing game to job loss. The next approved
P1 workstream is first-game college production in the private prospect repo.
