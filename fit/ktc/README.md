# KTC against title odds over the next seasons (Nov 29, 2026)

Colin asked whether KeepTradeCut reflects positional differences. The scripts ran from a scratch folder (/tmp/nfl/ktc)
with nflverse weekly data in /tmp/nfl/raw; their inputs and outputs are kept here, dated.

- `ktc_sf_top47_2026-11-29.csv`: KTC's dynasty rankings as a page fetch serves them: Crowdsourced Superflex, .5 PPR, TE
  premium off, its top 47 players (the page serves no more without its own scripts; picks left out).
- `dynasty_title.py`: each player's value 1-5 seasons ahead from comparable players at his position, seasons 2013-2025,
  weighted by closeness in points a game (last three seasons, 3:2:1), age and share of games played; outcomes valued at
  Colin's superflex measured levels (QB 14.80, RB 9.02, WR 9.78, TE 9.09 with the TE premium), title odds at the
  replays' 0.0712 per 100 points. Held out by base season 2016-2022, its three-season projection ranks players at 0.66
  against 0.58 for holding the last seasons flat (QB 0.62 and 0.63, RB 0.64 and 0.55, WR 0.72 and 0.62, TE 0.60 and
  0.53). Output: `dynasty_title_2026-11-29.csv`.
- `compare_ktc.py`: recalibrates each position, and each age band within it, on that held-out check (it under-projected
  players under 24 and over-projected backs and receivers past 30), then sets KTC against the projections. Output:
  `ktc_vs_dynasty_title_2026-11-29.csv`.

Results (43 veterans; rookies left out):
- One season at current form: at the same title odds and age, KTC priced backs about 1,100 below receivers (se 460).
- Five seasons with aging: the gap is about 400 (se 370), within noise; QBs +90 (se 330). KTC per point of five-season
  title odds: WR 616, QB 567, RB 498 (TE 414, against KTC's no-premium TE values). One line for all four positions:
  KTC = 4,740 + 170 x five-season title odds, R2 0.56.
- Furthest above that line: Caleb Williams, Josh Allen, Bijan Robinson, Jahmyr Gibbs, Justin Jefferson, Jaxon
  Smith-Njigba, Ja'Marr Chase (the top of KTC's scale runs steeper than title odds), then Malik Nabers and Matthew
  Golden. Furthest below: Puka Nacua (23.8 five-season title odds against Smith-Njigba's 22.8, for 2,940 less), De'Von
  Achane, Trey McBride (with the TE premium), Ashton Jeanty, Christian McCaffrey, George Pickens, Bucky Irving.
- Limits: production, age and games only (no team, quarterback or pedigree, so Jefferson's down seasons count in full);
  five seasons undersell the very young, quarterbacks most; two players on one team don't add their title odds in full,
  which is some reason for a premium on stars.
