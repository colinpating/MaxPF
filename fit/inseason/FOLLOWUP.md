# First starts after sitting · follow-up to PR 54

This is development on the same folds after inspecting the reversal and the
Bryce Young warning. No new independent test. Compare with the original
incumbent, the unconstrained role fit and the broad shape sensitivity.
Use exactly PLAN.md's cohort, chronological validation, weights, trust,
promotion gates and settlements. No new labels or tuning on trade dollars.

## Before rerunning

Keep the selected role design and ridge 2. Change only the fit along local
job transitions. Constrain differences in logits for ordinary first starts
after sitting, both replacing idle games and appending games. Also require
that losing the job after a short run and then remaining idle does not
improve the job outlook. Include a second-year returning starter. Leave
capital, quality, age, tenure and all individual coefficients free. Use
the endpoint horizons since contrast logits are affine in horizon.
Select the minimum change per start (0, .04, .10 log odds) by the same
earlier-only probability and games score. Check direction at full precision,
including the medical bypass. Report unsupported extrapolation separately.
Resample whole QB identities 5,000 times with seed 312, preserving their
within-week contributions, plus leave-one-QB-out influence.

### Additional stress check after the first narrow fit

The rookie prices passed all 682 fixed-team comparisons, but Young's W7
relief appearance raised the isolated quote and returning in W8 slightly
lowered it. In a separate stress grid 15 of 288 returns reduced discounted
expected games versus remaining benched. Extend the same constraints to
a short and a long run of starts followed by a benching and a return.
A brief low-production appearance should not be treated like winning the job.
Freeze that extension now. Use the same rolling inner search and thresholds.
Both narrow fits are post-hoc. Keep the first result, including its failure,
and require the extension to pass on its own. No selection by trade gain.

## How often did this actually happen?

[Every top-ten pick and the Love comparison](returns/support.csv), 2015–25.
Count *team games* before the first regular-season start. A bye adds nothing.
A relief appearance is not a start.

* **4 of 27 top-ten QBs** went the first nine games without starting.
  Jared Goff sat nine, Patrick Mahomes 15, Michael Penix Jr. 14 and
  J.J. McCarthy all 17. Goff was the **only one of nine first picks**.
  At game nine Penix had already appeared once and McCarthy was on
  reserve. Just Goff and Mahomes matched the zero-appearance, no current
  medical hold template at that cut. Of those, only Goff followed the
  nine quiet games with three straight starts. The older 2009–14 training
  history adds no first overall QB who sat through game nine.
* Count non-starts anywhere in the season and it becomes **6 of 27**,
  still one first pick. Trey Lance started game five and Anthony
  Richardson opened the season. Neither followed that path. Jordan Love
  sat through 16 at pick 26, outside the denominator.

This is thin support, especially at pick one. In a franchise transition
the team may plan to wait. A healthy rookie who wins the job after sitting
has supplied evidence of trust. Mahomes becoming a star does not establish
that sitting was a positive signal or that two ordinary starts were bad.

## What went wrong?

[Original logit contributions](returns/logits.csv) change only the job
evidence, from nine quiet games to three subsequent starts. In the
next-opener fit weighted starts alone added 0.62 log odds, but the
interaction with draft investment and youth removed 2.62, and its
interaction with team games removed another 0.72. Those same two terms
removed 2.10 and 0.77 from survival. The draft and youth interaction
alone removed 0.82 from conditional games log odds. Individual coefficients
share information. The **combined** decline at fixed team games confirms
the problem even after removing the effect of advancing the schedule.

[Full surface](returns/surface.csv) holds Mendoza's other W14 pricing inputs
fixed, including age, NFL scoring rate, prior, career inputs and elapsed
blend. Change draft slot **only in job estimation**. Each start replaces
a quiet game with 32 dropbacks, 16 points and 62 offensive snaps at the
end of the sequence. Dollars below are controlled SF prices, never values
for real players at those slots. Columns show zero → three starts.

