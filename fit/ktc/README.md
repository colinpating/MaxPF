# KTC against title odds over the next seasons (Nov 29, 2026)

Colin asked whether KeepTradeCut reflects positional differences. The scripts ran from a scratch folder (/tmp/nfl/ktc)
with nflverse weekly data in /tmp/nfl/raw; their inputs and outputs are kept here, dated.

- `ktc_sf_top47_2026-11-29.csv`: KTC's dynasty rankings as a page fetch serves them: Crowdsourced Superflex, .5 PPR, TE
  premium off, its top 47 players (the page serves no more without its own scripts; picks left out).
- `dynasty_title.py [sf|1qb]`: each player's value 1-5 seasons ahead from comparable players at his position, seasons
  2013-2025, weighted by closeness in points a game (last three seasons, 3:2:1), age and share of games played; outcomes
  valued at the league's measured levels and turned into title odds at the replays' rate. sf (Super Dynasty): QB 14.80,
  RB 9.02, WR 9.78, TE 9.09 with the TE premium, 0.0712 per 100 points. 1qb (Die Nasty): QB 18.02, RB 9.02, WR 9.78,
  TE 7.77, 0.0862 per 100 points. Held out by base season 2016-2022, the sf three-season projection ranks players at
  0.66 against 0.58 for holding the last seasons flat (QB 0.62 and 0.63, RB 0.64 and 0.55, WR 0.72 and 0.62, TE 0.60
  and 0.53); 1qb 0.64 against 0.55. Outputs: `dynasty_title_2026-11-29.csv`, `dynasty_title_1qb_2026-11-29.csv`.
- `recal.py`: recalibrates each position, and each age band within it, on that held-out check (it under-projected
  players under 24 and over-projected backs and receivers past 30).
- `compare_ktc.py [--tep 1|0]`: sets KTC against the recalibrated projections. The base is TE+ (below); `--tep 0` is
  the first, no-premium run. Outputs: `ktc_vs_dynasty_title_tep_2026-11-29.csv`, `ktc_vs_dynasty_title_2026-11-29.csv`.
- `roster_titles.py`: five-season title odds for every rostered player in both leagues (rosters from the MaxPF page's
  latest.json, which tools/publish.py now writes), with KTC TE+ and the gap to the TE+ line in Super Dynasty. A player
  needs 4 games over 2025-26 to be valued. Output: `roster_titles_2026-11-29.json`, the data behind the trade-check
  page (`page/`: `python3 page/build.py roster_titles_2026-11-29.json index.html`), published as a claude.ai artifact.
- `pick_values.py`: every 2027 and 2028 pick in both leagues, in the same title odds (below). Output:
  `pick_values_2026-11-29.json` (each spot's value by season, and each pick's owner, odds of where it lands and value);
  roster_titles.py adds the picks to the page when the file is beside it.

## Draft picks

A pick is worth what past rookies taken at that spot added over their first seasons inside 2027-31 (five for a 2027
pick, four for a 2028 pick). Past rookie drafts are rebuilt from the NFL classes of 2013-2021 (five seasons of results
each): each class's QBs, RBs, WRs and TEs in order of what their position and NFL draft slot were worth in that league
(a kernel in log pick, by position, fitted on the other eight classes so a class's own results don't set its own
order). Values by spot are averaged over the nine classes, smoothed over neighbouring spots (2 spots) and kept from
rising down the board. A pick's spot follows the MaxPF page's odds of each team's draft slot (now.probs for 2027,
next.probs for 2028; both leagues draft the same order every round).

Five-season title odds by spot:
- Super Dynasty, round 1: 17.1 15.6 13.7 11.8 10.0 8.6 7.5 6.7 6.3 6.0 5.9 5.8; round 2 5.8 to 3.1; round 3 3.1 to
  1.1; round 4 1.0 to 0.2.
- Die Nasty, round 1: 18.9 16.7 14.3 12.0 10.3 9.3 8.9 8.7 8.4 8.2 7.7 6.8; round 2 5.8 to 3.0; round 3 2.7 to 1.4;
  round 4 1.4 to 0.2.

So a top-three 2027 pick sits with the best veterans (1.01 at 17.1 against Bijan Robinson's 16.9), a mid 1st near
Malik Nabers (10.4), and the gap from 1.06 to 1.12 is smaller than from 1.01 to 1.06. KTC's two pick values in its top
50 sit below what the TE+ line pays for their title odds: a 2027 mid 1st (8.2) at 5,495 against 6,149 on the line
(-654), a 2028 early 1st (11.6 inside 2027-31) at 5,552 against 6,757 (-1,205). That line was fitted on veterans and
runs only to KTC's top 47, so read it loosely. Limits: nine classes, so the top spots rest on
a few stars (McCaffrey, Barkley, Allen, Mahomes); nothing about the 2027 class's strength; the 2028 order rests on a
projected 2027 season.

## TE+ as the base (Colin: one TE premium is the fairest match for Super Dynasty's +0.75 a catch)

KTC applies its TE premium in the browser (a cookie picks the tier), so a page fetch only gets the no-premium values.
`compare_ktc.tep_value` applies the formula in KTC's own site script (processTEPLab): TE+ = 1.1 x base + 250 x (rank /
list length) + 50, capped at 9,998; other positions keep their values. Bowers 7,955 -> 8,804, McBride 7,025 -> 7,786,
Loveland 5,612 -> 6,244. Not yet checked against the live TE+ numbers (that needs the page in a browser).

Results (43 veterans; rookies left out), no premium -> TE+:
- TEs against WRs at the same five-season title odds: -867 (se 577) -> -126 (se 578), so in line. KTC per point of
  five-season title odds: TE 414 -> 459 (WR 616, QB 567, RB 498 unchanged). RBs -399 -> -402 (se 371), QBs +88 -> +87.
- One line for all four positions: KTC = 4,740 + 170 -> 4,683 + 179 x five-season title odds (R2 0.51 -> 0.55).
- Gaps to that line: McBride -1,481 -> -859 (still cheap), Bowers 0 -> +738 (now dear), Loveland -597 -> +15. The rest
  barely move. Furthest above: Caleb Williams, Justin Jefferson, Bijan Robinson, Josh Allen, Jahmyr Gibbs, Jaxon
  Smith-Njigba, Ja'Marr Chase, Malik Nabers, Brock Bowers, Matthew Golden. Furthest below: Puka Nacua, De'Von Achane,
  Ashton Jeanty, Christian McCaffrey, George Pickens, Bucky Irving, Trey McBride.

## The first run, no premium

- One season at current form: at the same title odds and age, KTC priced backs about 1,100 below receivers (se 460).
- Five seasons with aging: the gap is about 400 (se 370), within noise; QBs +90 (se 330). KTC per point of five-season
  title odds: WR 616, QB 567, RB 498 (TE 414). One line: KTC = 4,740 + 170 x five-season title odds.
- Furthest below the line then: Puka Nacua (23.8 five-season title odds against Smith-Njigba's 22.8, for 2,940 less),
  De'Von Achane, Trey McBride, Ashton Jeanty, Christian McCaffrey, George Pickens, Bucky Irving.

## Limits

Production, age and games only (no team, quarterback, contract or draft capital, so Jefferson's down seasons count in
full and 2026 rookies rest on their first games); five seasons undersell the very young, quarterbacks most; two players
on one team don't add their title odds in full, which is some reason for a premium on stars; KTC's top 47 only.
