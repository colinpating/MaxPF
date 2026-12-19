# Should cash prices include years six to ten?

Keep the published five-season cash prices. The QB overshoot disappeared. An age adjustment does help the oldest pooled outcomes. It also raises five-season rookie error in both leagues. I counted that as a failed forecast check under the [frozen rule](extension-plan.md). If only ten-year pooled error counted, the decision would look different.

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

Across aligned players in SF, RB minus WR bias falls from +.576 to +.359 and RB minus QB from +1.548 to +.772. In 1QB those changes are +.595 to +.387 and +1.202 to +.756. SF veteran QB bias moves from −.854 to −.263, though QB RMSE edges up. SF and 1QB five-season rookie errors on those same classes rise from 6.197 to 6.313 [+ .030, +.202] and 6.165 to 6.252 [+.004, +.167].

The [original close trades](plan.md) hold peers fixed and use the adjusted payout model as control. Across 529 matched rookies in each format the change per call is +$0.94 [−3.99, +5.45] SF and −$0.39 [−3.49, +2.52] 1QB. Restricting to 2017–21 gives +$2.50 and +$0.57, both unresolved. The 1QB $37-unit tier from 7 to under 15 loses $23.61 [−31.36, −14.51]. This is a diagnostic subset.

## Reproduction and limits

Use [the prior grid](../lifetime/longrun-plan.md). Both selection windows pick relative smoothing with a one-year Gaussian width and prior mass 50. The mean normalized development MSE is .98955. Evict the subject's own histories from the numerator and denominator. Train the factor on veteran bases 2001–12 excluding 2012 entrants, plus 2008–11 classes. Hold out 2013–15 veteran bases and 2012–16 rookie classes. The prospect PAR model holds out all five classes together and uses both earlier and later training classes for the underlying forecast, with nested class calibration. Also fit the underlying model on 2008–11 alone. Use entering September age, 1.00 SF TE throughout, the current payout thresholds, rolling veteran fits, and actual replay money including losses discounted at 8%. Picks average the same 4,000 draws per draft. Pick position rows condition on position ultimately drawn. Slots have no known position. Aligned pool includes slots and their underlying players, weighted one per row. Three aligned starts and five draft classes are scant evidence. The secondary holdout overlaps development.

Use the [older replay builder](old_payout.py) with the active study's compiled replay libraries, roster and schedule inputs, S and O separate scratch folders, RAW pointing to the extended archive and OUT to scratch. Pass the historical NFL draft CSV. Use 240 allocations per year and format with SF rebalancing and 1QB ancillary scores sampled from 2015–19. Before 2008 use the prior season plus drafted players, updating on earlier weeks only, assuming three weeks of activity carryover. Injury reports start in 2009. From 2015 use the money study's joint redraws and verify fitted inputs against both published cash files. Run the private prospect explore/payout/extension.py tune then test with the original money study paths, LIFE pointing to the extended panel folder and STUDY to the redraw folder. Only aggregates leave the private study.

[Errors and position biases](extension-errors.csv), [paired dollars](extension-dollars.csv), [sensitivity](extension-checks.csv), [selection](extension-grid.csv). Live is current pricing, clean is the winning extension, fix restricts factor training to completed ten-season labels before the base. Player intervals resample within draft groups. Calendar restrictions apply to the factor only. Cohorts overlap in calendar time and the roster-era replay calibration itself uses later years. These are historical holdouts, not fully prospective trials. Restricting factor inputs to starts from 2008 reduces five-year rookie losses to +.077 / +.064 with ranges across zero. Restricting to fully elapsed labels reverses the pooled ten-year improvement. Neither sensitivity was the registered winner.

On 2015–21 starts alone the five-year changes span zero for each source. Applying a career multiplier to the shorter observed portion of the 2021–24 veteran forecasts raises errors 3.031 → 3.059 and 2.951 → 2.969. That is a partial-season-window stress test only. The first five observed seasons are the shorter yardstick. A long-term-only mandate or fresh complete cohorts could change this call.
