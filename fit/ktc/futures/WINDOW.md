# Expected rookies in the lineup • December 21

## Decision before the slot check

A 2031 lineup should allow for players drafted after today's last tradable
right. Add one rookie per round per team for each remaining draft. No sale
value, order simulation or extra roster inventory. Fill the usual flex
and backup slots only from entry. Each player uses the generic draft curve
at the appropriate career year discounted to the first forecast year.
Leave the two draft orders simulated by MaxPF alone.

Test whether a projected lineup tells us anything about that team's own
slot. Reconstruct earlier rosters at season end and use archived annual
forecasts, including generic replenishment at each draft. Use the same
starting requirements, four quarter-weight reserves and season values as
the Desk. Assume each historical franchise has its own picks to isolate
the strength signal without inferring past transfers from later owners.

Use completed 12-team dynasty seasons through 2025 with six playoff places,
a recorded bracket, regular-season MaxPF and a linked prior roster. Under
Colin's rules the six nonqualifiers pick by ascending MaxPF. The fifth-place
winner picks seventh, its opponent eighth, then fourth, third, runner-up
and champion. Respect the configured fifth-place rule on refresh. Match
franchises across years. Exclude a remapped roster if continuing owners
switch numbers. No other league identifiers leave the private cache.

A flat draft gives each team a 1/12 chance at every slot. Tilt the odds
toward later picks for stronger projected lineups. Center the previous
year's projected lineup values within the league, scale by their spread
with a floor at the first forecast year's spread in undiscounted units.
This keeps shrinking differences in distant years from becoming certain
orders. Balance the probability matrix so each team gets one pick and
every slot is used once in expectation. Average each slot's rookie value,
since the value at the average slot misses the upside at 1.01.

Fit one shared tilt for seasons two through four ahead. Use a grid from
0 to 1 by .05 on the product of standardized lineup and finish strength.
Pick the smallest expected-slot RMSE on seasons ending by 2024. Confirm
on 2025 finishes, with separate results by format, horizon and a paired
95% interval resampling whole league histories. Check the full distribution
with ranked probability score. Use the tilt if pooled errors fall on both
metrics and neither format shows clear harm. Otherwise retain uniform odds.
Report the one-year diagnostic separately. This tests slot information,
not title odds, trade returns or draft class quality.

Apply the decision uniformly from the first unsimulated draft. Credit a
traded right to its holder based on the original roster's strength. Feed
each new class into subsequent seasons. Keep that baseline opportunity
fixed on both sides of hypothetical offers so the calculator isolates
the asset change without assuming a manager will tank for a pick.

## Decision

Use the strength estimate for **all three** of 2029, 2030 and 2031 in lineups. Keep the 2029 trade price at the round average. Every 2030 and 2031 franchise gets five potential rookies, one per round. These are opportunities to replace someone, with zero credit before arrival. A pick is neither an extra starter nor guaranteed to crack the lineup. The owner can still trade a real 2029 pick, including one acquired from another team.

In the 2025 check, slot RMSE fell from 3.452 to 3.264 across 696 team projections in 40 league histories. The paired change was −0.188 slots [−0.244, −0.130]. There is enough signal to weight earlier slots more strongly for a weak team. There is far too much residual error to call anyone a lock for the first pick.

### Validation

Used archived end-of-season rosters and dated annual forecasts under the two scoring formats. The 12-team sample came from the existing Sleeper cache, with missing earlier linked rosters and completed winners brackets filled from the public API. Retained target years with all placements, six nonqualifiers with distinct recorded MaxPF, a prior roster in the same format and at least six priced players per team. No numeric manager or league identifiers are exported. Sleeper leagues differ in premiums, depth, schedule and management. We use their actual playoff results, ordered under Colin's rules. These results measure probable pick position. MaxPF simulates next season separately.

