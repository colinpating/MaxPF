# What a point above replacement buys · December 21, 2026

> **December 25, later · The correction now raises rookie points.** Every point uses the NFL rate ($2.83 / $3.20) and rookie projections go up 15.9% / 19.3% before pricing. Prices are identical to the two-rate version below, so its results still apply. "Today" below means that correction and "one rate" means dropping it.
>
> **December 25 · All 14 settled classes, and the four since. Keep the correction.** Dropping it would leave rookies too cheap. [fourteen.py](fourteen.py) prices each 2008–21 class with fits that never saw it ([totals](fourteen.json)). [fresh.py](fresh.py) adds the tests that can show a forecast shortfall ([totals](fresh.json)).
>
> | | SF | 1QB |
> |---|---:|---:|
> | Forecast points against scored, 2015–21 classes fitted on earlier classes only | 91% | 90% |
> | Forecast points against scored, 2022–25 classes, which no fit has used | 91% | 91% |
> | 2008–21 rookies returned per $1, today → one rate | $1.00 → $1.10 | $0.99 → $1.10 |
> | Veterans returned per $1, 2014–21 starts | $0.96 | $0.99 |
> | 2022–25 rookies returned per $1 so far, today → one rate | $1.14 → $1.26 | $1.14 → $1.28 |
> | Veterans over those same seasons | $1.07 | $1.09 |
> | Average rookie price, today → one rate | $127 → $117 | $111 → $100 |
> | Rookie-draft return per pick, today → one rate | $207 → $212 | $192 → $190 |
> | Close rookie-for-veteran trades, one rate against today | −$4.18 | −$6.15 |
>
> - Holding out one class at a time, forecast points match scored points (100%). That is close to guaranteed by the method: halving every 2008–14 outcome still gives 99–100%. It doesn't show that forecasts are unbiased.
> - The shortfall isn't even. For 2022–25, forecast points were 71% / 70% of scored at back and 67% / 71% at tight end, but 128% / 133% at receiver and 135% / 179% at quarterback. The splits differ in the earlier-classes test (tight ends ran high there), so there is no stable position fix yet. Pricing each position to its own past return worsened RMSE ($276 → $281, $258 → $261) and lost $10 / $8 on close trades.
> - Matching trades on the one-rate price instead gives −$2.65 / −$3.33. Counting whole careers with the age adjustment on both sides gives −$5.84 / −$9.31.
> - One rate has a slightly lower RMSE ($275.4 against $276.2, $257.1 against $257.9). Any small cut to noisy prices does that: today's prices times 0.92 / 0.90 score $275.7 / $257.1.
> - The receiver small-season discount comes from veterans. Rookies' own estimate is smaller (−0.09 / −0.18 with a standard error near 0.28, against −0.47 / −0.56). Removing it and rescaling lost $0.89 / $4.79 on close trades, and 2022–25 receivers returned $0.89 even with it. Leave it.
> - Limits: the whole-class 95% range for one rate is $0.94–1.25 / $0.93–1.27. Dollars before 2015 come from a fitted curve. 2022–25 is four partial careers' worth of classes, and without its two top earners rookies returned $1.10 / $1.11.
> - Watch: veterans in season five or later returned $0.75 when priced after 2013–17, with little training data, and $0.98 / $1.03 when priced from 2018 on. That isn't evidence of a current overprice.

**Keep the two forecast conversions.** The underlying unit is already consistent. On the seven held-out rookie classes a point of actual season PAR corresponds to $2.82 SF and $3.20 1QB, essentially the same as $2.83 and $3.20 across all NFL seasons. The rookie forecast leaves out some production. Lowering the draft rate to the shared fit makes that miss larger and loses money on close decisions in both formats.

[Plan committed before scoring](PLAN.md) · [Current pricing](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) · [Replays](../par_floor/RESULTS.md)

## Where the difference comes from

Rebuild each rookie rate using the same 531 players over their first five seasons, with weight 1/1.08 per year after entry. Read each row as one change from the preceding calculation. These are descriptive estimates on the calibration population. The tests below refit without the evaluated class.

| Dollars per PAR | SF | 1QB |
|---|---:|---:|
| All 6,318 NFL player-seasons, regression through zero | 2.826 | 3.201 |
| Same estimator on seven draft classes, years 1–5, discounted | 2.824 | 3.201 |
| Balance total prizes against total actual PAR on those rows | 2.875 | 3.316 |
| Replace actual PAR with held-out predicted PAR | 3.104 | 3.628 |
| Solve for the rate including the small-season correction | 3.275 | 3.819 |

