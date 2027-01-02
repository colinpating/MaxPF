# Forecasting next season from the previous winter

January 2, 2027 · Research in progress · [Roster control](../ROSTER_POLICY.md) · [Earlier peer comparison](../PEER_REPLAY.md)

## Sample locked before testing

Use a 12-team dynasty league with four common offensive positions, 9–11 starters, 8–14 bench spots, 3–6 rookie rounds, and six playoff berths after Week 14. Compare Super Dynasty to superflex leagues without K or DEF, and Die Nasty to one-QB leagues starting both. Prefer nearby lineups, reception scoring, passing touchdowns, roster depth and taxi size. Require the same format in the linked previous season. Exclude both home histories.

Reserve entire league histories by a stable hash of the oldest linked league. Always assign the original peers and their renewals to development. Cap new pairs at 20 per format, season and group before activity and scoreboard checks. The [sample](sample.py) has 140 development league-seasons in 68 histories, 141 reserved league-seasons in 51 histories, 2022–26. These are league holdouts. They share NFL players, seasons and sometimes managers. The selection favors leagues that persist and are reachable from the original Sleeper network.

- Qualify activity from the preceding regular season. Require filled seats, at most 1% empty starter slots, at most 4% inactive or bye starts, at least 24 unique new arrivals and at least six changes of team. This measures participation and churn. Neither waivers nor intent to rebuild are directly identifiable from roster changes.
- Use Week 17 winter ownership and eligibility, the prior bracket, outstanding pick rights, roster limits, league median games and divisions. Freeze the veteran forecast independently of the renewal. Use expanding fits through the preceding year where available, including the NFL's Week 18. Use the existing 2026 forecast fitted through 2025. Player-directory eligibility and unchanged fallback coefficients remain retrospective.
- Use the March fantasy board and the archived NFL projections. Some NFL boards have no precise observation date. This tests an offseason forecast with the same inputs for every candidate. It cannot recreate the exact information available on a December morning.
- Reconcile native MaxPF and PF from Weeks 1–14 to within 0.025 points per team. Optimize each actual weekly roster again under the home format's scoring and legal slots. Separately rescore submitted starters and restrict PF comparisons to the reference number of starters. Grade playoff probabilities against verified regular-season records. Sort the six nonqualifiers by native MaxPF to proxy pick odds under the home league rule. Omit missing draft or standings labels only from metrics needing them.
- The first forecast control is commit `e6341af`. Match seeds and schedules, pad unchosen draft position columns to keep other draws aligned, and compare the same teams. The optional no-rookie run charges the draft for any displaced depth and replacement points. Removing selected rookies from observed lineups cannot recover those choices.

## Private replay

Use the external caches and environment from [the original replay](../PEER_REPLAY.md). Keep all API responses, linkage data, ordinals and per-team outputs out of Git. Only aggregate statistics may be shared. Sleeper changes historical responses, so a new collection may have different coverage.

1. Start with the original discovery and both panels. Run `python -m fit.outlook.sample discover`, then `python -m fit.outlook.sample collect`. Keep the resulting assignment frozen.
2. Run `fit.roster_forward.forward(raw, cache, all_players=True)` with the [NFL inputs](../README.md) through 2025 and save its result to a private Parquet file. Only prior-season forecasts are read by [earlier](../peer_vintage.py).
3. Construct [Panel](panel.py) for development. Use the source-side `case` with [build and run](forecast.py) before reading `labels`. Keep the reference engine in a separate import namespace from `git archive e6341af maxpf`. Never combine a tuned development forecast with a new sample under the same test label.
