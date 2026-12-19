# Can the Desk identify a better player at the same price?

[December 19 amendment and current Desk results](no_cost/README.md). The original 3% analysis follows.

**December 19, 2026 · No card qualifies.** Three rules, three claim types and two formats gave 18 slots. None reached Medium or High. The strongest lead is the 1QB model disagreement signal for next-season winnings. It earned **$17.19 per swap after friction** in replay, positive in all seven seasons. Its player-cluster range includes a loss, and its Holm-adjusted p-value is .057. It is worth tracking prospectively.

[Design committed before scoring](DESIGN.md) at `3fe78cc`. Only the December 19 rules govern. No reversal of a losing direction, additional screen, threshold change or grade for a descriptive slice. The other 11 hypotheses were dropped at registration. The comparisons use DynastyProcess (DP). We found no eligible full KTC opening and closing pair among the 24 full SF captures, and no full historical 1QB series. The daily survivor panel cannot support a KTC claim.

## What was tested

- **H1, disagreement.** At similar cost, buy the player the dated model ranks higher relative to DP. A positive signal means the market rank number is larger than the model rank number on common players. Incoming rookies are excluded. The ranked forecast contains five discounted annual prices with the years 6+ adjustment and continuous prospect blend. It uses the preceding Week 14 information set. The model has no updates for new spring injuries or team changes.
- **H2, offseason reversal.** Buy the player who rose less or fell more from May to August on DP. Both players must be in both top 180s.
- **H3, relative age.** Buy the older player after subtracting each position's median age on the August board. This overlaps the first study's age search. All age results are Provisional even with strong evidence in the opposite direction.

The unit is one swap per pair. The alternative costs within 5% on the August board, except in the separate execution test that requires an actual exchange and checks the last price before it. Season means get equal weight. A forecast date or an additional league does not create another NFL season. Decisions within a season are disjoint for each board rule. The comparison allows the same player to reappear in later seasons and clusters both legs by identity. Overlap between rules and formats precludes adding their counts.

## Results after one concession

Winning measures incremental payout dollars in the purchased season. Market measures one-year relative quote change in percentage points of the outgoing August value. Execution uses the observed exchange as the entry and subsequent quotes as the marks, also in percentage points. Costs are 3% of outgoing value, converted to dollars for winnings using the registered prize-pool proxy. One swap of 1% of the top-180 quote pool costs $7.77 for a 14-week regular season. The actual mean fees were $4.19–$4.62. These are assumed costs. No archived spread data establish them as observed bid-ask costs.

Each interval is paired and uses 20,000 draws. Holm adjusts the two-sided season tests across six slots per claim, with absent tests assigned p=1. Both 95% intervals must clear zero as well. A dash means too few observations for a useful estimate. The two-trade season interval only spans the two realized differences.

### Winning edge in dollars

|Rule|League|Pairs scored|Positive seasons|Net|Season 95%|Player 95%|Holm p|Grade|
|---|---|---:|---:|---:|---|---|---:|---|
|H1|SF|329|3/5|+8.38|-15.20 to 32.79|-26.54 to 43.19|1.000|Low|
|H1|1QB|457|7/7|+17.19|9.28 to 25.79|-6.58 to 42.92|0.057|Low|
|H2|SF|401|4/5|+2.92|-11.05 to 15.03|-28.79 to 35.10|1.000|Low|
|H2|1QB|561|2/7|-9.97|-19.56 to -1.17|-31.93 to 11.51|0.492|Low|
|H3|SF|387|3/5|+21.58|-1.50 to 44.65|-5.49 to 50.01|0.520|Provisional|
|H3|1QB|541|5/7|+10.31|-0.10 to 20.69|-12.58 to 33.74|0.497|Provisional|

### Market-value edge in percentage points

|Rule|League|Pairs scored|Positive seasons|Net|Season 95%|Player 95%|Holm p|Grade|
|---|---|---:|---:|---:|---|---|---:|---|
|H1|SF|320|3/5|+5.21|-8.96 to 19.38|-28.68 to 45.87|1.000|Provisional|
|H1|1QB|449|5/7|+2.68|-9.29 to 13.98|-28.33 to 30.66|1.000|Provisional|
|H2|SF|393|2/5|-4.31|-16.03 to 9.25|-34.72 to 30.72|1.000|Low|
|H2|1QB|553|1/7|-26.63|-42.21 to -12.70|-55.83 to 3.89|0.094|Low|
|H3|SF|379|1/5|-28.28|-39.78 to -12.75|-60.81 to 6.76|0.104|Provisional|
|H3|1QB|533|0/7|-40.36|-56.98 to -25.68|-73.34 to -7.17|0.021|Provisional|

