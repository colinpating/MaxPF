# December 20 decision before the additional replay

Colin requested a post-hoc switch to the frozen B runner-up if it meets every numerical guard. The original A+B decision and failure stand. The same seven classes have been seen. No fresh evidence is claimed. Keep B unchanged and check a single safety exception before adoption on the same book. When the weekly roster lists reserve status or the last available injury report for the team's latest game says Out, retain the incumbent forecast for that player in either direction. Missing medical records do not establish health. No hand-picked exceptions. Compare all numerical guards again. Restrict this intervention to the tested Week 14 or later refreshes, using dated inputs at each cut.

After scoring the locked forecasts in January, recheck both the original B and its medical exception with the 2024 class in year three and the 2025 class in year two. Record the first read separately with the same decision rule, new full-season payouts, one common incumbent closing price and both paired ranges before tuning. Keep the 2026 outcome seal intact until then.

## Decision after replay

**Stage B with the medical exception provisionally.** The original [selection](frozen.json) remains A+B, which failed the 1QB rank guard. Colin explicitly requested this second decision after seeing the alternatives. Selecting B now and checking a protection motivated by Dart both reuse evidence. This is a post-hoc decision. The same seven classes cannot independently confirm it.

Across 87 QBs and 250 snapshots from the 2016–22 entry classes, the unprotected B decision gain is +$6.38 SF and +$0.34 1QB. The exception retains the incumbent forecast at 16 snapshots in each format. The protected change earns +$4.35 per SF decision and about half a cent per 1QB decision. The latter is a tie. In SF the class interval narrowly excludes zero and the secondary player range includes it. Omitting one class at a time gives +$2.75 to +$5.78 SF and −$0.86 to +$0.86 1QB. The career balance is an estimate common to both sides. No completed 2026 result enters any test.

Every numerical guard in the [original rule](PLAN.md) passes for each B version. Passing means no clear paired class deterioration. SF rank drops .658 → .651 and 1QB rises .704 → .712 with protection. Calibration slopes move farther from one, 1.291 → 1.323 SF and 1.383 → 1.409 1QB. 1QB forecast RMSE and late-pick absolute bias also edge up. The ranges on those changes include zero. The provisional rule reduces SF first-round absolute bias by $11.64 but leaves $156.84 of error in the group mean. Do not turn the remaining gap into a sale recommendation.

### Guard ledger

Each cell shows change from incumbent [paired 95% whole-class interval]. Positive is good for decision dollars and rank. Negative is good for errors. All five tier rows measure absolute bias. The primary decision also requires a nonnegative estimate in each league. The newest partial cohorts must not both point down. The [full table](guard_review.csv) records the raw levels, slope, class and player-within-round intervals, including the near-zero 1QB estimate. The 10,000 draws use seed 191219. Checkpoints stay together and a hundred peer matches do not become a hundred independent QBs.

| Guard | B SF | B 1QB | Protected SF | Protected 1QB |
|---|---:|---:|---:|---:|
| Primary dollars | +6.38 [+0.65, +12.97] | +0.34 [-2.15, +2.68] | +4.35 [+0.11, +9.04] | +0.0050 [-2.52, +2.39] |
| Dollar RMSE | -1.21 [-3.24, +1.20] | +0.26 [-0.79, +1.46] | -1.15 [-3.78, +1.72] | +0.21 [-0.75, +1.42] |
| Overall bias | -2.74 [-10.00, +3.48] | -0.76 [-4.02, +2.16] | -3.42 [-9.54, +1.04] | -1.14 [-3.77, +0.79] |
| First round | -9.20 [-20.48, +4.84] | -2.48 [-7.98, +4.72] | -11.64 [-19.52, -4.83] | -3.85 [-7.39, -0.74] |
| Rounds 2–3 | -0.64 [-3.48, +6.69] | -0.77 [-2.32, +2.72] | -0.56 [-3.37, +6.60] | -0.72 [-2.29, +2.64] |
| Later or undrafted | +1.71 [-2.99, +3.76] | +0.81 [-0.84, +1.84] | +1.63 [-2.94, +3.81] | +0.76 [-0.83, +1.85] |
| Top ten | -17.99 [-30.90, -7.28] | -5.83 [-11.74, -1.24] | -15.80 [-28.83, -4.09] | -4.88 [-10.79, +0.24] |
| Rest of round one | +7.10 [-22.76, +37.45] | +4.15 [-12.16, +19.69] | -5.14 [-9.84, +8.24] | -2.17 [-4.17, +3.19] |
| Slope distance from 1 | +0.0560 [-0.0153, +0.0915] | +0.0459 [-0.0263, +0.0793] | +0.0326 [-0.0176, +0.0489] | +0.0255 [-0.0241, +0.0433] |
| Rank correlation | -0.0091 [-0.0266, +0.0136] | +0.0061 [-0.0233, +0.0394] | -0.0076 [-0.0286, +0.0198] | +0.0085 [-0.0272, +0.0502] |
| Established peers | +7.64 [-2.76, +22.41] | +0.66 [-2.07, +3.12] | +5.10 [-3.97, +17.29] | -0.13 [-3.16, +2.90] |
| Short window | +1.12 [-0.75, +3.61] | +0.51 [-0.81, +2.33] | +1.21 [-0.0600, +2.58] | +0.90 [+0.0365, +1.97] |
| Five complete seasons | +12.58 [+2.40, +26.03] | +6.49 [-2.00, +20.20] | +8.98 [+1.36, +18.78] | +3.29 [-0.27, +8.53] |
| Payout redraw | +6.42 [+0.33, +14.06] | +0.32 [-2.03, +2.57] | +4.04 [-0.40, +9.04] | +0.22 [-2.30, +2.52] |
| Newest classes | +1.94 [-6.06, +9.93] | +3.22 [-3.11, +9.56] | +3.23 [-2.95, +9.41] | +4.77 [+0.0003, +9.54] |