| Pick | Team games | Original shadow | Local fit with returns |
|---:|---:|---:|---:|
| 1 | 4 | $212 → $201 | $177 → $211 |
| 1 | 9 | $200 → $179 | $165 → $194 |
| 1 | 12 | $190 → $160 | $157 → $185 |
| 1 | 17 | $172 → $124 | $144 → $169 |
| 10 | 4 | $125 → $161 | $104 → $163 |
| 10 | 12 | $111 → $117 | $97 → $137 |
| 10 | 17 | $102 → $94 | $93 → $128 |
| 26 | 12 | $80 → $107 | $76 → $117 |

At pick one and 12 games the next-season games forecast went 12.40 → 11.69
originally and 10.44 → 12.10 after correction. Across 11 slots, team games
1–17 and up to four starts, a one-start improvement cut the quote in
196 of 682 comparisons in each format. Now it cuts none. Holding even
the job performance score at zero (12 points per appearance), discounted
five-year games fell in 288 of 682 cases originally and zero now.

## Smallest change that passed

Keep the original input set and ridge objective. Impose linear inequalities
on **differences between two job states** for each of the four fitted
logits. At the minimum of the constrained objective, the additional cost
to the original training criterion is as small as those inequalities
allow. No per-player dollar floors or fixed pick bonuses.

* [First narrow fit](narrow/) constrained only first starts and healthy
  bench weeks. It earned +$2.68 SF and +$0.31 1QB per decision, but a
  relief appearance lifted Young's W7 job price by $4.51, then his W8
  start trimmed it by $0.92. [Regaining the job](narrow/stress.csv)
  reduced discounted games relative to staying benched in 15/288 cases
  on the current fit. Do not use that version.
* [Returning starters](returns/) also covers a brief relief appearance,
  a lost job and an ordinary start after a benching. At pick one this
  includes two or eight starts, 8 or 16 points per game, zero or 16
  prior starts and up to eight subsequent idle games. The minimum allowed
  increment won at **zero** in every [inner validation](returns/choices.json).
  The data still determine how strongly to move. Trust was 100% outside
  medical holds. Numeric suffixes in local0 and return0 denote minimum
  log-odds movement in hundredths. The original ridge penalty remains 2.
* [Stress grid](returns/stress.csv) tests picks 1, 10, 26 after 1, 2, 5
  or 8 starts at 8, 12 or 16 points, with zero or 15 prior starts.
  At all five historical origins and the current fit there were no adverse
  five-year exposure movements on immediate benchings (72 per fit),
  continued starts (72), returns versus staying benched (288), or returns
  versus the previous cut (288). Flat changes count as neutral. This
  checks ordinary situations. It cannot guarantee monotonicity for every
  history or a start with poor production.

## News and the original warning

[Same first-pick template](returns/news.csv), now advancing the team
schedule after nine games. Three starts, then either benching or Out.
The return path adds a fourth start after Out. Medical holds keep the
ordinary NFL projection. They do not assert the player lost his job.

| Evidence | Next games | Opener | SF role → return | 1QB role → return |
|---|---:|---:|---:|---:|
| Quiet | 11.09 | 90.5% | $200 → $165 | $108 → $90 |
| One start | 11.73 | 93.4% | $187 → $175 | $102 → $96 |
| Two | 11.94 | 94.3% | $172 → $181 | $94 → $98 |
| Three | 12.10 | 94.9% | $160 → $185 | $88 → $100 |
| Benched | 11.34 | 92.9% | $159 → $172 | $87 → $94 |
| Out | 8.79 | 92.9% | $112 → $112 | $63 → $63 |
| Returns | 11.85 | 94.3% | $153 → $180 | $85 → $98 |

[Young in 2024](returns/young.csv) was benched after two starts and had
relief appearances in W5 and W7. Isolate the job by freezing W2 terms.
W2, W3, W6, W7, W8 are now **$145, $134, $120, $118, $124 SF**
and **$66, $61, $55, $55, $57 1QB**. His full W7 shadow moves from
$160 to $128 SF and $82 to $67 in 1QB. Starting in W8 raises those
quotes to $145 and $77. The model still gives him 77% to open next
season at W7. A first pick may get another chance, but a relief snap
doesn't establish that. Don't sell this as a depth-chart update.

