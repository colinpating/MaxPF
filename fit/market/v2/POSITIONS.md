# What changed in dynasty prices?

December 19, 2026 · Standard KTC and DynastyProcess (DP) · Last common snapshot December 18 · NFL through Week 14

[Read the WR and TE audit](POSITION-REVIEW.md) for the dated methodology, calendar and player checks and the previous closing gaps.

**Start with receiver depth when looking for a trade partner.** In both leagues the model puts more money on the 12 most expensive receivers than a proportional share of KTC prices would buy. The other receivers more than erase that advantage. A manager who needs a starter might take an established WR for a higher-upside back or a pick. A pile of backups probably won’t buy a star. Check the actual ask and the player's route to touches.

**Descriptive only.** A trade recommendation drawn from these patterns is Low confidence under [DESIGN.md](DESIGN.md), with zero trading costs. No new direction was registered or confirmed on fresh seasons. An overlapping earlier lead stays at most Provisional. No Holm pass, executable evidence for these contrasts, or Medium or High card. The history ledger on `codex/research-process` already lists these prices and replay seasons as used. The January 2026-season checks remain sealed.

## Prices versus the money they represent

These are the December shares of the same player and pick pool. A positive dollar gap means the model puts **more** value on the position. Each entry gives the gap per team and its 95% player-mix range. There is one budget per scenario. We allocate the sum of estimated marginal winnings in proportion to board prices and subtract that allocation from each position’s model dollars, then divide by 12.

|Position|SF KTC %|Model at 1.25 %|Gap at 1.25|Model at 1.00 %|Gap at 1.00|1QB KTC %|Model at 0.50 %|1QB gap|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|QB|16.7|16.0|−$29 [−131, 84]|16.1|−$22 [−126, 92]|11.5|11.3|−$5 [−77, 69]|
|RB|23.1|25.5|+$99 [−55, 265]|26.4|+$134 [−25, 305]|25.2|31.4|+$213 [32, 408]|
|WR|35.2|24.8|−$431 [−588, −264]|25.6|−$394 [−553, −223]|37.2|27.0|−$348 [−516, −171]|
|TE|11.3|16.2|+$204 [76, 346]|14.1|+$116 [4, 243]|11.8|11.2|−$19 [−102, 75]|
|Picks|13.7|17.5|+$157 [111, 204]|17.7|+$166 [120, 213]|14.4|19.0|+$160 [109, 208]|

SF 1.25 holds the current league rule constant. SF 1.00 is the approved Redux pricing rule for **every** season. If only 2027 gets 1.25, stitching the first annual contribution onto the later 1.00 contributions puts TEs at 14.8%, +$143 [27, 272]. Die Nasty has no scoring switch. Both boards use standard SF or 1QB quotes. The premium comparison measures the effect of Colin’s settings against those boards.

The SF 1.00 and 1QB totals are $49,513 and $40,984 in discounted marginal contributions. Players can compete for the same lineup spot. Summing separate insertion values does not produce a prize pool or a promise that the dollars can be collected. The bands reprice 10,000 paired resamples within position (same assets for model and market, seed 191219), fixing the roster counts and all 48 rights. These are **composition sensitivities**. They omit model error, league dependence, contract news and future injuries. Even a band entirely on one side of zero doesn't prove an edge.

**What drives the WR gap?** At 1.00 the top 12 by KTC add +$248 per SF team relative to their allocation. WR13 onward contributes −$642. The same split in 1QB is +$273 and −$622. Two checks on market shape and roster depth follow.

- Keep every KTC rank, give each rank the corresponding sorted model price, average ties, and repeat. The WR gap remains −$371/−$453 and the RB gap +$188/+$208 (SF/1QB). SF QB moves from −$22 to −$222. Conclusions about QB depend much more on the shape of the price curve. On DP the raw SF QB gap is −$510.
- Exclude five taxi slots per team or add two IR spots. SF WR stays between −$407 and −$345 and RB between +$136 and +$149 across those two alternatives. In 1QB they run −$368 to −$313 and +$217 to +$225.

## What made football sense?

Same-month comparisons below avoid moving between the spring draft and the season. KTC values are estimates where quotes are missing. Ratios use each position's rank on that board divided by WR12. A rank can represent different players each month.