### What changes in the projection

Use the frozen direct expected-games model with ridge penalty 2 and full strength. Train each horizon only on seasons completed before the cut. At Week 14 onward refit using the matching week in earlier years. Only Week 14 has been evaluated. For QBs currently in NFL years one through three, split the change in exposure across play probability and conditional games with a common shift in log odds. The efficiency, draft blend and payout rules stay fixed. Pass the new fifth-year state through the usual career calculation. The separate opener probability is a warning signal only. Using it again as a multiplier would double-count the job.

For a QB on the weekly NFL reserve list or reported Out for his team's most recent completed game, retain the original projection. A Sunday update must skip unplayed Monday fixtures. Other status notes, including fantasy IR, can trigger review without changing the formula. Missing injury reports, playing hurt, earlier absences and healthy benchings remain difficult to distinguish. An unchanged forecast can still be low.

| Player | SF Desk dollars | 1QB Desk dollars | Football read |
|---|---:|---:|---|
| Fernando Mendoza | 112 → 145 | 63 → 81 | Four straight starts and the first pick buy time. His expected games rise from 8.79 to 11.15 and from 3.36 to 5.49 in year five. Four starts at 14.78 points per game with 22 sacks leave real downside. |
| Cam Ward | 258 → 284 | 139 → 152 | Thirteen starts support a longer runway. Check efficiency separately. |
| Jaxson Dart | 145 → 145 | 89 → 89 | Injury after two starts. A raw job update would have cut SF to $99. The absence supplies no proof of a benching. |
| Shedeur Sanders | 38 → 47 | 24 → 30 | Three starts provide limited evidence of a permanent role. |
| J.J. McCarthy | 72 → 84 | 41 → 48 | Recent starts help. His 58% opener estimate leaves substantial competition risk. |
| Drake Maye | 437 → 437 | 264 → 264 | Injury protection avoids a cut despite missed starts. |
| Caleb Williams | 395 → 400 | 233 → 235 | Already projected for most games. The change is mostly later security. |
| Bo Nix | 273 → 296 | 168 → 180 | A full starting workload provides stronger evidence than a handful of appearances. |
| Ty Simpson | 29 → 53 | 19 → 33 | Even without appearances his draft slot buys an opportunity. A deliberate redshirt and losing a camp battle still look similar. |
| Jayden Daniels | 292 → 270 | 174 → 162 | Four recent starts, but 12.2 games fall to 6.1. Check health and rushing value before believing this cut. |

Desk prices round annual discounted contributions before totaling. Managers may pay for the option of a stable multiyear SF starter, especially when quarterbacks are scarce. Mendoza's 86% opener estimate is consistent with a job today. His price still assumes appreciable attrition. Wait for protection, starts and pressure-to-sack evidence. A model that once let his games collapse should not tell Colin to sell him solely because the market expects development.

Run the archive procedure in [RESULTS.md](RESULTS.md), then run `python exception_check.py` in this directory with the same inputs. It checks the original B estimates and both paired ranges against checks.csv before writing guard_review.csv. The original verifier still rejects the original selection. The provisional decision is checked independently in [test_model_flags.py](../../tests/test_model_flags.py). The release matched the dated research prices for all nine requested players in both leagues after the two medical holds.
