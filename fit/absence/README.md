# Does the reason for missing games change the price?

**Keep the current blend.** Before buying a young backup, ask what will open the job and whether he is already taking snaps from the starter. Waiting behind someone is compatible with a franchise plan, an injury or an inability to win the job. Paying more for all three did not help.

December 19, 2026 · [registration](PLAN.md) at `8d4afaf` · [early choice](SELECTION.md) at `d60a193` · [player and trade review](FIELD_NOTES.md) · [inputs and reproduction](METHOD.md). Research on MaxPF `98d20cf` and prospect `52eb728`. No changes to published values.

## What the missed time tells us

An early-round RB with at least four blocked rookie weeks earned $173 against a $91 SF forecast. That looks like a discount to buy until we check the other early backs. **They beat their forecasts by just as much.** In the 13 blocked cases only six beat the forecast. James Cook and Damien Harris account for 77% of the group's net SF surprise. The median surprise was −$4. A larger prior nudges the group forecast only to $92.

| Rookie situation, 2016–23 | n SF / 1QB | SF forecast → earned | 1QB forecast → earned |
|---|---:|---:|---:|
| RB rounds 1–3, at least four blocked weeks | 13 / 13 | $91 → $173 | $94 → $182 |
| RB rounds 1–3, fewer blocked weeks | 42 / 42 | $219 → $304 | $232 → $314 |
| RB round 4 or later including undrafted, at least four blocked weeks | 66 / 66 | $26 → $26 | $25 → $25 |
| Same late group, 8+ statistical games at or below replacement | 62 / 66 | $33 → $43 | $35 → $49 |
| QB round 1 with 0–3 statistical games | 3 / 3 | $24 → $178 | $10 → $153 |

These [descriptive follow-ups](context.csv) are player means for years two and three. The late rows overlap. For the blocked early backs the equal-class SF surprise was +$68 [−9, 151], versus +$80 [−16, 169] for other early backs. Three of the 13 were already getting ordinary usage in at least three of their final four recorded weeks. Their surprise averaged +$228, versus +$39 for the other ten. That's a question about an **emerging role** worth tracking. Three players cannot settle it.

The [registered comparison](mechanism-later.csv) holds production, games, opportunities, age, price, capital, class and total observed missed/low weeks fixed. Each row below replaces eight active low weeks with the indicated reason at pick 16. Positive means more later earnings relative to the forecast. Dollars and whole-class 95% ranges, rounded. These are regression contrasts and can extrapolate beyond a thin group.

| Position | Behind starter SF | Behind starter 1QB | Medical SF | Medical 1QB |
|---|---:|---:|---:|---:|
| QB | +68 [−13, 176] | +48 [−18, 143] | +76 [−35, 272] | +69 [−30, 271] |
| RB | +21 [−92, 154] | +5 [−121, 152] | +65 [−618, 215] | +72 [−668, 246] |
| WR | +27 [−34, 80] | +24 [−30, 79] | −65 [−176, 7] | −61 [−153, −12] |
| TE | +57 [−45, 168] | +50 [−20, 116] | −16 [−122, 106] | −25 [−94, 42] |

No position has a reliable extra blocked-player premium [at pick 16 versus 150](capital-later.csv). Even the late QB signal, +$32 SF [5, 68] and +$24 1QB [3, 52], went the opposite way in the [early sample](mechanism-early.csv). The WR injury difference between picks flipped from +$252/+268 early to −$67/−60 later. Reporting and reserve identification changed. With stricter evidence the SF WR difference includes zero. Avoid reading a health prognosis into any coefficient.

As an additional check after selection, fit the same residual regression through 2015 and predict 745 later rookies without estimating a new class intercept. Adding the five reason and interaction terms to the controls **raised** [RMSE](transfer.csv) $134.61 → $139.95 SF (change +$5.34 [2.79, 7.96]) and $131.23 → $135.74 1QB (+$4.51 [0.73, 7.99]). These are two diagnostic regressions on first-year players, separate from the live price comparison below.

## Would it pay to keep more of the prospect forecast?

