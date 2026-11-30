# Title odds over the next five seasons: KTC, rosters, picks and trades (Nov 29, 2026)

Colin asked whether KeepTradeCut reflects positional differences, then for every rostered player and pick valued in
the same unit on a page for checking trades. The scripts ran from a scratch folder (/tmp/nfl/ktc) with nflverse weekly
data in /tmp/nfl/raw; their inputs and outputs are kept here, dated. The page is a claude.ai artifact ("Dynasty trade
check"), built from `page/` with the latest `roster_titles_*.json`.

## The unit

A player-season's title odds: the percentage points it adds to a team's chance of winning the title, from replays of
Colin's leagues (fit/title_value.py, 2015-2025, 150 drafts x 40 schedules a season). `curve.py` holds the replays'
curve, 100 x k x (v / 100) ^ g with v the season's points above a level x games:

| league | k | g | QB | RB | WR | TE |
|---|---|---|---|---|---|---|
| Super Dynasty (TE +0.75 a catch) | 0.0349 | 1.72 | 11.27 | 5.52 | 6.33 | 5.58 |
| Die Nasty (half PPR) | 0.0423 | 1.77 | 15.24 | 6.37 | 7.03 | 5.09 |

It rises faster than points for big seasons: 250 points above the level is worth about three times 125. On the replays
the straight line used until Nov 29 night (0.0712 per 100 points above QB 14.80, RB 9.02, WR 9.78, TE 9.09 in Super
Dynasty; 0.0862 above QB 18.02, RB 9.02, WR 9.78, TE 7.77 in Die Nasty) fits the middle but undervalues seasons worth 12
or more points of title odds by a fifth to a third. Five-season title odds add up 2027-31.

## Files

- `curve.py`: the curve above.
- `dynasty_title.py [sf|1qb] [--line]`: each player's title odds 1-5 seasons ahead from comparable players at his
  position, seasons 2013-2025, weighted by closeness in points a game (last three seasons, 3:2:1), age and share of games
  played; each comparable season is put on the curve before averaging, so a player's chance of a monster season counts
  at what such a season is worth. Held out by base season 2016-2022, its three-season projection ranks players at
  0.70 against 0.62 for holding the last seasons flat in Super Dynasty (QB 0.65 and 0.67, RB 0.69 and 0.61, WR 0.76 and
  0.64, TE 0.64 and 0.55) and 0.68 against 0.60 in Die Nasty. QBs are the one place recent seasons held flat do as well.
  Outputs: `dynasty_title_2026-11-29.csv`, `dynasty_title_1qb_2026-11-29.csv`.
- `recal.py`: recalibrates each position, and each age band within it, on that held-out check (it under-projected
  players under 24 and over-projected backs and receivers past 30).
- `compare_ktc.py [--tep 1|0]`: sets KTC against the recalibrated projections. Output:
  `ktc_vs_dynasty_title_tep_2026-11-29.csv` (TE+, the base); `ktc_vs_dynasty_title_2026-11-29.csv` is the first,
  no-premium run on the straight line.
- `rookie_ranks.py`: FantasyPros' post-draft consensus rookie rankings of the 2021-2025 classes (from DynastyProcess's
  archive, files/db_fpecr.parquet) matched to NFL draft slots: `rookie_ranks_2021-2025.csv`.
- `pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt]`: every 2027 and 2028 pick in both leagues
  (below). Outputs: `pick_values_2026-11-29.json`, `pick_examples_2026-11-29.txt` (who goes at each 2027 spot, and the
  past rookies behind each spot of the rebuilt drafts).
- `roster_titles.py <latest.json> <out.json>`: every rostered player and pick in both leagues (rosters from the MaxPF
  page's latest.json, which tools/publish.py writes), with KTC TE+ and the gap to the TE+ line in Super Dynasty. A player
  needs 4 games over 2025-26 to be valued. Output: `roster_titles_2026-11-29.json`, the page's data
  (`python3 page/build.py roster_titles_2026-11-29.json index.html`).
- `ktc_sf_top47_2026-11-29.csv`: KTC's dynasty rankings as a page fetch serves them: crowdsourced superflex, .5 PPR, no
  TE premium, its top 47 players.

## KTC on TE+ (Colin: one TE premium is the fairest match for Super Dynasty's +0.75 a catch)

KTC applies its TE premium in the browser (a cookie picks the tier), so a page fetch only gets the no-premium values.
`compare_ktc.tep_value` applies the formula in KTC's own site script (processTEPLab): TE+ = 1.1 x base + 250 x (rank /
list length) + 50, capped at 9,998; other positions keep their values. Bowers 7,955 -> 8,804, McBride 7,025 -> 7,786,
Loveland 5,612 -> 6,244. Not yet checked against the live TE+ numbers (that needs the page in a browser).

Results, 43 veterans (rookies left out), on the curve:
- One line for all four positions: KTC = 4,542 + 177 x five-season title odds, R2 0.55 (on the straight line it was
  4,683 + 179). At the same title odds, against WRs: QBs -20 (se 337), RBs -457 (se 373), TEs -186 (se 582), all within
  noise. KTC per point of five-season title odds: WR 579, QB 514, RB 464, TE 432.
