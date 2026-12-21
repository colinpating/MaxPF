# Keep the price and lineup answers separate

December 21, 2026 • Research only • [Design](TRADE-LOGIC.md) · [Settlement](TRADES-LIFETIME.md)

The price tells a manager how much tradable value changes hands. The two lineup changes answer whether each team can use what it receives. A contender offered picks for a star should pay attention to a large lineup loss even when the picks carry the higher total. Both managers can improve their lineups. Calling one the winner throws that information away.

**Recommendation.** Keep the signed sum and both five-season lineup changes. No blanket tax on the extra pieces. On a full roster it would help to show the cheapest likely cut, let the manager select the actual cut, and show that team's net separately. A future pick uses no slot today. Leave the verdict alone until a rule wins on both real consolidations and comparable alternatives across formats and closing marks. No calculator or price changes here.

## What was actually tested

The [original study](TRADES-RESULTS.md) figures concern trades where the model and the market picked opposite sides. Reproducing those calls before changing anything gave the following dollars per trade on the model side.

| Original disagreement sample | With our August mark | Earned through 2025 | With market mark |
|---|---:|---:|---:|
| SF, 492 | +31.81 | −15.59 | −32.74 |
| 1QB, 182 | +30.40 | −17.53 | −11.51 |

Those are signed margins. The policy tests below measure the **incremental dollars per decision** from changing sides, including zeros for unchanged calls. Use half the change in sign times the asset outcome spread. The full-price reconstruction restores all five discounted rookie payments on delayed picks. The lineup still stops after five calendar seasons. That distinction alone changes 37 SF and 24 1QB price calls among reconstructed trades relative to the earlier book. The Desk already accounts for those late payments.

Of 1,824 dated trades in the prior comparison, 1,758 had complete settlements and 1,744 also had full opening vectors. Exclude 271 live-draft transactions without selection timestamps and one inconsistent roster. The remaining 1,472 have the same two rosters when transactions are reversed from each of the following two matchup snapshots. Use the first full NFL season after purchase, complete years through 2025 and each August 28, 2026 closing value, discounted at 8% to purchase. The market close uses DynastyProcess. Cash is the marginal prize estimate on the original cleaned replays. It follows the assets, including drafted players, through later transfers. It cannot tell us who actually won a league or how a trade changed that particular team's trophy odds. No 2026 results.

## When they disagree

For this comparison only, the larger five-year lineup improvement wins. This also handles deals where both benefit or both lose. Neither the Desk nor the experiment charges the current lineup display for a forced drop. Its possible cost enters the challenger below.

| Format | Real deals | Opposite calls | Price won on earned dollars | Lineup won | Earned ties | Average earned advantage of lineup on those calls |
|---|---:|---:|---:|---:|---:|---:|
| SF | 1,072 | 299 (27.9%) | 140 | 156 | 3 | $37.03 |
| 1QB | 400 | 109 (27.3%) | 47 | 61 | 1 | $11.16 |

These are raw counts and averages. On the stricter definition where the more expensive side loses lineup value **and** the cheaper side improves, lineups won 116–93 SF and 48–35 1QB. There were 42 and 27 lineup ties in the full samples. Both managers gained lineup value in 54 and 15 deals.

The win rate depends on weighting. Giving each first season and each linked league within it equal weight as in the original study, the price side won 60.2% SF and 35.0% 1QB on disagreements, with half credit for ties. Sparse early years matter. SF has nine trades of any kind in 2021, 1QB has three in 2020 and two in 2021. Restricting to 2024–25 gives price 45.9% and 42.7% on earned dollars, but 59.9% and 58.2% after adding our mark. The model grading its own remaining value is a real limitation.

## Does the sum systematically favor quantity?

A consolidation means one piece worth more at market than any individual piece in a package of two or three. In the later sample, the price preferred the package on 60% of 212 SF deals and 65% of 88 1QB deals, balanced by year and history. Below, a positive error says the **single** did better than the signed price gap predicted. Ranges resample linked histories.

| Single minus package, later deals | Quoted | Earned | With our mark | Error with ours [95%] | Error with market [95%] |
|---|---:|---:|---:|---:|---:|
| SF | −38 | +25 | −39 | 0 [−105, +109] | +70 [−23, +161] |
| 1QB | −20 | −4 | +16 | +36 [−67, +143] | +41 [−83, +157] |

Some support for a star premium, especially at market resale, but the estimate is imprecise. Restricting to player-only one-for-two or one-for-three deals across all years leaves 93 SF and 21 1QB. Simple trade averages put singles $70 and $165 above the price prediction with our mark. Tiny early cohorts swing the season-balanced estimates to $301 and $245. The package can also win big when early picks hit. Do not apply these retrospective averages as a haircut.

Estimate the marginal drop on a full roster after the swap at the lowest available price among eligible skill players. Preserve existing exemptions, allow rookie taxi room, assume no new IR relief and hold other positions fixed. The buyer can decline to roster an incoming piece. A trade that frees a slot gets no speculative waiver bonus. Of 544 SF and 194 1QB trades requiring modeled cuts, median cost was only $2.67 and $1.55. The highest packages cost much more. Historical taxi eligibility, actual IR room and who a manager would drop are imperfectly observed. With spare IR/taxi room versus no new exemptions, charging only the drop changes later SF performance from −$0.02 to +$2.14 per trade and gives −$0.25 either way in 1QB.