Through 2024, 22 league and horizon observations from 16 histories selected 0.25 (RMSE 3.378). Multiply the two standardized strength measures by that coefficient and exponentiate. For the finish side, regular-season MaxPF sorts the bottom six, with the bracket ordering the top six. Assign fifth place the stronger finish but the earlier pick when that incentive rule is on. Normalize rows and columns alternately until each sums to one. This assigns the whole draft exactly once in expectation. All slots retain positive probability. Average the generic 2013–21 curve over the distribution and discount each annual amount once. Rescore next year's lineups with those rookies before assigning the next draft. SF uses the 1.00 TE rule throughout.

| 2025 check | League × horizon rows | Slot RMSE | Change, paired 95% | Cumulative probability error |
|---|---:|---:|---:|---:|
| Equal chances | — | 3.452 | — | .18056 |
| SF, 2–4 years ahead | 36 | 3.238 | −.214 [−.284, −.140] | .16764 |
| 1QB, 2–4 years ahead | 22 | 3.307 | −.145 [−.230, −.048] | .17129 |
| Both, 2 years ahead | 40 | 3.250 | −.202 [−.269, −.136] | .16833 |
| Both, 3 years ahead | 13 | 3.288 | −.164 [−.233, −.086] | .17014 |
| Both, 4 years ahead | 5 | 3.318 | −.135 [−.249, −.033] | .17164 |
| Only histories absent from training | 35 | 3.278 | −.175 [−.259, −.092] | .16997 |
| First year, diagnostic only | 76 | 3.234 | −.218 [−.275, −.162] | .16720 |

The target is the order generated by the finishing season. A 2023 roster projecting 2025 is a two-year forecast of the 2026 draft. It uses no 2026 games. Intervals resample 5,000 whole histories with their horizons kept together. The probability column averages squared errors over the 11 draft cutoffs. Lower is better. The small four-year sample includes only two SF leagues. The SF-only four-year range spans zero. Do not treat that horizon as independently established.

The main test used equal pick opportunities in historical rosters. Feeding earlier expected classes back into the historical calculations at the frozen setting gave 3.265 RMSE and .16904 probability error. Using the updated year-end draft ladder instead of the previously published one also gave 3.265. These reconstructions cannot fully recover owners' past trades, transactions or future coaching changes. The earlier practice of filling flex and then four quarter-weight reserve places with generic rookies continues. No position or named player is invented.

## What changes for managers

- **cpdodger.** Ten later selections compete for flex and depth spots. Adding the two classes raises his 2031 lineup by $46 SF and $19 1QB. The separate 2029 slot change brings the complete difference to $48 and $19. He slides from seventh to eighth in SF because Save Me Spencer gains more. Neither his actual holdings nor his title odds changed.
- **tmunetake and philipsiu808.** In SF, tmunetake already has 19 picks through 2029 including two 2029 firsts. Another rookie has to beat one of those players. The team that sent him its first, philipsiu808, has no firsts through 2029. Its first new class fills a much bigger hole. Both lineups improve but they switch places at the bottom in 2031.
- **Jojigly.** In SF, six firsts already cover a lot of future needs. In 1QB, Perpetual Tank has no firsts through 2029. Even a later first can help. This is why the 1QB bottom four get a better incoming class on average but see smaller 2031 lineup gains than the top four. A 1QB lineup also has one fewer flex spot.
- **One trade near a tie.** In Die Nasty, sending Colin's 2028 first for Jameson Williams moves from about −$4 to +$3 of discounted lineup fit. The other roster's margin moves from +$70 to +$41. Replacement depth can change the sign of a very small gain without changing a single asset price. A contender may prefer points sooner while a rebuilder may prefer the pick. The margin is too small to recommend a trade on this basis.

## All 24 rosters

Before and after are lineup ranks for **2027 / 2028 / 2029 / 2030 / 2031**. Mean slots are for **2029 / 2030 / 2031** at the original franchise, even when the 2029 right was sold. Dollar changes cover **2029 / 2030 / 2031** versus the prior page. The final column isolates adding 2030 and 2031 to a lineup that already uses the strength estimate for 2029. Prices, lifetime totals, the first two lineup years and both simulated orders are unchanged.

