# MaxPF project status

**January 2, 2027 · research · [Trading and waiver incentives](fit/MOVEMENT.md).** Keep the current before-trades forecast. The simulation moved existing players using patterns from earlier leagues. This widened the 2026 spread but increased team error on average. Late waiver differences were small. No changes to either league's defaults, prices or site.

**January 2, 2027 · draft · [Lineups and rookie picks](fit/ROOKIE_LIFT.md).** Next season now updates starters weekly and reports both starter points and MaxPF with and without the rookie draft. Kept the published roster rules, opponent order and scoring scale. Cuts and alternative draft order remain experiments. Corrected WR eligibility. The [hub reader](https://github.com/colinpating/vibe-projects-hub/pull/110) can land first. No published forecasts or prices changed.

**January 2, 2027 · draft · [Rookie refresh and Dynasty Desk](tools/ROOKIE_SYNC.md).** The weekly job, pick pricing and archive use the same prospect checkout with either folder spelling or an explicit `PROSPECT_ROOT`. The guide pairs both draft boards with pick prices before the hub release. No forecast, simulation or published data changed.

**December 28 · live · [His own team moved on](fit/ktc/README.md#his-own-team-moved-on).** Players who left their first NFL team get marked down at every position. So do backs and quarterbacks whose team has since drafted another one early without extending them, less for later picks. Close trades came out $5.20 / $5.50 better, nine of nine seasons. It took Kenneth Walker III from $579 to $435 and Christian McCaffrey from $445 to $327 in Super Dynasty, and added about 6% to everyone without a sign. The Saints extended Chris Olave after drafting Jordyn Tyson, so he went from $382 to $407. The league total stays the same. The hub has the chart step and a "When to trade" card with a fold on players who changed teams.

**December 28 · The weekly refresh rebuilds what the prize test needs.** On the current prospect board the Wednesday run stopped at the Desk reports, because the draft multipliers behind the [prize test](fit/prize_trades/README.md) were saved by hand for an older board. `refresh.sh` now makes them with the prices, and `tools/copy_redux.py` finishes the hub copy (next season's play and the page stamp). No price changes. Merge with the hub branch of the same name.

**December 28 · Dynasty Desk trades.** [The shared finder](fit/ktc/page/README.md#shared-trade-finder) keeps IR-only players in trades with a dated warning. On unchanged Week 15 prices and rosters, Super Dynasty gained 13 one-for-one comparisons and 6 packages. Die Nasty gained 10 comparisons and 69 packages. All 202 prior comparisons and 151 packages retained their estimates. The full roster review still applies outside trades. Keep the paired hub release with the static redirect. The standalone build is retired.

**December 27 · [Weekly pricing](fit/ktc/SCHEDULE.md#weekly-price-inputs).** One player list feeds both schedule-adjusted fits. The Week 15 change preserved all 7,090 annual forecasts and all 1,778 player and pick prices. The weekly job skips the legacy projection, recalibration and 19 expected-points downloads. The young RB check, resale scenario and prize simulation remain separate.

**December 27 · [Us or KTC?](fit/versus_ktc/RESULTS.md)** When we and KTC disagree on an NFL player, trust us on backs the NFL drafted in rounds 1–2 to buy and on receivers to sell in both leagues, and on veteran quarterbacks to sell in Super Dynasty. Sending a receiver we'd sell for one of those backs at the same KTC price returned $254 / $249 more, five of five years each. Between any two backs at the same KTC price, the early-round one returned $157 / $143 more. It holds with KTC's own resale price, plain fantasy points and another market. The league's shift toward backs since 2015–19 explains about a fifth / a seventh of the trade's gain. Dynasty Desk has a card with today's version of that trade, plus the record on player pages, Price gaps and Your team. It also corrects the numbers on "Stars or depth?". No price changes.

**December 27 · [Next season's starters](fit/ktc/README.md#a-quarterbacks-own-job), waiting for a list.** The list reaches prices again. A quarterback marked as not starting keeps a bit over a third of his price. Nothing moves until it is filled in, after free agency and the draft.

**December 27 · [Starting quarterbacks](fit/download.py).** nflverse's schedule lists some starters who never played, so our copy names whoever threw the most. It reaches prices at the December 30 refresh. On the December 27 build Kyle McCord moves $24 → $15 SF and $16 → $10 1QB, Quinn Ewers $11 → $18 and $7 → $11, and Fernando Mendoza $236 → $233 and $136 → $134.

**December 26 · [Prospect pricing and the 2027 board](fit/blend/README.md).** The main board and trade values use the league price. The optional Excluding draft capital grade leaves out the player’s own NFL pick and keeps teammate credit. It does not feed prices. Young tight ends and receivers use the draft price shown on the rookie board, with a third as much weight on a receiver’s NFL sample. The prospect prices omit quarterback passing and running back draft age. Updated team attempts also change the tight end grades. Kenyon Sadiq moves from $325 to $301 in Super Dynasty and from $208 to $188 in Die Nasty. Peter Clarke moves from $53 to $24 on the Super Dynasty rookie board.

**December 26 · [Price history between weekly refreshes](fit/ktc/release.py).** The release uses Week 15 NFL data, December 22 rosters and December 24 market values. The archive now records pricing changes between weekly runs. Verify the archive against `current/` before each refresh. Both 2027 boards match the prospect source, with 79 superflex and 78 one-QB consensus rows.

**December 26 · What builds each price.** Dynasty Desk shows the steps behind NFL and rookie prices, each rookie’s consensus rank and the largest gaps on My picks. [price_steps.py](fit/ktc/price_steps.py) supplies the NFL charts. The [2010–25 comparison](fit/ktc/rookie_classes/README.md#when-we-and-the-rankings-disagreed) uses earlier tight end inputs. Keep its archive label until the original May and June orders are available for a new run of `fit/ktc/rookie_classes/differs.py`.

**December 26 · published · tight ends priced on college production.** The prospect model now prices tight ends like the other positions, from the pick and college production. They use the average of the best and last seasons, because a career average adds almost nothing for them. Trey'Dez Green moves $293 → $321 SF and $199 → $219 1QB, Jamari Johnson $230 → $148 and $156 → $90. 2027 picks move by at most $6. Players already in the NFL are unchanged. `current/` was rebuilt on the December 25 inputs.

**December 26 · published · a receiver's last college season.** The prospect model now moves early receivers by up to 30% for whether their last college season beat their best earlier one, and cuts sudden jumps at an older age. Jeremiah Smith moves $777 → $900 SF and $711 → $822 1QB, and the 2027 1.01 rises with him. Players already in the NFL are unchanged. `current/` was rebuilt on the December 25 inputs.

**December 26 · published · starter check for college receivers.** The prospect model now counts college games a receiver started without a target. Ryan Coleman-Williams moves $450 → $445 SF and $411 → $406 1QB. No other player moves $1. `current/` was rebuilt on the December 25 inputs.

**December 25 · published · [rookie prices](fit/rookie_bias/RESULTS.md#the-10-raise).** Every rookie gets a 10% raise, receivers lose the small-season discount and backs taken around the fourth round are cut up to 30%.

**December 25 · published · [Late rookies](fit/ktc/rookie_classes/README.md#late-rookies-lean-on-the-rankings) and [light college receiving](fit/ktc/rookie_classes/README.md#light-college-receiving).** 2027 prices past the 24th-ranked rookie lean partway on the rankings. The weekly review holds back early-drafted tight ends with a small college receiving role.

**December 25 · published · [What rookie picks returned](fit/ktc/rookie_classes/README.md).** How often picks through round three hit, how often they beat KTC's price, and 1sts against players drafted near their KTC rank, for the 2010–25 classes in real draft order. No price changed. The far-off pick trim is off the list: it came from the newest classes and our own estimates. `study.py` writes the two files behind Draft / Pick values. Late tight ends and late first-round backs keep their prices. Next: the 2027 class discount, then late players that rookie drafters skip once real picks are set.

**December 25 · published · [KTC values](fit/ktc/compare_ktc.py).** Super Dynasty now uses KTC's TE+ setting, and scores move from December 18 to 24. League-wide, our tight end prices sat $1,958 above KTC on the old setting and $599 above on TE+ (same December 18 scores). No model price changed. The Wednesday refresh had kept old scores because one player had a zero. [The loader](fit/ktc/ktc_lists.py) now drops up to five such rows.

**December 25 · published · [one KTC price](fit/ktc/market_price.py).** KTC $ with its calculator's star premium now drives the weekly review, the finder's order, the team plan, KTC Redux and the position history. No player price changed. [Jeanty check](fit/rb_efficiency/role_loss.py) found no model error to fix.

**December 24 · local candidate · [RB opportunity](fit/ev/RESULTS.md).** Only the efficiency component survives the combined review. Half-credit gain $0.46 SF / $0.52 1QB per matched decision. [Colin’s rosters and top 25](fit/ev/MOVERS.md). The research replay now pins the pre-update Week 15 quotes and reproduces [all 56 comparisons](fit/ev/backs.csv) byte for byte. Review with the paired hub copy before publication. Historical calendar exceptions remain.

**December 24 · local · [Typical-team Season $](tools/SEASON_DOLLARS.md).** History and the current split use positive season PAR at one dollar rate (first seasons joined it December 25). Evidence isolates the effect of the manager's actual starts. Merge MaxPF before hub `codex/typical-team-seasons`. No price, odds or grading changes.

**December 22 · local · [Two Insights views](fit/ktc/README.md#dynasty-desk-reports).** Pair with hub `codex/insights-two-layers` after review. Wednesday’s finder now includes the roster plan. The revised buyer wording and receiver checks use the reviewed [study copy](fit/market/v2/EXPLICIT.md). Already priced assets and the underlying comparisons are unchanged.

**December 22 · published · [actionable Insights](fit/market/v2/EXPLICIT.md).** Historical group grades and individual offers are separate. Die Nasty WR13+ nearly covered cost, but equally priced alternatives did better. No automatic sale. Pair with hub `codex/insights-explicit` after review.

**December 22 · [idea scoring standard](fit/SCORING.md).** Agreed with Colin: earned money plus a neutral residual, market cross-check, −$1 harm line, shadow tracking for inconclusive ideas. No price changes.

**December 21 · draft #54 · [opening and game four](fit/inseason/smooth/RESULTS.md).** Only the combination of exposure-weighted neighboring fits, a rookie prior driven by opportunities and the continuous QB job rule clears the aggregate gates. Calendar breaches 2,999 → 0. Lifetime dollars per close decision +$0.67 SF / +$0.45 1QB. Shadow only pending TE, known absence and fresh-vintage checks.

**December 21 · draft #54 · [all-asset calendar guard](fit/inseason/CALENDAR.md).** Local only. Same evidence, different week broke the $25/10% limit 1,644 SF and 1,355 1QB times in 2015–25. Prioritize opening fits and W4 training eligibility. Refresh now checks every quote before publication. No price or task changes.

**December 21 · draft #54 · [local QB follow-up](fit/inseason/FOLLOWUP.md).** Job-only clock jumps eliminated, ordinary starts rewarded and close calls +$1.82 SF / +$0.22 1QB with wide ranges. Ready as a replacement candidate for NFL years 1–3. No live change. Week 15 reference and fresh evidence outstanding. [Archive staging](fit/ktc/archive/README.md) needs a Wednesday task edit. Next P1 is college production in the private repository.

**December 21 · local display review.** On `codex/philosophy-sweep`, [Redux](fit/ktc/page/README.md) and the Desk share lifetime dollars, market equivalents and discounted lineup labels. Use the current template with the existing weekly process. Price, waiver, model, approval and simulation inputs are unchanged. Land both source updates before the matching hub copy. No publication yet.

**December 21 · published · [NFL and rookie conversions](fit/conversion/RESULTS.md).** December 25: one rate for every point, with the rookie correction raising projected points instead (prices unchanged). Both paths and the Desk already use the [same bars](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft). Updated guidance and the historical sanity comparison. The SF rookie WR vs QB2 subset warrants follow-up with new classes. Local review only.

**December 21 · [Started busts and career safeguards](fit/par_floor/RESULTS.md).** Keep the seasonal floor and 75% weight with the 5% age guard. Forecasting the cost of started misses lost $1.14 / $2.70 per close decision after aligning the forecast and replay training windows. Clarified the training target and added tests. No price or release changes.

**December 21 · 2026 so far and projected, published.** Pair `codex/season-2026` with the hub branch of the same name. Merge MaxPF first. The weekly [player replay](tools/season_value.py) writes two display-only files beside the Desk summaries. The display checks dated NFL roster status, distinguishes missing projections from actual zeros and varies the regular-season schedule for played games only. Remaining games use the real standings and bracket. The same starter screen now feeds a [separate historical display](tools/REPLAY_HISTORY.md). PR #53 now freezes the baseline weekly rosters in both passes. The 1QB correction changed 264 public player-seasons, all in 2020 or 2022. SF and the 606 current-season splits match the previous candidate. The weekly export also includes scoring totals through completed weeks for profiles. No changes to odds, prices, research inputs or the sealed 2026 grading.

**December 21 · future drafts, published.** [Window and all 24 rosters](fit/ktc/futures/WINDOW.md). Each 2031 lineup can use returning 2030 rookies and the new 2031 class. Five picks per team each year, lineup only. Use strength for 2029–31 slot probabilities and leave 2029 trade prices at the round average. Land with the matching hub update.

**December 20 · 2029 picks, published.** [All 24 rosters](fit/ktc/futures/RESULTS.md) include their third rookie draft. Colin adds $645 SF and $568.40 1QB, still fourth and second. The 2027–28 lineups and odds hold. Land with the matching hub branch before refreshing.

**December 20 · #48 follow-up.** Roster-wide [screen](fit/ktc/REVIEW.md) now runs before the Desk and standalone Redux suggestions. PUP and other medical reserves retain incumbent QB exposure. The four-start minimum runs every week for QBs in years 1–3. It now holds Haynes King in SF even without a job forecast. Week 14 prices and locked forecasts are unchanged. Land with hub #37.

**December 20 · [QB and medical review](fit/sf_qb/RESULTS.md).** Local research and Desk explanations ready for review. No price or confidence change. Keep the separate QB payout fit frozen for January.

**December 20 · Insights confidence.** [Realized-only audit](fit/market/v2/CONFIDENCE-RESULTS.md) staged locally after the second flags pass. One High lead, 1QB WR13+. [Three group questions](fit/ktc/INSIGHT-FLAWS.md) need model review. No forecast, individual hold or 2026 score changed.

**December 20, second review.** [Candidate prices and checks](fit/young_qb/SECOND.md) supersede the first screen. QB retention and capped TE evidence are provisional. Keep RBs and older QBs unchanged. Show Colin before publishing. January checks remain sealed.

**December 20, pending model review.** Local `codex/model-flags` follows lifetime Desk and young QBs. [Weekly screen](fit/ktc/current/FLAGS.md) and [provisional starter update](fit/young_qb/PROVISIONAL.md) staged together. The post-hoc owner decision supersedes the initial recommendation below. Keep the fresh January checks separate. Nothing published.

**December 20, lifetime Desk.** [Model settlement](fit/market/v2/DESK-LIFETIME.md) on `codex/lifetime-desk` follows the trade study. Same seven leads, new paired close and position history. The standalone position preview now shows the same earned and estimated shares as the Desk. No weekly price, odds or seal changes.

**December 20, lifetime trade follow-up.** Local research on `codex/trades-lifetime`. [Holding the original packages](fit/market/v2/TRADES-LIFETIME-RESULTS.md) erased the first-season SF lead. Full-price calls depend on who supplies the closing quote. All results remain provisional. Prices, Desk, locked scoring and the 2026 season are untouched.

**December 20 · [Young quarterbacks](fit/young_qb/RESULTS.md).** Local research complete. Keep live. The early winner improved simulated trade dollars but reduced 1QB rank accuracy. Recheck the separately frozen starter-only forecast on fresh evidence after January scoring. No price, site or scoring changes.

**December 20, 2027 rookie prices.** Local `codex/birthdates-board` follows Phase 3 and the reviewed prospect export. All 81 SF and 80 1QB mock ranks hold. Becker moves to fifth in both. Pick prices and Desk reports use the December 18 rosters, market, Week 14 NFL inputs and 4,000 season draws. The 1QB third round now includes a possible TE at Colin’s pick. That extra simulation row changes the random draws. With rows aligned, Colin gained only five playoff appearances and four titles. Review the paired hub copy before publishing.

**December 20, League history.** Local `codex/parity-3` preserves both odds in the existing history snapshots and adds original slot and first owner to the Desk summary. Land before the matching hub update. The odds and prices themselves are unchanged.

**December 20, player profiles.** Local `codex/parity-1` adds two [roster evidence files](tools/desk_values.py) to the Wednesday copy. Prices, simulation, advice and the linked Redux artifact stay unchanged. Ship the two source changes before the hub. The December 20 release corrections below have shipped.

**December 20 release review** on `codex/clear-insights`, pending publication. [MaxPF](maxpf/tank.py) now prices each owned draft right for five seasons from entry and counts all finishing prizes and regular-season weekly highs. The December 18 replay used the payout board. The corrected 2027 playoff and title odds are 43.7% and 3.9% SF, 52.6% and 6.0% 1QB. No player repricing. Land #41 and prospect #22 before hub #27.

**December 19 local preview** on `codex/clear-insights`. [Redux and Desk](fit/ktc/page/lineup.cjs) share a five-season lineup rank with owned picks and replacement fill. All 120 scores match the December 18 basis. [RB warnings](fit/ktc/display.py) now account for an existing model premium. Coordinate the system font copies with the prospect dashboard and hub before the next refresh.

**December 19 follow-up on codex/clear-insights**. The local preview pairs the unchanged [lifetime leads](fit/market/v2/LIFETIME-RESULTS.md) with [current roster comparisons](tools/desk_values.py). The two approved Sleeper leagues now use team and owner display names. Trade research stays anonymous. Prices and simulation results match the previous preview. Land this source before the hub.

**December 19 · [Lifetime Insights](fit/market/v2/LIFETIME-RESULTS.md)** ready locally on `codex/clear-insights` for Colin’s review before the paired hub release. Three SF and four 1QB cards. All provisional. The comparison uses discounted replay payouts through 2025 plus August 2026 market value. No pricing or scoring changes.

[December 19 · position history](fit/market/v2/POSITION-REVIEW.md). Reviewed month by month. The sharp WR move was in late 2025. One dated method now extends to the close. Aggregate files and a matching Desk view are staged locally. No pricing change.

**December 19 release candidate** on local `codex/publish-dec19`. The [football checks](tests/sanity/SANITY.md), [trade study](fit/market/v2/TRADES-RESULTS.md), RB holdout notes and [Desk exports](fit/ktc/README.md#dynasty-desk-reports) are integrated. All 34 checks reproduced. No price changes. The 14 items marked Look are review questions. Ship both sources and the paired hub between refreshes. Nothing has been published from this branch.

[Dynasty Desk](fit/ktc/README.md#dynasty-desk-reports) is ready for local review on `codex/desk5`. Public reports now use stable team labels, the shared calculator and per-league price projections. The Week 14 quotes and season results are unchanged. Coordinate both source repos and the anonymized hub snapshot before any weekly refresh. No publication.

[December 19 · Desk display](fit/ktc/README.md#dynasty-desk-reports) on local `codex/desk-metrics`. Adds the engine’s replacement levels, discounted blend quotes and RB study flags. Same Week 14 fit and all prices. Pair with the new prospect builder and hub after owner review. No publication.

[December 19 · football sense](PRINCIPLES.md). [34 advisory checks](tests/sanity/SANITY.md) and a [holdout ledger](fit/HOLDOUTS.md) are ready for review. [Missed games](fit/absence/README.md) did not support a slower fade. All 114 current Desk comparisons keep the same higher standalone price. Research only.

[December 19 · actual trades](fit/market/v2/TRADES-RESULTS.md). Local research on 2,967 completed trades. Both forecasts and a full outcome were available on 1,824. All nine deal types remain Provisional. No live, Desk, lock or scoring changes.

[December 19 · no trading costs](fit/market/v2/no_cost/README.md). All 36 research grades held. The 1QB disagreement lead is now +$21.75 with Holm .019 but its player interval includes losses. Local Desk leads updated. No live price or offer changes.

[December 19 · pooled archetypes](fit/market/v2/ARCHETYPE_RESULTS.md). The pooled model modestly improves held-out prediction. No qualified purchase rule. Local Desk copy prepared with exploratory leads only.

[December 19 · market evidence](fit/market/v2/RESULTS.md). No new Desk card qualified in the three-rule study. Dated model disagreement earned +$17.19 in 1QB, with a player interval spanning zero. No price, page or hub changes.

[December 19 · January RB holdout](fit/rb_retention/FROZEN_RECENT.md). Form A frozen at ridge 200 and 75% strength for the two new 2026 returns. Score once without refitting. Research only.

[December 19 · continuous RB draft position](fit/rb_retention/RESULTS4.md). Keep live prices. Fourth study on overlapping holdouts. No setting passed early pooled MSE. The diagnostic log-pick rule gained $0.044 SF and lost $0.059 1QB per broad decision. SF five-season rank fell .00234 [−.00415,−.00054]. Retest frozen comparisons in January 2027 with 2024 year three and 2025 year two. Keep 2026 scoring and locks unchanged.

[December 19 · opportunity blend](fit/rb_retention/RESULTS3.md). Third study on overlapping cohorts. Keep live prices. Opportunity evidence lost $1.54 [−2.59,−0.65] SF and $1.18 [−2.08,−0.19] 1QB per years 2–3 decision. Most of the loss came from TEs with at least 25 opportunities. Capital gradients shrank to zero. Local research on `codex/rb-retention`.

[December 19 · ordered RB retention](fit/rb_retention/RESULTS2.md). Keep live prices. All three selected fits shrink the extra premium to zero. Forced full pooling chosen for early dollars gave −$0.012 SF and +$0.315 1QB per 2016–23 decision, and raised five-season SF Rounds 2–3 RMSE $0.69 [0.09,1.20]. The [first residual test](fit/rb_retention/README.md) also failed. Corrected #38 ranking weights changed only rank diagnostics. Retest the frozen comparisons after January 2027 payout replays add 2024 year 3 and 2025 year 2. Local research only on `codex/rb-retention`.

[December 19 · RB capital](fit/market/rb_capital/RESULTS.md). Local study on `codex/rb-capital`. Rounds 1–3 earned $127 SF and $143 1QB more in years 2–3 at similar rookie production in 2016–22. Discovery missed multiplicity control. Equal-cost trades lack support in all 16 tests. No Desk card or model change. Revisit workload retention with new classes.

[December 19 · early rookie checkpoints](fit/blend/CHECKPOINTS.md). Local `codex/blend-early` stages the bounded Week 1, 4 and 8 update. Week 14 and draft quotes are unchanged. Five-year close decisions improve $6.37 SF and $4.12 1QB with dated priors. Only SF clears zero. Monitor low QB forecasts and retest on new classes.

[December 19 · mover check](fit/blend/MOVERS.md). Retain the staged prospect update. The QB protection test loses ten-year accuracy versus that blend. No additional page, board or hub changes.

[December 19 · updating prospect prices](fit/blend/README.md). Local `codex/prospect-blend` follows the published one-year hybrid. Stage the continuous update on the Week 14 data. The original seven-class close decisions improve by $1.60 SF and $0.59 1QB, with the latter a tie. No change to the draft board or picks. Publish MaxPF before the paired hub snapshot. No lock or scoring changes.

[December 19 · one-year aging and career prices](fit/longrun/README.md). Local `codex/longrun-final` stages the hybrid with a 5% annual age limit. It improves pooled ten-season error and passes the calendar check. The 1QB middle tier still needs review. The earlier ratio proposal remains on `codex/longrun-money`. Publish the prospect source first, MaxPF second and the hub last. Locked forecasts and scoring stay separate.

## December 19 · money-weighted prices with Dynasty Desk

Local review on `codex/moneyweighted` includes master c8485b1. [Dollar checks](fit/money/README.md) support the cash scale on a tie. The [WR versus QB2 audit](fit/money/audit.md) found no repeatable improvement. Rebuilt the Week 14 page and Desk reports on the December 18 inputs. The saved 4,000-simulation run and historical scoring files stay unchanged. No push.

[December 18 research archive](fit/dec18.md) includes the earlier scoring studies. The published 1.00 TE rules supersede those proposals. No live changes here.

Checked December 18, 2026. **Week 14 is final. Annual rookie PAR is merged.** Next, test how well the multi-year simulator predicts historical playoff and championship rates. The KTC Redux release is merged.

## Super Dynasty scoring · December 18

Local review on `codex/sf-te-2028-rules` in the three checkouts. The [Week 14 rebuild](fit/ktc/SF_100.md) uses 1.00 per TE reception in every SF season and standard KTC SF. Retain started-point levels. The cash fit improves overall errors but loses close trades on independent draws. Die Nasty unchanged. Resolve #27 against these rules when ready. Preserve the December 17 lock and January 6 scoring.

## Longer histories · December 18

Local `codex/best-k-of-n`. [Paired tests](fit/bestk/results.md) complete. The short-season rule ties overall. The star RB gain disappears without two careers and receiver error rises. Keep the live level.

## What is live

- [MaxPF](https://colinpating.github.io/vibe-projects-hub/maxpf/) uses the [December 16 snapshot](https://github.com/colinpating/vibe-projects-hub/blob/e9b7d493689191beab000b34fb7b4b98a6086622/maxpf/data/latest.json). The [scheduled run](https://github.com/colinpating/vibe-projects-hub/actions/runs/49745776431) completed and requested a Pages rebuild. Both leagues have scores through Week 14, with no league or next-season errors. An independent 4,000-path run reproduced playoff odds, title odds and MaxPF for all 24 teams to display precision.
- The engine includes [return from injury](https://github.com/colinpating/MaxPF/pull/15) and [one rookie draft for both reports](https://github.com/colinpating/MaxPF/pull/13). The previous [handoff update](https://github.com/colinpating/MaxPF/pull/18) is on master.
- [KTC Redux](https://colinpating.github.io/vibe-projects-hub/ktc-redux/) shows lineup strength and trade value separately from simulated 2027 playoff and title chances. Since December 17 its veterans use [one aging method for every position](fit/ktc/README.md), with a discount on low-value seasons, rebuilt on Week 14 data. Picks and prospect-model rookies are unchanged.

## Quarterback calibration · December 18

Local `codex/qb-longrun`. [Results](fit/lifetime/qb-results.md) reject the combined adjustment. The early fit does not lower QB prices and SF five-season pool error rises. No live changes.

## Discounted long-run prices · December 18

Local `codex/longrun-adjust` from `561281f`. [Long-run test](fit/lifetime/longrun.md) complete. Keep five. The multiplier reduced RB versus WR bias but overshot SF quarterbacks. No live or publishing changes.

## Horizon review · December 18

[Scale each horizon before comparing to ten real seasons](fit/lifetime/horizon.md). The planned comparison favors five. Earlier outcomes overlap later calendars, and the oldest dated calibration produces a different ordering with much larger error. Research only on `codex/horizon-scale`.

## Window and calibration research · December 18

[Matched tests](fit/lifetime/calibration.md) on local `codex/base-calibration` support keeping the current five seasons. The older premium shrinks with production history. Further discounts raised held-out SF error. A ten-season forecast still loses on real ten-year outcomes. Recheck with the completed 2017 class. Rollover #27 is separate.

## Prospect pricing · December 18

[Annual PAR](fit/ktc/README.md#one-price-for-trades-and-the-rookie-draft) merged in MaxPF #28 with prospect #9 and hub #18. The manager’s draft and trade page use the same prices. Preserve the December 17 lock and January 6 evaluation.

## Week 14 peak history · December 18

Local [best two of three study](fit/best2/README.md) on `codex/best2of3` from `2409f32`. Keep recency weighting. The early winner raised trade RMSE in both eras and both leagues. Two careers drove nearly all the improvement for star backs with 1–4 games. MaxPF scoring tied. No release or hub change.

## Local accuracy study · December 18

[Matched replays](fit/gains/README.md) on `codex/gains-level` from `366438d` point to veteran scoring, especially RBs. Weekly trend tied on Redux and Week 14 scoring. Year-end MaxPF RMSE fell 0.82 SF and 0.68 1QB, without consistent pick gains. Check on a fresh season. No live or scheduled changes.

## Local review · December 18

`codex/consistency-method` from `365b7af` keeps engine forecasts unchanged. The [scoring check](fit/README.md#december-18-next-season-aging-check) found slightly higher error and bias. Redux HTML matched hub `ea108f6` (blob `49bf87d`), including 24 simulated team rows. The separate hub patch updates the December 9 tank annotations to December 17 on the December 16 simulation. Neither patch is published.

## Opportunity study · December 18

Local research on `codex/opportunity-components` from `366438d`. [Confirmation](fit/opportunity/README.md) found a tie at RB, little WR benefit and worse TE scoring. Keep the current method. The role study below follows up on RB workload. No release changes.

## Role retention · December 18

Local [two-era replay](fit/retention/README.md) on `codex/role-retention` from `023c1a0`. Recent August trade RMSE improved 3.114 → 3.057 SF and 2.998 → 2.957 1QB. Most of the difference came from the completed season. Earlier 1QB was worse. Keep live unchanged. Validate a plain offseason refresh prospectively.

## Decisions and next steps

1. **2028 picks.** The private prospect model's PR #5 contains the completed college-only comparison in `explore/class_strength/README.md`. Adding early class strength increased error for individual first-round selections in both formats. Keep historical prices. Revisit after the 2022 class completes five seasons.
2. **Championship scenarios.** The [five-season runner](https://github.com/colinpating/MaxPF/pull/16) at `62e7483` reproduced the standalone 2027 simulation. Full Week 14 inputs were tested with 10 veteran matches and with 25 matches plus half the age weight, at both 5 and 40 schedule batches. See `explore/class_strength/veterans.md` in the private study. Keep these scenarios experimental. Evaluate held-out playoff and title calibration, then check whether specific trades reverse under the two rules.
3. **Trade display.** [MaxPF #17](https://github.com/colinpating/MaxPF/pull/17) and [hub #13](https://github.com/colinpating/vibe-projects-hub/pull/13) merged in that order with identical HTML (`953fde2`). The build passed the Node trade checks and both league views at 390 and 1280 pixels. See the [Pages deployment](https://github.com/colinpating/vibe-projects-hub/actions/runs/49751223954). On the next refresh check both dates, the odds for all 24 teams and the generated page in both repositories.

4. **Aging method.** Score the forecasts locked December 17 after Week 17 against the old projections and a plain regression. See [the handoff](HANDOFF.md).

## Other evidence

- The pre-December 17 Redux baseline picked the stronger player in 66.8% of 1,152 comparisons versus 60.4% for simulated paths. Keep Redux for player choices. Only two overlapping full windows support the multi-year title comparison.
- The lineup index averages 100. Five-year trade net uses discounted points. A change in championship probability requires matching paired simulations.
- [QB and WR scoring](https://github.com/colinpating/MaxPF/pull/14) raised draft-slot error from 0.146650 to 0.146714 across 18 mock leagues. Leave the default unchanged.

## Keep this short

Read this first, then only the relevant [handoff](HANDOFF.md), plan section and current PR. Check for newer commits. At milestones replace the affected entry with the date, tested revision, result, uncertainty and next step. Keep private inputs in their source repository.
