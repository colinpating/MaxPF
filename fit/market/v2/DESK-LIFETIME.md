# December 20 Desk settlement

**Grading update, December 20.** [Who priced it better?](CONFIDENCE.md) supersedes the Provisional display rule below. This note still controls the lifetime amounts. [Results](CONFIDENCE-RESULTS.md) separate earned-only errors from both closing valuations.

Use our preseason estimate of remaining winnings for the Desk. Keep the registered studies and market-price control intact. This answers an accounting question on already used seasons. The [January seal](../../HOLDOUTS.md) still applies. Every grade stays provisional.

* Positions use the consistent dated refits from [the position review](POSITION-REVIEW.md), including the 1.25 TE sensitivity. Follow the same assets, including the rookie acquired with each pick. Use the historical orders through 2025, the first 48 linked entrants by August DynastyProcess price in 2026, and the lagged generic ladder in 2027. Rank only comes from the market. Replay the next full seasons through 2025. Add the August model balance including the hybrid once, assigning zero to unlisted names. Discount December 31 payouts and the balance separately to month end (August 2026 uses the 28th). Sum by opening role, then divide by the total across roles. Stop at the preseason close. Later forecasts remain visible. The published class-specific control stays pinned to its original build.
* Matched purchases reuse the [trade study](TRADES-LIFETIME.md) preseason vintage. Like the position series this uses the closed 2025 forecast plus rookies, but these are distinct retrospective refits. Compare [the new table](model_close/lifetime_results.csv) to [the original](lifetime_results.csv). The same seven displayed leads keep their signs. Backs 25–26 turn positive in both formats and young early-round SF receivers turn negative. Player intervals span zero. Workload changes and slow starts can move a peer group. Avoid paying for the average when a specific role is insecure.
* Actual deals use [the original paired sample](TRADES-LIFETIME-RESULTS.md) and the model end column, with earned-only and market-close columns for the same deals. The old SF next-season edge reverses to −$66. Full-price calls gain $32 SF and $30 1QB with our mark, lose $33 and $12 with a market mark. Each method rewards its own persistence. Preseason upside can still matter to a rebuilding manager. A contender needs starts. No automatic trade rule follows.

## Reproduce from frozen private inputs

Run locally in this directory with the original external cache variables from the cited studies and single-thread BLAS. Keep intermediates outside Git.

1. With T set to the final mature position archive and the historical Git object 0069d61 available, run `python positional.py`. Keep the original publication in the comparison, even after later weekly refreshes.
2. Restore T to the PR 45 trade directory with its settled private ledger. Run `python export_trades.py`. Earlier first-year exports now live under `first_season/`.
3. Use a separate private L with the same November cash files as [the original study](LIFETIME.md). Run `python model_close.py`, `python export_leads.py` and `python export_leads.py --check`. Only aggregate CSVs, reviewed role-only examples and public JSON go to Git.
4. The hub’s three study copy tools pin the six exports. This is a one-time review outside weekly prices. No recalibration or 2026 outcome scoring.