### Executable edge in percentage points

|Rule|League|Pairs scored|Positive seasons|Net|Season 95%|Player 95%|Holm p|Grade|
|---|---|---:|---:|---:|---|---|---:|---|
|H1|SF|1|1/1|+10.93|—|—|1.000|Provisional|
|H1|1QB|0|—|—|—|—|1.000|Provisional|
|H2|SF|2|1/2|-16.09|-43.12 to 10.93|—|1.000|Provisional|
|H2|1QB|0|—|—|—|—|1.000|Provisional|
|H3|SF|2|1/2|-16.09|-43.12 to 10.93|—|1.000|Provisional|
|H3|1QB|0|—|—|—|—|1.000|Provisional|

## What the evidence means

**Disagreement suggests an immediate benefit in 1QB.** On 457 pairs the model side earned $94.68 against $72.93 before a $4.55 concession. The hit rate was 52.2%. The year means were +$28.83, +$10.98, +$16.96, +$35.74, +$19.08, +$0.32 and +$8.45 from 2019 to 2025. Dropping one season gave +$14.10 to +$20.01. Dropping one player gave +$14.18 to +$18.86. Dropping a single player is a weaker check than resampling the whole player pool. The second replay draw gave +$17.41. Tighter 2.5% matching gave +$13.67 with a season interval of −$3.99 to +$31.68. SF had three positive seasons out of five and the leave-one-season estimates reached −$2.74. Its redraw was +$7.42. The redraw repeats the same history.

**The disagreement results do not establish a buy or sell rule.** The largest tenth of within-pair rank disagreements earned +$26.69 SF and +$34.20 1QB in replay but gave −29.44 and −5.73 points on resale. Each signed decile compares its members to their own actual matched counterparts, charging the fee from that side. The most model-favored decile earned −$12.60 SF and +$2.18 1QB, while the least favored earned −$44.64 and −$40.08. The two extreme deciles are not paired with each other. Intermediate deciles do not order reliably. The registered annual-quote check gave +$13.69 and +$16.09 but −22.93 and −11.81 points at resale. All these subsets are descriptive. No decile was selected after scoring.

**No reliable bargain in weaker offseason movers.** The 1QB direction was adverse for both mark and payout. Its payout season upper bound was −$1.17. Neither format supports adding that trade. Older players showed a trade-off between positive mean next-season dollars and lower resale. The older 1QB leg lost relative value in every season and its adverse mark survived Holm. We cannot turn this into a recommendation to buy youth after seeing the sign.

**Missing exits matter.** Market scores use complete pairs. A missing next-August listing alone cannot distinguish retirement from a missing quote. At H1 the missing rates were 1.2% vs 1.5% SF and 1.1% vs 1.1% 1QB. Zero-filling gave +7.94 and +2.81 points. Giving missing purchases zero and missing alternatives the highest quote gave −24.15 and −38.55. That stress test flips both signs, so the marks are Provisional. Even complete cases have intervals spanning zero. A second liquidation concession leaves +2.41 and +0.03. Profit cannot be inferred from a resale mark.

**Actual execution is the scarce observation.** The 114 fully cached 12-team league seasons contain 2,871 completed trades. Only 167 were one-for-one player swaps. Eighty occurred in September–November. Of these 67 had compatible TE terms and linked prior quotes. Require publication strictly before the exchange by timestamp and within 21 days. Only two distinct SF exchanges across the rules passed the signal and price requirements, neither with both legs resold in the covered window. Repeated appearances across H1–H3 are the same exchanges. There is no 1QB match. No execution test has four independent seasons or 20 players. A player-bootstrap draw lost at least one block 50–91% of the time. No league-cluster interval is defensible. Even the planning illustration at one trade a year over four years needed about 266 percentage points. The observed histories are too thin for an executable MDE at the required support. Without the 5% price limit H1 has 18 SF and five 1QB trades, with wide intervals. Dropping the limit changes the comparison, and there are no paired repeat sales even there. The cache stops in 2025, so 2025 exits in actual 2026 transactions are unobserved. No offer acceptance rate, repeatable exit or general Sleeper edge follows.

