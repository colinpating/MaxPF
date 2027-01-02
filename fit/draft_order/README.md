# Do opponents react to NFL draft position?

January 2, 2027 · [Model](../../maxpf/draft_order.py) · [Replay](replay.py)

A quarterback projected seventh in the NFL draft is unlikely to last until 2.06 in a superflex rookie draft. On the December 2026 board Austin Simmons moves from consensus 27 to an opponent priority of 15, before random variation. The published consensus, Colin’s order and the player’s price stay unchanged.

**Keep the dates on both boards in view.** The projected-slot adjustment helped in two of four league drafts. The two misses came when the archived NFL board was four months older than the fantasy ranks. Updating that board to the week of the NFL draft helped in both cases, a follow-up check prompted by the misses. Actual NFL picks helped in all four drafts.

## Results on the two leagues

The score measures error in the chance that each player is gone by picks 6, 12, 18, 24, 36, 48 and 60. For each cutoff, sum squared probability errors over all names on either list, then average over cutoffs. Smaller is better. The last column uses information that is available only after the NFL draft.

| Rookie draft | March consensus | With archived NFL projections | With April 2026 update | With actual NFL picks |
| --- | ---: | ---: | ---: | ---: |
| Die Nasty 2024 | 4.41 | 4.15 | — | 4.24 |
| Die Nasty 2025 | 8.99 | 6.90 | — | 4.38 |
| Die Nasty 2026 | 7.25 | 8.41 | 6.65 | 5.59 |
| Super Dynasty 2026 | 8.60 | 9.52 | 7.55 | 6.26 |
| Mean, carrying 2024–25 forward in the April check | 7.31 | 7.24 | 6.31 | 5.12 |
| Mean through pick 24 only | 3.98 | 4.08 | 3.41 | 2.51 |
| Mean absolute miss in picks | 7.99 | 7.73 | 6.90 | 5.52 |

The March boards covered 236 of 240 real selections. Missing names receive zero probability and draft spot 61. The absolute miss compares each real selection with the mean simulated spot, counting all outcomes after pick 60 as 61. Four drafts in three classes give little evidence about the size of the effect, especially in superflex. These tests score availability and order. Team strength, prizes and prices require separate evidence.

As a second target, compare with the latest FantasyPros rankings through June 1 in both formats, 2024–26. The same four mean probability scores were 6.77, 6.58, 5.87 and 4.67. These rankings share a source with the March forecast and represent expert opinion.

## What changed

- Fit each position and format on 2014–20 [MyFantasyLeague rookie rankings](../ktc/rookie_classes/mfl_ranks.csv) and [nflverse draft slots](https://github.com/nflverse/nflverse-data/releases/tag/draft_picks). Each anchor is the geometric mean fantasy rank, using 95 outside the first 80. Weights fall off as a Gaussian with width 0.42 in log(NFL pick + 5). Between anchors, interpolate the log fantasy rank.
- Blend log consensus rank with log rank implied by the NFL slot. Sort again, break ties in consensus order and apply the same random variation as before. The 4,000 simulated orders use matching draws across methods. All teams follow the opponent rule for this test, so it isolates the board signal.
- Select weights on 2021–23 against June rankings. We tested 0, 15, 25, 35, 50, 65, 80 and 100%. Actual picks scored best at 65%. Projected slots scored best at 80% on mostly late boards. We chose 50% before viewing the later results because the live forecast starts months earlier, when projections are less certain. Both weights are shared across positions and formats.
- Only an independent NFL projection (`nfl_slot=prospect model`) or a confirmed pick (`nfl_slot=actual`) enters the adjustment. Slots estimated from the fantasy consensus have no extra vote. The current exporter supplies projections and estimates. The actual-pick test keeps March fantasy ranks fixed. Recheck the adjustment if the fantasy ranks themselves already reflect the NFL draft.

## Reproduce

Run `python fit/draft_order/replay.py /tmp/rookie-order` with NumPy, pandas, PyArrow and requests. The script keeps downloads and replay tables outside Git. It exports the pre-draft boards, a separate April 2026 version and all scores in `metrics.csv`.

- [DynastyProcess FantasyPros archive](https://github.com/dynastyprocess/data/tree/8d4957b9effb58c566d25c90154e245ef12f0f8a/files) through March 15 gives each forecast pool and 1QB order. The dynasty superflex list gives the SF order of those same names. The June target follows the same rule. No future player list determines the March pool.
- [NFL Mock Draft Database archive](https://github.com/pwendel3/NFL_Draft_Dashboard/blob/242cf1153fb55c3978cf4b9af910c226f8fd40b9/big_board_final.csv) gives historical big-board ranks for 2021–25 and a November 2025 snapshot for 2026. The historical ranks are retrospective archives without individual observation dates. They stand in for spring projections. The separate [April 22, 2026 Wide Left consensus](https://wideleft.football/p/2026-nfl-draft-consensus-big-board) changes both timing and provider.
- [Sleeper draft picks](https://docs.sleeper.com/#get-all-picks-in-a-draft) provide the two leagues’ completed five-round drafts. Super Dynasty’s 2025 startup is excluded. In the later actual-pick test, an unmatched NFL draft name receives pick 300. The fantasy pool stays fixed in every run.
