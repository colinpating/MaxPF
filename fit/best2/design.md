# Week 14 peak history test · December 18, 2026

## Decision fixed before fitting

Use the same recipe for all positions and both leagues. Fit coefficients separately as in one_method. Compare the six cells (best two by PAR/game, best two by total PAR, prior peak minus current rate, each added and substituted). Select one configuration per cell and one overall by minimum pooled player-base squared error in discounted value points on **2009–14** bases, outcomes through 2015 only. Include live for comparison. Keep the winner fixed for both confirmations. Other cells are diagnostics. Never choose a fallback from confirmation results.

Walk forward as on the page. Use the archive starting in 1999 with bases from 2001 for development, replay conversion from 2005. For confirmations use production history starting in 2008, bases from 2010, replay conversion from 2015. At base t use only training outcomes and replay calibration before t. Refit the low-value correction for every alternative. Keep age constraints, discount and scoring fixed. The unit is one eligible player-base in the existing veteran replay, including early-career players. Also check established players (at least two prior years). Score the first five discounted seasons, truncated equally at 2025. This gives five real seasons for 2016–20 and 4/3/2/1 for 2021–24. Use paired percentile 95% ranges on new minus live RMSE, enumerating all resamples of whole bases within each era. Bias is prediction less replay.

Prepare a candidate for review if overall results win or tie (no whole-base interval wholly above zero) and pooled older RB/WR RMSE across the two confirmations does not increase in either format. Check each position and era for offsetting harms. A tiny point loss can block staging on this conservative safeguard without proving the method harmful.

## Diagnostics set before looking at errors

- Former star this year down. Top 12 at the position in positive PAR per game in either prior fantasy season with at least eight games. Now below nine games through Week 14 or down over 30% from his best qualifying PAR per game. Use the first projected season's scoring. Count player-bases, also show RBs and unique players. This is a new reproducible definition, independent of the six examples in the handoff.
- Short season with injury evidence. Fewer than nine games through Week 14 and at least two regular-season weeks through 14 listed Out with an injury on nflverse reports and no scoring row that week. A conservative proxy that can miss injured reserve. Also report short seasons regardless of reason.
- Decline risk. September 1 age at least 29 for RB or 31 for WR. Include everyone meeting the age cut, regardless of future participation. Check the two separately and together. Good older receivers are WRs 28+ with at least three PAR per game in a prior season of eight games or more in the same two-year lookback.
- Next-season scoring. Use the existing games-weighted MaxPF Week 14 test, its development and confirmation years and the selected feature. Leave availability alone.

Before confirmation, a count-only check found 49 recent down-year RB forecasts for 28 players under this definition. Also display the narrower prior-star RB group at 0–4 games and 1–4 games (with current play), to distinguish an Achane-like short season from full absence. Neither cut is used to choose a feature.
