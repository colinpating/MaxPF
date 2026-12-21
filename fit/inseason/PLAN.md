# Weekly QB job study · design before fitting

Keep the deployed method, medical protections and January tests intact. New
forecasts are a sidecar. Existing cohorts have been examined in earlier QB
work. Treat it as development evidence, never independent new confirmation.

* Join by league-independent NFL ID. After the draft before Week 1 (W0)
  and after each regular slate through W18, pool across cuts and horizons.
  No week indicator or cutoff in job prediction. Use only observations
  available by the cut. Older weekly files have no release clock. Use
  completed-slate proxies, explicit timestamps where present, test delayed
  rows and corrupted suffixes, and flag the lack of original vintages.
  No bye as a loss. Today's evidence is for current examples only.
* Fit four ridge logits for future share of team games started, Week 1
  start, any fantasy statistical game and additional games given participation.
  Separate horizons with shared features and interactions. Fractional targets
  use Bernoulli cross entropy. Include draft, age, history, job tenure,
  weighted starts, opportunity, depth, relief, usage and medical evidence.
  Compare opportunity alone with richer evidence. Sweep ridge 2/12/64 and
  trust 25/50/75/100%, also smooth shrinkage with evidence. Compare an
  elapsed-only bridge from baseline to starter forecast. Medical cases
  always retain original NFL exposure. Extend beyond NFL years 1–3 as
  a separate diagnostic, never select on that result.
* Refit to outcomes strictly earlier than each origin. Use older history
  for training only. Inner validations start at 2015. Pick the ridge and
  evidence family by mean of the three log losses plus normalized games
  MAE. Pick exposure trust by games MAE / 17 plus annual PAR RMSE / 100
  averaged over formats. Only completed inner validation labels, no tuning
  on dollars. Outer expanding tests 2020–24 with annual outcomes to 2025,
  horizons 1–5 as complete. 2025 closes the sample. No 2026 evaluation.
  Weight repeated forecasts of one player-outcome inversely. Report bias
  as forecast minus actual. Where the incumbent lacks an opener or start
  share use an explicitly labeled earlier-only games calibration. Show
  reliability and results by opportunity, early/middle/late and medical.
* Matched broad decision book at dated available cuts. Hold peer prices,
  prior, discount, same-policy hybrid and close sets fixed. Compare QBs
  with players within max($37, 25% of incumbent) and report a Week 14
  sensitivity including picks. Average within QB, cut and base before
  resampling whole origins and draft classes. Score half change in decision
  sign times realized payout difference through 2025 plus the same 2025
  closing forecast of remaining value, 8% annual discount. Also report
  earned-only. Control for historical reconstructions using revised data.
* Advance only if both leagues have nonnegative decision change, no wholly
  adverse season/class range, no more than 1% relative deterioration in
  annual PAR RMSE, games MAE and probability losses, and calendar-only
  job jumps shrink while added starts and benchings move quotes promptly.
  Inconclusive, anomalous or incomplete parity means keep in shadow.
  Audit uses the exact five projections at all cuts. Retain safety holds.
  Isolate the job switch and also show unrelated calendar movement from
  other components. Inspect individual hardest cases before any release.

## Subsequent checks after seeing the first results

The first fit selected role2 at full trust throughout. Two issues surfaced.

1. Schedule credits include quarterbacks with no snaps and no box score.
   Preserve the incumbent as issued. For the alternate fit and audit, only
   substitute a QB who took all recorded positive QB snaps and logged at least
   one dropback when the listed QB has neither a stat line nor a snap.
   Keep unresolved splits explicit. This corrects 40 events in 2022–25.
2. An otherwise ordinary start could reduce the first overall rookie's
   predicted future games. Try a separate smooth shape-constrained fit,
   regularizing the extrapolation at pick 1 and constraining the marginal
   effect of stronger starting evidence at each horizon. Force no calendar
   effect. Keep the same training dates, inner selection, trust choices,
   settlement and decision gates. Preserve the previous result. Do not
   choose a replacement using these same outcomes.

Both are post-hoc sensitivities. Repeat on new vintages before promotion.
