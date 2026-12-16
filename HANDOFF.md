# MaxPF handoff

## Rookie simulator · Dec 13, 2026

- [MaxPF #13](https://github.com/colinpating/MaxPF/pull/13), branch `codex/rookie-draft-consistency`, tested engine `0f27ebf`. One draft rule feeds the pick report and next-season rosters. Conditional trade-back odds and separate rookie bye draws are included.
- Four new tests passed. The 39 existing test functions passed by direct invocation with offline test helpers because pytest was unavailable. The 2027 board check covered 56,000 manager picks. Mock seasons with and without rookies completed for both formats. No live league projection was regenerated.
- Merge the engine before [hub #11](https://github.com/colinpating/vibe-projects-hub/pull/11). After both land run the MaxPF page workflow and check each league's new pick cards and next-season results. The trade-back estimate assumes intervening choices follow consensus. It does not price an offer.

## Last checked 2026-12-14 (Sunday night of week 14)

- **Task** · Refresh the playoff scenarios and MaxPF after week 14's Sunday games. Branch `claude/project-thread-spfqja` (from `c285eb3`). Week 14, the last regular-season week, had every game final but Monday's PIT at JAX.
- **Finding** · Super Dynasty's 6th seed comes down to points for between two 6-8 teams, and turns on Brenton Strange (JAX TE, missed week 13, untagged) scoring more than 4.90 Monday. Master gave him a 69% chance to play (`model.back_game`, tier-0 TE back from one miss), so that team 47%.
- **Change** · `fit/fit_return.py`, `model.back_role`, `params['return_role']`: an untagged player back from a miss plays the next game at the rate of the role Sleeper's projection gives him (over 4.5 half-PPR: 97.5%; QB 20+ throws: 99%); no projection keeps the table. Held out 2020-2025: Brier 0.172 → 0.130, 6 of 6 seasons (fit/README.md). That team 47% → 67%. `fit_params.py` now writes `fit/cleared_rows.csv.gz` (committed from a truncated run of the same code, which reproduces `return_play` exactly) and keeps `return_role` on a refit.
- **Checks** · 43 tests pass. League replay (checkpoints 4-13, 2,000 sims, seed 1, vs `c285eb3`): kept-roster bias −22.9 → −19.2 (wk 4), −14.7 → −11.6 (wk 6), +7.0 → +8.4 (wk 9), +0.3 → +0.9 (wk 11); odds scores unchanged. Not run: engine backtests (`backtest_pair.py`).
- **Next** · Owner's go-ahead to merge, then dispatch the hub's MaxPF workflow so the page shows it before Monday's kickoff. The Tuesday run scores week 14 final either way. Band 0 (no projection) would help too on final projections; test it with projections saved at Tuesday run time before using it.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.

## KTC Redux · December 16, 2026

- [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) separates the annual lineup index, discounted trade points and pre-trade championship odds. The optional [five-season simulator](https://github.com/colinpating/MaxPF/pull/16) remains experimental.
- The tested preview uses December 9 valuations and the [December 16 simulation](https://github.com/colinpating/vibe-projects-hub/blob/e9b7d493689191beab000b34fb7b4b98a6086622/maxpf/data/latest.json). It passed both league views at 390 and 1280 pixels. That preview is **not published**. The generated files on the branches are older. Confirm permission to publish embedded league data, check for newer inputs, rebuild and verify identical copies. Land the source before [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13).
