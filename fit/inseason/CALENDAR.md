# Does the calendar reprice the same player?

December 21, 2026 · draft #54 · incumbent prices only

**Yes. Smooth the weekly NFL fits first, especially the opening week and the
four-game training cutoff.** In 2015–25, weeks 1–4 account for 2,058 of
2,999 breaches (69%). Next smooth the rookie path where large gaps between
the prospect and NFL estimates get multiplied by a weekly time step, retire
the provisional W14 QB switch once the [job challenger](FOLLOWUP.md) clears
release checks, and avoid switching off TE snap evidence every preseason.
Retest news responsiveness and decision dollars before changing any price.
A hard limit on the total move would hide legitimate benchings and injuries.

## What changed with no new information?

For each pair below, use the **same observations through the later week**
with both clocks. The default [limit](GUARD.md) is the greater of $25 and
10% of the quote at the earlier clock. Dollars are discounted at 8%.
The table shows the largest absolute move / 95th percentile / largest
absolute percentage on quotes starting above $100. Maxima need not be the
same player's. Component rows are diagnostics, not independent charges.
The weekly gate applies to the complete clock move on each individual asset.

| 2015–25 mechanism | Super Dynasty ($ / $ / %) | Die Nasty ($ / $ / %) | Maximum-dollar example |
|---|---:|---:|---|
| All 122,760 player-steps per league | 277.80 / 19.72 / 74.3 | 291.53 / 17.18 / 73.4 | Le’Veon Bell 2016 W1 |
| W0 → W1 total | 277.80 / 42.93 / 72.2 | 291.53 / 32.87 / 73.4 | Bell |
| W3 → W4 total | 215.63 / 27.65 / 45.2 | 226.66 / 23.85 / 47.5 | Patrick Mahomes 2021 |
| NFL refit, recency and exposure | 278.39 / 18.31 / 72.2 | 292.14 / 15.91 / 73.4 | Bell |
| Rookie blend W1 | 99.97 / 39.18 / 18.6 | 107.92 / 32.85 / 20.7 | Todd Gurley 2015 |
| Rookie blend W4 | 120.70 / 35.21 / 31.1 | 124.88 / 31.42 / 31.4 | Puka Nacua 2023 |
| Rookie blend W8 | 86.48 / 26.92 / 41.9 | 85.86 / 24.43 / 34.2 | Nacua |
| Rookie blend W14 | 0 / 0 / 0 | 0 / 0 / 0 | Already at full progression in W8 |
| Blend after rookie season | 10.98 / 0.84 / 2.6 | 12.19 / 0.80 / 2.6 | Gurley 2016 W2 |
| TE snap switch and ramp | 54.99 / 2.16 / 25.9 | 41.42 / 1.62 / 25.5 | Brock Bowers 2025 W1 |
| Young QB W14 intervention | 116.12 / 63.99 / 63.3 | 65.95 / 31.59 / 43.1 | Gardner Minshew 2020 |
| W16 → fantasy close W17 | 17.69 / 3.01 / 6.5 | 18.54 / 1.69 / 6.3 | Christian McCaffrey 2021 |
| W17 → W18, effective week stays 17 | 0 / 0 / 0 | 0 / 0 / 0 | No second close |
| Rights, board and slot odds fixed | 0 / 0 / 0 | 0 / 0 / 0 | All 180 rights per format |

[Full results](clock_guard.csv) separate formats, today's inputs, each
half-slate transition and individual channels. First change the NFL clock
(training truncation, availability denominator, prior-season decay, small
season correction, tail and any ongoing role fit). Then enable the W14 QB
rule, move the prior weight, then advance the TE evidence ramp. Each leg
prices the same observation set. The endpoints telescope. Attribution of
interactions depends on this order. Percentage denominators are local to
the step. Only 1,644 SF and 1,355 1QB player-steps fail overall. None went
from $500 or more to below $150. Bryce Young 2024 W14 was the largest
relative SF move. The largest percentage fall in both was a stale player
record, Calvin Johnson in 2016. Historical templates include exits.

**Stress versus a plausible clock.** The second sweep pins W14 information
across all clocks. Kupp 2021 W1 jumps $654 SF / $630 1QB, and Kenneth Walker
2026 jumps $347 / $355. A preseason fit has never seen 14 current-season
games. Those are extrapolations. W0 is a simulated preseason cut. The
live scheduler requires a half-complete first slate. W1 changes can still
matter if the preseason quote starts using this path. Stepping from 7 to 8
finals of 16 changes the clock once. New Sunday performances entering at
that time belong to news. W17 uses full-season decay. Week 18 never advances
the incumbent NFL clock. Historical NFL totals stop at W16 through 2020.

### Why the same evidence can be worth much less

[Refit isolation](refit_check.csv) first changes exposure and recency with
coefficients frozen, then refits with only the previous training membership,
then admits newly eligible history. Each refit includes the low-season
calibration. Examples use dollars rounded after the calculation.

* Bell, 2016 W1, 1QB. No opener stat line and six previous games at both
  clocks. $667 → $602 from weighting, then $374 from the refit, then
  about $375 with the remaining changes. A manager may reasonably worry
  about a missing starter, but the information never changed here.
* Mahomes, 2021 W4, 1QB. $928 → $921 → $833 → $701. Newly eligible
  training rows alone cut $132. His own eligibility never changed.
  SF went $1,323 → $1,319 → $1,224 → $1,107. This is a training cliff
  independent of the separate KTC display filter.
* Nacua, 2023 W4, 1QB. $357 → $357 → $345 → $398, then $523 as the
  blend advances. The breakout is real evidence at both clocks. The extra
  $125 cannot be described as a new breakout. Bowers' returning TE
  adjustment is disabled at W0 and switches on at W1 despite the same snaps.
