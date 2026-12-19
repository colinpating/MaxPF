# Draft capital still predicts RB workload. Can a manager buy it cheaply?

**Keep the Desk unchanged.** The higher picks earned more in the replays after adjusting for production. We cannot establish that a manager can exchange a productive late pick for one of those backs at the same cost. No market comparison reached Medium.

The [plan](PLAN.md) was committed in `6429032` on December 19, 2026 at 07:12 UTC, before calculating results for this hypothesis. The quote archive and marginal payout simulations already existed. These seasons have informed other studies, including the blend. We ran discovery before confirmation and kept the boundaries and tests fixed. [Reproduction and data dictionary](README.md).

## What a higher NFL pick predicted

Each dollar below is the difference in estimated marginal winnings for an average team, rounds 1–3 minus rounds 4–7 and undrafted, for the **same current production profile** under the regression. Each season pays $3,700, $1,250 and $500 for the top three and $40 per regular-season weekly high. Discount future seasons by 8% annually, starting with weight one on the next season. No tail. Keep exits at zero and negative replay contributions signed.

Adjust separately by format for signed PAR per statistical game, its positive part, games, carries plus targets per game, touches per game, season PAR, age and entry class. After year two also include rookie games, opportunities per game and PAR per game. Require eight statistical games in the measured year. This selects on prior activity and does not require playing again. The study cannot distinguish talent from a team's willingness to keep handing work to an early pick.

|Measured through|Purchased seasons|Entry classes|RBs|SF dollars [95%]|1QB dollars [95%]|
|---|---|---|---:|---:|---:|
|Rookie|2–3|2008–15|122|100 [19,221]|113 [22,245]|
|Rookie|2–5|2008–15|122|158 [40,332]|169 [39,347]|
|Second|3–4|2008–15|124|9 [−38,83]|8 [−43,77]|
|Second|3–6|2008–15|124|7 [−67,114]|10 [−70,114]|
|Rookie|2–3|2016–22|116|127 [59,216]|143 [68,266]|
|Rookie|2–5|2016–21|96|252 [103,434]|267 [114,476]|
|Second|3–4|2016–22|108|113 [55,211]|122 [74,208]|
|Second|3–6|2016–20|76|217 [95,463]|223 [96,466]|

Brackets resample whole entry classes and refit 10,000 times. The later rookie two-year range resampling players within class and tier is $44–207 SF and $54–233 1QB. These are pointwise ranges. For discovery, the more conservative small-sample class tests give p=.115/.114 for years 2–3 and **no discovery among 24 tests after Benjamini–Hochberg** (minimum q=.301). Few classes, overlapping football seasons and the same players in both formats limit precision. The rookie result is a repeated association. The year-two result only emerged in later classes. The shorter discovery sample ending before the first confirmation payout year still gives +$83/+90 over years 2–3.

### Where the gap comes from

* The 116 later rookies split into 9 firsts, 28 in rounds 2–3 and 79 later backs, including 19 undrafted. Relative to late picks, R1 earned $256 [28,601] SF and $280 [32,679] 1QB in years 2–3. R2–3 earned $100 [60,166] and $113 [70,208]. The direct R1 over R2–3 ranges include zero. After year two, the next two seasons favor R1 by $174/$192 and R2–3 by $96/$102 over late picks.
* The same later rookie test for receivers gives +$2 [−41,37] SF and about $0 [−45,38] 1QB. For tight ends it gives +$20 [−112,136] and −$7 [−85,71]. All later primary WR/TE ranges include zero. This does not prove the positions differ.
* In an [explanatory follow-up](mechanism.csv), higher picks got about **53 [35,84] / 52 [34,84] more carries plus targets** in year two. The difference in games was +1.0 [−0.1,2.3] / +0.9 [−0.1,2.2]. Year two contributed $50/$62 of the gap and discounted year three another $77/$81.
* The [caliper check](overlap-confirm.csv) found close production matches for 57 of 79 later backs with 20 different early picks. Mean high-minus-late differences were +0.09 PAR/game, +0.32 games, −0.09 years of age and −0.03 opportunities/game. The estimated advantage was $99/$97. Some peers recur across classes, so treat these matches as descriptive. Removing undrafted players from the regression gives $117/$129. Lowering the minimum to four games gives $102/$117.
* Dropping any one later class gives $96–144 / $98–166. [Dropping any one player](direct.csv) gives $94–145 / $104–163. The 1,200-deal redraw gives $124/$123 and a [new 300-deal redraw](independent.csv) gives $118/$131. These change simulation noise, keeping the same NFL seasons.

### The strong-rookie claim is narrower

