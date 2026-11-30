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
- `pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt]`: every 2027 and 2028 pick in both
  leagues, in the same title odds (below). Output:
  `pick_values_2026-11-29.json` (each spot's value by season, and each pick's owner, odds of where it lands and value);
  roster_titles.py adds the picks to the page when the file is beside it.

## Draft picks

A pick is worth the title odds its player adds over his first seasons inside 2027-31 (five for a 2027 pick, four for a
2028 pick). A pick's spot follows the MaxPF page's odds of each team's draft slot (now.probs for 2027, next.probs for
2028; both leagues draft the same order every round).

- 2027 picks (Colin: use the prospect model): the prospect model's three-season projection for the 2027 class
  (data/prospect_model_2027.csv, points above the league's measured level), in the consensus rookie order
  (data/rookies_2027.csv), averaged over 4,000 simulated drafts in which a player's spot strays from his average rank
  by 0.5 + 0.2 x that rank. Seasons 4 and 5 come from past rookies at the same position (top four rounds of the
  rebuilt drafts below): against their first three seasons, seasons 4-5 added QB 0.59, RB 0.60, TE 0.94, WR 0.72 in
  Super Dynasty. Players the model has no projection for take the past average at their position and projected NFL
  slot. On past classes (2013-23) the model was about right on average and about 10% low on its 20 highest
  projections at QB, RB and WR.
- 2028 picks (no class to project yet): past rookie drafts rebuilt from the NFL classes of 2013-2021 (five seasons of
  results each). Each class's QBs, RBs, WRs and TEs, at the position they were drafted at (nflverse draft_picks; the
  players file lists today's, so Cordarrelle Patterson shows as an RB there), go in the order real rookie drafts give
  their position and NFL draft slot: a kernel in log pick, by position, fitted to FantasyPros' post-draft consensus
  rankings of the 2021-2025 classes (`rookie_ranks.py` -> `rookie_ranks_2021-2025.csv`, from DynastyProcess's archive of
  FantasyPros rankings: 1QB rookie rankings for Die Nasty, rookies within the superflex dynasty rankings for Super
  Dynasty). Values by spot are averaged over the nine classes, smoothed over neighbouring spots (locally linear, 2.5
  spots, so the first spots aren't pulled toward the middle) and kept from rising down the board. The rebuilt 1.01s in
  Super Dynasty: Tavon Austin, Sammy Watkins, Todd Gurley, Ezekiel Elliott, Leonard Fournette, Saquon Barkley, Kyler
  Murray, Joe Burrow, Trevor Lawrence. (The first version ordered each class by what its position and NFL slot were
  worth on average, which put Eric Ebron, Kyle Pitts, Daniel Jones and Patterson at 1.01; Colin caught it.)

Five-season title odds by spot (`pick_examples_2026-11-29.txt` lists who goes at each 2027 spot and the past rookies
behind each spot of the rebuilt drafts):
- Super Dynasty, 2027 class by the prospect model, round 1: 17.1 10.2 8.0 7.6 7.1 6.6 6.1 5.8 5.7 5.6 5.6 5.5; round 2
  5.5 to 3.0; round 3 2.7 to 2.1; round 4 2.0 to 1.4. Past classes, round 1: 21.3 17.6 14.8 12.7 11.2 10.2 9.6 9.2 8.8
  8.5 8.0 7.5; round 2 6.8 to 2.7; round 3 2.7 to 1.5; round 4 1.5 to 0.2.
- Die Nasty, 2027 class: 19.7 13.8 11.4 7.2 6.6 6.5 6.4 6.2 6.1 5.9 5.7 5.4; round 2 4.8 to 2.5; round 3 2.4 to 1.9;
  round 4 1.8 to 1.2. Past classes: 23.4 19.5 16.5 14.0 12.2 10.8 9.7 8.8 7.9 7.2 6.6 6.1; round 2 5.8 to 2.6; round 3
  2.4 to 1.6; round 4 1.6 to 0.4.

So the prospect model sees the 2027 class as Jeremiah Smith (17.7 in Super Dynasty, about Ja'Marr Chase's 19.3) and
then a thinner group than an average class: its 1.02 to 1.05 run 7 to 10 against 11 to 18 for past classes, partly
because the mocks have no back in the NFL's first 25 picks (five of the nine past classes had one in the top 15). After
1.01, a 2028 1st is worth more than a 2027 1st at the same spot. KTC's two pick values in its top 50 sit below what the
TE+ line pays for their title odds: a 2027 mid 1st (6.4) at 5,495 against 5,835 (-340), a 2028 early 1st (13.6 inside
2027-31) at 5,552 against 7,110 (-1,558). That line was fitted on veterans and runs only to KTC's top 47, so read it
loosely. Limits: the 2027 class's NFL draft slots will move its values in April; nine past classes, so the top spots
rest on a few stars (Elliott, Gurley, Barkley, McCaffrey, Chase); FantasyPros' rankings start with the 2021 class, so
the order of older classes is inferred from how 2021-25 drafts treated each position and slot; the 2028 order rests
on a projected 2027 season.

## Two-for-ones: trades scored through both lineups

Colin asked whether KTC-style two-for-one adjustments make sense in the title-odds framework. Mostly they patch KTC's
own scale: its values don't fall to zero at a waiver-level player (the TE+ line crosses zero title odds at about 4,700),
so adding up KTC values overrates quantity by about that much per extra player. Title odds are measured above a
waiver-level player, so adding them up already discounts depth. What adding up misses is the lineup: whether each
incoming player would start for the team getting him, and who fills the spot a departing starter leaves.

So the page scores a trade through each team's lineup (page/template.html, teamValue and lineupDelta): every season
2027-31, the best lineup the league's slots allow (Super Dynasty QB, 2 RB, 2 WR, TE, 3 flex, superflex; Die Nasty QB,
2 RB, 2 WR, TE, 2 flex; picks fill flex spots), from each player's title odds that season, before and after the trade;
the four best backups count a quarter of their value for the weeks they fill in, deeper backups nothing. The headline is
your lineup's change over 2027-31; the plain sum and the partner's lineup change (one partner only) sit beside it.
Example, Jeanty + Olave for Nacua in Super Dynasty: players -1.0, your lineup +1.3, hnlzack's lineup -3.7. Olave + Rice
for Nacua: players +8.8, your lineup +12.4. Jeanty for Pickens + Higgins: players +7.7, your lineup +0.6. Rosters
stay as they are for all five seasons, and the bench shares are a judgment, not a fit.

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
