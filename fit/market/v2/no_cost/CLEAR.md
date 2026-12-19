# What a manager can take from these leads · Dec 19, 2026

Historical record at `51e48e2`. The current [lifetime study](../LIFETIME-RESULTS.md) supersedes these cards. To reproduce this version’s export commands use that earlier revision.

Before writing the cards, ask what the manager is trying to buy.

- **Older for the position.** Age anxiety can make a veteran affordable while the role still lasts. Check for lost snaps or a job change before paying for a starter. Two players cost about the same in August. An extra prize dollar over the younger option says nothing about recovering the purchase price. The two 1QB differences almost cancel.
- **Model ranking (1QB).** A manager may chase summer news. Last December’s model might also have missed a real injury or depth chart change. Use the ranking gap to prompt a job check. The player range includes a loss and the small resale difference is uncertain.
- **Young early picks at WR.** A buyer can pay for a breakout before the route share arrives. A one-season shortfall matters to a contender and cannot tell a rebuilder to give up on a 22-year-old.
- **Backs aged 25–26.** Fear of a short career can lower the price while a starter still has the carries. Confirm workload and avoid counting on a resale buyer. The market estimate for each format allows either sign.
- **Firsts.** Rookie excitement and the option to wait may both matter. Follow each slot into its June consensus rookie. Neither date measures selling a pick during draft fever. November resale arrives midseason, April after the rookie season. Both comparisons use a full rookie season for prizes. They share draft classes and cannot choose the better month. A contender needs points sooner than a rebuilder.

## What the dollar lines add

The matched August studies compare replay prizes directly, without subtracting a price. The other studies compare prize dollars after deducting a one-season cost, measured against the same calculation for players on that month’s top-180 board. That includes the group itself where applicable. Higher means better in each difference.

Use `lead_dollars.py` with the original archived inputs. Each price is a share of its own board’s top-180 total. Multiply the change in share by the **opening** top-180 dollar budget (opening total × that board’s dollars per point). The rate uses the prior December forecast for the payout season, including its second season for November. An equivalent check multiplies each individual percentage change by its own opening cost. Difference the pair or group at that point, then average years equally. An equal-weight percentage and a dollar difference need not have equal precision. No future rate, imputed exit sale or trading fee enters the conversion.

`lead_years.json` retains only annual aggregates. The script checks both original effects and counts each year against the zero-cost studies. On the public cards the payout range is the original whole-season interval. The resale dollar range repeats the same season resampling in dollars. The original percentage test, both original interval types and grades remain in Evidence. Companion results provide context even where the study never selected that leg as a lead. No new claim was graded.

The displayed net adds the two unrounded differences with each study’s original coverage. It is a descriptive comparison in season dollars. It cannot be collected as cash, does not measure lifetime profit and has no independent test. The two legs can have different observations. Requiring both measurements on each observation moves 1QB older players from −$0.46 to +$0.29, effectively even either way. Every other sign holds. November resale and full-season payout also overlap in time.

Regenerate the reviewed JSON offline with `python export_leads.py` and verify with `python export_leads.py --check`. For the public copy run `python tools/research_study.py /path/to/maxpf/fit/market/v2 --copy` in the hub and repeat without `--copy`. Review fresh exports before updating the hub digests.
