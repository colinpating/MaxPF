# Why Super Dynasty sometimes picks the wrong receiver

December 19, 2026. [Rule registered before this run](audit-plan.md) · [Pricing and original comparison](README.md) · [Decision results](audit-dollars.csv) · [Errors](audit-errors.csv)

**Keep the money-weighted prices as tested.** A second starting quarterback can fill a real hole. Most of the receivers in these particular trades never became regular fantasy starters. A few others became stars worth several times their price. We can tell which is which now. We could not reliably separate them on draft day. A rule favoring the quarterback fixed 26 later decisions and broke five. The five cost a little more than the 26 saved.

The most useful missing evidence would be more complete rookie classes with dated college route and target records, NFL starting-job expectations available in December, and actual weekly rosters for several full five-year spans. Recheck the 2022 draft when 2026 is complete. Only one complete class overlaps the real-roster test. Extra simulations of the same players cannot resolve that uncertainty.

## Follow the money

One dollar result per eligible receiver, averaging over his close alternatives. Include unchanged calls. Keep the original payout draws, annual 8% discount and average of started-level and cash prices to select peers. The control refits the started levels to dollars. It differs from the old public title quotes. QB2 here means the 13th through 24th QB by that reference price.

* In 198 close comparisons involving 46 receivers, 139 changed, all toward the receiver. QBs won 112 of the changes. These were 38 receivers and 66 QB forecasts. With each flip counted once, WR projected 6.33 and delivered 1.61, QB projected 5.16 and delivered 5.52. Underlying discounted PAR was 77.1 → 28.5 for WR and 66.9 → 50.5 for QB. No positive PAR season in the changed calls was lost to an outcome join.
* Return to the registered weighting. The forecast edge of the changed picks contributed +$24.96 per eligible decision. Receiver misses removed $78.85 [−115.39, −40.97] and QB misses removed $2.07 [−21.07, +26.06]. Net −$55.96 [−101.65, −6.42]. Dropping the three worst receiver contributions still gives −$41.29 for all seven classes, but only −$3.14 in the three later classes.
* In 2019–21 the 96 WRs overall delivered 2.99 vs 2.52 expected. Eight priced 6–10 delivered 2.11 vs 8.21. The five above 10 delivered 23.46 vs 12.98. Of the 16 receivers with flips, eight matched at least three changed calls each, delivering 0.28 vs 7.14. The eight with fewer flips delivered 8.34 vs 5.63. Equal rookie weighting already limits repeated opponents. Choosing peers by the cash, started or literal title quote instead gives −$52.90, −$72.48 or −$81.76 over seven classes. Freezing estimates through 2018 gives −$20.81 later. In the shorter 2022–25 windows the dated comparison is −$57.98 at the unscaled one-point minimum.
* An independent two-team swap removes both players from every roster, puts them on opposing teams, then reverses the assignment. It holds other players and fixtures fixed. Check the fast selector against full lineup resets. In 240 new allocations and 40 schedules per season the difference is −$57.36 [−106.53, −3.25]. In 2019–21, using only seasons from 2021 on, it is −$50.48 on simulated teams versus +$38.21 [−128.59, +214.64] on real rosters. For 2021 alone those numbers are −$104 and −$129. Real outcomes are hypothetical interventions on actual rosters and schedules. They can be very noisy.

## Availability and variance

Use 21 training histories and 49 separate validation histories, 52 validation league-seasons from 2021–25. Use 1.00 SF TE scoring, half PPR elsewhere. For team-week metrics average weeks 2 through the regular-season end, then seasons within history. Human lineups keep original slot choices. Reoptimization and replay both use Super Dynasty slots and projected starters. A QB projected for 10+ is considered available.

|Per league-week|Managers|Real rosters reoptimized|Adjusted replay|
|---|---:|---:|---:|
|Two QBs started, teams|10.00|10.32|10.27|
|Weekly projected QBs 13–24 started|68.1%|70.8%|68.7%|
|QB starts available on waivers the prior week|0.34|0.38|0.51|
|QB starts projected below 10 at opening|2.44|2.47|2.47|
|Currently free projected QBs|0.20|0.20|2.48|
|Under two QBs and empty slot or legal flex below 8|1.60|1.27|1.27|
|Under two with a bye / unavailable QB|0.86 / 0.81|0.82 / 0.77|0.80 / 0.63|
|Points lost removing the lower projected starter|3.64|4.75|5.85|

