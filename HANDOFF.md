# MaxPF handoff

[December 18 research archive](fit/dec18.md) includes the earlier scoring studies. The published 1.00 TE rules supersede those proposals. No live changes here.

Start with [PROJECT_STATUS.md](PROJECT_STATUS.md) for open research, release order and the next test. The entries below preserve engine checks.

## Season rollover · ready for review · December 18, 2026

Local `codex/season-rollover` includes master through #31 (`74e46f5`). [Rules, reproduction and results](fit/ktc/ROLLOVER.md). Keep the live outputs. On January 6 use the **December 17 sealed forecasts** in their original scoring chat, before the low-value adjustment. Never reconstruct them from `current/`. Go live only after that score and Colin’s explicit yes.

The final NFL week admits the completed fantasy season to training. January 10 is the scheduled final day, so January 13 is the first possible Wednesday refit. Keep pricing 2027–31 until eight Week 1 games are final in 2027. Check both leagues, dates, drafts, prospect classes and the summary before publishing. The scheduled task still stops January 20. Confirm restart timing separately. Automatic discovery follows the completed Sleeper league until Week 1, so check roster provenance before using it for offseason decisions.

All 12 outputs matched master for the actual Week 14 and simulated Weeks 15–17. In both leagues the completion fixture added only 2026 labels to the veteran panel. The opener switched years, discounts, drafts, classes and tank joins. The previous 13-file test included the obsolete KTC TE+ table. See the rerun linked above. No future live data or external scorer was available.

Land MaxPF before the companion hub tank label (`codex/season-rollover`, `6515b50`). The current Redux HTML matches the hub. Copy the verified new build when published and use `tools/refresh_tank_values.py` only on a matching snapshot. A missing tank simulation needs a new MaxPF run with aligned draft prices. Keep all fixtures outside git.

## Super Dynasty scoring · December 18, 2026

Merged with prospect #12 and hub #19. [Numbers and rollover resolution](fit/ktc/SF_100.md). Keep the same TE scoring in the archived replays used for the active model and in the prospect handoff. The higher TE field now means 1.00 per catch. Use the standard KTC list. The SF weekly working snapshot is distinct from the original locked forecasts. No grading change. The December 16 simulation retains its timestamp and results, with updated Redux prices on the hub.

## QB calibration · December 18, 2026

[Paired results](fit/lifetime/qb-results.md) on local `codex/qb-longrun`. Keep five-season pricing. The earlier rolling QB improvement does not transfer to the long-run test. No release work pending.

## Long-run adjustment · December 18, 2026

[Matched study](fit/lifetime/longrun.md) on local `codex/longrun-adjust`. Keep five seasons everywhere. Years six through ten add relatively little to RBs, but boosting SF QBs overcorrected the gap. Pooled error tied and the calendar check hurt SF. Revisit with another complete ten-year window. No release, board or scoring changes.
## Longer histories · December 18, 2026

Local `codex/best-k-of-n`. [Tests and reproduction](fit/bestk/README.md). Keep live. The strongest early rule ignored current scoring after one to ten games. It ties overall, with worse receiver results and a fragile improvement for star backs. No release work pending.

## Horizon review · December 18, 2026

Local `codex/horizon-scale` builds on the earlier calibration work. [Scaled ten-year comparison](fit/lifetime/horizon.md) supersedes the raw horizon comparison. Keep five annual prices. The original short-horizon win drew on lower prices. Earlier-cohort scaling reverses it, while using only very old completed labels at each forecast gives a relative short-horizon win but badly inflated values. Retest with the 2016 base after 2026 and the matching next rookie class. No live or scoring changes.

## Five seasons and lifetime · December 18, 2026

Local `codex/base-calibration` includes the earlier [lifetime evaluation](fit/lifetime/README.md) and merged annual pricing through 2409f32. [Calibration and window checks](fit/lifetime/calibration.md) favor keeping the current five-year forecast. Check the QB cut independently before drawing a position-specific conclusion. Revisit ten seasons with another complete class. No changes to the page, board or January 6 scoring. The rollover draft has its own local branch.

## Prospect pricing · December 18, 2026

[Joint annual PAR study](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) merged in #28, alongside prospect #9 and hub #18. Keep the five-season prices and annual handoff. The historical SF draft loss depended on a few selections.

## Role retention · December 18, 2026

