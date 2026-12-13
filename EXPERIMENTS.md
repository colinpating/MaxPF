# MaxPF experiment log

A short index to the original analyses. Results below come from the linked records.

| Date | Question and evidence | Decision |
| --- | --- | --- |
| 2026-11-28 | Did opponent strength and betting lines help beyond Sleeper? The change in next-game R² was −0.001 to +0.008 by position. Rest-of-season QB R² moved −0.004. [Matchup tests](fit/README.md) | Leave out the extra inputs. |
| 2026-12-12 | Did the availability refit improve the replay? Preseason kept-roster bias moved from −113 to −70 points per team. After week 6 it moved from −56 to −36. [Replay](fit/replay/README.md) | Adopt the refit. |
| 2026-12-12 | Did a preseason Sleeper blend and QB roles help further? Preseason bias moved from −70 to −48. Coverage of the 80% range moved from 77% to 81%. [Fit notes](fit/README.md) | Adopted in [#10](https://github.com/colinpating/MaxPF/pull/10). |
| 2026-12-13 | [#11](https://github.com/colinpating/MaxPF/pull/11) at `ca95844` reports preseason replay bias −48 → −12. Next-season bias across the separate simulated sample moved −29 → −43. | Candidate at this checkpoint. Check the split and paired results before drawing conclusions. |

## For each new comparison

Record the question, baseline and candidate commits, forecast cutoff, held-out seasons, league format, seed and simulation count, command and data version. Give the primary metric before and after, the uncertainty and any tradeoff. Link the report and mark the decision and what would justify revisiting it.
