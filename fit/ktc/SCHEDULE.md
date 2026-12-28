# Projecting games across schedule lengths

The December 27, 2026 release uses one games forecast in both formats. Among players who record a stat, fit the fraction of remaining scoring games played after the first appearance. Teams usually had 15 eligible games through 2020 and 16 since 2021. The fantasy season excludes the NFL finale. Cap the fraction at one for players who skip a bye by changing teams. Scale the fitted fraction to the forecast season. Model the chance of appearing separately. Keep the existing young quarterback job targets in absolute games.

## Dollars

The same forecast feeds the weekly prices, the calendar audit and profile breakdowns. At the transition we held fixed the existing small-season coefficients and each year's aggregate player value. For each league and horizon, solve once for the NFL multiplier that reproduces the old pool across the 709 priced players, before manual QB cuts. Apply the multiplier after the career adjustment, then add the young RB correction, floor the result at zero and blend with the unmodified draft values. The fitted multipliers range from 0.962 to 0.971. Do not rerun the old method. Review calibration at the season changeover. Picks retain their own prices.

## Evidence and release checks

The 2021–24 retrospective test covered 2,728 player-seasons per league. Games RMSE fell about 0.052 in each format. After holding the annual pools fixed, average gains per close choice were $0.31 in Die Nasty and $0.40 in Super Dynasty. Removing two influential players changed those estimates to −$0.10 and +$0.16. The games evidence is stronger than the evidence for trading gains.

The cutover reused Week 15, the December 22 rosters and the December 24 market. Where the source feeds had since changed, we recovered QB job exposure from the published superflex NFL component and RB adjustments from the archived prices with and without the opportunity adjustment. The old calculation reproduced all 7,090 player-year prices to the precision of the dated comparison. The final calculation updates career factors consistently for job and opportunity adjustments. The largest difference from the trial was under $0.34 in discounted career value.

The single dated study file is retained as historical evidence. No refresh, pricing job, export or UI reads it. The independent young RB rollback check uses a separate archive. A same-week method release with new career factors must provide freshly computed RB comparisons to `release.main(..., refit=True)` in the build directory. The normal weekly job already creates its own archive record.

## Weekly price inputs

Build one player list with `player_metadata.py` from the settled NFL weeks and player biographies. Both league fits read that list. Each adds its own draft priors, including prospects without a recent stat line. Only players with a prior or four recent statistical games receive a price. A true forecast of zero remains valid. For everyone else the annual fields are blank and the archive retains the historical `old` marker with no annual amounts.

The weekly job no longer runs the Marcel and boosted forecasts or their calibration checks. The scripts remain available for reproducing older studies. The market, roster and archive read the same validated annual amounts. The archive holds undiscounted amounts and the trade pages apply the annual discount once. The same Week 15 inputs reproduced every one of the 7,090 priced player-years, 1,242 player breakdowns and 360 pick rights across both leagues.
