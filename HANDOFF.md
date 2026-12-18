# MaxPF handoff

Start with [PROJECT_STATUS.md](PROJECT_STATUS.md) for open research, release order and the next test. The entries below preserve engine checks.

## Ten-year test · December 18, 2026

Local `codex/lifetime-value` from the annual PAR branch at `6d232f1`. [Full evidence and reproduction](fit/lifetime/README.md). Keep five years for both drafts and trades. The old classes expose an RB versus WR bias, but the extension fails on SF prospect pricing and veteran prices in both formats. Treat recent estimated endpoints separately. Next test first-five calibration and check the 2017 class after its tenth season. The experiment changes no published forecasts, boards, simulations, hub files or scoring. No release steps for this study.

Both 2015 replay overlaps matched, 53 checks and standalone lineup passed. A scratch #27 comparison matched at Week 14 and after the prior completed season. Preserve the December 17 lock and January 6 scoring. The earlier annual proposal remains separate.

## Prospect pricing · December 18, 2026

Local `codex/prospect-par`. [Joint annual PAR test](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft). Source exports first, engine second, hub last after approval. Rerun on fresh inputs before publishing. The saved Dec 16 simulation reflects the older board. The new ranking takes effect on the next simulation. Do not splice in new draft choices or relabel old odds. The planned release is separate from locked scoring.

Both consensus orders, import totals, 51 tests, lineup check, Node trades and local 390 and 1280 previews passed. A scratch Week 14 integration with rollover #27 reproduced pick prices, recent imports and roster JSON byte for byte. Resolve the template text using rollover's year placeholders. Retain its dynamic board paths, eligibility and fallback checks. Carry the annual handoff into all three scripts. The branch retains master's date logic until that integration.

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
- Both 620-player refits reproduced all five annual columns. Rebuilt HTML matches hub blob `49bf87d`. 48 tests, standalone lineup and both Node trade checks passed.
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
- **Next** · On January 6, score the forecasts locked December 17 (they predate the low-value discount) against the old projections and a plain regression. The scoring is scheduled in the chat that made the lock, which also holds the lock file.
- **How the owner likes to work** · ChatGPT runs the heavy tests and writes patches, Claude reviews, explains and publishes. Test each idea at its best version, and on years not used to pick it. Come back once both agree. Short, plain answers for a phone.