Count a bye or reported absence only for a QB projected for 10+ at least once in the prior five weeks. Flags overlap and injury reports are incomplete. The removal test plugs in the highest projected reserve and scores actual points. Replay QBs are easier to find but replacing the starter still costs **more** in the replay. In direct swaps, when the recipient had fewer than two other Week 1 QBs versus at least three, the QB's season scoring advantage was 32.7 vs −4.6 points in simulation, 47.6 vs 6.7 on real rosters. Team need matters. There is no single roster state for a public price.

* Among 814 forward veteran forecasts with eight prior games and first-season prices of 0.35–4, split prior two-year weekly standard deviation within position and price band at Week 14. High vs low volatility earned $44.03 vs $33.83 per forecast point in adjusted replays and $37.05 vs $28.21 on real rosters. The relative premiums agree. For the overlapping years of rookie WRs priced 3–10 and QB2s, adjusted dollars per forecast point were $27.24 and $36.18, real $26.51 and $26.63. This does not establish a receiver upside premium to cut. The prior [validation](../ktc/SF_100.md) already narrowed the unadjusted $3.065/PAR to $2.736 vs $2.680 on real histories. The full 2015–25 pricing sample fits its own thresholds and rate.
* Adding one point every scoring week on real rosters with 96 schedule permutations within divisions yielded $1.33 / $2.14 / $3.29 per point from the bottom through top thirds by Week 1 projection. Simulations yielded $0.70 / $2.20 / $3.38. This measures team strength now. We do not have multi-year team paths establishing how much a particular 2030 point buys. At equal strength the model uses the same rate. The 8% discount makes 2030 worth 79.4% of 2027. Repricing the same pairs at 0%, 8%, 16% and 25%, keeping realized dollars fixed at 8%, gives −$55.01, −$55.96, −$55.77 and −$55.63.
* On flips, WR first-year projected/actual was 0.69/0.16, years 2–3 averaged 1.87/0.44 and years 4–5 averaged 1.52/0.44. QB first-year was 1.38/1.66. The veteran fit predicts appearing, games and useful scoring separately. On 84 QB2s it forecast 89.3% appearing and 10.70 games next year vs 95.2% and 11.96. By year five the figures are 64.2% and 6.97 vs 66.7% and 6.95. A start proxy of 15 pass attempts plus carries in two or more of Weeks 11–14 separated next-year jobs (8+ such games) at 65/77 versus 3/7.
* No double count. Below four statistical games across the cutoff and prior season, eligible recent rookies use only the remaining prospect years, extending years 6–7 with historical shares. Otherwise the NFL fit replaces the prior. Compare identical remaining original years. After one season, 67 WRs below four games had 0.65 remaining vs 0.03 earned. For 45 with 4–7 games the prior, NFL and actual values were 1.94, 0.69 and 0.29. For 106 with 8+ they were 3.28, 3.70 and 3.85. After two seasons the under-four group had 0.29 vs 0.01 (41 cases), the 4–7 group 0.75, 0.13 and about zero (18). There is a small stale-prior problem. No handoff happens in the original draft-day comparisons, so changing it cannot fix them.

## Fixes

Search only with outcomes through 2018. Use equal-class dollars subject to pooled error, then freeze. Use league behavior to select the claim policy independently. Confirm on 49,308 decisions, 228 rookies in 2019–21, including 78 WR/QB2 pairs. Changes below are **against unmodified money pricing**, with 95% paired whole-class intervals. The [detailed table](audit-dollars.csv) also has draft-round resampling, seven-class results, alternate peers and redraws. Positive dollars favor a fix.

