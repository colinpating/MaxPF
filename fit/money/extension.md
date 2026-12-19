# Should cash prices include years six to ten?

**Earlier proposal.** The [one-year follow-up](../longrun/README.md) supersedes this staging recommendation. The original review treated a significant miss against five observed seasons as a veto. That judged the longer price against a deliberately truncated outcome. Colin’s objective is discounted lifetime winnings. On the [registered comparison](extension-plan.md), use ten complete seasons for group errors and keep the original close-trade dollar test unchanged. Five seasons remain a diagnostic. This clarification came after the results. The recipe, samples, forecasts and intervals did not change.

Both close-trade dollar intervals include zero. Neither league shows a clear ten-year loss for veterans, rookies or slots, both aligned pools improve, both tilt gaps shrink and veteran SF QB bias stays negative. These are group tests. They do not promise gains at every position. SF veteran QB RMSE rises 6.402 → 6.460 [−.018, +.226]. Among aligned veteran and rookie QBs together it rises 6.404 → 6.508 [+.073, +.147]. Watch this group independently as the next base and class mature.

Prices and errors are in $37 units. The table gives RMSE and paired 95% change from whole bases or draft classes. Positive signed bias means overpriced.

|Format|Ten-year target|Five-year quote → extended|95% change|
|---|---|---|---|
|SF|Veterans|5.589 → 5.549|−.081 to +.017|
|SF|Rookies|8.410 → 8.430|−.057 to +.102|
|SF|Picks|9.788 → 9.747|−.115 to +.052|
|SF|Aligned pool|6.208 → 6.169|−.049 to −.024|
|1QB|Veterans|5.034 → 4.991|−.095 to +.022|
|1QB|Rookies|7.986 → 8.000|−.055 to +.099|
|1QB|Picks|9.441 → 9.403|−.105 to +.077|
|1QB|Aligned pool|5.842 → 5.797|−.071 to −.017|

Across aligned players in SF, RB minus WR bias falls from +.576 to +.359 and RB minus QB from +1.548 to +.772. In 1QB those changes are +.595 to +.387 and +1.202 to +.756. SF veteran QB bias moves from −.854 to −.263, though QB RMSE edges up. SF and 1QB five-season rookie errors on those same classes rise from 6.197 to 6.313 [+.030, +.202] and 6.165 to 6.252 [+.004, +.167].

The [original close trades](plan.md) hold peers fixed and use the adjusted payout model as control. Across 529 matched rookies in each format the change per call is +$0.94 [−3.99, +5.45] SF and −$0.39 [−3.49, +2.52] 1QB. Restricting to 2017–21 gives +$2.50 and +$0.57, both unresolved. The 1QB $37-unit tier from 7 to under 15 loses $23.61 [−31.36, −14.51]. This is a diagnostic subset.

## Rookies and relative pricing

Run explore/payout/extension_review.py in the private prospect study. Use all 366 players in 2012–16. Each bracket below is a paired 95% change, applying the same whole-class draw to both sides. The five classes give 3,125 ordered resamples. Signed bias is prediction less realized payout in value points.

|Measure|SF|1QB|
|---|---|---|
|Rookie RMSE|8.410 → 8.430 [−.057, +.102]|7.986 → 8.000 [−.055, +.099]|
|Rookie bias|−.585 → −.332 [+.213, +.294]|−.427 → −.193 [+.198, +.271]|
|Rookie minus veteran bias, aligned|−.986 → −.731 [+.181, +.324]|−.900 → −.658 [+.164, +.301]|
|Rookie minus veteran bias, similar prices|−1.026 → −.755 [+.226, +.322]|−.910 → −.660 [+.191, +.298]|

The secondary 10,000 player resamples within draft-round groups give rookie RMSE changes of [−.078, +.137] SF and [−.088, +.131] 1QB. Bias changes are [+.219, +.288] and [+.204, +.267]. The matched check uses all 217 rookies entering in 2014–16. Pair with veterans of the same start within one point or 25% of the rookie midpoint, whichever is larger, using the midpoint of old and adjusted prices for each player. Average peers first. Resample all players together by start, just 27 ordered draws. The correction narrows persistent rookie underpricing without eliminating it.

|Ten-year rookie bias|SF|1QB|
|---|---|---|
|QB|−1.044 → −.549|−.291 → +.009|
|RB|−.138 → +.005|−.013 → +.178|
|WR|−.840 → −.597|−.778 → −.519|
|TE|−.281 → −.054|−.378 → −.192|

Removing the career term restores every original five-year prediction. In squared points the five-year rookie MSE increases by 1.449 SF and 1.088 1QB. The mean squared size of the price change explains .286 and .228. Its interaction with existing errors explains 1.164 and .860. So the entire difference comes from the adjustment, but most arises because increases land on quotes already high for five seasons. The replayed years six to ten average 1.005 and .836 points, while the prices rise by .253 and .234. On identical players, scoring those extra years offsets 1.100 and .868 squared points, or **76% and 80%** of the five-year penalty. This follows from twice the mean of the price change times the realized tail. The remaining error differences span zero. The 1QB RB shift also shows a genuine ten-year calibration risk. This relative factor redistributes value on today's scale. It is not an additive estimate of all money earned after year five.

