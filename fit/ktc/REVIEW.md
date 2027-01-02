# Review a big price gap before trading

Read the [group error list](INSIGHT-FLAWS.md) alongside individual flags. When the market was closer, investigate the forecast before proposing a trade. A historical group concern alone cannot withhold or restore a current player.

Start with the possibility that our projection is wrong. [This week's report](current/FLAGS.md) explains the individual signals. [The first follow-up](../young_qb/GAP_CHECK.md) records what held up in replay. Market optimism, a missing injury and a broken model can all produce the same gap.

## Wednesday

Run `nice -n 10 bash fit/ktc/refresh.sh` in the usual working layout. It downloads the weekly stats needed by the [provisional QB rule](../young_qb/PROVISIONAL.md), prices both leagues, runs disagreement.py before building suggestions and writes the report plus `current/desk/flags-{sf,1qb}.json`. The per-horizon QB working file stays outside Git. The forecasts use the NFL cut and the report also sees the dated roster status. Its status can be more recent than the NFL cut. Never use December status to evaluate an earlier forecast.

1. Read new patterns and the largest cases in both directions. Check against prior weeks, lineup needs and plausible offers. Find a dated explanation for an injury or depth chart change. A new club can imply a new scheme, but the feed cannot verify a coordinator's plan, return timetable, fifth-year option or a demotion.
2. Verify identity, data cut, role, availability, unit conversions, career curve and market comparison before changing a price. Reproduce any coding error and add a regression check. For a shared forecasting error use early selection then matched lifetime trades and both paired ranges on held-out classes. Keep [the January seal](../HOLDOUTS.md). Do this without waiting for a manager to identify a bad recommendation.
3. Follow the [paired release procedure](../../tools/ROOKIE_SYNC.md#check-and-release-together) to copy and verify the reports against the matching boards. The public files have player IDs, league keys and explanations. No private prospect rows, medical histories or other leagues' managers belong in the review. Show Colin material changes before publishing.

## What counts

Screen every rostered player, including players with a neutral or missing quote. The rank cutoff only controls which gaps count toward patterns. Keep full evidence for the highlighted players and every hold in `flags`. The remaining players who passed appear as compact asset index and player ID pairs in `passed`. The Desk and copy steps require coverage of the whole roster. The model review affects suggestions only. Players on hold still count in lineup calculations and remain available manually.

Run the [paired rebuild](README.md#dynasty-desk-reports) after changing a decision. The reserve check covers RES, PUP, RSR and RSN even without an Out report. A healthy scratch, practice squad listing or suspension alone does not establish an injury.

Rank each direction among rostered non-pick players with KTC quotes and defined gaps. Use KTC minus the usual KTC quote at the player's projected price, in KTC units. Positive means the market pays more. Take 25 each way in each league. Equal gaps preserve the export order. Separately review other priced young QBs, prior warnings and the first five $37+ watchlist candidates with no listing or only a Questionable tag in each direction for the relevant owner side. Only reviewed, plausible names can take a watchlist slot.

A pattern is four players in one direction sharing a tag or a position and tag. It opens a research question. No number of receivers or tight ends on the list blocks an individual recommendation by itself. The [first screen](../young_qb/GAP_CHECK.md) rejected raising young WR prices and found no case for an across-the-board TE cut. The provisional lifetime lead concerns receivers ranked 13th or lower. Do not apply it to elite wideouts. KTC includes resale expectations that can differ from a manager's discounted winnings.

The [second review](../young_qb/SECOND.md) distinguishes material uncertainty from debate about a price.

- Withhold on missing NFL identity, current NFL reserve or Out status, or a latest Out report without an updated Questionable listing. Fantasy IR, a team move, a contract year, age, draft weight or Questionable alone do not suppress. For trade searches only, a listed IR player with just the reserve warning stays eligible with a dated flag. Other review holds still apply. The feed cannot resolve every return date.
- Require four meaningful games across the prior regular season through Week 17 and current games through the cut. For QBs in NFL years 1–3, count scheduled starts in completed games every week, even before job forecasts are available. Relief appearances do not count. For receivers count three-target games and for RBs require three carries plus targets. This is a recommendation screen only. A QB change from one starter for two games to another for the next two is a separate hold. Check whether it is temporary injury cover.
- Keep a young QB under model review after at least three starts in four team games if year-five expected games fall more than 40% from year one, or opener probability above 80% comes with fewer than ten expected games. The job forecast only runs from Week 14. A weak four-game swing in touches is no longer a trigger.
- Other reviewed players keep their recommendations and get evidence on the player sheet. Counts of eligible gaps do not equal actual trade offers. Check prices, lineup eligibility, owners and the market limit before showing a swap.

A tight end drafted by pick 105 within the last four classes is held as a buy when his best college season was at most 1.25 receiving yards per team pass attempt. Our prices ran high on that group before and after the draft ([evidence](rookie_classes/README.md#light-college-receiving)). Injuries are reported first.

## Clearing a case

The default is to keep missing information and suspected flaws out of automated suggestions, including both sides of peer comparisons. These players remain available for manual analysis. A prior warning follows the player ID for reassessment when prices reorder or vanish temporarily. It clears automatically if the current evidence no longer triggers a hold. A prior warning by itself cannot renew a hold.

After review, an evidence-based clearance can be recorded in [flag_reviews.json](flag_reviews.json). Copy the exact public `id`, `side`, `gap`, `league`, `week` and `market` from the current report (league, week and market are at the top of the JSON). Add one short, public-safe `evidence` sentence. Use the JSON list, one object per case. A stale gap or duplicate review fails the build. A different market date or week requires a new assessment if the issue persists. No current player was manually cleared.

For a clearance or corrected feed rerun the refresh, including the audit, before the hub copy. Check that both flag files match. The copy verifies release and player identity, carries a matching audit digest to the value, needs, trades and insights files, and omits flagged roster matches. The MaxPF simulation remains independent. Rerunning with unchanged inputs leaves the JSON unchanged and marks existing patterns as repeats.
