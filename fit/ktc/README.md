# Title odds over the next five seasons: KTC, rosters, picks and trades (Nov 29, 2026)

Colin asked whether KeepTradeCut reflects positional differences, then for every rostered player and pick valued in
the same unit on a page for checking trades. The scripts ran from a scratch folder (/tmp/nfl/ktc) with nflverse weekly
data in /tmp/nfl/raw; their inputs and outputs are kept here, dated. The page is a claude.ai artifact ("Dynasty trade
check"), built from `page/` with the latest `roster_titles_*.json`.

## The unit

A player-season's title odds: the percentage points it adds to a team's chance of winning the title, from replays of
Colin's leagues (fit/title_value.py and fit/calibrate_levels.py, 2015-2025, 150 drafts x 40 schedules a season). The
same unit as the prospect model and MaxPF: points above the measured level, a season at least zero, at the replays'
straight-line rate (Super Dynasty QB 14.80, RB 9.02, WR 9.78, TE 9.09 with the TE premium, 0.0712 per 100 points; Die
Nasty QB 18.02, RB 9.02, WR 9.78, TE 7.77, 0.0862). Five-season title odds add up 2027-31.

`curve.py` holds the replays' big-season curve (100 x k x (v / 100) ^ g above lower levels, g 1.72 and 1.77), which
rises faster than points for big seasons. On Nov 29 night the page briefly used it (Colin asked for the stud premium),
then went back: the same curve was tested as the prospect model's target that afternoon (its NEXT_STEPS.md,
"Big-season target") and ranked players' title odds over three seasons slightly worse than the line at the measured
levels (0.660 against 0.685 superflex), because the higher bar already rewards big seasons. `--curve` keeps it.

## Files

- `curve.py`: the curve above.
- `dynasty_title.py [sf|1qb] [--curve]`: each player's title odds 1-5 seasons ahead from comparable players at his
  position, seasons 2013-2025, weighted by closeness in points a game (last three seasons, 3:2:1), age and share of games
  played. Held out by base season 2016-2022, its three-season projection ranks players at 0.66 against 0.58 for holding
  the last seasons flat in Super Dynasty (QB 0.62 and 0.63, RB 0.64 and 0.55, WR 0.72 and 0.62, TE 0.60 and 0.53) and
  0.64 against 0.55 in Die Nasty. QBs are the one place recent seasons held flat do as well. Outputs:
  `dynasty_title_2026-11-29.csv`, `dynasty_title_1qb_2026-11-29.csv`.
- `recal.py`: recalibrates each position, and each age band within it, on that held-out check (it under-projected
  players under 24 and over-projected backs and receivers past 30).
- `compare_ktc.py [--tep 1|0]`: sets KTC against the recalibrated projections. Output:
  `ktc_vs_dynasty_title_tep_2026-11-29.csv` (TE+, the base); `ktc_vs_dynasty_title_2026-11-29.csv` is the first,
  no-premium run.
- `rookie_ranks.py`: FantasyPros' post-draft consensus rookie rankings of the 2021-2025 classes (from DynastyProcess's
  archive, files/db_fpecr.parquet) matched to NFL draft slots: `rookie_ranks_2021-2025.csv`.
- `pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt] [--curve]`: every 2027 and 2028 pick in
  both leagues (below). Outputs: `pick_values_2026-11-29.json`, `pick_examples_2026-11-29.txt` (who goes at each 2027
  spot, and the past rookies behind each spot of the rebuilt drafts).
