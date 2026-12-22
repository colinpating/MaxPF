# How a model idea is judged

Agreed with Colin on December 22, 2026. Use this for every challenger to the live NFL, rookie or prospect pricing.

1. **Best version first.** Build each idea at its best version, with an inner tuning loop on earlier years only. Fixes chosen after seeing errors stay provisional until a later season checks them.
2. **Large-sample accuracy leads.** Games, points per game, annual PAR and lifetime error, bias, interval coverage and width, log loss or Brier. These carry the most weight.
3. **Close-call replay.** At each historical decision date, pair every asset with each other asset the incumbent prices within the larger of $37 or 25%. A call scores only if the challenger flips the preference. It earns the realized gap between the two assets: a gain if the switch was right, a loss if it was wrong.
4. **Settlement is earned money plus what is left.** Earned money is the marginal league winnings through the last completed season in replays of the two leagues, discounted 8% a year. What is left of the career is valued in two ways:
   - **Main score:** a 50/50 blend of the incumbent's and the challenger's prices, so neither model grades the other.
   - **Cross-check:** the market price.
   Decisions whose value is mostly earned (2016–19 origins) are the strongest evidence. Recent origins, where most of the value is still unearned, count as weaker evidence.
5. **Report plainly.** The number of flipped calls, the share that were right, the dollars per flip, dollars per close decision with season-block and player ranges, the detectable effect, and whether the result rests on one or two players.
6. **Football direction.** Real news must move prices the right way, for example starts, benchings, injuries and returns. Show five named players before and after, and the hardest change to believe.
7. **Verdicts.**
   - **Adopt:** accuracy is no worse, the lower end of dollars per close decision is no worse than −$1 under both the main score and the cross-check, and the football checks pass.
   - **Harmful:** the whole range is worse than −$1, there is leakage, or the change moves prices the wrong way.
   - **Inconclusive:** anything else. These run in shadow next to live prices using the weekly archive in `fit/ktc/archive/`, and are judged on new weeks.
8. **No calendar or threshold jumps.** A challenger must also pass the calendar-only acceptance test (`tests/test_calendar_guard.py`): no move larger than the bigger of $25 or 10% of price, with information held fixed.

Results from older objectives, models or payout replays are a reason to retest, not evidence. See `design` notes in the retest branches (`codex/retest-all`, `codex/scoring-logic`).