Strong requires at least eight games and positive season PAR. In 2016–22, SF repeaters after a strong rookie year were 8/8 in R1, 11/16 in R2–3 and 4/10 later. In 1QB they were 7/8, 9/13 and 4/9. **The raw repeat rates of 79% vs 40% and 76% vs 44% are suggestive.** Only five classes have both groups of strong rookies. Adjusting within these classes gives repeat differences of +37 [−45,95] and +11 [−67,91] percentage points, and years 2–3 differences of $112 [16,321] and $132 [−41,472]. Six strong late backs per format had tight production matches. The all-player result cannot support a precise rule for selling strong late picks.

## What was actually available at the same price?

January 15 through August 31, same source and day after the rookie season. Start with a strong late back. The higher pick can have at most one more PAR per game and 16 more total PAR. Require eight games. Pick the closest price within 5% for a swap, independently of the nearest production match used for the price diagnostic. Average ties, dates per late player, players per purchased year, then years. A quote indicates a possible price, without evidence that an owner would accept the offer.

In 2022–25 there were only seven qualifying late backs per format **before** pricing. [Available comparisons](support.csv) show DynastyProcess prices for all seven and KTC for seven SF and six 1QB. Of 15 higher picks each archive covered 14 in each format. The nearest eligible high pick often produced much less, by 3.2–4.6 PAR/game on average. Strict production calipers found zero same-class peers in SF and one late back with a peer in 1QB. **No same-class pair met both strict production and 5% price calipers in either split.**

|Market and format|Late/high geometric price ratio, nearest production|Late cost at least as much|Matched late / early players within 5%|One-year dollar gain [95%] for high pick|Hit|Two-year gain|
|---|---:|---:|---:|---:|---:|---:|
|DynastyProcess SF|1.06|50%|1 / 2|71|100%|452|
|DynastyProcess 1QB|0.76|33%|1 / 1|101|100%|516|
|KTC SF|0.96|39%|3 / 4|34 [−1457,1526]|50%|524|
|KTC 1QB|0.88|33%|2 / 3|160|100%|324|

The unrounded ratios and wide uncertainty appear in [market-confirm.csv](market-confirm.csv). Prices do not show a reliable late-pick premium. The first two columns use 5, 6, 5 and 5 late players, respectively. The one-year returns cover 2022–25 starts. Every result without a dollar range has only **one matched start year**. The two-year confirmation buys in 2023–24 and every qualifying swap came from the 2022 draft. The 2022 two-year bridge had none. These are raw dollars per equal-price exchange, with zero returns counted and ties worth half a hit.

* In 2019–21 discovery the same-class pool had zero matched late backs on DynastyProcess SF, one on 1QB (−$21 in year one), and one per format on KTC (+$23/+101). The wider pool had at most two. The evidence gate was already closed in discovery.
* For 2022–25, the only matched late back on DynastyProcess was Tyler Allgeier. On KTC SF, 106 of 108 matched dates came from the Allgeier and Dameon Pierce class (+$119 in 2023). The other two were in 2025 (−$50). The captured-board check alone was −$50 SF with no 1QB coverage. Removing the sole DynastyProcess late player eliminates that comparison. Using only each late player's first matching quote changes KTC SF from +$34 to +$28. See [annual returns](annual-confirm.csv) and [rematching after omissions](influence.csv).
* Allowing early picks after any of years 1–3 gives one-year gains of +$71 [−1136,1278] / +$95 [−175,364] for DynastyProcess and +$43 [−144,231] / +$79 [−148,305] for KTC. No interval clears zero.

**Zero of 16 [registered trade tests](screen.csv) qualified.** All have screening q=1 from insufficient support. More dates for the same players cannot fix this. A new test needs additional independent draft classes or older complete boards, at least 20 late-player years, 10 distinct players on each side and two purchased years per split. The discovery and later price tests must then pass the frozen statistical and archive checks. Revising the population, era boundaries or 5% rule needs a new plan.

## What Redux already captures

The NFL component uses draft slot, experience and interactions with youth and forecast horizon. For a linked RB, the [current blend](../../ktc/credibility.py) still gives the prospect forecast 48.0% at eight games and 47.0% at 16 games at the end of year one, then 30.7% at 32 games after two years. No linked prior means zero prospect weight.

A [separate reconstruction](already.csv) on the 116 later backs puts the NFL-only years 2–3 gap at $28/$31 and the blended gap at $47/$50. The difference left after the blend was $80 [13,151] / $93 [18,194]. For strong rookies alone that remaining range spans zero in both formats. After year two the blended gap was $58/$61. These are dated-label fits using today's model settings, college features and levels, without either career extension. They do not recover the page as it looked then. Forecasts also have imperfect prior coverage (36/37 early picks and 54/79 later ones after the rookie year). Development used some of these same classes.

The next model question is whether predicting second-year workload retention improves new-class forecasts beyond the blend. A capital bonus would risk counting information twice. No change to prices, dashboards or the weekly jobs.