- `roster_titles.py <latest.json> <out.json>`: every rostered player and pick in both leagues (rosters from the MaxPF
  page's latest.json, which tools/publish.py writes), with KTC TE+ and the gap to the TE+ line in Super Dynasty, and
  each league's lineup. A player needs 4 games over 2025-26 to be valued. Output: `roster_titles_2026-11-29.json`, the
  page's data (`python3 page/build.py roster_titles_2026-11-29.json index.html`).
- `ktc_sf_top47_2026-11-29.csv`: KTC's dynasty rankings as a page fetch serves them: crowdsourced superflex, .5 PPR, no
  TE premium, its top 47 players.

## KTC on TE+ (Colin: one TE premium is the fairest match for Super Dynasty's +0.75 a catch)

KTC applies its TE premium in the browser (a cookie picks the tier), so a page fetch only gets the no-premium values.
`compare_ktc.tep_value` applies the formula in KTC's own site script (processTEPLab): TE+ = 1.1 x base + 250 x (rank /
list length) + 50, capped at 9,998; other positions keep their values. Bowers 7,955 -> 8,804, McBride 7,025 -> 7,786,
Loveland 5,612 -> 6,244. Not yet checked against the live TE+ numbers (that needs the page in a browser).

Results, 43 veterans (rookies left out):
- One line for all four positions: KTC = 4,684 + 179 x five-season title odds, R2 0.55. At the same title odds,
  against WRs: QBs +87 (se 334), RBs -400 (se 371), TEs -126 (se 579), all within noise. KTC per point of five-season
  title odds: WR 616, QB 566, RB 498, TE 459.
- Furthest below the line (cheapest): Puka Nacua (-1,877), De'Von Achane, Ashton Jeanty, Christian McCaffrey, George
  Pickens, Bucky Irving, Trey McBride (-860). Furthest above (dearest): Caleb Williams (+1,520), Justin Jefferson, Bijan
  Robinson, Josh Allen, Jahmyr Gibbs, Jaxon Smith-Njigba, Ja'Marr Chase, Malik Nabers, Brock Bowers (+737), Matthew
  Golden. The top of KTC's scale runs steeper than title odds; some star premium is fair (see two-for-ones).
- TE+ against no premium: TEs against WRs went from -867 to -126; McBride's gap from -1,481 to -860, Bowers' from 0 to
  +737.
- The one-season version (current form only) priced backs about 1,100 below receivers; five seasons with aging close
  most of that gap.

## Draft picks

A pick is worth the title odds its player adds over his first seasons inside 2027-31 (five for a 2027 pick, four for a
2028 pick). Its spot follows the MaxPF page's odds of each team's draft slot (now.probs for 2027, next.probs for 2028;
both leagues draft the same order every round).

- 2027 picks (Colin: use the prospect model): the prospect model's title odds over three NFL seasons for the 2027 class,
  the same numbers as its dashboard and the MaxPF page's rookie table (data/prospect_model_2027.csv: its projection
  carried to title odds by its own curve fitted to the same replays), in the consensus rookie order
  (data/rookies_2027.csv, the order the MaxPF 2027 projection uses), averaged over 4,000 simulated drafts in which a
  player's spot strays from his average rank by 0.5 + 0.2 x that rank. Seasons 4 and 5 come from past rookies at the
  same position (first four rounds of the rebuilt drafts below). Players the model has no projection for take the past
  average at their position and projected NFL slot. On past classes (2013-23) the model was about right on average and
  about 10% low on its 20 highest projections at QB, RB and WR.
