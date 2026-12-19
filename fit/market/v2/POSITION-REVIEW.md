# Why did the receiver line fall?

**The trough was December 2025.** The SF share was 33.1% in August 2024, 29.8% in August 2025 and 23.8% in December 2025. It **rose** from 23.9% in January 2026 to 25.6% at the December 18 close. The year labels in the first preview marked January. The plots now label January explicitly.

Advancing the forecast by a year took away some of the premium on young receivers. Brian Thomas Jr. and Justin Jefferson scored much less per game and Malik Nabers played only four games. Tight ends held almost the same dollars while the rest of the pool shrank.

## Read the calendar

Shares below are WR / TE as percentages of all modeled lifetime value on the KTC roster, including the next four rounds. [Every month from January 2024](position_audit.csv) reports roster count, input coverage, forecast season, absolute dollars, price components and contributions to the share change. Scoring stays fixed down each column.

|Board|SF 1.00|SF 1.25|1QB 0.50|What changed|
|---|---|---|---|---|
|Aug 2024|33.1 / 12.5|31.7 / 14.7|34.8 / 10.0|SF incoming WRs contributed $3,564 across the league.|
|Aug 2025|29.8 / 12.8|28.6 / 15.1|31.0 / 10.0|Incoming WRs contributed $2,286. That explains $1,278 of the $1,348 WR dollar decline. RBs added $2,629.|
|Sep 2025|27.5 / 12.5|26.4 / 14.5|29.4 / 9.9|Kickoff rolls the first forecast from 2025 to 2026. First NFL update through Week 4. Next draft rights lose one year of discount.|
|Oct 2025|27.3 / 13.3|26.3 / 15.5|29.4 / 11.3|Week 8. McBride and Warren rose while Hunter fell. SF WR dollars actually edged up.|
|Nov 2025|25.5 / 14.9|24.5 / 17.4|27.1 / 12.1|Week 12. Price revisions to returning WRs cost 1.64 share points. McBride rose again.|
|Dec 2025|23.8 / 15.0|22.9 / 17.2|24.6 / 12.4|Week 17 and annual refit. WR dollars fell another $548 and RBs gained $1,046.|
|Jan 2026|23.9 / 15.1|22.9 / 17.4|24.7 / 12.5|No January forecast turn. Through March only basket membership moves.|
|Aug 2026|25.8 / 15.8|24.8 / 18.1|26.7 / 12.8|April draft turnover lifted SF WR share by 2.0 points net. Small roster changes through August.|
|Sep 2026|23.7 / 15.1|22.8 / 17.4|25.3 / 12.3|Kickoff rolls to 2027 and the NFL update is only three weeks old.|
|Oct 2026|26.0 / 14.4|25.1 / 16.3|27.9 / 12.1|Week 7. Same-name revisions recovered 1.85 points of SF WR share.|
|Dec 2026|25.6 / 14.1|24.8 / 16.2|27.0 / 11.2|After Week 11 at 25.5 / 14.2, Week 14 barely moved SF.|

## Two ways to isolate the move

**Full book, August to December 2025.** SF 1.00 WR share lost 6.01 percentage points. Price updates on the four common forecast years contributed −3.88 points. Dropping 2025, adding 2030 and rebasing discounted contributions contributed −3.61. Receiver turnover contributed −0.02. Other players added 1.99 by losing value themselves and rights cost 0.49. For 1QB those components were −4.17, −3.72, −0.02, +2.11 and −0.59. The same SF comparison on a separately selected DynastyProcess basket goes from 29.8% to 23.8%. The standard basket sizes stayed 300 and 288 plus 48 rights. KTC price coverage by our forecasts exceeded 99% in both leagues throughout August 2025 to December 2026.

The share identity in [pos_audit.py](pos_audit.py) uses the change in position dollars minus the average share times the change in total dollars, all divided by the average total. Compare overlapping forecast years at the later date by multiplying earlier discounted contributions by 1.08. The lifetime adjustment is already in the annual prices. The CSV takes adjacent differences. Applying the same formula directly to the two endpoints gives the figures above. The rolling-window term measures an accounting change and includes different player ages at the endpoints.

**Fixed NFL forecast, same 90 SF and 88 1QB receivers.** Keep the Week 17 fit and payout conversion trained through 2024. Advance only age, then add one NFL year to the experience input that interacts with draft capital. Then substitute the new season evidence, still holding the fit fixed. Finally include the annual refit. These are ordered contributions to five discounted seasons of PAR in dollars, before the low-price correction, hybrid or prospect blend. They do not add to the preceding share decomposition.

