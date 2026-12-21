# What a Sunday should change

December 21, 2026 · research for draft #54 · no live price or release-gate changes

**Decision.** Advance only the combination of the exposure-weighted local
fit K, the evidence-driven prior C and the continuous jobs rule to release
review. It passes the three aggregate research gates on both books. Keep
the incumbent in production. K was introduced after seeing the first games
errors. Expensive tight ends deteriorate, and a scheduled absence can
still look like bad news. Check those cases on fresh evidence and run a
pinned weekly rehearsal before any switch.

Reject the single pooled NFL regression. Even with the new role and prior
it loses $0.98 SF and $0.35 in 1QB per close decision and exceeds the games
tolerance. Weighting alone improves decisions by $0.77 / $0.54 but leaves
large refit jumps. The prior alone loses $0.038 in SF. No component on
its own passes every gate.

## Comparison

We tested three changes separately and together. [Plan](PLAN.md) ·
[reproduction and file guide](README.md) · [earlier weekly guard](../CALENDAR.md).

* **A, opening fit.** One set of four age-constrained regressions across eight
  cuts, W0/1/3/4/7/10/14/17. The model sees how many games the player's team
  actually played and the player's appearances. It can learn from absence.
  A keeps the incumbent training threshold at each historical cut.
* **B, four-game eligibility.** Keep the per-cut fits. Include short histories
  with a weight of 1 − (1 − 0.5/s) exp(−g/s), where g is statistical games
  this year plus last year. s=2 beat 5 in every earlier selection. Zero,
  three and four games carry 25%, 83% and 90% of full weight. A drafted
  player can enter without a stat line. A previously unknown player still
  enters on first evidence. Identical quote eligibility on both sides.
  **AB** combines pooling and gradual entry.
* **K, neighboring fits.** After the first pooled model missed on games, we
  checked a second way to pool. Take B's four fitted components at each cut
  and average each component with Gaussian weights centered on observed
  opportunities. Compare widths 1/2/4 games on the inner folds. No one
  switches to a new set of coefficients because it is Wednesday. This extra
  test is post-hoc, even though width selection saw only earlier labels.
* **C, rookie progression.** Move along the same prior curve with evidence,
  keep its checkpoint values using monotone cubic interpolation and round
  off the elapsed-time hinge near game 14. Retain snap information across
  the TE preseason boundary. C also changes the small elapsed update for
  later career years. An ordinary bye supplies no new evidence. Where NFL
  rosters omit teams on bye, a league-wide missing roster record is unsafe
  evidence. We discarded the first run counting those cases and reran with
  absence credit only on large files covering **all 32 clubs**. A real
  missed team game is still evidence.
* **Jobs** means the previously qualified [continuous return model](../FOLLOWUP.md)
  in QB years 1–3, with the same medical protections. Other rows retain the
  deployed Week 14 starter switch. In the files, stack is AB + C + jobs,
  full is K + C + jobs.

Only completed labels before each origin enter the NFL fits. At each origin
select on earlier origin-outcome pairs starting in 2015 with games MAE/17
plus PAR RMSE/100 averaged over formats. The [selection file](selection.json)
includes the losing inner scores. Reused expanding 2020–24 origins are
development evidence. Only finished annual outcomes through 2025 enter
evaluation. Today's examples use 2026 W14 inputs only. The 2015–19 clock
illustrations use 2020 settings with their own earlier-only NFL fits.
Calendar sensitivity uses common contemporary prior exports and valuation
settings, unsuitable for historical decision scores.

## The calendar gate

Tables show largest / 95th-percentile absolute dollar change / count
over the larger of $25 and 10% of the earlier price. Both clocks know
the same facts through the later cut. This includes exits and fringe
players. There are 122,760 transitions in each format in 2015–25.
The live reconstruction matched the archived dollar endpoints within
half a cent. W18 carries the W17 quote. Pick curves and ownership stay
fixed. For pooled paths the money scale is anchored at W14, removing
weekly refits of small-season discounts too. The isolated weighted
trial B keeps the original cut-specific conversion.

### SF clock

