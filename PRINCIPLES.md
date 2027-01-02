# What Colin wants from the football models

Start with the decision. Who would we pick, keep, buy or sell? What would the other manager want in return? A more accurate number is useful when it changes a decision or makes the risk clearer.

## The money we care about

Maximize expected lifetime winnings. Count next season in full and divide each subsequent season by another 1.08. The practical estimate uses five annual forecasts, adjusted once for value after year five. The hybrid uses aging and survival from one season to the next, anchored to observed longer careers. Avoid adding a second tail or discounting twice.

Value an extra player by what he adds over the alternative. Use the [money-weighted replacement levels](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) from the cleaned league replays. Count $3,700 for first, $1,250 for second, $500 for third and $40 per regular-season weekly high. A value point represents $37 of expected additional winnings on this scale. A lineup point, a point above replacement, a market quote and a dollar each answer different questions.

Use both leagues. Super Dynasty has superflex and the 2028 TE rules in every modeled year, including 2027. A TE catch scores 1.00, other catches 0.50. Die Nasty starts one QB and scores all catches at 0.50. Match the actual roster, scoring and schedule for league simulations.

Start with what a real dynasty manager can do and has an incentive to do. Keep league rules fixed even when breaking one improves a backtest. Trace a crowded roster through the draft, cutdown, a bye, an injury and a return. Who loses a spot? Would we really cut that player or leave that starter on taxi? Check those decisions against actual managers. If an unrealistic assumption hides a scoring miss, fix the assumption and diagnose the miss separately.

## How to judge an idea

Give the challenger its strongest honest test. Ask what football mechanism it captures, what else could explain the pattern, and which awkward player or trade might disprove it. Tune on earlier data. Compare against live on the same later players, seasons, peers and draws with information available at the time. Keep a record of where we've already looked in [the holdout ledger](fit/HOLDOUTS.md).

See [the football sanity report](tests/sanity/SANITY.md) for examples. Run `python tests/sanity/report.py` for a fresh read. The weekly context rows use the dated NFL coverage table when available. These prompts never gate a release.

For trade decisions, ask how many discounted dollars the changed calls gained or lost. Check team valuation errors and who gets systematically overpriced. Show the uncertainty and how much rests on one class or player. On a genuine tie, prefer the truer, consistent approach if it causes no harm. Keep the method similar across positions unless the shared version is significantly worse or doesn’t help, and check a fix for one position on the others. Describe why a surprising result deserves belief or what information is missing.

Take market prices at market. Grade insights with zero trading costs. A rise on a ranking board, an offer someone accepted and an increase in winnings are different claims. Explain which one the evidence supports.

## What reaches the site

Show Colin the result and the surprising examples before publishing. The site is public. Colin approved Sleeper team and owner display names for Super Dynasty and Die Nasty only. Keep all other manager details, private inputs and credentials out of public files. Trade research stays anonymous. Rebuild at the source, update the matching hub copies and check the displayed values, dates and phone view together. Keep locked forecasts intact for the scheduled comparison.
