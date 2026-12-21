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