The NFL regression gives the largest seasons more influence. Balancing dollars instead counts every marginal dollar, even for seasons that never cleared replacement. Predicted PAR totals were 92.6% / 91.4% of realized PAR. The small-season correction discounts low WR seasons in both formats and boosts some small 1QB seasons. Its net effect requires a higher starting rate to hit the same total. The last line reproduces the published prospect constants. [Arithmetic](bridge.csv) uses the actual NFL position for realized PAR. A cross-check using draft positions instead changes only two positive season targets after position changes and puts coverage at 92.6% / 91.5%.

A common dollar rate plus a forecast calibration could give exactly today's prices. Multiplying the rookie PAR inputs to the **conversion only** by the rookie/NFL rate ratio before the same small-season rule is algebraically identical. Keep actual PAR, age transitions and the displayed signed point gap in football units. A manager should never add a second premium for a rookie producing the same points.

### Could upside explain it?

Measure 2015–25 player-seasons with identical scoring, start decisions and roster draws. In years 1–5 vs later the realized slopes are $2.88 vs $2.73 SF and $3.25 vs $3.11 1QB. In year one alone vs all later years they are $2.84 vs $2.83 and $3.13 vs $3.21. Career stage also changes the mix of positions, production and opportunity.

Match positive-PAR seasons without replacement within position and season, within one game and the larger of three PAR or 10% of the younger player's production. Greedily take the closest matches by games plus PAR difference divided by the allowed PAR gap. Subtract the live NFL slope times the small remaining PAR difference. Positive means more prize money for the earlier career. Brackets resample seasons then separately cluster by the younger player, conditional on the matches.

| Earlier career | Pairs | Adjusted extra payout per season | Season 95% | Player 95% |
|---|---:|---:|---:|---:|
| SF years 1–5 | 208 | +$8.46 | [−0.96, +18.75] | [−5.91, +22.75] |
| 1QB years 1–5 | 163 | +$7.94 | [−6.14, +23.07] | [−8.77, +25.31] |
| SF rookie season | 77 | −$0.13 | [−29.83, +24.01] | [−18.08, +17.26] |
| 1QB rookie season | 61 | −$0.33 | [−32.84, +28.25] | [−21.76, +19.88] |

The years 1–5 group had slightly higher weekly scoring dispersion (+0.29 / +0.30 points of SD) but fewer starts (−0.55 / −0.84) and slightly **less** marginal lineup production (−1.28 / −1.25). Playoff points moved the other way (+1.07 / +1.51), consistent with the importance of timing. The intervals allow some advantage. These [matches](matched.csv) cannot identify a permanent payout premium. A taxi spot or a buyer keen on youth can make a rookie easier to hold or sell. The replay never pays anyone for that option.

## Whole-class decisions

Hold out each 2015–21 class. Compare to the preceding Week 14 NFL book. Match once within the larger of $37 or 25% of the live rookie quote and reprice both sides. Score half the change in sign times the settled rookie minus NFL dollars, including ties and unchanged calls. Average over matches for each entrant, then entrants in a class, then classes. Both leagues match 528 of 531 entrants. SF changes 5,366 of 109,232 calls and 1QB changes 6,485 of 122,774. These are hypothetical choices of one asset and depend on many of the same careers.

The outcome is incremental replay dollars through 2025 plus a common model value for the remaining career at the 2025 close. Discount once at 8% with the entry season in full. Use the same payouts of $3,700/$1,250/$500 and $40 per regular-season high. A missing player in a covered season earns zero. A missing season stops the calculation. No 2026 results enter. The closing quote could favor the incumbent.

| Shared minus live per decision | SF | 1QB |
|---|---:|---:|
| Lifetime, whole-class 95% | −$1.88 [−8.38, +5.78] | −$4.24 [−11.97, +2.90] |
| Same estimate, player 95% | [−7.79, +3.57] | [−10.59, +1.84] |
| Earned only | +$0.21 [−6.55, +7.32] | −$2.10 [−10.33, +4.78] |
| Five earned seasons only | +$2.87 [−2.54, +9.31] | +$1.25 [−6.00, +7.68] |
| Independent 1,200-deal redraw with closing value | −$1.96 [−8.23, +5.53] | −$4.54 [−12.77, +2.95] |
| Historical matching band, 529 entrants | −$1.92 [−7.84, +4.80] | −$3.79 [−11.12, +3.66] |
| Against NFL leg alone | −$1.25 [−8.15, +6.88] | −$4.75 [−12.64, +3.93] |
| Against established peers, 4+ years since entry | −$4.87 [−13.07, +6.17] | −$6.05 [−15.32, +5.35] |
| WR versus QB13–24 | +$37.09 [−1.37, +77.56] | −$0.86 [−25.68, +23.07] |