| Total price | W1 | W4 | All 17 steps |
|---|---|---|---|
| Incumbent | 277.80 / 42.93 / 582 | 215.63 / 27.65 / 222 | 277.80 / 19.72 / 1644 |
| Rookie path C | 279.05 / 40.06 / 513 | 215.63 / 25.87 / 193 | 279.05 / 18.62 / 1280 |
| Pooled A | 103.41 / 8.85 / 60 | 118.01 / 5.09 / 56 | 118.01 / 1.67 / 389 |
| Weighted B | 251.29 / 40.75 / 509 | 139.28 / 21.49 / 116 | 251.29 / 18.38 / 1340 |
| Pooled AB | 95.93 / 8.20 / 56 | 114.05 / 4.82 / 49 | 114.05 / 1.58 / 335 |
| Local K | 96.13 / 7.88 / 53 | 118.36 / 4.87 / 53 | 126.84 / 1.65 / 350 |
| AB + C | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 100.19 / 0.00 / 47 |
| K + C | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 127.00 / 0.00 / 55 |
| AB + C + jobs | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 |
| K + C + jobs | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 |

### 1QB clock

| Total price | W1 | W4 | All 17 steps |
|---|---|---|---|
| Incumbent | 291.53 / 32.87 / 430 | 226.66 / 23.85 / 208 | 291.53 / 17.18 / 1355 |
| Rookie path C | 292.85 / 30.35 / 374 | 226.66 / 23.21 / 195 | 292.85 / 16.12 / 1102 |
| Pooled A | 106.27 / 7.30 / 45 | 119.06 / 4.50 / 43 | 119.06 / 1.44 / 271 |
| Weighted B | 254.87 / 30.48 / 356 | 133.88 / 18.80 / 109 | 254.87 / 15.99 / 1090 |
| Pooled AB | 104.04 / 6.59 / 39 | 114.49 / 4.28 / 38 | 114.49 / 1.38 / 242 |
| Local K | 104.09 / 6.51 / 38 | 120.53 / 4.32 / 39 | 120.53 / 1.44 / 238 |
| AB + C | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 61.28 / 0.00 / 22 |
| K + C | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 72.95 / 0.00 / 25 |
| AB + C + jobs | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 |
| K + C + jobs | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 | 0.00 / 0.00 / 0 |

### Prior-weight channel, including TE evidence

| Cut | SF | 1QB |
|---|---|---|
| W1 | 99.97 / 9.17 / 73 | 107.92 / 7.35 / 53 |
| W4 | 120.70 / 5.23 / 56 | 124.88 / 4.63 / 44 |
| W8 | 86.48 / 3.79 / 31 | 85.86 / 3.38 / 19 |
| W14 | 8.62 / 0.32 / 0 | 6.12 / 0.28 / 0 |
| all | 120.70 / 1.43 / 369 | 124.88 / 1.27 / 278 |


The last table isolates the change in prior weight, including returning
players and the TE ramp, over the **entire** weekly cohort. The alternative
moves this channel by $0 in every row. For rookies alone the incumbent's
general progression already finishes at W8. The small W14 changes above
include other players and TE usage.

**Attribution.** W1 NFL fit plus exposure alone reached $278.39 / $292.14
in SF / 1QB. A and K eliminate this move. They cannot alone eliminate the
remaining prior and QB job switches. At W4, changing **only** training
eligibility used to cost Mahomes $117 SF and $132 1QB. With weighted B
he goes from $1,092 to $1,079 and $701 to $687 on that leg.

| W4 training entry only | Maximum | p95 | Breaches |
|---|---:|---:|---:|
| SF | 145.46 → 40.36 | 15.94 → 4.78 | 75 → 0 |
| 1QB | 150.69 → 28.02 | 14.15 → 4.29 | 76 → 0 |

[Original isolation](../refit_check.csv) included re-learning the low-price
discount. [Weighted isolation](weight.csv) holds B's incumbent cut-specific
discount fixed while changing the weights. That distinction is intentional.
The comparable total W4 move still reaches $139 / $134 for B alone. The local
fit K avoids even that weekly re-estimation by using one evidence-to-quote
function for the whole year.

The W14-evidence stress at all W0–18 clocks went from $654 / $630 maximum
to zero for both combined methods. The separate current-input replay had
9,510 weekly transitions per league with maxima $203.15 / $135.38 and
119 / 87 guard hits, all zero under the combined methods. This has no
bearing on the correctness of the level of those prices.

## Forecast checks

Games MAE and annual PAR RMSE, with forecast minus actual bias in parentheses.
Survival is whether the player records any statistical game. Lower losses
are better. Each player-outcome gets equal weight across repeated forecasts.
The all-player test has 177,940 forecasts of 4,541 outcomes for 1,122
players at W0–17. The unchanged original young QB check has 10,301 forecasts
of 334 outcomes for 93 players including the final real slate. Neither
a price-only correction nor C changes these NFL forecasts.

### All players