Zero adjustment won every position on the early error constraint. The registered fallback gives partial clock credit for verified competition, greater for earlier picks, plus games credit at QB. It gives no credit for injury. The prices below are for that **diagnostic only**. The rule already failed early. We tested it anyway to measure the cost of missing a useful effect.

847 distinct anchors, 1,591 checkpoints per league. Primary dollars gained per close decision include unchanged calls. First range resamples whole classes and decides the result. Second resamples players within class and round group.

| Test | SF change [class] [player] | 1QB change [class] [player] |
|---|---|---|
| Remaining years 2–3, broad | −0.0003 [−.027, .031] [−.025, .024] | −0.0037 [−.044, .035] [−.038, .028] |
| Original year-one vs established vets | +.004 [−.047, .051] [−.041, .049] | +.049 [.011, .092] [.011, .096] |
| Five seasons, 2016–20 bases | +.049 [−.114, .177] [−.162, .247] | −.299 [−.861, .010] [−.660, −.027] |
| Independent payout redraw | +.001 [−.026, .034] [−.022, .025] | −.005 [−.043, .032] [−.039, .026] |
| 2023–25 single seasons | −.003 [−.009, .002] [−.008, .002] | −.040 [−.079, −.0003] [−.087, −.006] |
| Of those, 2023–24 entrants | −.008 [−.012, −.004] [−.014, −.003] | −.031 [−.061, −.001] [−.076, −.002] |
| Original seven-class draft vs player | +.011 [−.017, .041] [−.014, .041] | +.062 [.017, .109] [.008, .130] |

Only 449 of 637,633 SF calls and 520 of 682,871 1QB calls changed. The [payout reconciliation](contributions.csv) explains the difference from a veteran-only result. In 1QB the changes against other young players won 136 and lost 108, with 63 flat. The costly misses outweighed the wins. In the full book those peers contributed −1.32 cents per decision against +0.77 cents from vets and +0.18 from picks. No changes in the [527 original WR vs QB2 calls](seven.csv). These are simulated choices, not accepted offers.

| [Checks](checks.csv) in years 2–3 | SF live → diagnostic | 1QB live → diagnostic |
|---|---:|---:|
| RMSE, dollars | 92.133 → 92.129 | 90.612 → 90.617 |
| Bias, quote minus payout | −2.94 → −2.91 | −3.49 → −3.46 |
| Round 1 / rounds 2–3 / later bias | −19.03 → −18.95 / −3.36 → −3.28 / −.52 → −.51 | −23.63 → −23.58 / −4.43 → −4.35 / −.47 → −.46 |
| Calibration slope | 1.1739 → 1.1740 | 1.1754 → 1.1753 |
| 80% interval coverage | 81.79% → 81.85% | 82.02% → 82.08% |
| Within-class rank | .4387 → .4389 | .4011 → .4016 |
| Five-season RMSE | 193.28 → 193.25 | 181.91 → 181.92 |

Colin's tie preference applies when point gains are nonnegative in both leagues and safeguards hold. Both primary means are slightly negative. The late-tier errors also increase about a cent in both formats and the latest short windows point down. Tiny effects carry little practical cost. They give us little reason to move anyone either.

## Did the error screen discard a good idea?

[Other frozen versions](stress.csv) help separate low power from a useful decision. These cannot replace the early winner. Extra guard checks were run after reading the primary comparison.

- Injury credit alone earns +$0.024/+0.006 per decision. Both ranges cross zero. Five-season SF falls −$0.072 [−.141, −.012].
- Optimizing only the dollar gain gives +$0.033 [−.005, .073] / +$0.007 [−.046, .062]. Five-season SF gains $0.445 [.197, .691]. But late-tier RMSE rises in both formats, SF calibration worsens and 1QB forward rank falls. This is the most interesting comparison to repeat on new classes.
- Full credit loses $0.148/$0.089 and the later entrants lose $0.468/$0.416 per decision. Counting only active backups for the main adjustment still yields −$0.001/−$0.003.

The latest two-class check is fragile and reused. No new grading or retuning on these outcomes. The next incremental check after the [January seal](../HOLDOUTS.md) adds the 2024 class's third season and 2025 class's second. Keep the settings frozen. Collect dated evidence of actual role changes and announced succession plans before testing a new hypothesis.