## Week 14 staging

Refit the selected recipe after evaluation on 8,715 complete player starts per format through 2016, with payouts through 2025. The public career.json contains age curves and leave-player-out curves for the 43 overlapping current NFL players. Private historical boards withhold their own class. Keep the annual PAR and rate fits unchanged. Apply one multiplier after the small-season correction. The same factor weights each of the five annual price contributions. The page discounts them once. The most recent prospects and 2027 picks arrive already scaled. Later drafts and missing board players use the scaled historical fallback. The numbers represent relative career prices in units based on $37, not literal annual receipts.

|2027 pick, discounted five weights|SF|1QB|
|---|---|---|
|1.01|18.61 → 22.02|17.65 → 21.08|
|1.06|7.45 → 8.67|6.45 → 7.44|
|1.12|5.62 → 6.48|4.22 → 4.83|
|2.06|4.22 → 4.84|3.14 → 3.58|

|Largest absolute roster moves|SF|1QB|
|---|---|---|
|QB Brock Purdy|14.9 → 17.7|9.1 → 10.7|
|RB Jahmyr Gibbs|27.3 → 24.6|28.2 → 25.7|
|WR Carnell Tate|18.2 → 21.1|17.3 → 20.4|
|TE|Harold Fannin Jr. 14.0 → 15.4|Brock Bowers 16.2 → 17.6|

With the same December 18 KTC snapshot and the market curve refitted, mean absolute gaps move 646.3 → 645.2 on 304 matched SF players and 686.0 → 687.7 on 289 in 1QB. Signed market minus fitted gaps move +110.0 → +82.4 and +200.2 → +184.3.

### Release checks

Rebuilt from raw Week 14 inputs and independently from the published, frozen comparison columns. All 620 one-method players in each format reproduce the published annual prices times one factor. Picks, roster JSON, page, summary and all six Desk reports matched byte for byte before the final wording change. The legacy 1QB reconstruction changed one position for a player with no current games and three unused values by .01 for players below four games. Stage the version preserving the published comparison inputs. Verified the four prospect exports retain all PAR values and change only league prices and their weights. The saved simulation keeps its historical draft results. The hub copy refreshes the associated tank prices.

## Reproduction and limits

Use [the prior grid](../lifetime/longrun-plan.md). Both selection windows pick relative smoothing with a one-year Gaussian width and prior mass 50. The mean normalized development MSE is .98955. Evict the subject's own histories from the numerator and denominator. Train the factor on veteran bases 2001–12 excluding 2012 entrants, plus 2008–11 classes. Hold out 2013–15 veteran bases and 2012–16 rookie classes. The prospect PAR model holds out all five classes together and uses both earlier and later training classes for the underlying forecast, with nested class calibration. Also fit the underlying model on 2008–11 alone. Use entering September age, 1.00 SF TE throughout, the current payout thresholds, rolling veteran fits, and actual replay money including losses discounted at 8%. Picks average the same 4,000 draws per draft. Pick position rows condition on position ultimately drawn. Slots have no known position. Aligned pool includes slots and their underlying players, weighted one per row. Three aligned starts and five draft classes are scant evidence. The secondary holdout overlaps development.

Use the [older replay builder](old_payout.py) with the active study's compiled replay libraries, roster and schedule inputs, S and O separate scratch folders, RAW pointing to the extended archive and OUT to scratch. Pass the historical NFL draft CSV. Use 240 allocations per year and format with SF rebalancing and 1QB ancillary scores sampled from 2015–19. Before 2008 use the prior season plus drafted players, updating on earlier weeks only, assuming three weeks of activity carryover. Injury reports start in 2009. From 2015 use the money study's joint redraws and verify fitted inputs against both published cash files. Run the private prospect explore/payout/extension.py tune then test with the original money study paths, LIFE pointing to the extended panel folder and STUDY to the redraw folder. Only aggregates leave the private study.

[Errors and position biases](extension-errors.csv), [paired dollars](extension-dollars.csv), [sensitivity](extension-checks.csv), [selection](extension-grid.csv). Live is current pricing, clean is the winning extension, fix restricts factor training to completed ten-season labels before the base. Player intervals resample within draft groups. Calendar restrictions apply to the factor only. Cohorts overlap in calendar time and the roster-era replay calibration itself uses later years. These are historical holdouts, not fully prospective trials. Restricting factor inputs to starts from 2008 reduces five-year rookie losses to +.077 / +.064 with ranges across zero. Restricting factor training to fully elapsed labels leaves mostly much older players and reverses the pooled ten-year improvement. SF goes 6.208 → 6.243 [+.021, +.044] and 1QB 5.842 → 5.854 [−.015, +.053]. Neither sensitivity was the registered winner.

On 2015–21 starts alone the five-year changes span zero for each source. Applying a career multiplier to the shorter observed portion of the 2021–24 veteran forecasts raises errors 3.031 → 3.059 and 2.951 → 2.969. That is a partial-season-window stress test only. The first five observed seasons are the shorter yardstick. Revisit when further complete cohorts mature.
