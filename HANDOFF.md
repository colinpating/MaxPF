# MaxPF handoff

## January 2, 2027 · next season, draft

[Lineups and draft impact](fit/ROOKIE_LIFT.md) on both `codex/roster-forecast` branches. The hub reader can land first. Weekly starter decisions now default on for next season. Both reports show the net change from adding picks. Use [league limits](fit/ROSTER_POLICY.md) at cutdown and before weekly scores in both the full and no-draft runs. Keep consensus draft order. Adjusted opponent rankings remain experimental. The [trade and waiver replay](fit/MOVEMENT.md) widened the spread but missed which teams would improve. Keep it in research. Revisit team-specific movement once there is new evidence about likely buyers and sellers. Rebuild both leagues together after approval and verify the bank, lineup points, board, rookie effects, sale scenarios, price sync and history.

The 2027 checks put cpdodger sixth in Super Dynasty MaxPF, essentially tied with Zack. The [scoring sensitivity](fit/ROSTER_POLICY.md#does-calibration-help) helped both later peer years but cannot explain the missing points. Keep the common factor out of the default. Next, verify veteran weekly rates and availability, and distinguish true NFL exits from injury stashes. No roster or pricing files changed. The Travis Hunter fix brings the Week 14 MaxPF gaps of 1.70 and 5.90 to zero. Use [the holdout ledger](fit/HOLDOUTS.md) before grading further outcomes.

## December 28 · team signs and trade timing, live

[What it does](fit/ktc/README.md#his-own-team-moved-on). [Study](fit/versus_ktc/RESULTS.md#his-own-team-moved-on). Published on the Week 15 inputs, December 22 rosters and December 24 KTC list, so only the rule moved anyone. The archive has the release, so the next refresh runs without `REDUX_PRIOR_ROOT`. Two refreshes in a row on the same data moved nobody the second time.

- **First refresh on new data: December 30.** The summary should name anyone with a new team, a new rival or an extension that cancels one. Check those against the news.
- **The drafted-over sign** covers backs and quarterbacks only, and fades out between picks 32 and 96. It lost money on the last two boards, so retest it once 2026 is graded. The extension tests in the study used the first version.
- **Extensions.** They come from OverTheCap's contracts through nflverse, by year. A raise without new years (Nico Collins, May 2026) doesn't count. A year after an extension the few past players did no better than the rest, so look again once there are more.
- **Grading.** `versus.py` takes the signs out of today's prices before valuing what's left of a career. Keep that if the rule changes. In-season extensions are dated by hand in `own_team.py`.
- If prices are rebuilt with a new method, recheck `NFL_SCALE` against the pool with the signs in.

## December 28 · Dynasty Desk trades

[The shared finder](fit/ktc/page/README.md#shared-trade-finder) keeps IR-only players in trades with a dated warning. On unchanged Week 15 prices and rosters, Super Dynasty gained 13 one-for-one comparisons and 6 packages. Die Nasty gained 10 comparisons and 69 packages. All 202 prior comparisons and 151 packages retained their estimates. The full roster review still applies outside trades. Keep the paired hub release with the static redirect. The standalone build is retired.

## December 27 · trade rules

[Hub #79](https://github.com/colinpating/vibe-projects-hub/pull/79) loads the [finder](fit/ktc/page/finder.cjs) after the lineup calculations. Run `node fit/ktc/page/test_finder.cjs` and `node fit/ktc/page/test_team_plan.cjs` when changing eligibility. After copying, run the hub's `tools/test_trade_signals.cjs` against the served site to compare saved packages with a fresh exhaustive search. Keep both the live data and review timestamps paired.

## December 27 · weekly projections

Run [refresh.sh](fit/ktc/refresh.sh) with the prospect checkout available through `PROSPECT_ROOT` or the sibling folder. It builds one player list and fits each league directly. Keep blank annual amounts for unpriced players. The old projection scripts remain for historical studies only. Keep the [release archive](fit/ktc/archive/README.md) with the matching prices. The existing Week 15 roster, trade reports and public prices are unchanged.

## After free agency and the draft · fill in next season's starters

`python3 fit/ktc/next_starters.py fit/ktc/current --sheet` prints the quarterbacks to judge. [README](fit/ktc/README.md#a-quarterbacks-own-job) has the steps. Show Colin who moves before the list goes in. The weekly refresh stops after January 20, so this also needs someone to run it in the offseason. Dynasty Desk already has the extra line for these players (hub #69).

## December 25 · Late rookies and light college receiving, published

MaxPF #67 (with the notes from #66), hub #54 and prospect model #30. [Rule and evidence](fit/ktc/rookie_classes/README.md#late-rookies-lean-on-the-rankings). `current/` was rebuilt on the December 23 inputs with `reprice_picks.py`, after a control run matched every published file, so there is no new archive entry. When the 2027 class is drafted, keep it in the prospect model's mock export on post-draft rankings so its late prices don't jump back. Next: test college receiving inside the tight end draft and NFL forecasts.

## December 25 · What rookie picks returned, published

[Notes](fit/ktc/rookie_classes/README.md). The hub's Draft / Pick values reads `returns-{sf,1qb}.json`. The weekly job leaves both alone, so rerun the study after the season. `inputs.py` needs two files from the DynastyProcess data repo and rebuilds the inputs kept outside Git. `mfl_orders.py` asks MyFantasyLeague for a page or two a second and took about an hour without its cache. `late.py` also needs a checkout of the private prospect model and writes totals only. One question is open: whether the 2027 class deserves its discount.

## December 25 · KTC values, published

The Redux trade bar now has round dollar lines that fit a phone. This was a KTC-only rebuild on the December 23 fit with December 22 rosters, so there is no new archive entry. The next Wednesday refresh writes one. The matched-purchase studies still use DynastyProcess prices with no tight end bonus. Their Super Dynasty TE result needs a rerun at TE+ before anyone acts on it.

## December 25 · KTC $ everywhere, published

The snapshot is the same December 23 build with only the conversion changed. The veteran curve's `gap` stays in the exports for the RB display guard. `flag_reviews.json` entries now need `premium` in dollars instead of `gap`. [star_premium.py](fit/market/v2/star_premium.py) converts a raw positional export once and refuses to run twice, so rerun `positional.py` first if that study is rebuilt.

## December 24 · RB efficiency release candidate

Review [evidence](fit/ev/RESULTS.md) and [players](fit/ev/MOVERS.md) with Colin. Keep the MaxPF and hub snapshots together. No scheduled job changes. Commit the archive along with current on each refresh. The previous quote is recoverable from the snapshot's annual values plus shadow overrides. Read summary.txt for pending outcomes or REVIEW ROLLBACK. Update frozen.json from closed training years before pricing a new NFL season, and supply settled replay labels annually. Real Week 18 and eight mature snapshots are pending.

## December 24 · Typical-team season display, local

Review the [ten-player comparison](tools/SEASON_DOLLARS.md) before publishing. Land MaxPF first, then the paired hub branch. The existing Tuesday run emits schema 2. The hub rebuilds history from the pinned public football stats and its own profile games. Keep the old payout studies and replay labels unchanged. Review 2026 and advance the display years and conversion pins separately after the sealed evaluation.

## December 22 · Market and Your team, local

Review the buyer wording and updated study files in both branches together. The top 12 trailed on average but could have come out ahead. The other three receiver groups in Die Nasty stayed behind in the player checks. The January review should repeat the deletion and player checks before keeping these headlines.

Review the [weekly shortlists](fit/ktc/README.md#dynasty-desk-reports) with Colin. Land MaxPF before the paired hub branch `codex/insights-two-layers`. If the league snapshot changes, rerun the usual Wednesday refresh and paired copy. The [mature study](fit/market/v2/EXPLICIT.md) remains a separate reviewed release. Recheck it in January. No prices or scheduled jobs changed.

## December 22 · idea scoring standard and shadow list

[How an idea is judged](fit/SCORING.md): earned money plus the rest of the career at a 50/50 incumbent/challenger blend, market as a cross-check, mature origins weighted most, −$1 per close decision as the harm line. Research branches: `codex/retest-all` (127 distinct ideas, 86 retested), `codex/scoring-logic` (settlement sensitivity), `codex/trade-logic` (trade box kept as is).
Shadow next to live prices from the weekly archive: fading young-RB draft capital, relief-QB appearances, medical-return RB credit, displaced starter, patient QB development and tail strength (mature careers support both; 2021–24 origins do not). Bundle what holds up with the in-season continuity release before 2027 Week 1. Week 18 and a season-close refresh go into the continuity work, not a separate adjustment. Weekly upside stays rejected.

## December 21 · draft #54 · continuity challenger

[Results](fit/inseason/smooth/RESULTS.md) and [reproduction](fit/inseason/smooth/README.md).
Advance the combined local method to review only. Do not replace the live
fit with the pooled regression or change the release gate. Confirm on new
vintages after locked scoring, especially missed games that managers could
anticipate, early high-value TE calls, RB games and late weeks. Check both
formats against dated releases, including actual W15, before proposing a
pricing release. No deployment or change to Wednesday tasks.

## December 21 · draft #54 · weekly release gate

See [calendar tests](fit/inseason/CALENDAR.md) and the [weekly procedure](fit/inseason/ARCHIVE.md#weekly-mover-attribution--schema-2).
Keep the pointer and compressed record together. For a pricing release set REDUX_PRIOR_ROOT to the previous trusted checkout with fresh inputs. A blocked run leaves the report in scratch. Review individual exceptions before publication. No exceptions granted. Smooth the opening refit and W4 training cohort before treating early-season gaps as signals.

## December 21 · draft #54 · archive and young QBs

[Job follow-up](fit/inseason/FOLLOWUP.md). The return0 fit passed all three
research gates for replacing the W14 switch in NFL years 1–3. It remains
outside live pricing. Keep the incumbent until the [real Week 15 parity
check](fit/inseason/ARCHIVE.md) and fresh verification after locked scoring.
Use REDUX_EXPECT_WEEK=15 with REDUX_REFIT=1 on the actual vintage. Keep
medical holds. If integrated later, use the same full precision five
horizons for the audit. Recheck 1QB dependence on residuals and individual
careers. No deployment or sealed 2026 evaluation.

Wednesday still needs an external staging edit. Keep REDUX_ARCHIVE unset,
run `git add -- fit/ktc/current/ fit/ktc/archive/` after refresh succeeds
and include both in the same commit. The writer warns above 192 KiB per
record. Never backfill a reconstructed vintage. No hub change.

## December 21 · expected rookies through 2031

MaxPF and the hub are paired on `codex/future-drafts`. Land MaxPF first and the hub before the next refresh. The existing weekly `desk.cjs` step now needs the matching `pick_values.json` beside the roster file. It writes a separate future lineup block inside each needs report. Build the standalone page after the reports and use `tools/copy_redux.py` as usual. No new data pull or schedule step. The 180 assets per league across three drafts remain the only tradable rights.

[Validation and team changes](fit/ktc/futures/WINDOW.md) use 2025 and earlier results. The previous 2029 report records the baseline before modeling the next two classes. Check all five years again when the base rolls. The fourth and fifth drafts belong only in lineups. Never fill their missing KTC quotes, owner lists or lifetime values.

## January 2027 checklist · young QB starter forecast outside Week 14

The provisional starter forecast and retention credit (fit/young_qb/starter.py) only run from Week 14: `forecast()` returns None for weeks 1–13, so young QB prices fall back to the old games forecast from September until December. The weekly replay now covers Weeks 1, 4 and 8. Recheck protected sitters, job changes and actual as-of vintages before any September 2027 switch. Do this with the January recheck in [PROVISIONAL.md](fit/young_qb/PROVISIONAL.md) and [SECOND.md](fit/young_qb/SECOND.md), after the locked scoring; keep the 2026 seal until then.

## December 20 · three drafts of rights

Both local `codex/picks-2029` branches are ready for review. Land MaxPF then the hub together before the next refresh. The hub snapshot already contains the reconciled ownership. For weekly runs, publish MaxPF's three-draft inventory first, rebuild Redux and its reports against that snapshot, then run `python -I tools/copy_redux.py <hub>`. The copy checks each original right and owner. On a missing draft or conflicting transfer, check the feed and rebuild from the same roster release. Never fill a failed request with original ownership.

[Prices and team changes](fit/ktc/futures/RESULTS.md) use a generic third class. When rolling to a new base year, move the pick labels, curve keys and window together and recheck the two years of value after the window. Only the first two drafts have simulated order probabilities.

## December 20 · follow-up to the model review

[Investigation](fit/sf_qb/RESULTS.md) and reviewed research exports are included in #48 with the weekly starter screen. Land #48 before hub #37. No price refresh or prospect deployment required. Following January’s locked scoring, evaluate the frozen QB-only level and rate against the unchanged book with another year of earned outcomes. Retain the newest-base absolute bias check and report dependence on the closing mark.

## December 20 · earned-only Insights review

See [method](fit/market/v2/CONFIDENCE.md), [results](fit/market/v2/CONFIDENCE-RESULTS.md) and [model review](fit/ktc/INSIGHT-FLAWS.md). Land with the three pinned study pairs on the matching hub branch after Colin reviews. Keep the new grades separate from the old lifetime settlement. Repeat after locked January scoring with the original forecasts and the new full year, before refitting.

## December 20 · weekly model checks

Read [the review protocol](fit/ktc/REVIEW.md) before the next refresh. MaxPF generates reviews and the matched copy to the hub. Show Colin the player changes and outstanding risks. After scoring locked forecasts first, recheck the [first QB rule](fit/young_qb/PROVISIONAL.md) separately from the [second pass](fit/young_qb/SECOND.md). Check the recent TE breakout risk and the zero-snap cap. Use the matching hub and prospect price explanation. Keep the sealed year out of fitting until then.

## December 20 · player sheet parity

Local work from cfdf487. The [copy command](tools/copy_redux.py) adds `ktc-redux/basis-{sf,1qb}.json` to the normal hub copy. Stage both. A pick retains its original team after a trade. The owner field records its current holder. [Regression tests](tests/test_desk_basis.py) cover transfers, unpriced players and duplicate identities. No engine, prize, schedule or sealed forecast change.

## December 20 release corrections

The public publisher checks for a matching payout board before simulating the manager’s rookie picks. The paired hub run keeps the December 18 inputs and seed, recomputed December 20. Leave the December 17 forecast lock and January scoring alone. The removal ladder reports partial effects. It cannot price a return from a trade partner. See the [refresh contract](README.md) before comparing runs.

[Redux](fit/ktc/README.md) now includes 2032 in a 2028 pick price. The current five lineup columns still cover 2027–31. The two calculators use the same adjusted market minimum. Weekly copying refreshes the saved pick distributions at the current curve, checks both rosters and supplies unrounded blend totals for dollar display. Keep the current trade and prospect job commands. Publish with prospect #22 and hub #27 between weekly runs.

## December 19 lineup ranks and forecast warnings

Use [windowValue](fit/ktc/page/lineup.cjs) for the window. It fills empty slots at zero above replacement and keeps a pick out until its draft season. The original calculator already counted projected rookies and priced picks. Zero fill makes the baseline explicit. The [window test](fit/ktc/page/test_window.cjs) compares each team and year against the calculator, also testing empty rosters, negative values and future picks.

[Display generation](fit/ktc/display.py) hides an early RB warning when the KTC equivalent of model value is at least 120% of the KTC quote. This is a presentation threshold. Prices, lineup trade math and the small-sample late RB warning stay unchanged. Keep the hidden draft keys in the needs exports so the prospect UI applies the same rule. The usual weekly commands still generate and copy these files. Pair the synced system styles and exports with the prospect source, then the hub, between refreshes.

## December 19 roster and Insights follow-up

The approved public labels come from [the two-league projection](maxpf/desk_names.py). The regular publish step rekeys earlier odds by roster order. [The migration](tools/relabel_desk.py) only refreshes a matching frozen pair. It takes private Sleeper responses outside the repository. No new scheduled command is needed. The release uses the December 18 simulation and prices, including the same picks. Do not replace the reviewed trade study with raw transactions.

[Lifetime study](fit/market/v2/LIFETIME-RESULTS.md) results remain provisional. The current comparisons use KTC ranks and projected career dollars. They are a screen for possible swaps, with separate lineup checks for the counterparty. Ship this source and the paired hub between refreshes. Update the trade task's old manager-name restriction for these two leagues only.

[December 19 · Lifetime Insights](fit/market/v2/LIFETIME-RESULTS.md). This supersedes the one-year lead display from 51e48e2. Review MaxPF before the hub. Check the research exports offline with `python fit/market/v2/export_leads.py --check`. The January 31 recheck must replace the old market exit when adding another paid season. Keep January scoring separate and run it first.

[December 19 · position history](fit/market/v2/POSITION-REVIEW.md). Pair this branch with the private prospect history and then the hub on `codex/positional-insights`. The hub checks both aggregate files against MaxPF and embeds the updated theme event. Use its reviewed D3 view under Insights. The weekly jobs, Dec 17 lock and January scoring stay unchanged. Show Colin before publishing.

## December 19 integration

Local `codex/publish-dec19` combines the executed trade audit, research process and Desk on the merged RB notes. No changes to the December 17 lock, January scoring or model inputs. The Week 14 publication steps reproduced the reviewed standalone HTML, price rows and both trade aggregates. The engine suite, lineup solver, Redux tests, 22 market and absence tests and [advisory report](tests/sanity/SANITY.md) passed locally. Keep the registered results separate from the live pricing pipeline.

The public team labels also replace names in the November 30 roster export and older worked examples. All numeric fields match. Take this branch and the private prospect integration before the linked hub release, in one interval between jobs. The new public history guard requires the relabeled hub snapshot. No live task or hosted artifact changed here.

## Dynasty Desk, December 19

Local review on `codex/desk5`. The [Wednesday copy](fit/ktc/README.md#dynasty-desk-reports) generates two values files and the shared lineup script for the hub. The [trade page](fit/ktc/page/README.md#shared-front-office) includes the new navigation and theme for standalone use. Public runs skip manager profiles and reject old labels. Deploy the paired hub including its relabeled history in the same gap as the sources, before the next scheduled job. No schedule, price or simulation changes. No hosted update.

## December 19 · Desk metrics

Local `codex/desk-metrics` exports [display metadata](fit/ktc/README.md#dynasty-desk-reports) with the six Wednesday reports. The [study](https://github.com/colinpating/MaxPF/blob/ca41e5889898aacb2b92e93885afd8014dc7fb24/fit/rb_retention/RESULTS4.md) supports caveats only. Check new reports against both source repos. No change to price, selection, schedule, lock or simulation.

[December 19 · why didn’t he play?](fit/absence/README.md) Local `codex/research-process`. Read [the principles](PRINCIPLES.md) and [the player review](fit/absence/FIELD_NOTES.md). Keep the current blend. Check for a real succession plan before treating an inactive QB as a bargain. Keep the 2026 finish [sealed](fit/HOLDOUTS.md) for January. The prospect and hub changes are review guidance only. Land the principles first so their links resolve.

[December 19 · actual trades](fit/market/v2/TRADES-RESULTS.md). Registration 71adbc1, private price build 51b51d2. Keep raw exchange ledgers external. The [December 20 lifetime check](fit/market/v2/TRADES-LIFETIME-RESULTS.md) separates original and full-price calls. After sealed scoring, recheck on new trades and show the separate impact of the residual price. The old August disagreement test has only one mature exchange in each format.

[December 19 · no trading costs](fit/market/v2/no_cost/README.md). Zero-cost regrade after original results. Use regrade.py and export_leads.py in fit/market/v2. The parent tables retain the original 3% analysis. The original eight SF and nine 1QB entries are archived. None reached Medium. Recheck January and August 2027.

[December 19 · pooled archetypes](fit/market/v2/ARCHETYPE_RESULTS.md). Frozen rules at 577476c. Recheck annual winnings Jan 31 and resale Aug 31, 2027. Regenerate the separate hub research files with fit/market/v2/export_leads.py only after review.

[December 19 · market evidence](fit/market/v2/RESULTS.md). Use the frozen DP comparisons for the next untouched season. Retain dated opening and closing boards and executed trade terms. The 2026 Week 14 Desk export was a units check only. No card, hub or scoring update.

[December 19 · January RB holdout](fit/rb_retention/FROZEN_RECENT.md). Form A frozen at ridge 200 and 75% strength for the two new 2026 returns. Score once without refitting. Research only.

[December 19 · continuous RB draft position](fit/rb_retention/RESULTS4.md). Keep live prices. Fourth study on overlapping holdouts. No setting passed early pooled MSE. The diagnostic log-pick rule gained $0.044 SF and lost $0.059 1QB per broad decision. SF five-season rank fell .00234 [−.00415,−.00054]. Retest frozen comparisons in January 2027 with 2024 year three and 2025 year two. Keep 2026 scoring and locks unchanged.

[December 19 · opportunity blend](fit/rb_retention/RESULTS3.md). Third study on overlapping cohorts. Keep live prices. Opportunity evidence lost $1.54 [−2.59,−0.65] SF and $1.18 [−2.08,−0.19] 1QB per years 2–3 decision. Most of the loss came from TEs with at least 25 opportunities. Capital gradients shrank to zero. Local research on `codex/rb-retention`.

[December 19 · ordered RB retention](fit/rb_retention/RESULTS2.md). Keep live prices. All three selected fits shrink the extra premium to zero. Forced full pooling chosen for early dollars gave −$0.012 SF and +$0.315 1QB per 2016–23 decision, and raised five-season SF Rounds 2–3 RMSE $0.69 [0.09,1.20]. The [first residual test](fit/rb_retention/README.md) also failed. Corrected #38 ranking weights changed only rank diagnostics. Retest the frozen comparisons after January 2027 payout replays add 2024 year 3 and 2025 year 2. Local research only on `codex/rb-retention`.

[December 19 · RB capital](fit/market/rb_capital/RESULTS.md). Local study on `codex/rb-capital`. Rounds 1–3 earned $127 SF and $143 1QB more in years 2–3 at similar rookie production in 2016–22. Discovery missed multiplicity control. Equal-cost trades lack support in all 16 tests. No Desk card or model change. Revisit workload retention with new classes.

[December 19 · early rookie checkpoints](fit/blend/CHECKPOINTS.md). Local `codex/blend-early` stages the bounded Week 1, 4 and 8 update. Week 14 and draft quotes are unchanged. Five-year close decisions improve $6.37 SF and $4.12 1QB with dated priors. Only SF clears zero. Monitor low QB forecasts and retest on new classes.

[Mover check](fit/blend/MOVERS.md) on the same branch. Leave the first-round protection out. The only two zero-game first-round QB examples with complete outcomes in the prospect history are Mahomes and Jordan Love. Flag Simpson and Jeremiyah Love as particularly uncertain. Recheck the 2024 sitters after 2029.

[December 19 · prospect update](fit/blend/README.md). Local review on `codex/prospect-blend`. The December 19 hybrid is merged. The refresh now needs the four recent classes matched to NFL IDs from the downloaded player file. Use the current `career-adjacent-2025` prospect exports. Keep `fit/blend/frozen.json` with the code. Recheck the TE 4–8 and RB 17+ groups on new classes. The January scoring inputs stay separate.

[December 19 · one-year aging and career prices](fit/longrun/README.md). Staged on `codex/longrun-final` against the December 18 Week 14 data. Use the matching `career-adjacent-2025` exports and identical inference module in both projects. See [age support](fit/longrun/multipliers.csv) and [the paired copy procedure](fit/ktc/README.md#dynasty-desk-reports). Revisit 1QB middle prices and the individual age limit with new classes. The saved simulation is unchanged.

## December 19 · payout prices on Dynasty Desk

Review [the crossover audit](fit/money/audit.md) and [Week 14 impact](fit/money/README.md). Use the money model as staged, without an extra QB or WR adjustment. The older December 16 simulation comparison has been superseded by the matching December 18 snapshot from master c8485b1.

Local only. Land the private prospect source before MaxPF and the hub last. Follow [the paired copy procedure](fit/ktc/README.md#dynasty-desk-reports) on any newer snapshot. The saved run keeps its original draft units. No simulation rerun, lock change or January 6 scoring change. Coordinate the rollover draft separately before merging its generated files.

[December 18 research archive](fit/dec18.md) includes the earlier scoring studies. The published 1.00 TE rules supersede those proposals. No live changes here.

Start with [PROJECT_STATUS.md](PROJECT_STATUS.md) for open research, release order and the next test. The entries below preserve engine checks.

## Super Dynasty scoring · December 18, 2026

Ready for local review alongside the prospect and hub branches of the same name. [Numbers and rollover resolution](fit/ktc/SF_100.md). Keep the same TE scoring in the archived replays used for the active model and in the prospect handoff. The higher TE field now means 1.00 per catch. Use the standard KTC list. The SF weekly working snapshot is distinct from the original locked forecasts. No grading change. The December 16 simulation retains its timestamp and results, with updated Redux prices on the hub.

## QB calibration · December 18, 2026

[Paired results](fit/lifetime/qb-results.md) on local `codex/qb-longrun`. Keep five-season pricing. The earlier rolling QB improvement does not transfer to the long-run test. No release work pending.

## Long-run adjustment · December 18, 2026

[Matched study](fit/lifetime/longrun.md) on local `codex/longrun-adjust`. Keep five seasons everywhere. Years six through ten add relatively little to RBs, but boosting SF QBs overcorrected the gap. Pooled error tied and the calendar check hurt SF. Revisit with another complete ten-year window. No release, board or scoring changes.
## Longer histories · December 18, 2026

Local `codex/best-k-of-n`. [Tests and reproduction](fit/bestk/README.md). Keep live. The strongest early rule ignored current scoring after one to ten games. It ties overall, with worse receiver results and a fragile improvement for star backs. No release work pending.

## Horizon review · December 18, 2026

Local `codex/horizon-scale` builds on the earlier calibration work. [Scaled ten-year comparison](fit/lifetime/horizon.md) supersedes the raw horizon comparison. Keep five annual prices. The original short-horizon win drew on lower prices. Earlier-cohort scaling reverses it, while using only very old completed labels at each forecast gives a relative short-horizon win but badly inflated values. Retest with the 2016 base after 2026 and the matching next rookie class. No live or scoring changes.

## Five seasons and lifetime · December 18, 2026

Local `codex/base-calibration` includes the earlier [lifetime evaluation](fit/lifetime/README.md) and merged annual pricing through 2409f32. [Calibration and window checks](fit/lifetime/calibration.md) favor keeping the current five-year forecast. Check the QB cut independently before drawing a position-specific conclusion. Revisit ten seasons with another complete class. No changes to the page, board or January 6 scoring. The rollover draft has its own local branch.

## Prospect pricing · December 18, 2026

[Joint annual PAR study](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) merged in #28, alongside prospect #9 and hub #18. Keep the five-season prices and annual handoff. The historical SF draft loss depended on a few selections.

## Role retention · December 18, 2026

Merged research branch `codex/role-retention` from `023c1a0`. [Results and reproduction](fit/retention/README.md) cover August information, both expert samples and two eras for xFP and role forecasts. No release changes. 63 tests and standalone lineup passed. Preserve the December 17 lock and January 6 scoring. Next compare completed-season results alone with roster updates from genuinely dated snapshots. Save team, injury, suspension and starter information as observed at the cutoff. Evaluate the December RB signal separately. Keep all source snapshots outside git. The expert archives supply no projected games.

## Opportunity components · December 18, 2026

Merged research branch `codex/opportunity-components` from `366438d`. [Research only](fit/opportunity/README.md). Keep the current model, December 17 lock and January 6 scoring. The early-selection grid was repeated after correcting TE premium. 57 tests plus standalone lineup passed. The 648-row lineup replay needs its original rows and scoring code. Raw season PAR is a proxy. See the role follow-up above for RB carry share. The external comparisons have months of extra information. Keep their source tables out of git.
## Remaining accuracy · December 18, 2026

Merged research branch `codex/gains-level` from `366438d`. The [replay at b064ce6](fit/gains/README.md) and published-weight sensitivity support keeping scoring unchanged. 51 checks and standalone lineup passed. The original regression rows for the reported Week 14 gap were unavailable. Use paired residuals if later available. Preserve the separate December 17 lock and January 6 scoring. No engine, page or export update. The private companion study records pick exposure.

## Rookie simulator · Dec 13, 2026

- [MaxPF #13](https://github.com/colinpating/MaxPF/pull/13), branch `codex/rookie-draft-consistency`, tested engine `0f27ebf`. One draft rule feeds the pick report and next-season rosters. Conditional trade-back odds and separate rookie bye draws are included.
- Four new tests passed. The 39 existing test functions passed by direct invocation with offline test helpers because pytest was unavailable. The 2027 board check covered 56,000 manager picks. Mock seasons with and without rookies completed for both formats. No live league projection was regenerated.
- Merged Dec 14, 2026, followed by [hub #11](https://github.com/colinpating/vibe-projects-hub/pull/11). The Dec 14 hub snapshot contains conditional trade-back data in both leagues. The trade-back estimate assumes intervening choices follow consensus. It does not price an offer.

## Return from injury · Dec 14, 2026

- **Task** · Refresh the playoff scenarios and MaxPF after week 14's Sunday games. Branch `claude/project-thread-spfqja` (from `c285eb3`). Week 14, the last regular-season week, had every game final but Monday's PIT at JAX.
- **Finding** · Super Dynasty's 6th seed comes down to points for between two 6-8 teams, and turns on Brenton Strange (JAX TE, missed week 13, untagged) scoring more than 4.90 Monday. Master gave him a 69% chance to play (`model.back_game`, tier-0 TE back from one miss), so that team 47%.
- **Change** · `fit/fit_return.py`, `model.back_role`, `params['return_role']`: an untagged player back from a miss plays the next game at the rate of the role Sleeper's projection gives him (over 4.5 half-PPR: 97.5%; QB 20+ throws: 99%); no projection keeps the table. Held out 2020-2025: Brier 0.172 → 0.130, 6 of 6 seasons (fit/README.md). That team 47% → 67%. `fit_params.py` now writes `fit/cleared_rows.csv.gz` (committed from a truncated run of the same code, which reproduces `return_play` exactly) and keeps `return_role` on a refit.
- **Checks** · 43 tests pass. League replay (checkpoints 4-13, 2,000 sims, seed 1, vs `c285eb3`): kept-roster bias −22.9 → −19.2 (wk 4), −14.7 → −11.6 (wk 6), +7.0 → +8.4 (wk 9), +0.3 → +0.9 (wk 11); odds scores unchanged. Not run: engine backtests (`backtest_pair.py`).
- **Merged** · [MaxPF #15](https://github.com/colinpating/MaxPF/pull/15) and [hub #12](https://github.com/colinpating/vibe-projects-hub/pull/12) landed Dec 14. Check the next published snapshot for Week 14 final scores.
- **Next** · Band 0 (no projection) would help too on final projections; test it with projections saved at Tuesday run time before using it.

## Next handoff

Replace the relevant entry with the date, branch or PR, last tested commit, goal, latest result, checks run or skipped, next action and any paired hub change. GitHub records the new head after the push.

## Consistency review · December 18, 2026

- Local `codex/consistency-method` at base `365b7af`. [Next-season scoring check](fit/README.md#december-18-next-season-aging-check) supports retaining the blend. No change to weekly scores, availability, picks or odds. The #16 historical comparison predates the veteran update. Keep the #21 points trial separate.
- Both 620-player refits reproduced all five annual columns. Rebuilt HTML matches hub blob `49bf87d`. 48 tests, standalone lineup and both Node trade checks passed.
- Land the source first. Hub `codex/consistency-maxpf` uses [the tank refresh](tools/refresh_tank_values.py) only for the same December 16 rosters. If another simulation lands, check its Redux date and regenerate from matching inputs instead of overwriting the newer run.

## KTC Redux · December 16, 2026 (superseded snapshot)

- [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) separates the annual lineup index, discounted trade points and pre-trade championship odds. The optional [five-season simulator](https://github.com/colinpating/MaxPF/pull/16) remains experimental.
- The [KTC Redux page](https://colinpating.github.io/vibe-projects-hub/ktc-redux/) pairs December 9 roster and market values with the [December 16 MaxPF simulation](https://github.com/colinpating/vibe-projects-hub/blob/e9b7d493689191beab000b34fb7b4b98a6086622/maxpf/data/latest.json). The source and [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13) share HTML blob `953fde2`. Both formats passed at 390 and 1280 pixels and passed the Node trade checks. Rebuild from the latest inputs on the next refresh.

## One aging method in KTC Redux · December 17, 2026

- Merged in [#22](https://github.com/colinpating/MaxPF/pull/22). `fit/ktc/one_method.py` replaces the veterans' projections. Evidence, caveats and how to go back: [fit/ktc/README.md](fit/ktc/README.md), "One aging method for every position".
- Checks · `refresh.sh` ran end to end on week 14 data. 620 players projected, picks and prospect-model rookies unchanged, Node trade checks passed in both leagues, page checked at 390 and 1280 pixels. A clean download of 2008-09 worked. Engine tests not run (no engine change).
- Also Dec 17 · a discount on low-value seasons (`discounts` in `one_method.py`), mostly cheap receivers. The locked forecasts predate it, so score them without it.
- Next · Score the Dec 17 locked forecasts after week 17 against the old projections and a plain regression. The private full-points trial (#21) still builds on the old projections.

## Where KTC Redux's aging work stands · December 17, 2026

- **December 17 baseline** · `fit/ktc/one_method.py`: one aging method, fitted separately to each position, plus the discount on low-value seasons ([#22](https://github.com/colinpating/MaxPF/pull/22), [#23](https://github.com/colinpating/MaxPF/pull/23)). The Wednesday refresh now uses [money-weighted bars and rates](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft). Preserve the original assumptions for the locked comparison.
- **Older QBs, closed** · They ran under their forecasts in base years 2016-24, mostly in years 3-5 (90% of forecast a year out, 46% five out, Super Dynasty). An age cut on QBs alone lowered that error, but on base years 2007-15 older QBs beat their forecasts (147% against 78% with equal training length). A few careers drive both. Don't add an age cut.
- **Left out, could be revisited** · Scaling past QB seasons to a common scoring level, 75% blended: QBs 28+ 2.531 → 2.287 and 1.020 → 0.887 on 2021-24, under-28s slightly worse, all QBs worse in 2023 and 2024, best of 93 versions. Judged too small to add. ChatGPT would add it.
- **Expert rankings** · A 25% mix of December dynasty rankings (DynastyProcess archive, 2020-24) lowered error about 1-2%. The owner declined it: the page should stay independent of the market. The [December 26 study](fit/versus_ktc/RESULTS.md#what-ktc-knows-that-we-dont) found a larger gain and left prices alone for the same reason.
- **Known soft spots** · Cheap receivers still run somewhat high. Former star backs in a down year can be too low (six players, so a caution and not a rule). Good receivers 28+ came in about 15-20% under in 2021-24.
- **Best two of three · December 18** · [Week 14 replay](fit/best2/README.md) on local `codex/best2of3`. Among 101 recipes the 2009–14 winner substituted two ten-game season PAR totals for the recent level. It lost in both confirmation eras. The added peak gap tied. Removing McCaffrey and Barkley erased nearly all the small-sample gain for former star RBs with 1–4 games. Revisit with more independent injury returns. Leave Redux and MaxPF scoring as they are.
- **Next** · On January 6, score the forecasts locked December 17 (they predate the low-value discount) against the old projections and a plain regression. The scoring is scheduled in the chat that made the lock, which also holds the lock file.
- **How the owner likes to work** · ChatGPT runs the heavy tests and writes patches, Claude reviews, explains and publishes. Test each idea at its best version, and on years not used to pick it. Come back once both agree. Short, plain answers for a phone.
