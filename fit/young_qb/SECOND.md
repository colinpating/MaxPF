# Second price review • December 20, 2026

**Stage the young starter and capped TE updates provisionally. Keep RBs and older QBs unchanged.** These are decisions under Colin's tie rule. All four primary dollar ranges include zero in both leagues. Neither provisional rule constitutes a confirmed trading advantage. The benchmark here is 327453a, including medical holds and the first starter update.

### What we knew and when

[Plan](SECOND_PLAN.md) at 5cd98ba, early grid locked at 80bb2e8, initial results and separate directional question at 979544e, directional choice at c83949f, zero-evidence check at d8be198. The QB exception and the TE safety check were **post-hoc**. All use previously seen cohorts. Neither was chosen on an independent second holdout. The 2026 season remains sealed. The Week 14 inputs in the player examples only illustrate the release.

At each Week 14, both sides face the same alternatives within the larger of $37 or 25% of the original price, including established veterans, young players and picks. Change both prices when relevant. The gain is half the change in decision sign times the difference in realized plus remaining money. The [dated study](PLAN.md) counts all full seasons from the next one through 2015 in development or 2025 in confirmation. Add one common model mark after those seasons. Discount 8% a year, with the first full season at face value. The incumbent mark can favor the old rule. Hence the complete five-year cash test, separate replay draws and established-peer check. We use the same payouts, career formula and TE scoring in every comparison. No current player performance went into selection.

Select with 2009–14 checkpoints, confirm on 2016–22 entry classes in career years 1–3, with 2023–24 partial classes separately. Older QBs use base seasons instead of rookie classes. Within each group, average over alternatives, checkpoints per player, players per class, then classes. Paired 95% ranges use 10,000 draws, seed 191219. Whole classes or bases decide. The second interval keeps a player's checkpoints together within class and round, or clusters repeated veterans across years. For veterans the within-year ranks use bootstrap multiplicity once. Each veteran has only one row per base. Use absolute bias and distance of slope from one as guards. Negative signed bias means forecast too low.

### Lifetime dollars gained per matched decision

| Change | Format | Mean | Whole block | Player |
|---|---|---:|---:|---:|
| A • young starter retention | SF | +2.12 | −2.33 to +7.63 | −0.89 to +5.32 |
| A | 1QB | +1.20 | −1.07 to +4.01 | −0.75 to +3.21 |
| B • RB snaps | SF | −3.45 | −7.51 to +0.18 | −7.27 to +0.09 |
| B | 1QB | −0.89 | −4.34 to +1.78 | −2.96 to +1.15 |
| B • TE snaps, capped | SF | +1.65 | −1.20 to +4.72 | −0.97 to +4.91 |
| B | 1QB | +0.42 | −1.85 to +2.67 | −1.21 to +2.18 |
| C • older starter curve | SF | −0.35 | −1.51 to +1.11 | −2.02 to +1.55 |
| C | 1QB | −0.02 | −1.01 to +1.07 | −1.02 to +0.72 |
| Both staged changes | SF | +2.17 | −0.98 to +5.58 | −0.27 to +4.92 |
| Both staged changes | 1QB | +1.11 | −0.99 to +3.09 | −0.29 to +2.64 |

The [joint run](joint.csv) contains 238 players and 642 checkpoints. Omit any one class and the pooled estimates stay positive ($0.79–3.34 / $0.52–1.86). The five complete cash seasons gain $2.81 [0.72, 4.89] / $2.01 [1.12, 2.90]. Established alternatives gain $3.84 / $0.48, the redraw $2.15 / $1.15 and recent partial classes $1.74 / $2.17. No whole-block decision guard fails for either staged rule separately or together. The negative TE estimate against established 1QB peers is small at −$0.26 [−4.54, 3.26].

| Players | Format | Dollar RMSE | Signed bias | Calibration slope | Rank correlation |
|---|---|---:|---:|---:|---:|
| Young QB (87) | SF | 311.48 → 307.83 | −59.10 → −53.33 | 1.323 → 1.267 | .651 → .655 |
| | 1QB | 235.64 → 233.63 | −53.80 → −51.02 | 1.409 → 1.355 | .712 → .708 |
| RB (222) | SF | 269.49 → 270.56 | −41.35 → −40.43 | 1.471 → 1.436 | .607 → .604 |
| | 1QB | 262.94 → 264.83 | −31.45 → −30.60 | 1.371 → 1.336 | .584 → .576 |
| TE (151) | SF | 170.61 → 169.78 | −8.50 → −10.13 | 1.294 → 1.307 | .602 → .605 |
| | 1QB | 129.44 → 129.13 | −7.83 → −9.16 | 1.208 → 1.212 | .650 → .655 |
| QB 30+ (48) | SF | 117.50 → 117.41 | +18.21 → +18.32 | .802 → .805 | .593 → .596 |
| | 1QB | 71.83 → 71.69 | +1.56 → +1.61 | .928 → .932 | .681 → .684 |

### A • How long does the job last?

Earlier incumbents with similar age, draft investment, production and starts lost their jobs faster than this cohort. Neither early QB similarity grid passed both error screens. The best dollar diagnostics lost $0.55 / $0.97 on young QBs and gained $0.07 / lost $0.08 on older QBs. Fitting games alone was worse. See [choices](second.json), [early scores](second_early.csv), [workloads](second_games.csv) and [all original guards](second_guards.csv).

