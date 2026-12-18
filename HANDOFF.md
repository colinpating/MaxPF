# MaxPF handoff

## December 18, 2026 · Comparison version

Local `codex/consistency-windows` on #16 at `62e7483`. The [window results](fit/window_results.md) and hybrid predate December 17. Keep them frozen. The simulator still needs fresh outcome checks. All 63 tests and the standalone lineup check passed. No model, result or page changed.

## Redux trade comparisons · Dec 15, 2026

- [Draft #16](https://github.com/colinpating/MaxPF/pull/16) now accepts two-team exports from the [Redux source branch](https://github.com/colinpating/MaxPF/tree/codex/lineup-strength-and-trades). See [Redux trades](fit/five_seasons.md#redux-trades) for the command. Keep this branch available for the optional runner. The dashboard works independently.
- [Verification at 83cdc3f](https://github.com/colinpating/MaxPF/actions/runs/49541941064) passed 62 tests, the standalone lineup check, both formats at 390 and 1280 pixels, and 1,000 paired simulations per format using browser exports. The browser import used test results. The temporary workflow is removed. After correcting the printed baseline for other managers, 16 focused local tests and the standalone lineup check passed.
- The 2027 trade transfers the original selection. Later seasons still require the validation below. No production model change or standing workflow.

## Five-season research · Dec 14, 2026

- [Draft PR #16](https://github.com/colinpating/MaxPF/pull/16) on `codex/five-season-roster-paths`, based on `715fec2`. Read [method, run commands and next checks](fit/five_seasons.md). Use the current branch, with the compatibility fix at `f853637`. Existing behavior is unchanged when no season log is requested.
- Both formats completed two 4,000-path runs with the real roster inputs. Year one matched the separate 2027 simulator on every finish, draft slot, playoff berth and MaxPF. 53 tests plus the standalone lineup check passed. The first trial found a material shift between 2027 and 2028, where the player and weekly models change. Treat years 2–5 as research. No live hub changes.
- [Three-way historical comparison](fit/window_results.md) complete. All four historical jobs and 12 focused tests passed after capping the calibration lookup at age 45. Keep Redux for trades. The hybrid slightly improved five-year team ordering in two overlapping windows. No change to live odds. The temporary workflow has been removed.
- Next, isolate switching weekly engines, then veteran attrition and rookie contributions at the season boundary with rosters and picks held constant. Verify on fresh outcomes before publishing long-run probabilities.

## Rookie simulator · Dec 13, 2026

- [MaxPF #13](https://github.com/colinpating/MaxPF/pull/13), branch `codex/rookie-draft-consistency`, tested engine `0f27ebf`. One draft rule feeds the pick report and next-season rosters. Conditional trade-back odds and separate rookie bye draws are included.
- Four new tests passed. The 39 existing test functions passed by direct invocation with offline test helpers because pytest was unavailable. The 2027 board check covered 56,000 manager picks. Mock seasons with and without rookies completed for both formats. No live league projection was regenerated.
- The engine and [hub #11](https://github.com/colinpating/vibe-projects-hub/pull/11) shipped on Dec 14. The refreshed snapshot showed both leagues with their pick cards and next-season results. The trade-back estimate assumes intervening choices follow consensus. It does not price an offer.

## Last checked 2026-12-14 (Sunday night of week 14)

- **Task** · Refresh the playoff scenarios and MaxPF after week 14's Sunday games. Branch `claude/project-thread-spfqja` (from `c285eb3`). Week 14, the last regular-season week, had every game final but Monday's PIT at JAX.
- **Finding** · Super Dynasty's 6th seed comes down to points for between two 6-8 teams, and turns on Brenton Strange (JAX TE, missed week 13, untagged) scoring more than 4.90 Monday. Master gave him a 69% chance to play (`model.back_game`, tier-0 TE back from one miss), so that team 47%.
- **Change** · `fit/fit_return.py`, `model.back_role`, `params['return_role']`: an untagged player back from a miss plays the next game at the rate of the role Sleeper's projection gives him (over 4.5 half-PPR: 97.5%; QB 20+ throws: 99%); no projection keeps the table. Held out 2020-2025: Brier 0.172 → 0.130, 6 of 6 seasons (fit/README.md). That team 47% → 67%. `fit_params.py` now writes `fit/cleared_rows.csv.gz` (committed from a truncated run of the same code, which reproduces `return_play` exactly) and keeps `return_role` on a refit.
- **Checks** · 43 tests pass. League replay (checkpoints 4-13, 2,000 sims, seed 1, vs `c285eb3`): kept-roster bias −22.9 → −19.2 (wk 4), −14.7 → −11.6 (wk 6), +7.0 → +8.4 (wk 9), +0.3 → +0.9 (wk 11); odds scores unchanged. Not run: engine backtests (`backtest_pair.py`).
- **Next** · Owner's go-ahead to merge, then dispatch the hub's MaxPF workflow so the page shows it before Monday's kickoff. The Tuesday run scores week 14 final either way. Band 0 (no projection) would help too on final projections; test it with projections saved at Tuesday run time before using it.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.