|Format and August|QB %|RB %|WR %|TE %|Picks %|QB12|RB12|WR24|TE6|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|SF 2021|18.9|26.0|34.1|9.4|11.6|1.04|1.05|0.86|0.84|
|SF 2024|18.4|22.6|36.4|10.1|12.5|1.11|0.78|0.80|0.76|
|1QB 2021|11.6|29.1|38.2|9.8|11.2|0.60|1.08|0.85|0.83|
|1QB 2024|12.3|24.9|38.7|10.8|13.3|0.77|0.85|0.85|0.80|
|SF Dec 2026|16.7|23.1|35.2|11.3|13.7|1.00|0.88|0.82|0.79|
|1QB Dec 2026|11.5|25.2|37.2|11.8|14.4|0.73|0.91|0.87|0.83|

**Running backs fell too far for teams trying to win soon.** The 2020–21 drop had some basis. Between those August vintages the model's lifetime RB share fell from 30.3% to 26.8% SF and 37.6% to 32.9% 1QB. Five real seasons also fell from 32.7% to 30.9% and 36.7% to 35.0%. The decline went on at market even as playing time concentrated. The average team’s leader took 55.7% of its RB carries through Week 14 in 2021, 62.8% in 2024 and 63.1% in 2025. That weakens a broad committee explanation. RB12 has since recovered some ground. In the complete SF captures RB12 went from 1.07 WR12 in October 2021 to 0.77 in January 2025 and 0.85 in December 2025.

**Receivers had a real run followed by a reversal.** SF WRs in the August 2023 book earned 34.2% of that season’s money. That fell to 30.1% in 2024 and 26.0% in 2025. The corresponding 1QB path was 35.3%, 31.5%, 28.1%. Managers may reasonably pay for longer careers, tradability and the chance a young WR breaks out. The five-season window beginning August 2021 still paid WRs only 28.9%/29.8% versus 34.1%/38.2% in quoted share. The current gap also survives the model's career extension. Recent five-season windows have yet to mature.

**Superflex scarcity mattered, but the full QB premium was temporary.** Rushing yards and TDs supplied 16.5% of top-12 QB fantasy scoring through Week 14 in 2021, 24.3% in 2022, 23.2% in 2024 and 14.0% in 2026. That helps explain enthusiasm for dual threats. It doesn't guarantee a job or a rushing floor for QB12. From August 2021 to 2025 DP lifted SF QB share from 24.6% to 30.3%. KTC eased from 18.9% to 17.2%. The contemporaneous model went from 18.9% to 17.0%, while immediate realized share fell from 20.2% to 16.1%. DP's SF rise looks unsupported. KTC's cooling fits better. In 1QB the early DP discount narrowed from 6.4% in August 2019 to 12.0% now, much closer to the model's 11.3%.

**The TE premium buys actual separation.** For the same August 2025 SF book the modeled TE share was 18.3% at the then-current 1.50, 15.1% at 1.25 and 12.8% at 1.00. Replaying that season gives 19.6%, 15.9% and 14.6% respectively. The 2026 top three TEs averaged 98 more points than TE12 through Week 14 at 1.25 and 91 more at 1.00. Die Nasty’s 0.50 gap was 76. That supports paying for elite production in SF, with much less reason to buy every 1QB TE. The TE6 price slid to 0.53/0.60 WR12 in March 2025 and rebounded to 0.79/0.83. A common move across formats cannot be attributed to Colin's league rule.

**Draft excitement has a calendar.** Using only direct pick quotes, the same 2024 rights climbed from 12.5%/12.8% in August 2023 to 14.9%/15.5% in March 2024. The next class went from 12.5%/13.3% to 14.2%/15.0%. The 2026 class broke the pattern, from 12.7%/13.3% to 12.4%/13.5%. April's change of draft year is mechanical. Names becoming familiar and scarcity near the draft are plausible explanations. A voting board cannot show that a manager would actually pay those quotes.

### How quickly did the money arrive?

Each row averages five August books from 2021–25. The next draft is a year away and earns zero in the first season, so the opening percentages here use **players only**. The corresponding model column takes only the first annual contribution on those same assets. Replays use 1.00 SF and half PPR 1QB.