* On 2026 inputs, Trey McBride SF W1 goes $1,078 → $875, Brock Bowers 1QB
  $438 → $303. W4 costs Walker $97 / $105. Jordyn Tyson's largest isolated
  rookie change is $65 / $61. Nix gains $57 / $30 from the QB rule alone.
  No buy or sell signal follows from any of these moves.

## What the weekly gate would have stopped

**Current-method replay**, with the current board and player metadata.
Across 9,510 steps per format through W14, SF has 119 breaches and 1QB
has 87. The 95th percentiles are $19.81 / $16.43. Josh Jacobs has the
largest percentage moves above $100 at 56.6% / 56.1%. Freezing the inputs
and varying only the clock is the point. No 2026 forecast was scored.

| Entering week | Priced / matched players per league | SF blocked | 1QB blocked |
|---|---:|---|---|
| 12 | 699 / 695 | 6 · Lemon, Boston, Williams, Bernard, Cooper, Concepcion | 6 · Burden, Lemon, Boston, Williams, Cooper, Concepcion |
| 13 | 704 / 699 | 1 · Makai Lemon | 1 · Lemon |
| 14 | 709 / 704 | 6 · Nix, Daniels, Caleb Williams, Ward, Lemon, Mendoza | 1 · Lemon |

For Nix SF, $263.75 → $282.13 from information, then $330.43 from the
clock. The $48.30 clock increase includes the $57.20 QB switch and the
offsetting refit and blend. For Lemon 1QB, $141.79 → $164.84 → $134.76.
His small net decline hides a $30.08 calendar loss. Bowers' SF W13 fall of
$47.36 passes because he started at $906.14. No pick breach at fixed odds.
A single uncovered breach stops both formats before publication.

**Actual published history** is much less complete. At revisions 610a09a,
13e63ec and ffe064b we can compare rounded discounted player legs pairwise
by unique name and position. W12→13 matched 302 SF / 279 1QB. The largest
changes were Carnell Tate +$171 and Antonio Williams −$169. W13→14 matched
297 / 282. Jeremiyah Love moved +$501 / +$519. Those are totals across
different releases. They lack as-of input bundles and old-method runs on
the next cut, so an exact attribution of those originals is unavailable.
Do not label the Love increase a clock effect.

## Thresholds outside the dollar calculation

[Every boundary](thresholds.csv) has **$0 max, $0 p95 and 0% directly**
on discounted player prices and fixed-odds picks. They can still affect
lineup advice or the comparison a manager sees. These stresses use
2015–26 position and tier templates, with the prior season's average
points per statistical game as a pool reference. Apply the same synthetic
condition to everyone in the test. The examples identify a template,
not an assertion about that player's actual health or Sleeper forecast.

* W2 with no statistical games cuts up to 4.31 points per game (p95 2.93,
  Josh Allen 2020 template). At a fixed normalized Sleeper projection 25%
  above model, first-bank weights move Patrick Mahomes' 2019 template
  2.38 next game / 0.98 later (p95 1.18 / 0.49). This isolates the weights.
* Age 25.5 / 29.5 changes healthy preseason no-game risk by up to 1.56 /
  2.75 percentage points. Next-season fallback jumps 15.08 / 16.40,
  and 29.99 at 32.5. The NFL pick 10/11 RB bin costs up to 3.43 points
  per game. At 150/151 the TE no-game risk jumps 31.36 points. No extra
  move at 299/300. These step tables feed MaxPF. Redux uses September
  age and continuous log capital for its own fits.
* Holding the board still, dropping the nine exactly-four-game veterans
  from the KTC curve moves the indicated market comparison up to 19 SF /
  39 1QB KTC units (Tank Bigsby / Kyle Williams). Crossing early/mid first
  moves KTC's label price 1,019 / 930. The 94 unlinked players under four
  games have **no quote**. Draft-linked players retain a quote. The W14 RB
  evidence freeze affects a warning only. Extending it through the fantasy
  season changes 6 / 2 late-back warnings in 318 historical examples.
* The pick pricer takes a curve and a slot distribution, with no week
  argument. Exercised every current right and 2020–25 reconstructed slot
  curves on fixed rights. Earlier dated ownership and slot probabilities
  were unavailable. Revised odds from MaxPF count as new inputs to Redux.
  No claim that recalculating upstream simulations at a different clock
  would leave those odds unchanged.

## Reproduce

Set RAW to the pinned NFL cache, LATEST to the matched MaxPF snapshot,
PROSPECTS and PROSPECT_ROOT to the corresponding prospect checkout, and
SWEEP to a fresh private scratch directory. Optionally set CLOCK_PICKS to
the trade study slot cache. Keep the panels and coefficient caches out
of Git. Use a full clone for the three historical Git snapshots.

```sh
python -m fit.inseason.calendar_fit
python -m fit.inseason.prepare_clock
python -m fit.inseason.all_clock
python -m fit.inseason.all_clock --adjacent
python -m fit.inseason.guard_report
python -m fit.inseason.thresholds
python -m fit.inseason.refit_check
REDUX_CALENDAR=1 python -m pytest -rx tests/test_calendar_guard.py
```

Annual NFL and QB fits use earlier seasons. Apply today's conversion,
calibration, priors and tail to historical templates on both sides.
This is a sensitivity exercise, never held-out accuracy. Three unlinked
historical draft slots lacked a unique NFL match. Frank Gore's near-zero
1QB margin in a W3 stress fell below the tail grid. The diagnostic clips
its initial tail state to the grid floor. Live arithmetic is unchanged.
The independent weekly refits agree within $0.0000001 on all W12–14
endpoints. Eight strict expected failures cover the overall limit and seven
overlapping incumbent diagnostics. The gate itself has no expected-failure exceptions.
