# Which changes deserve a parallel forecast?

December 21, 2026 · historical research only · Super Dynasty first, Die Nasty second

**Run the season close, displacement and fading draft investment beside live.** Track two much narrower exceptions for injured backs and genuine QB cameos in their own reports. Keep the consensus comparison external. None of this changes the trade page, model inputs, board, schedule or publication.

[Full tables for all ten](TABLES.md) include paired dollar ranges, detectable effects, calibration, coverage, width, deletion checks and **five named before/after examples per idea** in both formats. [Protocol](PLAN.md) was committed before this round. All the years had already been used. The table below identifies the exact rules proposed for follow-up, including post-hoc checks. This is a shortlist for gathering new evidence.

| Change | Verdict | Lifetime gain per matched decision, SF / 1QB | What to freeze |
|---|---|---|---|
| A31 season close | Ready for shadow | +$4.87 / +$3.66 | Final information update with a price-scale check, integrated with #54 |
| A14 RB capital | Ready for shadow | +$1.23 / +$0.87 | Fade out by year four and let late picks earn back the discount |
| A03 displaced starter | Ready for shadow | +$0.15 / +$0.14 | Measure the next legal lineup by phase of season |
| A02 medical RB | Ready for shadow | +$0.26 / +$0.08 | Track separately, only when his team still used him before the absence |
| A13 relief appearances | Ready for shadow | +$2.19 / +$0.08 | Actual short relief appearance and a retained starting job only |
| A24 consensus | Ready for shadow, external benchmark only | +$1.49 / +$1.65 | Report the separate comparison, never use it to set our price |
| A08 patient QB | Keep testing | +$18.45 / +$5.45 | Monotone job path, still exposed to very expensive misses |
| A83 RB over WR | Keep testing | +$3.06 / +$1.57 | Expanding workload check, too few independent opportunities |
| A42 tail strength | Keep testing | +$0.15 / +$0.16 | Keep the 75% default. Gains depend on when careers are valued |
| A60 weekly upside | Reject | −$0.12 / −$0.02 | No separate premium. The volatility-only test also worsens both errors |

Shadow means write down a second quote before the next games, without influencing an offer. For A02 and A13 it is especially important to record cases where the method says **no change**. They clear the loss screen with very few revised decisions. Neither is reliable enough for a manager recommendation.

## Comparison design

* Use the [same books](../RESULTS.md), annual payout draws, matched alternatives and settlement. Pay $3,700/$1,250/$500 plus $40 regular-season highs, through 2025, with a common model balance before 2026 play. Discount at 8% per year. Never let a challenger change the ending mark. Earned-only removes that balance from both sides. Young and recent cohorts have less time to earn, so also compare maturities. No completed 2026 outcomes.
* Eligible snapshots determine forecast metrics. Within origin, compare to every other eligible offer in the original book within the larger of $37 and 25% of the live quote, including pick counterparts where present. Keep the original A24 covered universe and A83 August market matches. Reprice both sides under the rule. Multiply half the change of sign of the price difference by the realized spread. No switch earns zero. Average across peers, then matched anchors, then years. These are counterfactual choices. A manager who prefers a name or has a different window may decline.
* Resample whole years and, separately, recurring anchor players with the original weights. Seed 191219 with 10,000 draws, 210126 with 5,000 for the displacement/replay book. A83's player interval resamples RBs. Player deletion additionally removes the player as a peer and as the settlement of a pick, recalculating denominators. Delete years separately. No refitting on deletions. CSVs ending in `-years` give the actual result and remaining estimate for each origin. MDE approximates 80% power at 5% by dividing block interval width by 1.4. A zero-change book cannot establish safety. Repeated seasons, peers and a common closing balance limit effective sample size.
* A block lower bound above −$1 clears the loss screen. An upper below −$1 would establish material harm. Neither a small negative nor an interval spanning −$1 proves harm. Use forecast errors, calibration, direction, concentration and earned-only reversals too. 80% dollar bands use absolute errors from the other origins in the same live-price band (breaks $37, $150, $400, fallback to all others below 15 observations). They diagnose dispersion retrospectively. They could not have been issued at the time. A wider band pays a penalty in the interval score. Small changes in signed bias or coverage alone are not evidence of a fix.
* Week 14 football selection used 2009–14 origins, labels through 2015, tests 2016–24. [Choice grid](choice.csv) averages relative squared errors across formats. For the RB workload fits hold out each training origin. For tail weight include the earned-only check. Annual replay fits tune on 2018–19 with outcomes through 2020, freeze training before 2021 for 2021–24. Closed-season origins are 2020–24 SF and 2018–24 1QB. Consensus uses 2020–24 / 2019–24. August swaps use 2021–25 / 2019–25.
* [Football](football.csv), [lineup](lineup.csv) and [market](market.csv) retain the first specifications, including losses. Changing the QB job surface, screening actual cameos, rolling the modern RB fit, the duration sensitivity, exposure guards, recalibrating the close against prior quotes and combinations are **post-hoc**. No new data split is claimed. The chosen thresholds below were set by football or accounting arguments. Do not search these seasons again for the highest dollar gain.

