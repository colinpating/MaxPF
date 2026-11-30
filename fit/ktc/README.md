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
