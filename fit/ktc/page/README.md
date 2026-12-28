# Dynasty Desk trade export

The [weekly export](desk.cjs) creates a single pricing release per league. Dynasty Desk reads it for the calculator, finder, recent trade review and team plan. The former standalone interface has been retired. The small HTML in current is a compatibility redirect for old links and legacy publication jobs. No model step reads HTML.

## Shared trade finder

[Finder](finder.cjs) and [lineup](lineup.cjs) serve both the export and Desk. The single-swap finder keeps its $37 player threshold. [Uneven packages](packages.cjs) search Colin's players and picks in both directions and require the secondary piece to carry at least 15% of the larger KTC quote. The weekly plan also retains its existing [two-for-two](team_plan.cjs) player search and separate signal study.

Every automatic package must clear both adjusted KTC limits and improve each discounted five-year lineup by at least $1. Exclude independent review holds, other listed statuses, provisional roles and RB warnings. An IR listing alone allows an offer with a dated caution at the normal lineup rank.

The weekly [screen](../disagreement.py) checks the role even for players on IR before tagging an IR-only concern. An older untagged reserve note cannot clear the trade. We replayed the Week 15 IR reviews using weekly NFL usage through Week 17 of 2025 and Week 15 of 2026, the same starting QB rules, college data and frozen job forecasts. The exporter lists these asset indices in `insights.ir` and keeps the full roster checks intact. Fantasy reserve slots alone do not determine a player's NFL status.

All eligible packages get the same [paired prize test](../../prize_trades/README.md) as single swaps. Desk rechecks eligibility, evaluates one year plus resale and groups offers by counterparty and highest KTC piece on each side. The primary ranking uses lineup dollars, with lifetime value breaking ties. Alternatives remain available.

Always pass the team to teamValue and windowValue. The third draft follows its original franchise for slot strength and its owner for lineup credit. Later drafts belong to the projected team. The same pre-trade distribution applies on both sides. Asset prices include extra pick years beyond the five-year lineup horizon.

## Release checks

Run the [paired release commands](../README.md#weekly-team-plan) on the exact MaxPF snapshot behind the roster. Use test_window.cjs to check future drafts, complete single-swap coverage, the uneven search, review exclusions and league trades. The copy step verifies the matched reports, reads roster_titles.json directly and binds the calculator and evidence files to the published prices. Keep the old ktc-redux directory for these internal data URLs.
