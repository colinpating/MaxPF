# Football sanity report

Week 15 snapshot built 2026-12-28 · advisory only. SF first. A price point is $37. Prices use the discounted annual columns. Flags start a conversation, thresholds are illustrations. Historical trade checks use their own recorded comparisons. Fixed-game examples use Week 14.

| Question | Read | Evidence and interpretation |
|---|---|---|
| Sitting QB | Look | Ty Simpson, 0 statistical games, 7.7% draft weight and 1.40 points. A plan to sit could look like failure. |
| Job vs clock | Look | A rookie QB playing 13 games instead of zero loses only 0.06 extra percentage points of draft weight. The calendar does most of the work. |
| Blocked early back | Look | A blocked second-round RB and a 13-game regular differ by 2.04 percentage points of draft weight. Check who took the carries. |
| rookie_questions | Missing | UndefinedVariableError · check inputs before drawing conclusions. |
| context | Missing | ValueError · check inputs before drawing conclusions. |
| Exits in aging | OK | 2155 exits in the transition audit. Missing next years count, including retirement. Exit is not a confirmed retirement. |
| Returns after missing a year | Look | 333 historical returns. Check how many comebacks the selected simulation permits. |
| QB after year five | OK | 12 young QBs above three have median estimated tail 2.65 before normalization. Do not add it twice. |
| WR after year five | OK | 31 young WRs above three have median estimated tail 0.53 before normalization. Do not add it twice. |
| QB ages 23–33 | OK | At fixed year-five strength the largest annual factor change across formats is 1.26%. Check for bumps over 5% or increases. |
| RB ages 23–33 | OK | At fixed year-five strength the largest annual factor change across formats is 2.78%. Check for bumps over 5% or increases. |
| WR ages 23–33 | OK | At fixed year-five strength the largest annual factor change across formats is 2.61%. Check for bumps over 5% or increases. |
| TE ages 23–33 | OK | At fixed year-five strength the largest annual factor change across formats is 1.89%. Check for bumps over 5% or increases. |
| Second QB slot | OK | 24/24 top SF QBs cost more than in 1QB. Investigate any inversion. |
| TE premium response | OK | Same top 12 TEs have median 7.75 vs 5.23. Both scoring and replacement move. |
| TE rule date | OK | Catch settings through all five seasons ['100', '100', '100', '100', '100'] / ['50', '50', '50', '50', '50'] in hundredths. |
| SF replacement | Look | Payout threshold minus old started-lineup proxy at the same catch scoring, QB/RB/WR/TE +1.88/+0.60/+0.79/+0.48. Different targets and replay settings can explain a point or more. |
| 1QB replacement | OK | Payout threshold minus old started-lineup proxy at the same catch scoring, QB/RB/WR/TE -0.08/+0.57/+0.82/+0.06. Different targets and replay settings can explain a point or more. |
| Discount once | OK | Largest difference from the public SF comparison is 0.00000 points. The comparison columns already include the discount. |
| Prospect units | OK | Annual columns reconcile for 316 prospects in both formats. |
| sf slot order | OK | First and twelfth cost 21.11 and 5.98. Largest later-slot advantage 0.00. |
| 1qb slot order | OK | First and twelfth cost 19.73 and 4.54. Largest later-slot advantage 0.00. |
| sf third draft | OK | 60 rights. A generic first averages $365.09. Check for no contribution before 2029 and full prices through 2033. |
| 1qb third draft | OK | 60 rights. A generic first averages $332.05. Check for no contribution before 2029 and full prices through 2033. |
| sf projected drafts | OK | Mean slots 5.2–7.5. Check one full class per draft from 2029 through 2031, discounted only once. Only the first has trade rights. |
| 1qb projected drafts | OK | Mean slots 5.7–8.1. Check one full class per draft from 2029 through 2031, discounted only once. Only the first has trade rights. |
| sf unresolved reviews | OK | 103 reviews pending, 0 conflicting watchlist entries. Check both sides before calling a gap a bargain. |
| sf eligible price gaps | OK | 35/50 leaders and 210/313 audited names eligible. A cluster alone must not suppress a signal. |
| sf forecast concerns | Look | Shedeur Sanders, Joe Milton, Spencer Rattler, Mason Taylor, Nate Boerkircher, Will Kacmarek, Oscar Delp |
| sf position concentration | Look | WR 16/25 above, RB 11/25 below. Above means KTC pays more than usual. Check the shared quote curve and lineup scarcity. |
| 1qb unresolved reviews | OK | 94 reviews pending, 0 conflicting watchlist entries. Check both sides before calling a gap a bargain. |
| 1qb eligible price gaps | OK | 36/50 leaders and 199/293 audited names eligible. A cluster alone must not suppress a signal. |
| 1qb forecast concerns | Look | Joe Milton, Shedeur Sanders, Spencer Rattler, Nate Boerkircher, Mason Taylor |
| 1qb position concentration | Look | WR 23/25 above, RB 11/25 below. Above means KTC pays more than usual. Check the shared quote curve and lineup scarcity. |
| Young starter games | Look | Spencer Rattler 5.0 → 2.3, Shedeur Sanders 5.5 → 3.0, Joe Milton 4.8 → 1.6. Of 9 priced starters with at least three of four starts, check any projected games decline over 40% by year five. |
| No. 1 picks with the job | OK | Fernando Mendoza 87%, Caleb Williams 96%, Cam Ward 94%. Check next opening day odds under 70%. These are a diagnostic, never a second multiplier. |
| Injury vs QB job loss | OK | 4 medical exceptions. Reserve status or a recent Out report must preserve the old games forecast. |
| Opening job vs workload | OK | None. Check a likely starter over 80% with fewer than ten projected games next season. |
| sf rookie WR vs QB2 | Look | 198 pairs, 0 flips from the old switch, 33.8% hits. Repeated opponents make this volatile. |
| 1qb rookie WR vs QB2 | Look | 329 pairs, 7 flips from the old switch, 52.3% hits. Repeated opponents make this volatile. |
| Consolidation | OK | The live calculator assigns 13343 vs 8000 to 8000 vs two 4000s. A manager giving up the star may ask for more. |