|Market, format and basis|QB %|RB %|WR %|TE %|
|---|---:|---:|---:|---:|
|KTC SF prices|20.8|27.8|40.0|11.4|
|Model SF first year|18.5|34.7|34.2|12.5|
|Realized SF|18.4|38.2|30.3|13.1|
|KTC 1QB prices|13.5|30.9|43.5|12.0|
|Model 1QB first year|13.0|42.1|35.3|9.5|
|Realized 1QB|14.2|43.0|31.3|11.5|

The model itself missed part of the rebound. August 2024 and 2025 SF forecasts put 32.6% and 35.5% of first-year value at RB. Those backs earned 40.9% and 43.3%. Keeping next-draft rights in the denominator, three-season RB returns on August 2021, 2022 and 2023 purchases rose from 30.8% to 34.0% to 38.0% SF and from 35.2% to 37.7% to 42.4% 1QB. The DP cohorts show the same direction. The overlapping windows are not independent experiments.

### Before offering a trade

For this player check only, use the actual published Week 14 prices and 2027 picks. Jaxon Smith-Njigba's SF quote carries about $960 of modeled lifetime value against $411 of the proportional KTC budget. His 13 games and a 17.1-point scoring level help explain the exception to the WR average. Trey McBride’s $819 versus $291 likewise depends on an elite 17.3 level. The market scale compresses all stars. Those dollar differences cannot be collected by trading away depth at its summed list price.

Jeremiyah Love’s $736 versus $256 rests on six games, pick three and a 53% prospect weight. Ty Simpson’s $29 versus $147 rests on zero games and only 8% remaining prospect weight. A real path to starts, injury status and team investment could change the interpretation of both. The model lacks a reliable explanation for every missed game. Verify the roster situation before treating either as an opportunity. The crowd's attachment to youth and the option to resell might be rational.

## What the charts measure