[Football cross-check](returns/players.csv). Zach Wilson's 2023 SF
quote drops $95 → $79 → $69 before recovering to $78 on starting again.
Penix's first 2024 start lifts next-season games 7.44 → 7.95 but the
full quote eases $74 → $70 as the forecast share above replacement
falls from 27.6% to 24.9%. Keep the distinction between opportunity and
performance. The illustrative 2025 Dart W11–12 holds still match live.

## Does it clear the replacement criteria?

**Yes, for the NFL years 1–3 job component.** Ready to replace the W14
switch in a subsequent integration, subject to release parity. This PR
leaves pricing, published audit decisions and scheduled jobs alone.
The tests reuse known seasons and the fix came after seeing errors.
Count this as a candidate for prospective verification. It does not
establish a trade advantage.

1. **Calendar.** [Every cut](returns/clock.csv) on the 38 linked QBs
   at the reference release. Job-only maximum and p95 at W13→14 fell
   from $57.22/$52.24 SF and $30.10/$25.24 1QB to zero. Zero job-only
   price and rank movement anywhere in W0–18. With other week-dependent
   components still active the W14 maximum/p95 fell from $48.30/$46.70
   to $6.01/$3.93 and $22.78/$20.87 to $8.51/$4.43. Across all
   transitions the full-price maximum/p95 went $101.95/$24.29 to
   $60.78/$14.64 SF and $64.06/$14.76 to $38.06/$10.36 1QB.
   Full top-ten exits summed across transitions went 2 → 3 and 6 → 3.
   Full pipeline continuity remains open, particularly W0→1 for Maye.
2. **News.** Both leagues pass the above isolated tests, including
   three starts versus two, loss of job, Out and return. At today's
   fixed dollars per game the 288 return-versus-still-benched contrasts
   improved at least $7.34 SF and $3.86 1QB (rounded). The first
   narrower fit went the wrong way in 22/21 of them.
3. **Predictions and decisions.** [Annual losses](returns/losses.csv)
   below use the same 93 QBs, 334 player-outcomes and 10,301 rows as
   the original test. The only primary loss to rise is 1QB PAR RMSE
   (+0.17%, inside the 1% tolerance). All gains in the primary
   lifetime decision book are nonnegative at the format level.
   Both season and class intervals span zero in each format.

| Predictive check | Live | Return fit |
|---|---:|---:|
| Start share log loss / Brier | .3676 / .1114 | .3380 / .1019 |
| Opener log loss / Brier | .3085 / .0900 | .2546 / .0735 |
| Survival log loss / Brier | .4899 / .1629 | .4599 / .1531 |
| Conditional games MAE | 3.190 | 3.107 |
| Games MAE / signed bias | 2.701 / +.024 | 2.504 / −.001 |
| SF annual PAR RMSE / bias | 22.823 / −1.435 | 22.810 / −1.360 |
| 1QB annual PAR RMSE / bias | 16.430 / −1.154 | 16.458 / −1.141 |

Live start metrics use the [original calibration proxies](RESULTS.md).
[Calibration](returns/reliability.csv) remains imperfect. The highest
start-share bin forecasts 90%, actual 82%. Openers in the top bin
average 92% vs 93%. Keep the audit safety checks. Among 39 recent
starter seasons also clearing the 80% opener screen, 3 missed opening
day. Late games MAE inches up 2.451 → 2.469. Early improves 3.078 → 2.590.

### Paired lifetime dollars

[Decision results](returns/decisions.csv) with the original settlement,
2020–24 origins, expanding inner folds beginning 2015, labels through
2025. SF 886,497 and 1QB 1,023,920 directed pairs. Verify exact identity
of focal QB, season, cut, class, peer count, incumbent regret, quote and
settlement against both previous runs. Positive dollars favor the candidate.