|Group|Aug NFL estimate|Age +1|Also experience +1|2025 evidence|2025 refit|
|---|---:|---:|---:|---:|---:|
|SF WR|18,385|16,612|14,685|13,324|13,063|
|1QB WR|16,452|14,785|13,014|11,850|11,672|
|SF TE (35)|6,517|6,134|5,485|5,720|5,709|
|1QB TE (34)|4,116|3,876|3,442|3,765|3,798|

About 70% of the SF holdover decline came from the age and experience inputs in this order. Production and availability took another $1,361. Relearning the coefficients, thresholds and rate cost $261. The SF WR replacement level moved from 9.10 to 9.08 and TE from 8.17 to 8.23. In the full WR basket the small-season adjustment went from −$1,364 to −$1,591, the hybrid shifted from −$738 to −$826 and the smooth blend on returning players from −$30 to +$52. Incoming rookie quotes are counted separately until the first update. There is no evidence of a release-day cliff. Whether the model fades the draft pedigree of young WRs too quickly is a separate, untested question.

**TE share is a denominator story.** SF 1.00 TE dollars went from $8,029 to $8,014 while the total fell from $62,763 to $53,536. Other players shrinking added 2.45 share points, larger than the net TE increase. McBride ($515 → $840), Fannin ($154 → $510) and Warren ($403 → $603) offset declines including Bowers ($982 → $763) and LaPorta ($440 → $268). McBride drew 161 targets. Fannin and Warren drew 107 and 104. Bowers and LaPorta recorded 12 and nine statistical games. Both SF scenarios show a TE gain, so the reception rule cannot explain the timing.

## Would a manager act on it?

- **NFL evidence.** Through Week 17, Thomas fell from 14.2 to 8.3 half-PPR points per statistical game ($806 → $297) and Jefferson from 16.2 to 9.1 ($703 → $225). Smith-Njigba went from 12.5 to 18.1 ($500 → $768). Those revisions have a football basis. Nabers ($993 → $487) still scored 12.0 per game in four appearances. Missed time can reduce projected production without proving a loss of talent. Check health, quarterback and role before acting on a price like that. These are model revisions, not individual realized winnings.
- **Market behavior.** Youth, name recognition and the ability to resell can protect a WR quote. A manager taking a shorter-lived RB needs real starts in return. A manager consolidating into one star may reject a bundle even if the board totals agree. No proposed deal was priced or tested here.
- **Desk takeaway.** Compare a spare receiver outside KTC’s first 12 with an established starting back when the other team needs a receiver. At 1.00 SF and 0.50 1QB, WR13 onward contributes −$642 / −$622 per team, versus +$248 / +$273 for WR1–12. RB1–12 contributes +$262 / +$321, while the rest contributes −$128 / −$108. The overall RB composition range crosses zero in both SF scenarios. Do not infer a bargain on a committee back.

Two near-equal SF KTC quotes illustrate when this could matter. The December 18 published prices put Jonathan Taylor (5,588 KTC, $426 modeled) ahead of Nico Collins (5,548, $198). Taylor had 240 carries and 53 targets through Week 14. Collins saw 84 targets in 11 games. A team short at receiver may value Collins more than the payout estimate. With a different pair the call reverses. George Pickens (5,667, $353) beats De’Von Achane (5,656, $202) in the model, but Achane has just three statistical games after averaging 18.8 points through Week 14 a year ago. Ask about health and expected workload before trusting that discount. These are illustrative asks, with no acceptance or profit assumption.

## What was fixed

The old line changed to published player and class-specific pick quotes only for its final point. The reconstruction also previously fitted each rookie horizon on its own support and normalized the career tail to that week's players. It now refits five settled rookie seasons together with the production extrapolation limits and an out-of-class conversion, uses the seven-year draft table and keeps a mature-cohort reference for the hybrid. It uses the frozen early-season update and generic rights across **all** months. [The main report](POSITIONS.md) explains what remains approximate. The live price files are unchanged. With the 2027 class-specific board the actual closing pick quotes sum to $8,304 / $6,922 against $8,780 / $7,806 for generic slots. This is the largest difference in the closing comparison.

|Gap in dollars per team, previous → revised|QB|RB|WR|TE|Picks|
|---|---:|---:|---:|---:|---:|
|SF 1.00|−17 → −22|+146 → +134|−383 → −394|+124 → +116|+131 → +166|
|SF 1.25|−25 → −29|+112 → +99|−422 → −431|+214 → +204|+121 → +157|
|1QB both|+3 → −5|+234 → +213|−323 → −348|−9 → −19|+96 → +160|

All price comparisons are descriptive. Previous seasons were already used. No new outcome, including the sealed 2026 season, was tested for a market edge.