Merged research branch `codex/role-retention` from `023c1a0`. [Results and reproduction](fit/retention/README.md) cover August information, both expert samples and two eras for xFP and role forecasts. No release changes. 63 tests and standalone lineup passed. Preserve the December 17 lock and January 6 scoring. Next compare completed-season results alone with roster updates from genuinely dated snapshots. Save team, injury, suspension and starter information as observed at the cutoff. Evaluate the December RB signal separately. Keep all source snapshots outside git. The expert archives supply no projected games.

## Opportunity components · December 18, 2026

Merged research branch `codex/opportunity-components` from `366438d`. [Research only](fit/opportunity/README.md). Keep the current model, December 17 lock and January 6 scoring. The early-selection grid was repeated after correcting TE premium. 57 tests plus standalone lineup passed. The 648-row lineup replay needs its original rows and scoring code. Raw season PAR is a proxy. See the role follow-up above for RB carry share. The external comparisons have months of extra information. Keep their source tables out of git.
## Remaining accuracy · December 18, 2026

Merged research branch `codex/gains-level` from `366438d`. The [replay at b064ce6](fit/gains/README.md) and published-weight sensitivity support keeping scoring unchanged. 51 checks and standalone lineup passed. The original regression rows for the reported Week 14 gap were unavailable. Use paired residuals if later available. Preserve the separate December 17 lock and January 6 scoring. No engine, page or export update. The private companion study records pick exposure.

## Rookie simulator · Dec 13, 2026