| NFL method | SF games | 1QB games | SF PAR | 1QB PAR | Survival log loss |
|---|---|---|---|---|---|
| Incumbent | 3.357 (-0.44) | 3.358 (-0.45) | 17.596 (+0.40) | 15.018 (+0.25) | 0.4540 / 0.4540 |
| Pooled A | 3.429 (-0.23) | 3.430 (-0.24) | 17.687 (+0.55) | 15.079 (+0.35) | 0.4456 / 0.4456 |
| Weighted B | 3.354 (-0.34) | 3.354 (-0.34) | 17.546 (+0.52) | 14.974 (+0.35) | 0.4462 / 0.4461 |
| Pooled AB | 3.442 (-0.14) | 3.443 (-0.14) | 17.642 (+0.61) | 15.039 (+0.41) | 0.4410 / 0.4409 |
| Local K | 3.375 (-0.29) | 3.376 (-0.29) | 17.575 (+0.59) | 14.995 (+0.41) | 0.4478 / 0.4478 |
| AB + C + jobs | 3.430 (-0.15) | 3.431 (-0.15) | 17.642 (+0.62) | 15.040 (+0.41) | 0.4404 / 0.4404 |
| K + C + jobs | 3.367 (-0.29) | 3.368 (-0.29) | 17.572 (+0.60) | 14.994 (+0.42) | 0.4475 / 0.4474 |

### Original young QBs

| NFL method | SF games | 1QB games | SF PAR | 1QB PAR | Survival log loss |
|---|---|---|---|---|---|
| Incumbent | 2.701 (+0.02) | 2.701 (+0.02) | 22.823 (-1.43) | 16.430 (-1.15) | 0.4899 / 0.4899 |
| Pooled A | 2.776 (+0.19) | 2.776 (+0.19) | 22.662 (-1.30) | 16.323 (-1.10) | 0.5075 / 0.5075 |
| Weighted B | 2.585 (+0.07) | 2.585 (+0.07) | 22.734 (-1.07) | 16.374 (-0.92) | 0.4556 / 0.4556 |
| Pooled AB | 2.666 (+0.17) | 2.666 (+0.17) | 22.613 (-1.18) | 16.257 (-0.97) | 0.4630 / 0.4630 |
| Local K | 2.602 (+0.04) | 2.602 (+0.04) | 22.807 (-1.08) | 16.405 (-0.91) | 0.4598 / 0.4598 |
| AB + C + jobs | 2.505 (+0.02) | 2.505 (+0.02) | 22.645 (-1.20) | 16.295 (-0.98) | 0.4583 / 0.4583 |
| K + C + jobs | 2.500 (+0.01) | 2.500 (+0.01) | 22.786 (-1.05) | 16.415 (-0.90) | 0.4577 / 0.4577 |

K + C + jobs clears the one-percent loss tolerances on both registered
populations. The time-free QB job fits still give start-share and opener
log losses 0.338 and 0.255 versus 0.368 and 0.308. A and B on their own
retain the old job signal. The direct start-share and opener inputs are
unchanged by NFL or prior smoothing. The RB games MAE rose 1.44% and late
weeks rose 1.14% in both formats with the full method. These slices go
against the overall result. Per-position gates would stop promotion.

## What was worth buying?

Lifetime dollars gained per close call, with paired 95% ranges by origin
season. Positive means lower regret. Use the same dated board, peers within
max($37, 25% of the incumbent quote), payout vintages, 8% discount and
common 2025 closing model residual as the [previous comparison](../RESULTS.md).
The next full season has weight one. Hold the earlier-only dollar rate,
low-value calibration, prior legs and years 6–10 extension policy fixed
within each replay. Reprice both sides when eligible. Average peers within
player, then players within cut, cuts within origin and the five origins
equally. Resample 5,000 times with seed 312. Many pairs share the same
players and seasons. The [full results](decisions.csv) include paired
class and player ranges and each origin's sign.

The original QB cohort uses the exact original quotes. The control with
only the prior job fix reproduces +$1.815 / +$0.219 on 886,497 / 1,023,920
directed pairs. The all-position extension uses archived board prices plus
the paired change in reconstructed dollars, floored at zero. Older non-QB
quotes can differ from the reconstruction because their weekly calibration
and priors were archived separately. Use the dated book only for available
prior legs. Hold 141 unmatched peer observations per league at their original
price, excluding them as focal players. See the independent reconstructed
book and fixed-peer sensitivities. A Week 14 pick's eventual draftee enters
settlement only. W1–15 in 2020 and W1–16 in 2021–24 have comparable open boards.

### All positions