- Furthest below the line (cheapest): Puka Nacua (-1,740), Christian McCaffrey, De'Von Achane, Ashton Jeanty, George
  Pickens, Bucky Irving, Trey McBride (-884). Furthest above (dearest): Caleb Williams (+1,475), Justin Jefferson, Bijan
  Robinson, Jaxon Smith-Njigba, Josh Allen, Jahmyr Gibbs, Ja'Marr Chase, Brock Bowers (+799), Malik Nabers, Matthew
  Golden. The top of KTC's scale runs steeper than title odds; some star premium is fair (see two-for-ones).
- TE+ against no premium (straight line, the first run): TEs against WRs went from -867 to -126; McBride's gap from
  -1,481 to -859, Bowers' from 0 to +738.
- The one-season version (current form only) priced backs about 1,100 below receivers; five seasons with aging close
  most of that gap.

## Draft picks

A pick is worth the title odds its player adds over his first seasons inside 2027-31 (five for a 2027 pick, four for a
2028 pick). Its spot follows the MaxPF page's odds of each team's draft slot (now.probs for 2027, next.probs for 2028;
both leagues draft the same order every round).

- 2027 picks (Colin: use the prospect model): the prospect model's title odds over three NFL seasons for the 2027 class
  (data/prospect_model_2027.csv, its own curve fitted to the same replays), in the consensus rookie order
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
- Super Dynasty, 2027 class: 21.8 12.2 9.4 8.8 8.2 7.6 6.9 6.6 6.4 6.3 6.3 6.2; round 2 6.2 to 3.3; round 3 3.1 to 2.4;
  round 4 2.3 to 1.6. Past classes: 23.2 19.3 16.2 13.9 12.3 11.3 10.6 10.1 9.8 9.4 9.0 8.4; round 2 7.7 to 3.4;
  round 3 3.4 to 1.9; round 4 1.9 to 0.2.
- Die Nasty, 2027 class: 21.3 13.8 10.9 6.3 5.8 5.6 5.6 5.4 5.3 5.1 5.0 4.7; round 2 4.2 to 2.1; round 3 2.1 to 1.7;
  round 4 1.6 to 1.2. Past classes: 22.8 18.9 15.8 13.4 11.6 10.2 9.1 8.3 7.5 6.9 6.3 5.8; round 2 5.6 to 2.6; round 3
  2.4 to 1.6; round 4 1.6 to 0.4.

So the prospect model sees the 2027 class as Jeremiah Smith (22.5 in Super Dynasty, about Jaxon Smith-Njigba's 23.0)
and then a thinner group than an average class, partly because the mocks have no back in the NFL's first
25 picks (five of the nine past classes had one in the top 15). After 1.01, a 2028 1st is worth more than a 2027 1st at
the same spot. KTC's two pick values in its top 50 sit below the TE+ line: a 2027 mid 1st (7.3) at 5,495 against 5,839
(-344), a 2028 early 1st (15.1 inside 2027-31) at 5,552 against 7,206 (-1,654); that line was fitted on veterans, so
read it loosely. Limits: April's NFL draft will move the 2027 values; nine past classes, so the top spots rest on a few
stars; FantasyPros' rankings start with the 2021 class; the 2028 order rests on a projected 2027 season.

## Two-for-ones: trades scored through both lineups

Colin asked whether KTC-style two-for-one adjustments make sense here. Mostly they patch KTC's own scale: its values
don't fall to zero at a waiver-level player (the TE+ line crosses zero title odds at about 4,500), so adding up KTC
values overrates quantity by about that much per extra player. Title odds already discount depth. What adding up
misses is the lineup: whether each incoming player would start for the team getting him, and who fills the spot a
departing starter leaves.

So the page scores a trade through each team's lineup (`page/template.html`, teamValue and lineupDelta): every season
2027-31, the best lineup the league's slots allow (Super Dynasty QB, 2 RB, 2 WR, TE, 3 flex, superflex; Die Nasty QB, 2
RB, 2 WR, TE, 2 flex; picks fill flex spots), before and after the trade; the four best backups count a quarter of
their value for the weeks they fill in, deeper backups nothing. The headline is your lineup's change; the plain sum and
the partner's lineup change (one partner only) sit beside it. Super Dynasty examples (sum, your lineup, theirs):
Jeanty + Olave for Nacua -2.7, +0.2, -2.8; Olave + Rice for Nacua +7.4, +11.7, -12.6; Jeanty for Pickens + Higgins
+8.0, -0.2, +2.6. Rosters stay as they are for all five seasons; the bench shares are a judgment, not a fit; the curve
works per player-season, so a contender's extra edge from the same points (team strength) isn't in it: the replays
averaged over random teams and can't separate it yet.

## Limits

Production, age and games only (no team, quarterback, contract or draft capital, so Jefferson's down seasons count in
full and 2026 rookies rest on their first games); five seasons undersell the very young, quarterbacks most; KTC's top
47 only.
