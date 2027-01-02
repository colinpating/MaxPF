# Does Super Dynasty run low in other leagues?

January 2, 2027 · Research on the [winter roster revision](ROSTER_REPLAY.md). For the selected lineup policy using the original roster rules and the separate draft tests, see the [follow-up](ROOKIE_LIFT.md).

**Keep the published scoring scale.** The revised model underestimated MaxPF in 31 of 34 active peer seasons. Correcting the revision using earlier peers nearly tied the original forecast for team error. Updating weekly starter decisions is the more consistent improvement. The next roster test should explain why real team scores spread out more during the offseason and regular season.

## How large is the gap?

All points below are 14-week season totals per team. Each history has equal weight within a year. The comparison always scores 1 QB, 2 RB, 2 WR, 1 TE, 3 flex and 1 superflex, with 1.00 per TE catch and 0.50 for everyone else. A negative gap means the forecast was low.

| NFL year | Active leagues | Verified teams | Actual | Original | Revised | Revised gap | Frozen winter gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2024 | 11 | 128 | 1,961 | 1,952 | 1,914 | −47 | −55 |
| 2025 | 11 | 126 | 1,937 | 1,958 | 1,912 | −25 | −8 |
| 2026 | 12 | 144 | 1,934 | 1,918 | 1,874 | −60 | −102 |
| Super Dynasty 2026, scored separately | 1 | 12 | 1,948 | 1,929 | 1,875 | −73 | −109 |

Every 2026 league was low under the revision, by 11 to 104 points. The mean miss was 59 in ten half-PPR leagues, 60 in the seven with half PPR and ten starters, and 40 in the three that also matched both catch weights. It was 61 in seven histories unseen in the earlier panel, 56 in nine high-turnover leagues (at least 48 new names and 36 players changing teams the year before), and 67 in the four with 9–11 bench places. These overlapping slices check the direction only.

**Does a fifth round matter?** The main 2026 sample had eleven four-round drafts and one three-round draft. After seeing that mix, we checked all seven additional eligible five-round leagues. All seven passed the activity screen and all seven ran low. On 82 verified teams MaxPF was 1,883 against 1,941 actual (−58). The frozen gap was −107. Including the two teams with native score discrepancies also gave −58. All seven used full PPR and two started ten. This checks the draft length separately from catch weights.