- [MaxPF #13](https://github.com/colinpating/MaxPF/pull/13), branch `codex/rookie-draft-consistency`, tested engine `0f27ebf`. One draft rule feeds the pick report and next-season rosters. Conditional trade-back odds and separate rookie bye draws are included.
- Four new tests passed. The 39 existing test functions passed by direct invocation with offline test helpers because pytest was unavailable. The 2027 board check covered 56,000 manager picks. Mock seasons with and without rookies completed for both formats. No live league projection was regenerated.
- Merged Dec 14, 2026, followed by [hub #11](https://github.com/colinpating/vibe-projects-hub/pull/11). The Dec 14 hub snapshot contains conditional trade-back data in both leagues. The trade-back estimate assumes intervening choices follow consensus. It does not price an offer.

## Return from injury · Dec 14, 2026

- **Task** · Refresh the playoff scenarios and MaxPF after week 14's Sunday games. Branch `claude/project-thread-spfqja` (from `c285eb3`). Week 14, the last regular-season week, had every game final but Monday's PIT at JAX.
- **Finding** · Super Dynasty's 6th seed comes down to points for between two 6-8 teams, and turns on Brenton Strange (JAX TE, missed week 13, untagged) scoring more than 4.90 Monday. Master gave him a 69% chance to play (`model.back_game`, tier-0 TE back from one miss), so that team 47%.
- **Change** · `fit/fit_return.py`, `model.back_role`, `params['return_role']`: an untagged player back from a miss plays the next game at the rate of the role Sleeper's projection gives him (over 4.5 half-PPR: 97.5%; QB 20+ throws: 99%); no projection keeps the table. Held out 2020-2025: Brier 0.172 → 0.130, 6 of 6 seasons (fit/README.md). That team 47% → 67%. `fit_params.py` now writes `fit/cleared_rows.csv.gz` (committed from a truncated run of the same code, which reproduces `return_play` exactly) and keeps `return_role` on a refit.
- **Checks** · 43 tests pass. League replay (checkpoints 4-13, 2,000 sims, seed 1, vs `c285eb3`): kept-roster bias −22.9 → −19.2 (wk 4), −14.7 → −11.6 (wk 6), +7.0 → +8.4 (wk 9), +0.3 → +0.9 (wk 11); odds scores unchanged. Not run: engine backtests (`backtest_pair.py`).
- **Merged** · [MaxPF #15](https://github.com/colinpating/MaxPF/pull/15) and [hub #12](https://github.com/colinpating/vibe-projects-hub/pull/12) landed Dec 14. Check the next published snapshot for Week 14 final scores.
- **Next** · Band 0 (no projection) would help too on final projections; test it with projections saved at Tuesday run time before using it.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.

## Consistency review · December 18, 2026

- Local `codex/consistency-method` at base `365b7af`. [Next-season scoring check](fit/README.md#december-18-next-season-aging-check) supports retaining the blend. No change to weekly scores, availability, picks or odds. The #16 historical comparison predates the veteran update. Keep the #21 points trial separate.
- Both 620-player refits reproduced all five annual columns. Rebuilt HTML matches hub blob `1129c6d`. 48 tests, standalone lineup and both Node trade checks passed.
- Land the source first. Hub `codex/consistency-maxpf` uses [the tank refresh](tools/refresh_tank_values.py) only for the same December 16 rosters. If another simulation lands, check its Redux date and regenerate from matching inputs instead of overwriting the newer run.

## KTC Redux · December 16, 2026 (superseded snapshot)

- [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) separates the annual lineup index, discounted trade points and pre-trade championship odds. The optional [five-season simulator](https://github.com/colinpating/MaxPF/pull/16) remains experimental.
- The [KTC Redux page](https://colinpating.github.io/vibe-projects-hub/ktc-redux/) pairs December 9 roster and market values with the [December 16 MaxPF simulation](https://github.com/colinpating/vibe-projects-hub/blob/e9b7d493689191beab000b34fb7b4b98a6086622/maxpf/data/latest.json). The source and [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13) share HTML blob `953fde2`. Both formats passed at 390 and 1280 pixels and passed the Node trade checks. Rebuild from the latest inputs on the next refresh.

## One aging method in KTC Redux · December 17, 2026

- Merged in [#22](https://github.com/colinpating/MaxPF/pull/22). `fit/ktc/one_method.py` replaces the veterans' projections. Evidence, caveats and how to go back: [fit/ktc/README.md](fit/ktc/README.md), "One aging method for every position".
- Checks · `refresh.sh` ran end to end on week 14 data. 620 players projected, picks and prospect-model rookies unchanged, Node trade checks passed in both leagues, page checked at 390 and 1280 pixels. A clean download of 2008-09 worked. Engine tests not run (no engine change).
- Also Dec 17 · a discount on low-value seasons (`discounts` in `one_method.py`), mostly cheap receivers. The locked forecasts predate it, so score them without it.
- Next · Score the Dec 17 locked forecasts after week 17 against the old projections and a plain regression. The private full-points trial (#21) still builds on the old projections.

## Where KTC Redux's aging work stands · December 17, 2026

- **Live** · `fit/ktc/one_method.py`: one aging method, fitted separately to each position, plus the discount on low-value seasons ([#22](https://github.com/colinpating/MaxPF/pull/22), [#23](https://github.com/colinpating/MaxPF/pull/23)). The Wednesday refresh runs it. Nothing below is live.
- **Older QBs, closed** · They ran under their forecasts in base years 2016-24, mostly in years 3-5 (90% of forecast a year out, 46% five out, Super Dynasty). An age cut on QBs alone lowered that error, but on base years 2007-15 older QBs beat their forecasts (147% against 78% with equal training length). A few careers drive both. Don't add an age cut.
- **Left out, could be revisited** · Scaling past QB seasons to a common scoring level, 75% blended: QBs 28+ 2.531 → 2.287 and 1.020 → 0.887 on 2021-24, under-28s slightly worse, all QBs worse in 2023 and 2024, best of 93 versions. Judged too small to add. ChatGPT would add it.
- **Expert rankings** · A 25% mix of December dynasty rankings (DynastyProcess archive, 2020-24) lowered error about 1-2%. The owner declined it: the page should stay independent of the market.
- **Known soft spots** · Cheap receivers still run somewhat high. Former star backs in a down year can be too low (six players, so a caution and not a rule). Good receivers 28+ came in about 15-20% under in 2021-24.
- **Best two of three · December 18** · [Week 14 replay](fit/best2/README.md) on local `codex/best2of3`. Among 101 recipes the 2009–14 winner substituted two ten-game season PAR totals for the recent level. It lost in both confirmation eras. The added peak gap tied. Removing McCaffrey and Barkley erased nearly all the small-sample gain for former star RBs with 1–4 games. Revisit with more independent injury returns. Leave Redux and MaxPF scoring as they are.
- **Next** · On January 6, score the forecasts locked December 17 (they predate the low-value discount) against the old projections and a plain regression. The scoring is scheduled in the chat that made the lock, which also holds the lock file.
- **How the owner likes to work** · ChatGPT runs the heavy tests and writes patches, Claude reviews, explains and publishes. Test each idea at its best version, and on years not used to pick it. Come back once both agree. Short, plain answers for a phone.