We then explicitly tested slower loss of starts. For at least three starts in four team games, give back a fraction of the decline from projected year one, capped at that first forecast. The fraction is min(1, starts across three seasons / 12) times the cube of opening-job probability. A shaky job gets little credit. Use the probability to shape retention only, never multiply all scoring by it. The existing reserve and latest Out exceptions still apply. The year-five state feeds the career calculation exactly once.

**Exception.** [Early choice](directional.json) won early dollars and lowered early money MSE, but worsened early games calibration by 5.15 squared games. It was originally diagnostic only. Given Colin's direction to adopt qualifying changes provisionally, the decision here uses the later money and guard results **after seeing them**. Among 38 recent-starter checkpoints with five actual seasons and no medical hold (one fewer than the original 39), actual games went 12.03 → 11.26. The old curve went 11.95 → 9.27 and the revision 11.95 → 10.77. The 28 established cases reached 12.18 in year five against 10.34 → 12.09 predicted. The ten takeovers reached 8.70 against 6.27 → 7.07. Development can be underpriced, but giving every starter a flat curve would ignore real benchings. First-round signed bias improves from −$157 to −$141 / −$135 to −$127. The small 1QB rank loss has a class range of −.0091 to zero. [Games](directional_games.csv) · [guards including flat sensitivity](directional_guards.csv).

### B • Time on the field

Try carries and targets, offensive snaps, and a mix, with two decay shapes, draft effects and shrinkage back to the old weight. Snap data start in 2013 for this test. Some snaps were linked for 723/776 RB and 488/517 TE archived young checkpoints, counting the adjacent cohorts too. For a missing player-season use carries plus targets divided by 180 RB or 80 TE. No consistent route archive was available. A block and a route can both count as a snap.

The RB choice put a quarter of the weight rule on extremely fast exponential decay. Both leagues lost and 1QB ranks fell beyond the class interval. Low-volume rookies were already underpriced by about $16 / $15. First-round underpricing remains about $265 / $232 even after the change. Keep the existing RB weights. Emmett Johnson's 52% is worth checking against next year's touches, but a broad cut would promote some hot handcuffs as well as discount blocked rookies.

The initial TE choice averaged the incumbent with 1 / (1 + 128 × accumulated offensive snaps / 700 × (pick / 100)^−0.25). Zero exposure raised the prior on an idle rookie from 35% to 68%. Across 15 linked TEs with zero measured evidence this raised RMSE $16 → $27 / $13 → $22, clearly worse. [The capped rule](te_zero.csv) never raises the prior. Phase in the blend over the first 14 weeks of year one, keep full strength in years two and three and leave year four alone. Only Week 14 was tested. The cap is a second post-hoc decision. Rookie bias below 32 opportunities improves from +$9.68 to +$5.44 / +$6.06 to +$2.74. First-round bias improves +$23 → +$6 / +$34 → +$22, while rounds two and three worsen −$53 → −$58 / −$40 → −$44. Neither overall absolute bias nor calibration loss is decisive.

**Risk to recheck first.** The newest 34 TEs gain $1.15 / $1.70 in decisions but RMSE rises $67 → $82 / $48 → $57. The recent class ranges for RMSE increases are [+9.93,+22.50] / [+5.05,+13.84]. This is two partial classes and the model mark still carries much of the result. The rule gives a breakout more weight too. Sam LaPorta's 2023 SF projection rises $674 → $770 against $192 earned plus $238 remaining. Brock Bowers in 2024 rises $996 → $1,130 against $178 plus $724. The predeclared recent guard was decision direction. Treat the error warning seriously even though the main seven classes pass.

### C • Older QBs

Ages 30–33 (23 balanced incumbent checkpoints) actually went 12.04 → 6.13 games against 10.29 → 6.70 projected. At 34+ (31 cases) actual 11.29 → 2.65 compared with 8.63 → 3.57. The model gives up near-term games too early and holds on too long at the end. An age-matched bend raising early workloads and lowering later ones lost both decision tests. Ages 30–33 already ran $4 low in 1QB. Prescott and Goff can lose resale demand in a one-starter league without being bad short-term starters. Do not cut them for age alone.

### Current release and next test

[Desk dollars and weights](second_now.csv) cover the changed players and named controls. The release check reconstructs all five contributions on 803 rows per format. Eight young QBs and 41 TEs move. No other price moves. A QB with four recent starts can still be hard to price. Mendoza has a short track record and Milton low projected job security. Both still trip the decline check. Check protection and who enters camp as starter. Dart's absence supplies no evidence of benching. A small rise for Cuevas or Endries means the NFL estimate exceeded the prior. Check routes before betting on another year.

After the locked January scoring, add the completed 2026 season once, mark what remains at the common pre-2027 model price, and rerun with the same opponents, separate arms, both leagues, both intervals and no new tuning. Check year-five attrition, takeovers, TE receiving roles, zero exposure, Bowers and LaPorta explicitly. Revert a provisional change if decisions turn negative in either league or a full-sample guard clearly worsens. Report the new season separately. Do not unseal it for development.

Use the archive inputs and environment in [RESULTS.md](RESULTS.md). Run `second.py early`, verify the lock, then `second_check.py`, `direction.py early`, verify the second lock, then `direction.py later`, `te_zero.py`, `joint.py` and `verify_second.py` in this directory. The last check requires the Week 14 release and 327453a locally. The CSVs contain the two intervals on every decisive comparison. Raw research caches stay outside the repo.