**Returning players account for the 2026 miss.** Keeping everyone on their previous Week 17 teams gave 1,850 actual against 1,748 projected. Real roster changes added 84 points, whereas simulated changes added 126. Extra replacement players would increase that overstatement. The [separate Super Dynasty audit](ROSTER_REPLAY.md#why-super-dynasty-ran-low) attributed 60 of its 110 missing winter points to RBs. The peer comparison isolates the total veteran gap.

**The simulation compresses the spread.** In 2026 the mean within-league standard deviation was 254 actual and 247 simulated with rosters frozen. With roster changes it was 282 actual and 215 simulated. The revised middle 80% intervals covered 77%, 86% and 73% of observed teams in 2024–26. Cross-team rank correlations were .48, .61 and .52. A shift of the whole league cannot change the team order.

## Which fixes held up?

Team RMSE in points, lower is better. Average squared errors over teams within each history, then over histories within a year. The last line gives the three years equal weight.

| Year | Original | Revised | Prior peer correction | RB +5% | Availability +4% | Both |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 208.4 | 209.9 | — | 207.4 | 205.5 | 204.8 |
| 2025 | 182.6 | 184.5 | 184.0 | 182.1 | 181.9 | 181.9 |
| 2026 | 239.8 | 244.6 | 238.4 | 240.6 | 238.0 | 235.7 |
| All three | 211.6 | 214.4 | — | 211.4 | 209.7 | 208.6 |

- **Earlier peer correction.** Add the mean shortfall of the revised forecast in earlier active years, excluding the entire evaluated history and weighting years equally. That moved 2025 from 25 low to 22 high, and 2026 from 60 low to 24 low. The 2025–26 RMSE was 216.6 revised, 212.9 corrected and 213.1 original. A second simulation seed slightly worsened 2025 with the correction, and again helped 2026. For Super Dynasty only, the 2024–25 correction of 36 brings 1,875 to 1,911, still 37 low. Adding 44 to the revised 2027 projection would reflect all three years. It would double-count corrections if applied to the original, whose average bias was already −2.
- **More scoring and games.** Use [the same RB and attendance tests](ROSTER_REPLAY.md#which-fixes-travel) as before, chosen after seeing the local 2026 data. Both together helped team RMSE in 28 of 34 active league-seasons but overpredicted 2025 by 17. They also raised error in the eight-year synthetic veteran test. Treat these as promising recent results. Hundreds of teams still share three NFL seasons.
- **Starter choices under the revised roster rules.** Only compare submitted points for the 29 active ten-starter league-seasons, 338 verified teams. Updating expectations from earlier simulated games cut starter RMSE in 27 of 29 (28 of 29 on repeat), from 224.1 to 215.5 overall. The annual changes were 237 → 226, 195 → 189 and 237 → 229. This left every MaxPF draw unchanged. Managers submitted these lineups under their own scoring and flex rules, so the target remains approximate.
- **Earlier player fits.** Substituting expanding forecasts for 324 players per year gave revised gaps of −63 and −32 in 2024 and 2025, versus −47 and −25. These [refits](peer_vintage.py) use the complete preceding NFL season, including Week 18, on frozen Week 17 rosters. TE rates are scaled by prior winter positional means. Unmatched players, rookie parameters and weekly simulation coefficients retain the regular model, whose fits include seasons through 2025. This sensitivity cannot produce a fully unseen test.

## Sampling and checks

[Discovery](peer_sample.py) followed public [Sleeper API](https://docs.sleeper.com/) membership links from the two seed leagues, supplemented with a targeted half-PPR search. The initial search found 3,960 league-season records. After supplementation and filtering, 130 eligible adjacent-season pairs from 94 linked histories yielded 12 per year from 28 histories. Neither seed league nor its earlier seasons entered the comparison. Some managers play in multiple histories. Historical roster endpoints show 287 distinct primary owners across the 36 source seasons. Three share at least one owner with the seed leagues. Network recruitment favors prolific managers. This sample supports comparison with these leagues.

Both seasons had to be managed 12-team dynasty with six playoff berths, 14 regular weeks, one superflex, 9–11 skill starters, 8–12 bench, 3–6 rookie rounds, conventional flex and no K, DEF or IDP. Favor catch weights near half PPR, then ten starters, similar pass and TE settings, positions, depth and draft length. Select before scoring. The main panel included 17 half-PPR and 19 full-PPR seasons, 31 with ten starters. It requires the league to renew into the evaluated season, with no subsequent renewal requirement.

Flag activity from the **previous** regular season. Require all prior rosters to list owners, at most 1% empty and 4% inactive or bye starts, plus at least 24 distinct new players after Week 1 and six players changing fantasy teams. Weekly membership changes are proxies, including trades and pickups. A player with no recorded game can be a dressed backup. Owners on the historical endpoint can change after the cutoff. All 36 pairs supplied the snapshots. Two missed the lineup or ownership screen, and no other pair failed the turnover thresholds. The activity comparison is too small to infer a causal effect. Super Dynasty passed with zero empty slots, 2.1% inactive starts, 67 newcomers and 51 changes of team.

[Reconstruction](peer_replay.py) checks native MaxPF from weekly player points and native lineup rules, plus weekly team scores against official PF. Apply the previously documented Hill QB exception in 2024 Week 11 only to this check. Of 432 teams, 421 agreed within 0.025 on both totals. Exclude the other 11 from all primary comparisons, leaving 398 active observations in 27 histories. All 144 teams in 2026 passed. With all activity levels the verified gaps were −53, −22 and −60. Including score discrepancies as well gave −48, −24 and −60. Rescore the players from NFL stats and re-optimize the full weekly roster separately.

[Forecast inputs](peer_inputs.py) use the previous Week 17 player lists, prior league taxi tags, draft length, traded-pick snapshot and finish, assuming Super Dynasty's slot rules. The prior league's archived settings and pick rights may reflect later offseason changes. Use the existing historical spring boards and prior roster limits, including bench size and reserve rules. Omit zero-stat free agents without a team or a recorded game this or last year. This guards against future names in historical directories. On the original local 2,000 draws the filter lowered revised MaxPF by 3.2 points. The peer control uses 1,200 draws across two schedule batches. Its frozen total, actual score and prior pick rights agree with the earlier reconstruction.

Each peer gets 400 draws with seed 1700 plus its zero-based sample index and a second check of the main variants with 250 draws and base seed 4100. Use two schedule batches per run and identical player columns and draws across alternatives. The second run covered the main 36 pairs. The five-round comparison uses the first seed only. All 2026 comparisons end at fantasy Week 14. No postseason result is needed from any target year.

## Reproduce

Use the dependencies and external cache from [the original study](ROSTER_REPLAY.md#reproduce), including the expanding veteran output for the optional earlier fits. Keep both caches private outside any checkout. Use one rate-limited collector. Preserve the original cache for an identical sample since API data changes. Only anonymous aggregates belong in Git. The second seed checks the main variants.

```sh
export C=/tmp/peer-private S=/tmp/desk-history
python -m fit.peer_sample discover
python -m fit.peer_sample supplement
python -m fit.peer_sample collect
python -m fit.peer_replay
python -m fit.peer_results "$C/regular-1700-400"
python -m fit.peer_replay --seed 4100 --sims 250
python -m fit.peer_results "$C/regular-4100-250"
python -m fit.peer_replay --forward /tmp/desk-forward/forward.parquet
python -m fit.peer_results "$C/early-1700-400"
python -m fit.peer_replay --control
python -m fit.peer_sample collect --five
python -m fit.peer_replay --five
python -m fit.peer_results "$C/five-1700-400"
```