[Class detail](classes.csv) · [All comparisons](trades.csv) · [Head-to-head differences](contrasts.csv). Dropping any class gives −$5.17 to +$0.43 SF and −$6.86 to −$0.88 1QB. A single class can change the SF direction. Neither trade interval establishes a loss on its own. The point estimates fail Colin's nonnegative rule and the forecast checks independently rule out the switch.

### Forecast checks

Bias is price minus outcome. Negative means priced too low. Calibration regresses outcome on price with an intercept, ideal slope one. Brackets give whole-class 95% **changes** in RMSE. First two rows of each league use all 531 entrants or 4,055 NFL observations, even without a close comparison.

| Group | Lifetime RMSE, live → shared | Bias | Calibration |
|---|---:|---:|---:|
| SF rookies | $322.44 → $327.80 [+2.15, +7.53] | −$34.02 → −$48.31 | 1.33 → 1.48 |
| SF NFL | $218.53 → $219.39 [+0.29, +1.45] | −$8.76 → −$7.72 | 1.14 → 1.10 |
| SF established | $139.50 → $140.73 [+0.05, +2.96] | +$7.76 → +$9.72 | 0.92 → 0.88 |
| 1QB rookies | $293.84 → $299.26 [+3.24, +7.31] | −$28.47 → −$42.08 | 1.33 → 1.49 |
| 1QB NFL | $202.51 → $203.35 [−0.16, +1.91] | −$9.09 → −$7.18 | 1.15 → 1.10 |
| 1QB established | $127.41 → $128.73 [−0.39, +3.77] | +$3.78 → +$6.18 | 0.97 → 0.91 |

Rookie RMSE player ranges are [+1.97, +8.88] and [+1.39, +9.57]. Absolute rookie bias rises by $14.29 [+10.59, +16.85] and $13.60 [+10.03, +16.33]. The calibration slopes move further from one in both formats. The [forecast table](errors.csv) gives both ranges for every row. Bias and calibration intervals there measure changes in absolute distance from zero and one respectively.

Today’s career adjustment redistributes value on the aggregate five-year scale. This contributes to negative bias against absolute lifetime dollars. As a post-hoc check, multiply both opening and residual quotes by the same historical population ten/five factor (1.185 / 1.168). This reduces the incumbent rookie bias to −$13 / −$12. Shared-rate rookie RMSE still rises $3.32 / $3.46 but the intervals now include zero. NFL RMSE rises $1.69 [+0.57, +3.06] / $1.98 [+0.35, +4.02]. This check changes only the forecast comparison.

### Where the SF signal helps

The **matched** rookie minus NFL margin is underpriced on average. Its signed error moves from −$17.67 to −$32.26 SF and −$11.66 to −$26.73 1QB. These matched margins use different weights from the two group means above. The change in absolute margin bias is uncertain in both leagues.

In contrast, SF WRs versus second-tier QBs were overpriced by $61.57 relative to the QB, falling to $30.71. There were 63 WRs, 248 choices and 89 flips. The +$37.09 decision gain has a player interval of [+13.75, +61.98] but the class interval crosses zero. Gains in five classes include +$131 in 2015 and +$99 in 2020. The 2018 and 2019 classes each lost about $24. In 1QB the relative error falls from +$32.28 to +$15.24 across 365 choices with essentially flat trade performance.

A starter can occupy the SF slot for years while a WR prospect still has to win targets. The shared rate would have picked Jared Goff over Elijah Moore in 2021, correctly. It also would have passed on Tee Higgins for Jimmy Garoppolo in 2020 and A.J. Brown for Matthew Stafford in 2019, two costly misses. It cuts projected value on backs like Todd Gurley, Christian McCaffrey and Saquon Barkley who already outperformed their rookie quotes. A manager may happily swap a middling QB for the excitement of a new receiver. Check the QB’s actual job security and the receiver’s path to targets before acting. A universal rookie markdown is too blunt.