| Price | SF | 1QB |
|---|---|---|
| Rookie path C | -0.038 [-0.10, +0.02] | +0.018 [-0.04, +0.08] |
| Pooled A | -1.603 [-3.24, -0.11] | -0.622 [-2.51, +0.93] |
| Weighted B | +0.774 [+0.52, +1.02] | +0.538 [+0.36, +0.81] |
| Pooled AB | -1.110 [-2.56, +0.11] | -0.387 [-1.78, +0.86] |
| Local K | +0.609 [+0.35, +0.86] | +0.439 [+0.15, +0.90] |
| AB + C | -1.103 [-2.56, +0.16] | -0.399 [-1.79, +0.86] |
| K + C | +0.576 [+0.30, +0.88] | +0.447 [+0.13, +0.92] |
| AB + C + jobs | -0.982 [-2.56, +0.45] | -0.353 [-1.91, +0.98] |
| K + C + jobs | +0.667 [+0.19, +1.09] | +0.446 [+0.19, +0.85] |

### Original young QBs

| Price | SF | 1QB |
|---|---|---|
| Rookie path C | -0.262 [-0.57, +0.08] | -0.129 [-0.26, +0.00] |
| Pooled A | -0.012 [-4.39, +3.78] | -1.109 [-4.49, +1.09] |
| Weighted B | +1.921 [-1.03, +4.88] | +1.231 [-1.14, +3.60] |
| Pooled AB | +1.190 [-3.76, +7.43] | +0.367 [-3.38, +3.87] |
| Local K | +1.373 [-2.23, +4.98] | +1.299 [-1.69, +4.19] |
| AB + C | +0.999 [-3.75, +6.90] | +0.368 [-3.32, +3.74] |
| K + C | +1.072 [-2.33, +4.47] | +1.151 [-1.72, +3.97] |
| AB + C + jobs | +1.135 [-5.36, +8.44] | +0.087 [-4.43, +4.34] |
| K + C + jobs | +1.729 [-3.38, +6.99] | +0.686 [-2.46, +4.07] |


The combined local method lowered regret $37.57 → $36.90 SF and $31.88 →
$31.43 in 1QB on 16,888,095 / 18,442,126 directed comparisons. The draft
class ranges were +$0.14 to +$1.08 / +$0.01 to +$0.78 and player ranges
+$0.09 to +$1.23 / −$0.07 to +$0.95. Gains were +$1.99 / +$1.85 W1 and
+$1.24 / +$0.62 W4. Moving the focal asset alone gave +$0.26 / +$0.19.
Rebuilding even the incumbent peer set from the paired reconstruction
gave +$0.79 / +$0.52. W14 including picks gave +$0.14 / +$0.52.
Total settlement RMSE fell $173.50 → $172.46 / $157.22 → $156.41.

**The residual matters.** Earned-only gains are +$0.026 / −$0.110 on
the broad set and −$0.13 / −$0.48 on young QBs. The common residual is our
own estimate. The lifetime gate passes, but earned money alone provides
little evidence for this method. The all-position SF result went negative
in 2022. Do not present five reused seasons as independent confirmation.

**TE risk.** The [price bands](tiers.csv) show +$3.54 / +$2.26 per decision
over $100 overall, but −$4.95 / −$3.97 on TEs in that band. All TE decisions
lost $0.83 / $0.48, with season ranges [−$1.36, −$0.30] / [−$1.10, +$0.13].
George Kittle contributes −$0.44 / −$0.45 to that mean as the focal player.
For example, W4 2021 SF the paired change took him from $211 to $181,
below Teddy Bridgewater at $199. Kittle subsequently settled at $1,220,
Bridgewater at about −$3 in marginal replay dollars. One exceptional
career repeats across the cuts. McBride and Kelce also hurt SF. This
starts with B (−$0.61 / −$0.41 for TE) and C by itself is near flat.
Check whether short-history training mass pulls down proven TEs coming
off interrupted years before changing the production price. No TE-specific
tuning on these same decisions.

## Does real news still count?

First-overall rookie template with Mendoza's other W14 information held fixed.
These are separate role scenarios, in dollars. Read each line as zero starts,
one, two, three, benched, medically out, return. No start adds fantasy points
in this test. The medical exception restores the ordinary NFL forecast. It
does not estimate the severity of an injury. [Exact amounts and expected
games](news.csv) distinguish small changes hidden by rounding.