- 2028 picks (no class to project yet): past rookie drafts rebuilt from the NFL classes of 2013-2021. Each class's QBs,
  RBs, WRs and TEs, at the position they were drafted at (nflverse draft_picks; the players file lists today's, so
  Cordarrelle Patterson shows as an RB there), go in the order real rookie drafts give their position and NFL draft
  slot: a kernel in log pick, by position, fitted to `rookie_ranks_2021-2025.csv` (1QB rookie rankings for Die Nasty,
  rookies within the superflex dynasty rankings for Super Dynasty). Values by spot are averaged over the nine classes,
  smoothed over neighbouring spots (locally linear, so the first spots aren't pulled toward the middle) and kept from
  rising down the board. The rebuilt Super Dynasty 1.01s: Tavon Austin, Sammy Watkins, Todd Gurley, Ezekiel Elliott,
  Leonard Fournette, Saquon Barkley, Kyler Murray, Joe Burrow, Trevor Lawrence. (The first version ordered each class by
  what its position and NFL slot were worth on average, which put Eric Ebron, Kyle Pitts, Daniel Jones and Patterson at
  1.01; Colin caught it.)

Five-season title odds by spot:
- Super Dynasty, 2027 class: 22.2 12.4 9.5 8.9 8.3 7.7 7.0 6.7 6.5 6.4 6.3 6.3; round 2 6.3 to 3.3; round 3 3.1 to 2.4;
  round 4 2.3 to 1.6. Past classes: 21.3 17.6 14.8 12.7 11.2 10.2 9.6 9.2 8.8 8.5 8.0 7.5; round 2 6.8 to 2.7; round 3
  2.7 to 1.5; round 4 1.5 to 0.2.
- Die Nasty, 2027 class: 21.3 13.9 11.0 6.4 5.9 5.7 5.6 5.5 5.4 5.2 5.1 4.7; round 2 4.3 to 2.2; round 3 2.1 to 1.7;
  round 4 1.7 to 1.2. Past classes: 23.4 19.5 16.5 14.0 12.2 10.8 9.7 8.8 7.9 7.2 6.6 6.1; round 2 5.8 to 2.6; round 3
  2.4 to 1.6; round 4 1.6 to 0.4.

So the prospect model sees the 2027 class as Jeremiah Smith (22.9 in Super Dynasty, about Jaxon Smith-Njigba's 22.8)
and then a thinner group than an average class, partly because the mocks have no back in the NFL's first 25 picks (five
of the nine past classes had one in the top 15). After 1.01, a 2028 1st is worth more than a 2027 1st at the same spot.
KTC's two pick values in its top 50 sit below the TE+ line: a 2027 mid 1st (7.4) at 5,495 against 6,013 (-518), a 2028
early 1st (13.6 inside 2027-31) at 5,552 against 7,111 (-1,559); that line was fitted on veterans, so read it loosely.
Limits: April's NFL draft will move the 2027 values; nine past classes, so the top spots rest on a few stars;
FantasyPros' rankings start with the 2021 class; the 2028 order rests on a projected 2027 season.

## Two-for-ones: trades scored through both lineups

Colin asked whether KTC-style two-for-one adjustments make sense here. Mostly they patch KTC's own scale: its values
don't fall to zero at a waiver-level player (the TE+ line crosses zero title odds at about 4,700), so adding up KTC
values overrates quantity by about that much per extra player. Title odds already discount depth. What adding up
misses is the lineup: whether each incoming player would start for the team getting him, and who fills the spot a
departing starter leaves.

So the page scores a trade through each team's lineup (`page/template.html`, teamValue and lineupDelta): every season
2027-31, the best lineup the league's slots allow (Super Dynasty QB, 2 RB, 2 WR, TE, 3 flex, superflex; Die Nasty QB, 2
RB, 2 WR, TE, 2 flex; picks fill flex spots), before and after the trade; the four best backups count a quarter of
their value for the weeks they fill in, deeper backups nothing. The headline is your lineup's change; the plain sum and
the partner's lineup change (one partner only) sit beside it. Super Dynasty examples (sum, your lineup, theirs):
Jeanty + Olave for Nacua -1.0, +1.4, -3.7; Olave + Rice for Nacua +8.7, +12.5, -13.4; Jeanty for Pickens + Higgins
+7.8, +0.3, +2.2. Rosters stay as they are for all five seasons; the bench shares are a judgment, not a fit. A
contender's extra edge from the same points (title odds rising faster with team strength) isn't in it: the replays
gave each player to a random team, so they can't separate it; a replay that records team strength would.

## Limits

Production, age and games only (no team, quarterback, contract or draft capital, so Jefferson's down seasons count in
full and 2026 rookies rest on their first games); five seasons undersell the very young, quarterbacks most; KTC's top
47 only.