|Change|Early dollars|Later dollars|WR vs QB2|7 to under 15|
|---|---:|---:|---:|---:|
|Keep claimed QBs|−0.30|+0.41 [−0.11, 1.11]|−0.96 [−2.40, 0]|+0.36 [−1.37, 5.18]|
|QB duties|+0.11|+0.02 [−0.08, 0.11]|−11.84 [−39.46, 13.47]|−0.74 [−2.92, 2.10]|
|WR probability and size|+3.42|−4.52 [−5.48, −3.66]|−12.63 [−22.63, 6.95]|−6.26 [−21.63, 12.41]|
|Duties and WR together|+3.46|−4.73 [−5.70, −3.75]|−12.73 [−29.60, 14.66]|−9.55 [−21.22, 11.14]|
|Partial QB credit|+1.82|+0.60 [−3.05, 7.31]|−0.48 [−66.15, 54.81]|+1.63 [−7.60, 17.90]|

|RMSE, lower is better|Vet bases 2016–20|Vet bases 2021–24|2019–21 rookies|2019–21 picks|
|---|---:|---:|---:|---:|
|Money pricing|4.660|3.031|5.420|6.963|
|Keep claimed QBs|4.667|3.027|5.408|6.953|
|QB duties|4.664|3.040|5.420|6.963|
|WR probability and size|4.660|3.031|5.557|7.049|
|Duties and WR together|4.664|3.040|5.557|7.049|
|Partial QB credit|4.679|3.030|5.412|6.938|

[Error ranges and bias](audit-errors.csv) include all panel sizes. A retained waiver claim looks realistic for some measures. The training choice among 18 options claimed 60% of free QBs projected for 10+ each week, dropped a reserve, and allowed spare QB exchanges at 40%. Free QBs fell from 2.47 to 0.65 on validation against a target of 0.19, but claim starts rose from 0.49 to 0.57 vs 0.38. The fitted QB level barely moved, 15.305 → 15.297. Only one later crossover changed and it lost. Keep this as a replay refinement to investigate.

The duties test adds recent and longer-term full-game proxies and their horizon interactions to all four equations. The WR model separates the chance of positive annual PAR from size when positive, using college reception share and yards per catch alongside existing inputs. Refit the conversion using nested predictions. Later veteran or rookie RMSE worsens clearly. Combining them fails too.

A season can have zero PAR and still win money during bye weeks. Across changed calls, these years contributed +1.07 discounted points to QBs and −0.16 to WRs. On early QB data, giving partial credit near the threshold lowered the direct season payout error from $39.43 to $35.42 at a width of 3.25 points. For forecasts, search threshold widths and blending separately. After an initial optimum at the grid boundary, extend the grid before confirmation. Early dollars selected a 20% blend of a two-threshold QB model at ±8 points per game and 80% ordinary pricing. Refit both veteran and rookie forecasts, payout rates and small-season terms. Over all seven drafts this recovers $18.22 [−20.61, 52.32] in the crossover, $10.99 [0.92, 19.86] in the tier and $1.00 [−1.37, 3.67] overall. It does not rescue the later crossover. The 26 favorable changes contribute +$59.38 per eligible rookie and five costly changes −$59.85, rounded independently. Overall results also change sign using literal title peers. Keep this test for new data.

## Reproduction and delivery

Use the original [money study](README.md) environment and an empty private AUDIT folder. Use the 1.00 TE inputs. From this directory run realism.py and leverage.py on the cached panel, then scarcity.py. Preserve the original draws separately. The private companion fits the price folds and writes a transient three-column match.csv for swap.py. Compile with `g++ -O3 -shared -fPIC swap.cpp -o "$AUDIT/swap.so"`. Run swap.py against those match indices. Never publish the intermediate reports. Only the anonymous summary tables belong here. Inputs include reused historical drafts and matched level tables. This is a challenger check on familiar history, with only three later complete classes, not prospective validation.

The Week 14 rebuild uses the December 18 market and roster snapshot from Dynasty Desk. Run the [paired copy](../ktc/README.md#dynasty-desk-reports) and regenerate the two MaxPF data reports with tools/desk.py. Those reports contain simulation results and pick rights, so they reproduce the saved files exactly. Reprice Redux, including its six Desk reports, and regenerate both public prospect boards. Keep the original MaxPF simulation and its draft units until a new simulation runs. The December 17 lock and January 6 scoring are independent.