| Format | Live → new regret | Gain per decision | Season 95% | Class 95% | Player 95% |
|---|---:|---:|---:|---:|---:|
| SF | $54.67 → $52.85 | +$1.82 | −1.93 to +5.83 | −1.91 to +6.24 | −3.89 to +7.87 |
| 1QB | $33.79 → $33.57 | +$0.22 | −1.41 to +2.10 | −1.38 to +2.19 | −3.06 to +3.55 |

The 2022 and 2023 origins lose in both formats. Earned seasons alone
yield +$0.21 SF and −$0.47 1QB. The separate W14 book including picks
is −$0.61 and +$1.37 with wide intervals. The lifetime result depends
on the common closing valuation in 1QB. Extending this fit to older QBs
loses $2.59/$2.68 per decision. Keep the original age-of-career scope.

### Is the loss a few careers?

[Bootstrap](returns/bootstrap.csv) and [each QB's contribution](returns/influence.csv)
use the original equal-origin, equal-cut, equal-focal-player weights. Draw
93 entire QB histories with replacement and normalize their combined
weights in each draw. Intervals cluster the **focal** QB. Shared opponents
and seasons remain correlated. Deletions remove the QB's focal decisions,
keeping the original peer book. These stress checks never change the sample
used to choose or judge a fit.

* **Yes for the broad constraint.** Hurts, Allen and Purdy together
  contributed −$8.40/−$6.35 to the −$4.68/−$4.13 result. Removing all
  three yields +$3.87/+$2.30. Removing any single QB leaves both negative.
  Player ranges were −$16.33 to +$4.71 and −$13.07 to +$3.03. The
  broad rule cut the 2021 Hurts mean SF quote from $247 to $170, 2020
  Allen $668 to $540 and 2023 Purdy $224 to $152. Each delivered much
  more than even his incumbent quote including residual. The local return
  fit quotes $221, $631 and $200 respectively. Preserve upside for a
  proven starter even if his draft slot once implied a short leash.
* The same three remain the biggest losses, now contributing −$2.99
  and −$2.02 together. The corrected gain is positive without any
  single QB in SF (minimum +$0.54), but 1QB becomes −$0.70 without
  Burrow. Removing each format's three biggest winners gives −$1.35
  and −$1.47. Treat both results as ties under Colin's rule.

### Today's price illustrations and release boundary

| W14 illustration only | SF live → return | 1QB live → return |
|---|---:|---:|
| Nix | $330 → $318 | $198 → $191 |
| Mendoza | $156 → $182 | $86 → $99 |
| Milton | $18 → $25 | $12 → $16 |
| Jayden Daniels | $334 → $304 | $196 → $180 |
| Penix | $62 → $62 | $35 → $35 |

The market can reasonably pay for Mendoza's draft commitment. His
four starts and 95% model opener estimate do not establish a safe
career. Keep the medical hold on Penix and investigate playing time
before recommending Milton. Cross-check the first real W15 reference,
then verify on a new vintage after locked scoring. Until then use the
shadow job and audit together for review only. No 2026 outcomes were
used to select or judge any fit.

### Reproduce

After the original and broad [runs](RESULTS.md#reproduce-and-limits)
with the same environment and WORK still pointing at the original run,
use separate scratch directories.

```bash
export ROLE_WORK="$WORK" SHAPE_WORK="$WORK-shape"
INSEASON_LOCAL=1 WORK="$ROLE_WORK-narrow" nice -n 10 bash fit/inseason/run.sh
INSEASON_RETURNS=1 WORK="$ROLE_WORK-returns" nice -n 10 bash fit/inseason/run.sh
```

With pinned caches, reuse just the reconciled evidence, targets, current
input, b0–b18 and today parquet files in each fresh scratch directory.
Run the same steps beginning at model. Do not reuse forecasts. The original
[archive note](ARCHIVE.md) describes the missing Week 15 release and
the external Wednesday staging change.
