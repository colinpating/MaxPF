# Season dollars on player cards · December 24, 2026

Use the production conversion because it gives identical NFL production the same value at the same position, rate and scoring. A prize replay can swing with the lineup displaced, playoff weeks, opponents and tiebreakers, all useful context for a manager but distracting in a season comparison.

## From points to dollars

[Tuesday's publisher](publish.py) and the hub history builder both use [typical.py](typical.py). A game with a negative fantasy score contributes zero fantasy points, as in [the pricing fit](../fit/ktc/one_method.py). Add those game scores and subtract the full-precision position bar once per game played. Keep this signed gap in ± pts. Multiply **only the positive season surplus** by the rate in value points per point, then by $37. No time discount, forecast-error correction or additional career value belongs on a completed season.

| League | QB | RB | WR | TE | $/point |
|---|---:|---:|---:|---:|---:|
| Super Dynasty | 15.31 | 8.44 | 9.08 | 8.22 | 2.82613 |
| Die Nasty | 17.64 | 9.11 | 9.87 | 7.54 | 3.20107 |

**Every season uses one rate (changed December 25).** First seasons had used the draft rate, which ran 16% (SF) and 19% (1QB) higher. That rate [calibrates forecast prices](../fit/conversion/RESULTS.md), and a rookie point earns no more once played: $2.84 against $2.83 a point in Super Dynasty and $3.13 against $3.21 in Die Nasty. TreVeyon Henderson's 2025 goes from $129 to $108 in Die Nasty. Replays gave him $93 and similar back seasons $85, since a modest surplus wins fewer weeks per point than a large one. Forecasts use the same rate. The rookie correction raises projected points instead (December 25). Recheck the pinned rate on rollover. These reports never recalibrate prices.

* History uses full regular seasons through 2025, including the final NFL week, as in the NFL tab. For drafted players the denominator includes the profile's games with offensive snaps but no box score. For other historical roster links use nflverse weekly stat lines. SF tight ends score one point per reception, everyone else half a point.
* The 2026 sidecar is display only. Count completed weeks and finalized games in a live week once, using Sleeper stat lines or offensive snaps. Include every simulated game left on the fantasy schedule, through Week 17. For each draw combine the actual points and games with remaining points and games, then apply the season floor. Projected change is the average final amount less the amount so far. It may be negative. Zero points in a game still incur the bar, an absence does not. Do not use any of these data as forecast labels.
* Evidence is separate. Replay only games in completed weeks when the Desk manager actually started this player. Replace him with the best projected eligible bench option on that week's roster under banked scoring, leaving other scores and future draws fixed. Compare the manager's expected winnings including weekly highs on the real schedule. This is a counterfactual estimate. A zero can mean that no prize changed. Omit this detail if no recorded starts or replay unavailable.

## How much the measures differ

The averages and examples below predate the single rate, so their first seasons read 16% (SF) or 19% (1QB) high.

The old $98.77 for Olave already averaged **all 12** recipient lineups and varied schedules. It did not measure his owner's elimination. His 2025 figure came from simulated rosters. Use matched rows without counting a draft profile twice via its roster link.

| Public display comparison | Rows per format | Super Dynasty, old → new | Die Nasty, old → new |
|---|---:|---:|---:|
| Draft profiles, 2015–25 | 4,024 | $42.02 → $42.76 | $36.04 → $35.57 |
| Active roster links, 2015–25, separate overlapping sample | 1,049 | $100.34 → $100.45 | $85.16 → $83.16 |
| Week 15 display so far | 313 / 293 | $21.64 → $49.36 | $19.50 → $45.33 |
| Remaining change | 313 / 293 | $12.75 → $6.25 | $11.60 → $5.47 |

Historical averages agree within $1 for the draft sample. Individual differences average $20.86 / $19.78 in absolute value. The incomplete-season split does **not** agree on average. The old checkpoint rewarded wins that affected prizes, with much of the payout still riding on two playoff weeks. The new display values production as it happens. These are display checks only, with no scoring of 2026 outcomes.

The local rebuild uses the December 22 roster order and injury tags, Week 15 scores, 4,000 draws and seed 1. The original player draws were not archived. The December 24 rebuild uses refreshed input feeds for the projection, separately timestamped. It reproduced the displayed sidecars through the publisher with the same inputs. Enabling the display capture left simulated results unchanged. No published league odds, standings, board prices or locked forecasts were rebuilt.

## Football check

Olave's 218 points in 16 games and 192.4 in 14 clear the Super Dynasty WR bar by 72.70 and 65.26. His season values are now just over $13 per game in both years. Rice's five extra games in 2025 compared with 2024 matter even with good scoring in both. Bowers benefits from the TE reception rule. Mendoza at 14.88 per game falls below both QB bars through Week 15. Zero measures production above the bar so far, not his value in a trade. Gibbs's high average drives his large surplus. Unlike a playoff replay, no particular scoring week gets extra credit.

## Ten player checks

The changes below compare the former replay display with the new production conversion. The 2026 main column covers only games played. The last column is the separate remaining projection. Dollars use full precision before rounding.

### Super Dynasty

| Player | Season | Games | Pts/g | Signed points | Season $, old → new | Remaining $, old → new |
|---|---:|---:|---:|---:|---:|---:|
| Chris Olave | 2022 | 15 | 10.81 | +25.98 | $45.29 → $85.09 | — |
| Chris Olave | 2023 | 16 | 11.74 | +42.50 | $140.32 → $120.11 | — |
| Chris Olave | 2024 | 8 | 7.71 | -10.95 | −$24.94 → $0.00 | — |
| Chris Olave | 2025 | 16 | 13.62 | +72.70 | $400.40 → $205.46 | — |
| Chris Olave | 2026 | 14 | 13.74 | +65.26 | $98.77 → $184.44 | $46.17 → $21.17 |
| Ashton Jeanty | 2025 | 17 | 12.80 | +74.16 | $263.10 → $242.89 | — |
| Ashton Jeanty | 2026 | 14 | 13.96 | +77.27 | $128.29 → $218.37 | $69.97 → $32.44 |
| Rashee Rice | 2023 | 16 | 10.81 | +27.70 | $89.25 → $90.72 | — |
| Rashee Rice | 2024 | 4 | 13.22 | +16.57 | $41.09 → $46.84 | — |
| Rashee Rice | 2025 | 8 | 15.45 | +50.95 | $96.88 → $143.99 | — |
| Rashee Rice | 2026 | 12 | 7.38 | -20.48 | −$32.18 → $0.00 | $1.86 → $0.17 |
| Fernando Mendoza | 2026 | 6 | 14.88 | -2.55 | $47.08 → $0.00 | $11.91 → $15.46 |
| Brock Bowers | 2024 | 17 | 15.45 | +122.92 | $396.61 → $402.61 | — |
| Brock Bowers | 2025 | 12 | 14.68 | +77.53 | $179.21 → $219.12 | — |
| Brock Bowers | 2026 | 10 | 17.83 | +96.08 | $124.41 → $271.53 | $101.85 → $48.66 |
| Trey McBride | 2022 | 16 | 3.84 | -70.06 | $25.82 → $0.00 | — |
| Trey McBride | 2023 | 17 | 10.68 | +41.72 | $175.89 → $117.91 | — |
| Trey McBride | 2024 | 16 | 15.24 | +112.24 | $281.02 → $317.21 | — |
| Trey McBride | 2025 | 17 | 18.58 | +176.12 | $486.01 → $497.74 | — |
| Trey McBride | 2026 | 14 | 16.54 | +116.39 | $117.71 → $328.93 | $92.44 → $45.92 |
| Bijan Robinson | 2023 | 17 | 12.79 | +73.96 | $173.68 → $242.23 | — |
| Bijan Robinson | 2024 | 17 | 18.31 | +167.76 | $543.82 → $474.10 | — |
| Bijan Robinson | 2025 | 17 | 19.49 | +187.86 | $663.77 → $530.90 | — |
| Bijan Robinson | 2026 | 14 | 17.19 | +122.47 | $96.51 → $346.11 | $64.91 → $34.30 |
| Jahmyr Gibbs | 2023 | 15 | 14.41 | +89.53 | $269.93 → $293.25 | — |
| Jahmyr Gibbs | 2024 | 17 | 19.82 | +193.46 | $622.36 → $546.73 | — |
| Jahmyr Gibbs | 2025 | 17 | 19.32 | +184.96 | $419.03 → $522.71 | — |
| Jahmyr Gibbs | 2026 | 13 | 27.24 | +244.41 | $381.72 → $690.73 | $199.13 → $87.97 |
| Puka Nacua | 2023 | 17 | 14.47 | +91.62 | $412.49 → $300.08 | — |
| Puka Nacua | 2024 | 11 | 15.19 | +67.21 | $177.98 → $189.93 | — |
| Puka Nacua | 2025 | 16 | 19.41 | +165.20 | $730.40 → $466.87 | — |
| Puka Nacua | 2026 | 7 | 19.80 | +75.03 | $71.93 → $212.05 | $41.69 → $18.07 |
| Bo Nix | 2024 | 17 | 18.63 | +56.51 | $90.26 → $185.09 | — |
| Bo Nix | 2025 | 17 | 17.93 | +44.65 | $65.57 → $126.18 | — |
| Bo Nix | 2026 | 14 | 14.60 | -9.90 | $40.67 → $0.00 | $5.61 → $2.50 |

### Die Nasty

| Player | Season | Games | Pts/g | Signed points | Season $, old → new | Remaining $, old → new |
|---|---:|---:|---:|---:|---:|---:|
| Chris Olave | 2022 | 15 | 10.81 | +14.15 | $45.73 → $54.05 | — |
| Chris Olave | 2023 | 16 | 11.74 | +29.88 | $100.57 → $95.65 | — |
| Chris Olave | 2024 | 8 | 7.71 | -17.26 | −$5.05 → $0.00 | — |
| Chris Olave | 2025 | 16 | 13.62 | +60.08 | $421.12 → $192.33 | — |
| Chris Olave | 2026 | 14 | 13.74 | +54.22 | $101.72 → $173.57 | $37.73 → $18.47 |
| Ashton Jeanty | 2025 | 17 | 12.80 | +62.68 | $204.43 → $239.38 | — |
| Ashton Jeanty | 2026 | 14 | 13.96 | +67.82 | $111.59 → $217.09 | $77.29 → $32.59 |
| Rashee Rice | 2023 | 16 | 10.81 | +15.08 | $91.50 → $57.60 | — |
| Rashee Rice | 2024 | 4 | 13.22 | +13.42 | $33.78 → $42.96 | — |
| Rashee Rice | 2025 | 8 | 15.45 | +44.64 | $87.42 → $142.90 | — |
| Rashee Rice | 2026 | 12 | 7.38 | -29.94 | −$2.09 → $0.00 | $0.66 → $0.01 |
| Fernando Mendoza | 2026 | 6 | 14.88 | -16.59 | −$3.13 → $0.00 | $8.25 → $2.14 |
| Brock Bowers | 2024 | 17 | 12.16 | +78.51 | $176.40 → $299.85 | — |
| Brock Bowers | 2025 | 12 | 12.02 | +53.71 | $106.86 → $171.94 | — |
| Brock Bowers | 2026 | 10 | 14.73 | +71.89 | $117.38 → $230.14 | $72.92 → $44.59 |
| Trey McBride | 2022 | 16 | 2.94 | -73.65 | $21.31 → $0.00 | — |
| Trey McBride | 2023 | 17 | 8.29 | +12.81 | $57.80 → $41.00 | — |
| Trey McBride | 2024 | 16 | 11.77 | +67.65 | $162.43 → $216.55 | — |
| Trey McBride | 2025 | 17 | 14.88 | +124.71 | $370.35 → $399.20 | — |
| Trey McBride | 2026 | 14 | 12.89 | +74.93 | $41.59 → $239.86 | $48.66 → $34.99 |
| Bijan Robinson | 2023 | 17 | 12.79 | +62.48 | $100.17 → $238.62 | — |
| Bijan Robinson | 2024 | 17 | 18.31 | +156.28 | $522.18 → $500.25 | — |
| Bijan Robinson | 2025 | 17 | 19.49 | +176.38 | $811.33 → $564.60 | — |
| Bijan Robinson | 2026 | 14 | 17.19 | +113.02 | $124.40 → $361.77 | $68.00 → $34.34 |
| Jahmyr Gibbs | 2023 | 15 | 14.41 | +79.40 | $260.65 → $303.27 | — |
| Jahmyr Gibbs | 2024 | 17 | 19.82 | +181.98 | $576.23 → $582.52 | — |
| Jahmyr Gibbs | 2025 | 17 | 19.32 | +173.48 | $365.93 → $555.31 | — |
| Jahmyr Gibbs | 2026 | 13 | 27.24 | +235.63 | $442.08 → $754.27 | $202.90 → $93.59 |
| Puka Nacua | 2023 | 17 | 14.47 | +78.21 | $219.71 → $298.71 | — |
| Puka Nacua | 2024 | 11 | 15.19 | +58.53 | $151.66 → $187.36 | — |
| Puka Nacua | 2025 | 16 | 19.41 | +152.58 | $637.41 → $488.42 | — |
| Puka Nacua | 2026 | 7 | 19.80 | +69.51 | $87.38 → $222.51 | $40.33 → $19.50 |
| Bo Nix | 2024 | 17 | 18.63 | +16.75 | $71.74 → $63.96 | — |
| Bo Nix | 2025 | 17 | 17.93 | +4.89 | $52.06 → $15.64 | — |
| Bo Nix | 2026 | 14 | 14.60 | -42.64 | $10.44 → $0.00 | $20.42 → $0.00 |
