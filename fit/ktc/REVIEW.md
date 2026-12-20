# Review a big price gap before trading

Start with the possibility that our projection is wrong. [This week's report](current/FLAGS.md) explains the individual signals. [The first follow-up](../young_qb/GAP_CHECK.md) records what held up in replay. Market optimism, a missing injury and a broken model can all produce the same gap.

## Wednesday

Run `nice -n 10 bash fit/ktc/refresh.sh` in the usual working layout. It downloads the weekly stats needed by the [provisional QB rule](../young_qb/PROVISIONAL.md), prices both leagues, runs disagreement.py before building suggestions and writes the report plus `current/desk/flags-{sf,1qb}.json`. The per-horizon QB working file stays outside Git. The forecasts use the NFL cut and the report also sees the dated roster status. Its status can be more recent than the NFL cut. Never use December status to evaluate an earlier forecast.

1. Read new patterns and the largest cases in both directions. Check against prior weeks, lineup needs and plausible offers. Find a dated explanation for an injury or depth chart change. A new club can imply a new scheme, but the feed cannot verify a coordinator's plan, return timetable, fifth-year option or a demotion.
2. Verify identity, data cut, role, availability, unit conversions, career curve and market comparison before changing a price. Reproduce any coding error and add a regression check. For a shared forecasting error use early selection then matched lifetime trades and both paired ranges on held-out classes. Keep [the January seal](../HOLDOUTS.md). Do this without waiting for a manager to identify a bad recommendation.
3. Use `python3 -I tools/copy_redux.py ../vibe-projects-hub` and the hub's check_desk.py. The public files have player IDs, league keys and explanations. No private prospect rows, medical histories or other leagues' managers belong in the review. Show Colin material changes before publishing.

## What counts

Rank each direction among rostered non-pick players with KTC quotes and defined gaps. Use KTC minus the usual KTC quote at the player's projected price, in KTC units. Positive means the market pays more. Take 25 each way in each league. Equal gaps preserve the export order. Separately review other priced young QBs, prior warnings and the first five healthy $37+ watchlist candidates in each direction for the relevant owner side. Only reviewed, plausible names can take a watchlist slot.

A pattern is four players in a direction sharing a tag or a position and tag. Ten at a position also puts any otherwise unexplained gap in that direction under review. These are prompts for a human, with no statistical significance implied. Counts overlap. A large positional gap could come from fitting a common KTC curve even if projected payouts are sound.

Signals include season games with stats (six or fewer), carries plus targets changing by three per team game over two four-game stretches (at least three appearances in each), reserve or reported status, change of club, listed contract expiry, a draft weight over 10%, fewer than 35 TE targets and age at least 32 QB, 27 RB, 29 WR or 30 TE. The cumulative TE threshold is especially conservative early. Young QB checks include three starts in four games and projected games dropping more than 40% by year five. Job odds are diagnostics. The [sanity report](../../tests/sanity/SANITY.md) also checks first overall picks, medical exclusions and the watchlist.

## Clearing a case

The default is to keep missing information and suspected flaws out of automated suggestions, including both sides of peer comparisons. These players remain available for manual analysis. A prior warning follows the player ID when prices reorder or vanish temporarily. Repeated flags need football evidence, not a market price target.

After review, an evidence-based clearance can be recorded in [flag_reviews.json](flag_reviews.json). Copy the exact public `id`, `side`, `gap`, `league`, `week` and `market` from the current report (league, week and market are at the top of the JSON). Add one short, public-safe `evidence` sentence. Use the JSON list, one object per case. A stale gap or duplicate review fails the build. A different market date or week requires a new assessment if the issue persists. No current player was manually cleared.

For a clearance or corrected feed rerun the refresh, including the audit, before the hub copy. Check that both flag files match. The copy verifies release and player identity, carries a matching audit digest to the value, needs, trades and insights files, and omits flagged roster matches. The MaxPF simulation remains independent. Rerunning with unchanged inputs leaves the JSON unchanged and marks existing patterns as repeats.