## Head-to-head

For sides A and B use net price = received minus sent for A, minus A's drops plus B's. The lineup margin is half of A's lineup change minus B's, each measured after its own cuts. Average the margins with weights summing to one, so the cut isn't charged twice. Tune on 77 trades through 2022, with payouts through 2022 and a February 2023 model close. Use unknown future picks by round. Hold 2023 aside. Of 0/10/25/50/75/100% lineup weight with starter-only, four reserves at 25% or eight at 50%, the early choice was 75% lineup at four reserves and 25% net price. Early gain was almost entirely 1QB (+$0.02 / +$12.26). All vintages reuse earlier research, so the time split tests the **combination** only.

Confirmation uses 927 SF trades in 71 histories and 273 1QB trades in 18 histories with 2024 or 2025 as first full year. Parentheses are changes of call, including changes into ties.

| Rule | SF our mark / market / earned | 1QB our mark / market / earned |
|---|---:|---:|
| Net price only (8 / 1) | +2.37 / +1.49 / +0.55 | −0.25 / −0.25 / −0.11 |
| Fixed 25% lineup (48 / 12) | +5.92 / +9.83 / +4.99 | −0.36 / +1.58 / +0.32 |
| Selected 75% lineup (153 / 48) | −22.91 / +4.57 / +1.99 | −8.36 / +0.25 / +0.12 |
| Current lineup alone, no cuts | −32.77 / +8.37 / +7.98 | −29.32 / −15.60 / −1.10 |
| Selected on actual consolidations | −71.31 / −34.59 / −18.74 | −28.87 / −28.64 / −15.23 |
| Selected on closest alternatives | −2.14 / +5.88 / −1.98 | −9.44 / −6.88 / +0.38 |

Paired 95% ranges for the selected policy, 20,000 resamples, seed 191219. Average counteroffers within event, then trades within history and histories within year. Two year blocks give only endpoints, so read the history intervals too. Neither one removes the dependence from shared players across leagues.

| Close | SF years / histories | 1QB years / histories |
|---|---|---|
| Our value | [−43.22, −2.60] / [−54.84, +3.30] | [−16.96, +0.23] / [−28.94, +10.41] |
| Market | [−8.26, +17.40] / [−14.23, +23.80] | [−14.86, +15.36] / [−22.99, +20.91] |
| Earned only | [−2.26, +6.23] / [−7.15, +10.65] | [−3.60, +3.85] / [−15.85, +13.69] |

* The price side won more often with our closing marks even though the lineup side did better on earned wins in 2024–25. Forcing a winner penalizes draft rights that enter late and have remaining value beyond the lineup window. The selected mix gained $29.46 SF and $0.26 1QB on later player-only trades but lost $39.65 and $11.61 when picks were included, with our mark. Treat this split as exploratory. The fixed 25% mix also lost $9.85 SF on consolidations and $12.84 1QB on nearest alternatives.
* Deducting the actual later earnings and residual of the forecast-selected cut on **both** policies gave −$22.72 / −$8.65 with our mark. Leaving any one league out gave −$26.56 to −$11.69 SF and −$12.25 to −$1.65 1QB. Counting all trades equally gave −$17.15 / −$4.76. Including uncertain snapshots across all years gave −$15.79 / +$1.47 against −$16.01 / −$0.21 in the main all-years sample.
* Same two rosters, same date, no picks. Match one $100+ player to two $20+ players within 10% of the single, closest package per direction, excluding the exact real exchange. Of 2,943 alternatives eight lacked complete settlement. The later comparison has 1,846 / 545 offers. Often prices were only cents apart. A secondary match targeting a 5% spread yielded +$16.14 / −$3.66 with our mark and +$21.74 / −$0.80 with the market. No robust two-format gain. Feasible holdings don't imply a willing counterparty.
* The history uses dated forecast vectors and known rights. Untraded background rights default to their originating team when earlier transfers are unavailable. Unquoted peripheral players enter at zero. Use each league's skill slots and Colin's scoring. The shared Desk functions project generic future drafts from the available curve. The current .25 slot tilt was itself chosen on seasons through 2024. Removing it throughout, including tuning, selected the same rule and gave −$22.99 / −$8.36, so that hindsight cannot explain the result. All 3,488 original before-lineups and 500 sampled team deltas matched the JavaScript.

### Football checks

The five deals in the private review span a contender surrendering a star for rights that could not yet start, a similar deal where the picks hit, a two-back package undermined by injury, a WR consolidation in a format with limited need for the QB drafted later, and a depth package where the cut explained only part of the difference. Those examples illustrate why “can I start these players now?” and “what could I keep or sell later?” deserve separate answers. They are deliberately selected counterexamples.

### Reproduction

Use the original private [settlement inputs](TRADES-LIFETIME.md), including complete transactions and matchups through two legs past each trade and the local draft caches. Set O to a private directory outside Git with mode 700. From this directory run `python trade_logic.py`, `python trade_compare.py`, `python trade_checks.py` and `python -m pytest -q test_*.py`. Use a different O and SLOT_TILT=0 for the uniform-slots check. Only aggregates may leave scratch. The bootstrap file reports the fraction of history draws missing a whole year, which can be substantial on sparse all-year slices and is zero on the principal later comparison.