| Price | SF | 1QB |
|---|---|---|
| Incumbent | 149 → 149 → 145 → 150 → 145 → 112 → 163 | 83 → 82 → 80 → 83 → 80 → 63 → 90 |
| Rookie path C | 149 → 149 → 145 → 150 → 145 → 112 → 163 | 83 → 82 → 80 → 83 → 80 → 63 → 90 |
| Pooled A | 173 → 172 → 168 → 174 → 168 → 134 → 190 | 101 → 100 → 98 → 101 → 98 → 79 → 110 |
| Weighted B | 152 → 152 → 148 → 153 → 148 → 121 → 167 | 86 → 86 → 84 → 87 → 84 → 69 → 94 |
| Pooled AB | 191 → 190 → 185 → 192 → 185 → 171 → 209 | 116 → 115 → 112 → 116 → 112 → 104 → 126 |
| Local K | 163 → 162 → 158 → 164 → 158 → 136 → 179 | 94 → 93 → 91 → 94 → 91 → 79 → 102 |
| AB + C + jobs | 212 → 225 → 232 → 238 → 221 → 171 → 231 | 127 → 134 → 138 → 141 → 132 → 104 → 138 |
| K + C + jobs | 180 → 192 → 198 → 202 → 188 → 136 → 197 | 103 → 109 → 112 → 114 → 106 → 79 → 111 |


Any version that retains the legacy role gate still prices a first start
slightly below zero starts. The unrounded SF comparison is $149.40 → $148.62
for the incumbent and $152.31 → $151.51 for B. Both versions
with continuous jobs react in the intended direction.

## Football check

First two numbers in each cell are the old prices at consecutive
clocks. Bold is the combined local method at **both clocks**, in dollars.
The second table lists the ten largest current changes across either format
at W14, ranked by the larger absolute change. The [per-method lists](movers.csv)
also show each league independently.

| Same facts | SF | 1QB |
|---|---|---|
| Brock Bowers | 851 → 817 → **813** | 606 → 589 → **579** |
| Gardner Minshew | 260 → 138 → **103** | 159 → 87 → **67** |
| Le'Veon Bell | 643 → 365 → **430** | 667 → 375 → **440** |
| Patrick Mahomes | 1323 → 1107 → **1107** | 928 → 701 → **711** |
| Puka Nacua | 362 → 515 → **506** | 357 → 523 → **505** |

| Player | SF | 1QB |
|---|---|---|
| Fernando Mendoza | 156 → 199 | 86 → 113 |
| Makai Lemon | 174 → 213 | 135 → 169 |
| Jeremiyah Love | 736 → 770 | 759 → 794 |
| KC Concepcion | 378 → 413 | 336 → 371 |
| Brock Bowers | 807 → 842 | 577 → 599 |
| Puka Nacua | 766 → 798 | 774 → 801 |
| Omar Cooper Jr. | 161 → 192 | 127 → 155 |
| Ashton Jeanty | 891 → 922 | 920 → 950 |
| Carnell Tate | 667 → 697 | 635 → 662 |
| Tyler Shough | 206 → 235 | 127 → 147 |


* **Bell and Mahomes.** Bell had six prior games and no opening line on
  both sides. The file covered 32 teams and omitted Bell, which counted
  as one absence. Mahomes had four current appearances. No scout learned
  anything from other historical rookies reaching their fourth game.
  A manager could still reasonably sell on *new* unavailability.
* **Missed games need context.** In a separate forced DNP with no change
  in output, depth or medical report, Bell's pre-opener 1QB price goes
  from $563 to $440, SF from $549 to $430. A known absence can be predictable.
  The method can't tell whether a missed game was already priced in. The
  worst simulated W1 drop is about $131 for a Barkley 2020 template in
  either league. This was a simulation. The
  [stress](dnp.csv) is evidence against treating all apparent news as a
  surprise. Keep monitoring large total moves even after the clock check.
* **Nacua and Bowers.** A breakout can legitimately change an estimate.
  The same targets a second time should not. Likewise a returning TE's
  snaps should not disappear over the summer. Bowers rises $35 SF today
  despite only nine statistical games. Given the TE results, review his
  actual availability before considering a trade.
* **Minshew, Mendoza and Shough.** A lower Minshew level reflects evidence
  of a fragile role. It does not need a W14 reset. Mendoza's five games
  over 13 team slates give much less evidence than Shough's 11. Both
  reprice upward, but only concrete job news should change lineup plans.
* **Rookies and backs.** Lemon and Concepcion logged 13 lines. Cooper
  logged five and Love six. A higher estimate for the latter two is
  particularly sensitive to deployment. Tate's 11 and Jeanty's 13 offer
  stronger NFL evidence. Do not call these changes market bargains. Managers
  already pay for upside and pedigree, and the altered fit supplies no
  new scouting information. For Colin, wait for actual usage or a job
  change before acting on a sudden change around the opener or game four.
