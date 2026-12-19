# What counts as evidence?

Read [the decision](README.md) first. [PLAN.md](PLAN.md) predates the new outcome joins. [SELECTION.md](SELECTION.md) records the zero-strength choice and three explanatory contrasts before the later outcomes. No roster, team-odds or production price changes.

## From game to reason

[labels.py](labels.py) reads the public [nflverse releases](https://github.com/nflverse/nflverse-data/releases) for the schedule, players, weekly rosters, depth charts, weekly player stats, injuries and snap counts. Match GSIS IDs, convert unambiguous PFR IDs for snaps, normalize relocated teams and intersect with actual regular-season team weeks. Drop conflicting teams for a player-week. A position conflict disables depth evidence. A role with several first options only needs one actually used. From 2025, take the last full team chart strictly before kickoff, at most ten days old. Legacy weekly charts have no precise publication time. This is a retrospective Week 14 assessment. A starter’s actual usage only becomes known after the game.

[Coverage](coverage.csv) is by young player-week on any source, independent of the pricing cohort. The 2001–08 archive is separate and descriptive only. No 2001 weekly roster was available. In 2003–08 the target column is nearly empty even where catches are recorded. Use catches as a lower bound and leave ambiguous low-use non-QBs unknown. Those rows never train a strength. The 2012 snap file had zero rows both locally and on the release. Use opportunities through that season and where later snap records are absent.

From 2009 through 2025, 68,045 first- and second-year observations include 4,682 medical, 14,831 behind a starter, 16,410 inactive/reserve, 5,804 other low-use, 8,747 unknown and 17,571 normal weeks. The classification follows [the registered priority](PLAN.md). A reserve code counts as medical only for PUP or RES/R01 with no observed participation. Questionable counts only on a missed game with an injury listed. Exclude rest and personal reasons. A questionable player who appears with low usage is ambiguous. Reports can miss an injury sustained during a game. Explicit inactivity can coexist with a starter ahead, as it does for Simpson. Preserve both flags. A missing roster row by itself establishes nothing. The absence of an injury designation cannot prove health.

Week 14 of year one in the 2016–23 evaluation gives 745 players and 9,458 observed weeks. Of these 736 are medical, 2,827 blocked, 1,500 inactive, 962 other low, 170 unknown and 3,263 normal. Across both checkpoints 98 of 1,073 early rows and 14 of 1,677 later rows including 2024 entrants have no weekly evidence. No credit for missing information. The earlier roster files omit active players and reserve coding changes over time. In particular many reserve weeks have no medical detail. Do not compare the raw rates as a trend.

## Estimation and checks

- [reasons.py](reasons.py) estimates the partial difference by replacing eight low-use weeks at a fixed total. Standardize within-class demeaned columns and fit ridge with penalty 10. Bootstrap class sufficient statistics together, holding predictor scaling fixed. Use log pick relative to 100, ceiling 300. [Early](capital-early.csv) and [later](capital-later.csv) capital contrasts subtract pick 150 from pick 16 on the same draw. Inactive is a separate indicator per eight weeks. See the [tier counts](counts-later.csv) for support. A player may have several reasons.
- The diagnosis omits outcomes after 2015 in training. For 2014 rookies only, express the single season on a two-season scale for this regression. The trade book always uses actual observed windows without extrapolating. The separate [transfer check](transfer.py) compares the eight controls to the full thirteen columns, using only early means and coefficients for later predictions. [context.py](context.py) and [influence.py](influence.py) are descriptive checks added after selection. Singleton class-round cells cannot vary in the within-round bootstrap.
- [select_rule.py](select_rule.py) uses the same 96 active settings and zero per position. No coefficients are estimated from a held-out fold for a given setting. Equal class means decide, and [omitting each class](selection.csv) checks stability. The candidate adjusts the fitted evidence before applying the same Week 1/4/8/14 path. If the earlier prior is below the NFL projection, greater reliance on it can **lower** the price. The frozen rule is inactive for release.
- [book.py](book.py) and [confirm.py](confirm.py) reuse the broad peer definition and paired bootstrap. Both sides update at the anchor's horizon. The 2015 sophomores in 2016 and 2024 rookies in 2024 can be counterparties only in the primary comparison. No unobserved seasons count. Each distinct player contributes equally within class, splitting weight between eligible dates. Bootstrap ranking uses multiplicities within each checkpoint, without dividing twice. Intervals for forecast coverage use the early 80th percentile of absolute error divided by the square root of one plus price, separately for each model and window. The original [seven-class check](seven.py) instead preserves its historical equal-rookie mean and fixed mid-price matches.
- The historical pick price is the point-in-time generic slot curve from RB retention study 4, using only earlier completed history, never the subsequent drafted player's identity. The payout comes from the next consensus player. Orders are Fantasy Football Calculator 2014–18, DynastyProcess 2019–20 and archived format-specific FantasyPros from 2021. Only slots with known outcomes enter. No pick peers before the 2013 base. This is a decision book, not a sample of completed Sleeper trades.
- [current.py](current.py) starts from the annual public columns. It recovers the NFL endpoint by undoing the published mix once. It requires exact game-count agreement and matching prior weights. The draft starts at 100%. Through Week 14 the largest extra weekly change from the rule at fixed endpoints is .36 percentage points of weight, .020 SF and .012 1QB points. The live early path still accounts for the largest weekly move, 13.51 percentage points. The price check excludes updates caused by changing player performance or a different projected horizon.

## Reproduction

The public report requires no private data. Run `python tests/sanity/report.py` from MaxPF. The research replay additionally needs the private, dated inputs kept outside the repository. See the companion research branch `codex/rb-retention` at MaxPF `b371fac` and prospect `3f1bc18`, particularly the latter's `explore/payout/retention.md`, `broad_data.py`, `broad_picks.py` and `blend.md`. No college inputs or private player rows are in this checkout.

Set RAW to the nflverse parquet directory with players, sched and per-year stats_player_week, roster_weekly, injuries and snap_counts. Set DEPTH to the depth_charts directory, T to local scratch (also searched for older inputs), E to the broad-book cache and BLEND to the seven-class cache. E needs early/later, peer4 for 2015/2025 at each position and picks4-early/later. BLEND needs base, cash_panel and each league's a, c, early and late files. Use one BLAS thread. From this directory, in a scratch checkout:

```sh
nice -n 10 python labels.py
nice -n 10 python reasons.py early
nice -n 10 python select_rule.py
git diff --exit-code d60a193 -- frozen.json early-grid.csv selection.csv
nice -n 10 python reasons.py later
nice -n 10 python confirm.py
nice -n 10 python seven.py
nice -n 10 python current.py
nice -n 10 python context.py
nice -n 10 python influence.py
nice -n 10 python transfer.py
nice -n 10 python stress.py
```

Rebuilding writes research files only. Checks use 10,000 paired draws and seed 191219. See [stress results](stress.csv) and [the separate seven-class contrasts](stress-seven.csv). The second run reproduced all 17 CSV files and the frozen specification byte for byte.