## How hard we tried to share the rate

* Refit all conversion inputs in each fold. The archive reproduces both sets of pre-career prices, both isolated career-adjusted prices, both rates and all position corrections to numerical tolerance. The NFL calibration omits test draftees and their five payout seasons. Annual prospect regressions for calibration exclude both the held class and each other class being forecast. Reprice remaining prior years on the same fold and use the frozen games/time weights. Keep the existing five-year state, 75% career adjustment and 5% age limit on every arm.
* The grid covers 70% through 135% of the NFL rate at one-percent spacing with the small-season adjustment refitted at each NFL rate. Equal weight to each source’s normalized annual MSE plus squared bias. Each NFL player-season counts once over repeated horizons, rookie years use discounted weights. The diagonal of the 66 × 66 grid gives one common rate. The entire grid gives the two-rate comparison. [Average archive rates](rates.csv) are $2.86/$3.26 SF and $3.24/$3.81 1QB under incumbent estimators, $2.95 and $3.43 shared, $2.77/$3.19 and $3.16/$3.78 independently optimized.
* Simply imposing the NFL slope lost $1.65 / $3.31 and moving both rates halfway to shared lost $0.75 / $1.93. Separately tuning gained $0.89 [−0.73, +3.01] / $1.78 [+0.22, +3.25] against live. Shared minus separately tuned was −$2.76 [−8.19, +3.11] / −$6.01 [−14.36, +0.99]. Even the separately tuned fit raised NFL RMSE $1.24 [+0.42, +2.11] / $0.87 [+0.32, +1.53] and hurt SF rookie calibration. It was a diagnostic only.
* The archive holds out classes but allows later classes and overlapping NFL seasons in other classes' targets. Its NFL forecasts predate provisional starter and TE updates. The extra 2019–25 comparison uses only outcomes completed by the preceding Week 14 for rate fitting and annual prospect regressions. It uses current prospect features, historical NFL forecasts with updated young-QB and TE evidence where covered, and the common historical eligibility rule of four appearances across two years. Both use the frozen career reference. This checks timing of calibration, without claiming to recreate historical published boards.
* In that later book, shared minus live gives **+$0.73 [−1.98, +4.20] / −$0.56 [−4.33, +3.25]**. The SF WR versus QB2 subset gains $31.18 [−2.88, +77.07]. Earned-only improves $5.06 / $4.42, but later purchases have as little as one completed season, favoring players who contribute immediately. On lifetime money the 541 rookie forecasts have bias −$28.43 → −$38.36 and −$22.21 → −$33.40. Absolute bias worsens beyond the class ranges in both. Recheck the SF matchup on genuinely new classes once starting roles and targets are observable. Keep the 2026 holdout sealed.

## Reproduction

Run from MaxPF with the repository root on PYTHONPATH. Put all row-level data in private scratch. Use an empty OUT on each full run. Set RAW, B, DRAW, ADJ and META as in [the floor study](../par_floor/RESULTS.md). B contains the remeasured seasons. Point BLEND at the earlier matched class panels and cash_panel, ARCH at the private prospect archive with its original work and output files, PROS at the corrected prospect checkout with trade_par and the historical files, and MARK at the [trade study](../market/v2/trade_lifetime.py) closed week-17 parquet. The private inputs used here correspond to the blend (ae9f68d) and birthdate (4ddedfb) checkouts. Only aggregates are public.

Run Python on [prepare.py](prepare.py), [calibrate.py](calibrate.py), [price.py](price.py), [results.py](results.py), then [mechanism.py](mechanism.py). The first script caches private folds. The last two output paired checks and mechanism diagnostics. Bootstrap seed 191219, 10,000 paired resamples. Whole draft classes govern. The secondary check resamples within class and draft round group (1, 2–3, later) with all peers together, or clusters repeating NFL players by ID for NFL errors. Calendar overlap, repeated peers and earlier use of these classes limit precision. The seven classes are the relevant evidence count.

As a release cross-check, set `TE_EXPORT_RAW` to the NFL input directory when running `python -m pytest fit/blend`. The old export test compared the base credibility weight directly with every final weight. All 41 differences per format reconcile to the Week 14 TE adjustment. The public tests check the fade limits, both leagues, the downstream roster file and an exact synthetic snap case even without those files. No price changed.
