# Does the QB and receiver link improve draft predictions?

**Leave the link off.** The individual scores move together, but the effect on draft order was small and changed direction across seasons. Use a replay of actual historical fantasy rosters before reconsidering the default.

## Experiment on December 14, 2026

The 2018–22 same-team errors suggested normal-score weights of .34 and .30 for the two leading receivers. The optional `Season.qb_wr` argument changes the QB draw while keeping its marginal distribution and leaving both WR draws and the random stream alone. Group by NFL team across fantasy rosters. Synthetic rookies and waiver players have no known shared team. The projected starter and receivers are fixed for the simulation. This experiment does not model backup substitution.

Score 2023–25 after Week 6 in three mock leagues per year and format, with 12 teams each. Both formats score half PPR with two RBs, two WRs and one TE. The one-QB version has two flex slots. Superflex adds a flex and a superflex. No kicker, defense or premium. Same rosters, accrued points, schedules, byes, level uncertainty, availability, lineup algorithm, playoff bracket and draft rules within each comparison.

The mock draft uses performance through Week 6 and a fixed position prior. It reconstructs the first six weeks for that roster. Future stat lines score the result, with the top projected available lineup starting. Calendar byes are inferred from team games. This is a controlled test of the simulation, not a reconstruction of real trades or historical manager behaviour. The league model uses current parameter tables. Only the dependence weights are explicitly trained before 2023.

| Lower is better unless noted | Baseline | Linked |
|---|---:|---:|
| Draft-slot ranked probability score, primary | 0.146650 | 0.146714 |
| Top-three Brier | 0.149158 | 0.149517 |
| Playoff Brier | 0.184535 | 0.184740 |
| Title Brier | 0.071713 | 0.071795 |
| MaxPF mean absolute error | 103.27 | 103.28 |
| Signed bias, target 0 | +72.23 | +72.22 |
| Interval coverage, target 80% | 62.0% | 62.5% |
| Interval score | 490.12 | 490.27 |

Linked minus baseline draft-slot score was −.000090 in 2023, +.000157 in 2024 and +.000124 in 2025. By random seed it was −.000095, +.000186 and +.000100. The 18 simulated leagues share three NFL seasons. The mock prior overprojects points and undercovers actual totals, so these estimates should not replace the actual league calibration report.

## Reproduce

From the repository root with the nflverse weekly player files in a directory named by NFLW, run the following. Each file is named `stats_player_week_YEAR.csv` and needs season, week, season_type, position, player_id, team, fantasy_points_ppr and receptions.

```sh
python -m unittest discover -s tests -p test_receiver_link.py
python -I fit/receiver_replay.py "$NFLW" --leagues 3 --seeds 11 29 47 --draws 1500
```

This yields 81,000 simulated league finishes per arm. No public projection or dashboard job opts in.