## What changed and why

### A31 · Keep the late games, avoid a second reset

The raw close gains $4.93/$4.01 but raises the 1QB calibration slope from 1.232 to 1.285. Matching budget and dispersion gains $4.83/$3.70 but worsens SF slope distance by .023. Instead, [news](checks.csv) reprices on the final regular-season stats, refitted levels and games, updated QB jobs, TE evidence and the existing prospect blend. On the common players use a positive power of the final quote and a common multiplier. Preserve the sum of prices and set the correlation numerator between the old price and its change to zero. This allows news to widen the spread without making old prices systematically predict the update. The transformation uses only the two price lists. No target enters. Slope changes shrink to +.011/+.004. Every year deletion retains at least $4.23/$3.13.

[#54](https://github.com/colinpating/MaxPF/pull/54) smooths **within** the season. Its last archived K + continuous jobs + prior forecast is W15 in 2020 and W16 in 2021–24. Re-matching on those prices, the end update still gains $1.45 [−0.34, 3.24] / $2.34 [0.64, 4.04]. RMSE falls 166.89 → 165.64 / 152.32 → 150.70. This comparison mixes the last two games with closing refits. It does not isolate a pure method change. Run A31 as the terminal checkpoint of #54, never add both gains. Require its clock-only test with a full late-week archive before deployment. St. Brown's late 2021 surge is plausible news. Brian Thomas Jr. in 2024 rose from $594 to $750 SF yet settled at $269. A hot finish can also be a bad extrapolation.

### A08 and A13 · Separate opportunity, bad play and relief

A08 protects only the portion of the annual prior above the quote for a top-64 rookie behind a veteran with at least six starts, a rookie with a documented absence or a current starting job, and medically affected second-year starters. Leave displaced healthy passers alone. Early choice was a half step, scaled by log pick and opening odds. The initial credit rose with starts but the underlying job calculation could still reduce the **total** quote. Gains $11.09/$5.04 did not clear either loss bound.

[Re-solving jobs](direction.py) at zero through 13 starts refits the historical start/games equations using only completed labels and reruns career pricing. Hold box scores, draft slot, age and other inputs fixed. A sitter wins the job at the first start. Keep the most recent starts first for existing starters. This is a synthetic direction test, not a claim all combinations are observed. Across 32 protected rookie paths the worst raw step was −$24.20/−$13.83. On each path use the running maximum of protected quotes and the suffix minimum of unprotected quotes. Both are nondecreasing. Interpolate by demonstrated scoring, from full protection at 12 points per 35 dropbacks or better to none at a cumulative one-game deficit of 12 points. This lets actual bad games hurt without penalizing a start itself. No negative steps remain in the path test. The constraint covers the rookie job path, not changes in performance, injury designation or team.

[SF](passer-sf.csv) and [1QB](passer-1qb.csv) give the paths. A simulated first start lifts 2017 Mahomes from $127 to $134 SF. Penix stays flat near $100. Rosen in 2018 goes from $128 to $126 rather than $169, then gets no help after losing the job. Anthony Richardson's injury and rushing still pull $266 to $426 SF against $94 settled. That is a risk a scout would recognize. Both year limits miss −$1 even though every individual deletion stays positive. Wait for fresh starters.

A13 re-estimates the weekly scoring distribution after removing non-starts under 10 dropbacks (also tested 20 and all). Preserve job evidence. Require at least three starts, the latest job, two of four recent starts, no medical hold, scoring above the format bar in starts, opener probability above .35 and smooth taper to full strength. McCoy gets zero. Applying the coefficient changes even to otherwise qualified QBs with **no cameo** gave +$0.68/−$1.20. Restricting to actual cameos fixes that direction. Jackson 2018 gets $107 → $226 SF. His gadget work understated starter output, but the full career paid $1,705. Without Jackson the gain falls to $0.20/$0.01. Only shadow that narrow case and wait for another independent promotion. The weak Winston 2024 settlement warns against a blanket starter premium.

### A02 and A14 · What can restore a back's work?

[Five annual workload regressions](football.py) residualize medical misses or continuous log capital against known role, health, price, prior service and age. Translate the incremental opportunity using the fold's partial payout slope. Both selected the strongest ridge and smallest dose, with early loss slightly above live. A02 changed just 1/5 decisions by format. A14 gained $0.04/$0.06. The indirect route explains little. [Reproduced the earlier direct rules](interaction.csv) at +$0.26/$0.08 and +$1.22/$0.92. [Role and timing checks](checks.csv) keep their earlier doses and address specific risks.

* A02 starts with [the medical rule](../../shortlist/RESULTS.md). Require current evidence of medical absence and actual missed time. Scale by the player's share of team RB carries and targets over his last four appearances, capped at full credit at half the room. Healthy job loss and no work get zero. The team still used James Conner, but Kerryon Johnson also gets $271 → $273 SF and settled below zero. A diagnosis is not a recovery forecast. Only 7/9 calls change. The 1QB gain falls to −$0.002 without Javonte Williams and −$0.112 using earnings alone. Coverage near 73% merits caution. Shadow as a small exception with a return-status log. Do not trade on it alone.
* A14 uses (price + $37) × log(105 / pick) / 128 with pick 300 for undrafted, floored at zero price. Fade through year three to zero by year four. A late pick can earn away the debit by 32 career appearances and half the recent backfield. Barkley's 2018 SF price goes $1,549 → $1,599. McCaffrey had both pedigree and an established role. The older full correction also raised an overpriced 2018 Elliott, a reason to fade rather than keep paying for the draft. The new rule survives every one-player deletion. Recheck when the next class matures, separately from the January freeze.

### A24 · What the crowd knows

**The experimental quote explicitly incorporates market information. Our actual prices do not.** For a benchmark use the last available DynastyProcess board, normalize to the same player budget and move at most 10% toward it. Halve that pull every 28 days of staleness, cap the change at 10% of the larger of $250 and live, and skip medical holds. Actual boards were 3–37 days old. [Pure consensus and unguarded comparison](market.csv) distinguish crowd forecasts from pricing. Pure consensus worsened RMSE by $6.26/$6.52. A guarded comparison can flag role news we missed, such as Taylor being priced too low in 2022. A famous but injured player can also retain stale name value. Keep the market out of any automatic valuation or claim about market inefficiency.

### A42 · Years six and beyond

Rebuild both annual legs and the QB year-five job state with the same normalized career curve and 5% age bound. Prices of pick counterparts stay fixed. Full strength won development. It gains $0.38/$0.53 overall but earned-only is −$0.06/+$0.18. [2016–19 vs 2020–24](interaction.csv) separates six or more earned seasons from shorter histories. The former gain $1.77/$1.26, the latter −$0.74/−$0.05. Earlier [completed-career checks](../../par_floor/tail-checks.csv) show years 6–10 RMSE 107.35 → 107.33 / 92.02 → 92.14.

[Requiring staying power](durable.csv) scales the extra quarter by year-five dollars divided by year-one dollars plus a $40 buffer, capped at one. SF earnings still come in just below zero and recent SF decisions lose $0.17. Pitts in 2021 rises $725 → $747 SF against $567 settled. A valuable fifth year is itself a forecast. Keep 75% until independent long careers settle.

### A60 and A03 · Which weeks earn money?

[Replay fit](lineup.py) separates weekly highs from placing prizes. Nonnegative slopes mean a started shortfall always costs money. Refit five annual corrections against the incumbent NFL component, then restore the blend, career adjustment and 8% discount. Actual replay lineups are chosen on projections. The two phase prices for a displaced point differ materially. At RB one regular-season point is worth $1.41/$1.81 and a playoff point $6.41/$7.46 in these [training fits](lineup-slopes.csv). The contender needs to beat the player actually available off his bench. Taylor 2021 benefits. Stroud 2023 also goes up despite disappointing returns, so this is no QB development fix. A [simple recalibration of seasonal PAR](reference.csv) gains more decision dollars but worsens SF RMSE by $0.24 and improves 1QB by only $0.02. Displacement improves both and reduces interval scores.

A60 fits separate rates for started gains and losses relative to a signed net-points control. It gives the largest increases to expensive QBs. Managers cannot selectively sit their bad weeks. [At fixed price and average scoring](isolate.csv), vary only dispersion relative to a typical player. Error rises $0.10/$0.08 and decisions lose $0.30/$0.03. Both the primary and isolated versions lose on earnings too. Reject the weekly premium on this evidence. This does not establish losses greater than $1.

### A83 · A trade preference needs a plausible counterparty

The [original 10% market-cost bid](swaps.csv) still gains $13.58/$10.21, with only 26/38 changes. Remove the most influential person on either side and the gains are $19.88/$5.99. Tightening from a 1.05 to 1.025 maximum price ratio leaves $14.24/$8.65 but lower year bounds of −$3.92/−$10.75. The broader player bounds already allow losses of $7.59/$3.02.

Learn a nonnegative workload premium from the next two seasons of price error vs similarly priced receivers, using opportunities per game, the square, share and receiving work. Cross-validate shrinkage by origin. The early fit selects zero in both formats. Zero switches cannot establish non-inferiority. An [expanding modern check](markets.py) starts from 2016 and permits only origins whose two outcomes finished before each August. Use strongest shrinkage with one year, cap at 20% of the existing RB quote. Only 7/6 calls change and only 3/5 on tighter matches. In 1QB only one year contributes positive decision dollars. A contender might pay for a secured role like Henry's. Chubb 2023 illustrates how quickly that assumption fails. A rebuilder may reasonably prefer the receiver. Collect more equal-price offers before treating this as an edge.

## Interactions and next decisions

All joint prices are recomputed before rescoring. Standalone gains have different denominators and cannot be added.

* On the [2021–24 shared replay book](checks.csv), displacing a starter plus fading capital earns $0.25/$0.30. Adding the medical guard gives almost the same result, $0.250 [−0.047, +0.498] / $0.296 [+0.050, +0.617]. RMSE improves $0.35/$0.51. Earned-only gains are $0.16/$0.18. The unrefined [stack](interaction.csv) earns $0.26/$0.34. Keep individual logs to identify whether the medical rule contributes anything new.
* Adding the supported tail to that refined combination changes the gains to −$0.21/+$0.30 and earned-only to −$0.32/−$0.01. Adding weekly upside instead leaves +$0.06/+$0.22. Both reuse information already in the quote. Do not deploy either addition.
* For [overlapping QBs](direction.csv) take the larger of the two corrections when there is qualifying cameo credit and otherwise keep the guarded quote. The union earns $6.71 [−0.10, 15.23] / $1.97 [−0.64, 5.36]. Moving from 109 young snapshots to 357 combined also dilutes losses. This cannot clear A08 on its own cohort.
* A31 comes at a different date. Update the underlying price once. Do not add a season-close bonus to a Week 14 quote or roll a temporary medical adjustment into the next season. A24 is a check on every price. A83 concerns specific offers. Neither is a component of the joint NFL price.
* Next evidence should be recorded before seeing new results. Separate changed from unchanged calls, freeze interval construction on earlier years for prospective use and log job loss, medical clearance, actual backfield work and holdovers. Do not tune again on January's sealed tests. No scheduled refresh or shadow job has been activated.

## Reproduction

Use the archived inputs described in the [parent run](../RESULTS.md#reproduction), including the corrected payout labels. Set X to a fresh private scratch directory, Y to the dated young-QB job panels and fit parameters, SM to the [smooth run](https://github.com/colinpating/MaxPF/tree/7555434/fit/inseason/smooth) with dated league tables, and EXT to the extended weekly NFL cache. Keep raw and private files outside the public tree. Use only trusted serialized inputs. Create the two annual career endpoints with the companion private branch at 8fb1ad0 and its retention environment first, with the same X. Run from here in separate processes, one numerical thread each.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
RAW="$EXT" nice -n 10 python qbs.py
nice -n 10 python football.py
nice -n 10 python markets.py
nice -n 10 python lineup.py
nice -n 10 python lineup.py --reference
nice -n 10 python lineup.py --isolate
nice -n 10 python interactions.py
nice -n 10 python refinement.py
nice -n 10 python survival.py
RAW="$EXT" nice -n 10 python direction.py
nice -n 10 python report.py
nice -n 10 python -m pytest test_followup.py
```

Scoring checks the original sample, eligible pairs, RMSE and bias before reporting any base comparison. QB changes are differences applied to the frozen quote. The rebuilt unperturbed annual leg differs by at most 0.012 value points per season. Preserve the existing quote as the offset in both versions. The separate output tables keep the aggregate uncertainty, every omitted year and examples without requiring any private inputs to run the regression tests.