- Monthly end points, UTC, from the [daily KTC and DP archives](DESIGN.md#what-is-actually-available) and [24 dated SF captures](https://github.com/pstiehl/Dynasty-Football-Model/tree/4543b3bf55c468b7ca02b56197e05b381f467194/data/consensus/history). Use the last available publication. DP starts in February 2019 for 1QB and October 2020 for native SF. Suppress incomplete and over-45-day-old boards. That leaves 90 and 73 DP months. KTC gives 81 months in 1QB from April 2020, 80 in SF from May. April SF has no QBs. Both use complete November 30 and December 18, 2026 Desk captures. No historical TE+ feed.
- Each source prices its own top 300 SF or 288 1QB players, with identical names for that source's model and realized comparisons. Twelve teams carry 10 skill starters + 10 bench + 5 taxi in SF or 8 + 11 + 5 in 1QB. K, DEF and conditional IR spots are outside the main pool. Add the first 48 rights in the next NFL draft separately. Both leagues have a fifth round, but KTC has no comparable fifth-round history. Use exact quoted slots, four seats per early/middle/late band or a generic round price. Roll at NFL draft completion. Exclude incoming players while the corresponding rights are still in the book.
- The daily file has 464 player columns. Fill only missing assets from the most recent eligible DP board, matching the price percentiles of players quoted on both sources that day. Use up to 90 days of lag for this bridge only. SF before October 2020 uses a flagged two-QB proxy. No later KTC price or return fills a gap. The JSON includes raw survivor-panel shares, direct counts, lag, full SF captures and separate DP series. Some dependence on DP remains.
- Against 24 full SF captures the mean absolute player-only QB/RB/WR/TE share errors in percentage points are 1.04/1.34/0.61/0.36 raw and 0.37/0.41/0.49/0.26 after filling. Eight recent refreshes per format give 0.45/0.17/0.64/1.19 SF and 1.31/1.43/1.12/1.24 1QB. Those are repeated dates over three weeks. Older 1QB coverage is unverified. Estimated pick shares missed by 1.90/2.54 points on the recent refreshes. Just 38 monthly observations per format have direct full pick pricing. Avoid reading small movements as signal.
- A visual check exposed February spikes inherited from DP when no KTC pick quote existed. DP’s 4.01 went from 0.5% to roughly 25% of 1.01 in SF in early 2022. Leave DP untouched. After seeing this break, flag months where 4.01 exceeds 5% of 1.01. For an unquoted KTC ladder only, take the last non-flagged month-end DP ladder for the same class within 45 days, mapped at the current player exchange rate. This affects February 2022 and February 2023. The SF estimates change from 19.5% and 18.7% to 12.7% and 13.2%. The corresponding 1QB estimates move from 16.3% and 16.5% to 12.3% and 12.9%. The original shares remain in `unadjustedKTC`. This descriptive repair did not select any trade rule.
- The observed-rule series uses season settings from the six available league histories, starting in calendar 2025 for SF and 2023 for 1QB. Exact intrayear rule-change dates are unavailable. Each series holds the applicable scoring constant over the forecast. Older months show only hypothetical rule comparisons. SF 1.50 extends the paired 1.00 and 1.25 reception difference in the 150-deal clean replay, including an approximation to pregame projection changes. Only the separate published-price check at 1.25 adds the paired change to each published Week 14 annual player and pick price with a zero floor. The historical population ratio and pre-2015 payout archive remain common within format. The site always holds one rule fixed across the entire chart and its replay. The optional historical settings series stays in the export for audit.
- [NFL weekly data](https://github.com/nflverse/nflverse-data) close 12 hours after the last scheduled weekly kickoff, capped at Week 16 through 2020 or 17 afterward. NFL kickoff rolls the first purchased season. At each cut refit the cash replacement thresholds and PAR conversion using only settled seasons from 2015 onward. Refit the four NFL components, low-price discount, annual prospect labels, career kernel and historical slot ordering on available history. Apply the fixed smooth blend and five annual contributions with one hybrid extension, $37 per value point and 8% per year. Picks incur an extra year of discount if drafted after the first paid season. Use the generic ladder every month. The published Week 14 quotes with specific 2027 rights are a separate check. This is a dated refit, with a historical rookie-rate fallback in 2019 and recomputed cohort scales, so it need not exactly reproduce a weekly publication. Unpriced players count as zero, with at least 97.5% of quoted value covered. Brandon Aiyuk is the only missing current KTC projection in each pool.
- These are dated reconstructions using today's model design. Earlier research informed its choice of features and weights. Removing later annual outcomes reproduced 12,846 player and 540 draft-slot vectors exactly across the three fixed scoring scenarios at the 2018 close, 2023 Week 3, 2024 close, 2025 Weeks 4 and 17 and 2026 Week 14. Five unmatched historical names per format are omitted from slot-order training in 2016–18. All 48 settlement slots used in completed windows matched. That checks settlement leakage. It cannot undo retrospective design.
- Realized means signed marginal payout in the clean team replays on actual NFL results. Count $3,700/$1,250/$500 and $40 per regular-season high, with exits at zero. Settle rights by the player in each consensus slot, August DP through 2020 and the archived format-specific rookie rankings afterward. The early SF settlement proxy is two-QB. No later name enters an opening quote. Follow each opening basket for 1, 3 and 5 full seasons, discounted from its first year. Show only windows completed by 2025. The 2026 NFL input ends at Week 14. No realized lifetime result is claimed.

## Reproduction

Start from the external [trade study caches](TRADES.md) with the matching private prospect checkout at `26e32b7`. Use a new external T directory for this run, R for the previous trade-board cache, S and O for the original replay and active inputs, F for the SF trade-adjusted study and LOWER for the matched 1.00 replay tree. Keep every input, identifier and intermediate outside the public checkout.

1. Run `nice -n 10 python fit/market/v2/pos_replay.py`, then the private pos_history.py and audit_pos_history.py instructions.
2. From this directory run `nice -n 10 python pos_boards.py`, `nice -n 10 python positional.py` and `nice -n 10 python pos_audit.py`. Run the private pos_fixed.py for the holdover check. The two public JSON files contain only aggregates. The former uses the eight Desk snapshots retained in the local Git history. A shallow checkout missing those blobs must restore them before reproduction.
3. Run `nice -n 10 node positional/preview.cjs /home/claude/design/v4 /home/claude/design/poshist`. Serve the latter folder locally and open `positional/`. This stages the existing D3 and fonts with their licenses and checks the display at 390 and 1280 px. Nothing is published.
