# MaxPF handoff

Start with [PROJECT_STATUS.md](PROJECT_STATUS.md) for open research, release order and the next test. The entries below preserve engine checks.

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

## KTC Redux · December 16, 2026

- [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) separates the annual lineup index, discounted trade points and pre-trade championship odds. The optional [five-season simulator](https://github.com/colinpating/MaxPF/pull/16) remains experimental.
- The [KTC Redux page](https://colinpating.github.io/vibe-projects-hub/ktc-redux/) pairs December 9 roster and market values with the [December 16 MaxPF simulation](https://github.com/colinpating/vibe-projects-hub/blob/e9b7d493689191beab000b34fb7b4b98a6086622/maxpf/data/latest.json). The source and [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13) share HTML blob `953fde2`. Both formats passed at 390 and 1280 pixels and passed the Node trade checks. Rebuild from the latest inputs on the next refresh.

## One aging method in KTC Redux · December 17, 2026

- Merged in [#22](https://github.com/colinpating/MaxPF/pull/22). `fit/ktc/one_method.py` replaces the veterans' projections. Evidence, caveats and how to go back: [fit/ktc/README.md](fit/ktc/README.md), "One aging method for every position".
- Checks · `refresh.sh` ran end to end on week 14 data. 620 players projected, picks and prospect-model rookies unchanged, Node trade checks passed in both leagues, page checked at 390 and 1280 pixels. A clean download of 2008-09 worked. Engine tests not run (no engine change).
- Also Dec 17 · a discount on low-value seasons (`discounts` in `one_method.py`), mostly cheap receivers. The locked forecasts predate it, so score them without it.
- Next · Score the Dec 17 locked forecasts after week 17 against the old projections and a plain regression. The private full-points trial (#21) still builds on the old projections.