Lineup dollars measure discounted contributions to that season's starting lineup and depth. Actual payouts depend on league results. For the bottom/top comparison, incoming rookies are valued before roster competition. The gain measures the later drafts alone after competition. Removing one rookie at a time measures the amount lost after refilling the lineup.

### Super Dynasty

| Team | Before | After | Mean slots | Change in lineup $ | Later drafts alone |
|---|---|---|---|---|---|
| The Strib Club (Fuks808) | 5 / 5 / 3 / 2 / 1 | 5 / 5 / 3 / 2 / 1 | 6.8 / 6.9 / 7.1 | −$3 / $3 / $18 | $6 / $20 |
| Rb Factory (whiteclawbrando) | 1 / 1 / 2 / 3 / 3 | 1 / 1 / 2 / 3 / 2 | 7.5 / 7.2 / 7.0 | −$9 / $9 / $50 | $21 / $61 |
| Jojigly | 7 / 2 / 1 / 1 / 2 | 7 / 2 / 1 / 1 / 3 | 7.1 / 7.3 / 7.2 | −$1 / −$2 / $5 | $3 / $9 |
| kmunes | 3 / 4 / 5 / 5 / 4 | 3 / 4 / 5 / 5 / 4 | 6.9 / 6.8 / 6.7 | −$4 / $14 / $47 | $18 / $51 |
| Save Me Spencer (kittkaneko) | 9 / 9 / 9 / 9 / 8 | 9 / 9 / 9 / 9 / 5 | 6.1 / 6.2 / 6.3 | $3 / $33 / $73 | $28 / $70 |
| ianakamine | 11 / 10 / 7 / 7 / 6 | 11 / 10 / 7 / 8 / 6 | 6.0 / 6.3 / 6.4 | $4 / $15 / $45 | $11 / $41 |
| hnlzack | 4 / 3 / 4 / 4 / 5 | 4 / 3 / 4 / 4 / 7 | 7.0 / 6.9 / 6.7 | −$1 / $6 / $41 | $10 / $45 |
| cpdodger | 6 / 7 / 6 / 6 / 7 | 6 / 7 / 6 / 6 / 8 | 6.3 / 6.4 / 6.5 | $2 / $19 / $48 | $18 / $46 |
| mohtani808 | 8 / 8 / 8 / 8 / 9 | 8 / 8 / 8 / 7 / 9 | 6.2 / 6.3 / 6.4 | $3 / $31 / $64 | $27 / $61 |
| dysue | 10 / 11 / 11 / 10 / 10 | 10 / 11 / 11 / 10 / 10 | 6.0 / 6.0 / 6.0 | $5 / $26 / $55 | $21 / $51 |
| philipsiu808 | 2 / 6 / 10 / 11 / 12 | 2 / 6 / 10 / 11 / 11 | 6.7 / 6.2 / 6.0 | $0 / $46 / $128 | $47 / $129 |
| tmunetake | 12 / 12 / 12 / 12 / 11 | 12 / 12 / 12 / 12 / 12 | 5.4 / 5.6 / 5.8 | $10 / $16 / $34 | $7 / $26 |

The largest share lost by removing any one 2029–31 rookie was 13.3% (philipsiu808). In 2031, 3 to 6 of these rookies per lineup added value above the next alternative.

In 2030, the prior bottom four averaged $96 of incoming rookies and $26 of lineup gain. The top four averaged $84 of incoming rookies and $10 of lineup gain.

In 2031, the prior bottom four averaged $88 of incoming rookies and $69 of lineup gain. The top four averaged $78 of incoming rookies and $34 of lineup gain.

### Die Nasty