## Integrity and next check

* The [board audit](boards.csv) covers 2021–25 native SF and 2019–25 1QB. All opening August top 180s and the final August 28, 2026 marks link completely. A placeholder in the May 2025 board reduced linkage to 179/180 in each format. Use the first 180 identifiable players. Both archive panels rebuilt identically from 312 published releases. No rank-only data enter. The 2026 board closes 2025 only.
* The retrospective method covered 745/747 SF and 1,046/1,049 1QB nonrookie board observations. Model availability precedes pairing. Use the calendar reconstruction from RB study 4, including its shared as-of conversion for draft and NFL contributions. The live draft export has a separately calibrated rate. Using today's fitted draft rate historically would import later seasons. NFL fit labels and payout conversions end before the checkpoint year. Reconstruct prior targets before each draft, then compute sixth and seventh annual shares from fully observed cohorts. Removing later labels reproduced all 1,390 opening-vintage predictions exactly. Today's structural choices, blend coefficients and replacement levels were developed retrospectively. Actual historical Desk offers are unavailable for these seasons. No claim of pristine prospective testing.
* The December 2026 Week 14 exports check units and orientation only. All 371 linked player rows per format matched their discounted prices. The Desk floor, years and ordering were checked on 58 SF and 56 1QB comparisons. Positive model disagreement points toward buying, opposite to raw KTC minus fair. No 2026 NFL outcomes, Jan 6 scoring or locked forecasts were used or changed.
* Payout means use the cleaned replay file for each format, $3,700/$1,250/$500 and $40 per regular-season high score. SF TE catches earn 1.00, other catches and all 1QB catches earn 0.50. The independent 1,200-deal redraw uses the same NFL seasons and payouts. A missing player with no scoring-window offensive stat row earns zero. One two-way player had offensive production and no replay row in 2025. Drop the affected payout pair in each H2/H3 format, retaining market observations. The prior-price control uses the fitted marginal slope of replay dollars on normalized August price across all earlier native top-180 boards. It omits the first year, which has no prior slope.
* The registered release rule still applies. Medium needs both lower bounds positive, Holm ≤ .05, a positive mean omitting any year, the registered coverage checks and no clearly adverse payout. Winning also needs the independent redraw direction and execution needs league support. High needs both formats plus evidence unavailable when registered. Leave the Desk unchanged. Freeze the next calendar board and calls before their labels mature, keep retired players and exact publication timestamps, and cache future trade entry and exit terms. January can add 2026 payouts only for signals built from a pre-outcome August 2026 opening set. A one-year market test must wait for August 2027. Reapply the frozen rules. Withdraw on clearly adverse payout, broken coverage, changed scoring or failed independent refresh.

## Files and reproduction

The [full results](results.csv) include counts on both sides, fees, raw and net means, median transaction, hit rates, signed price differences, single-season fee, prior-price control, tighter matching, leave-one-block and leave-one-player ranges, exit bounds, redraw and grades. [Season blocks](blocks.csv) include every opening season, even empty execution cells. [Deciles](deciles.csv), [checks](checks.csv) and the [transaction census](sleeper.csv) contain aggregates only. Missing estimates are blank. Every year is scored without that year's outcomes entering its decision. The rules have no fitted market cross-season parameters. Earlier settled NFL seasons may train later model vintages. The leave-one-season estimates measure omission sensitivity.

Use external caches and one CPU thread. Set MARKETS to a cache with the [DP data repository](https://github.com/dynastyprocess/data) under dp, including Git history since 2018 and files at the commits named in releases.py. Keep the 24 archived SF captures under ktc from the source in DESIGN.md. Set D to a private workspace and RAW to the NFL parquet directory. Use the private companion at `bf84624` for D/run/model-*.parquet. Set C and S to the private transaction and discovery caches from [the active league study](../../active/README.md). Set REDRAW to the external [money study](../../money/README.md) replay folder with correct/sf_54000.csv and clean/1qb_54000.csv. Use the same historical league sample. None of these scripts needs manager identifiers in source or posts anything.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 10 python releases.py
nice -n 10 python study.py
nice -n 10 python -m pytest -q test_v2.py
```