| Team | Before | After | Mean slots | Change in lineup $ | Later drafts alone |
|---|---|---|---|---|---|
| Perpetual Tank (Jojigly) | 1 / 1 / 1 / 1 / 1 | 1 / 1 / 1 / 1 / 1 | 8.0 / 7.7 / 7.3 | $0 / $21 / $69 | $23 / $71 |
| cpdodger | 7 / 4 / 4 / 3 / 2 | 7 / 4 / 4 / 3 / 2 | 6.5 / 6.6 / 6.7 | $0 / $3 / $19 | $3 / $19 |
| Med Tent (jakefuj) | 3 / 3 / 2 / 2 / 3 | 3 / 3 / 2 / 2 / 3 | 6.8 / 6.8 / 6.7 | −$3 / $5 / $31 | $7 / $34 |
| Team ianakamine (ianakamine) | 4 / 5 / 5 / 4 / 6 | 4 / 5 / 5 / 4 / 4 | 6.5 / 6.5 / 6.6 | $0 / $8 / $38 | $9 / $38 |
| Ned Destroyer (whiteclawbrando) | 11 / 7 / 6 / 6 / 4 | 11 / 7 / 6 / 6 / 5 | 6.4 / 6.5 / 6.6 | $0 / $6 / $15 | $6 / $15 |
| Tanking Again? (ianoya) | 10 / 9 / 7 / 5 / 5 | 10 / 9 / 7 / 5 / 6 | 6.2 / 6.5 / 6.6 | $1 / $7 / $18 | $7 / $17 |
| kmunes | 2 / 2 / 3 / 7 / 7 | 2 / 2 / 3 / 7 / 7 | 6.8 / 6.6 / 6.4 | −$2 / $5 / $37 | $7 / $40 |
| dysue | 6 / 8 / 9 / 8 / 8 | 6 / 8 / 9 / 8 / 8 | 6.4 / 6.4 / 6.4 | $1 / $10 / $37 | $9 / $36 |
| The Kaneko Klan Killah (Fuks808) | 5 / 6 / 8 / 9 / 9 | 5 / 6 / 8 / 9 / 9 | 6.5 / 6.4 / 6.3 | $0 / $9 / $31 | $9 / $31 |
| mohtani808 | 8 / 10 / 11 / 11 / 12 | 8 / 10 / 11 / 11 / 10 | 6.2 / 6.2 / 6.2 | $1 / $14 / $35 | $11 / $32 |
| The Miracle in Manoa (kittkaneko) | 12 / 12 / 12 / 12 / 10 | 12 / 12 / 12 / 12 / 11 | 5.6 / 5.8 / 6.0 | −$1 / $7 / $18 | $6 / $13 |
| tmunetake | 9 / 11 / 10 / 10 / 11 | 9 / 11 / 10 / 10 / 12 | 6.1 / 6.2 / 6.2 | $4 / $12 / $29 | $8 / $25 |

The largest share lost by removing any one 2029–31 rookie was 8.2% (dysue). In 2031, 2 to 4 of these rookies per lineup added value above the next alternative.

In 2030, the prior bottom four averaged $84 of incoming rookies and $9 of lineup gain. The top four averaged $75 of incoming rookies and $10 of lineup gain.

In 2031, the prior bottom four averaged $77 of incoming rookies and $25 of lineup gain. The top four averaged $70 of incoming rookies and $40 of lineup gain.

## Repeat

The weekly Desk exporter reads the saved slot curve. It does not need any historical inputs. The standalone page and Desk must use the same forecast block. From the repository root run `node fit/ktc/futures/teams.cjs` for the latest tables and `node fit/ktc/page/test_window.cjs` for the reconciliation.

For the separate historical check, use an external directory with the original 251 eligible target league seasons, their linked end-of-year rosters and winners brackets, and the dated weekly vintages from the position-history study. Keep all paths and source identifiers private. The original target list covers 2020–25 dynasty league seasons with 12 teams, six playoff places and a cached roster before backfill. Use the command below on the private inputs, with variables documented in `sample.py`. Without `--confirm` the second command prints only the early selection.

```sh
python -I fit/ktc/futures/sample.py "$PRIVATE/targets.json" > "$PRIVATE/panel.json"
node fit/ktc/futures/check_slots.cjs "$PRIVATE/panel.json" --confirm
```
