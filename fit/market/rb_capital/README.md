# RB draft capital study

[Findings](RESULTS.md) · [Registered design](PLAN.md) · [All market tests](screen.csv) · [Additional diagnostics](FOLLOWUP.md)

## Data

Use Python with NumPy, pandas, SciPy and PyArrow. Start in this directory. Keep raw data outside Git. The study uses no individual owner records.

* Set RAW to the [nflverse](https://github.com/nflverse/nflverse-data) archive with players.parquet and stats_player_week_YEAR.parquet, 2008–25. The direct scoring check uses the production loader, which also reads 2026 then discards it. Statistical games are weeks with a player line. Use Weeks 1–16 through 2020 and 1–17 afterward. Current half-PPR levels are in [one_method](../../ktc/one_method.py), including SF TE 1.00 for every season. RB replacement is 8.438 SF and 9.113 1QB. Undrafted status relies on missing draft metadata and a known rookie season. Age and player links reflect the available archive.
* Set OLD to the output of the [earlier payout simulation](../../money/extension.md) with the 240-deal seasons 2009–14, named sf2009.csv, 1qb2009.csv and so on. Earlier simulations have less pregame data and use later K/DEF distributions in 1QB. From 2015 through 2025 read the [published SF](../../ktc/replay_payout_sf.csv) and [1QB](../../ktc/replay_payout_1qb.csv) calibration draws. Comparing against the original 150-deal exports by player and year gave a maximum absolute cash difference below 1e-9 in both formats. All 8,209 observed RB/WR/TE player-seasons in the payout years have a match per format. Exits and missed seasons earn zero. No current roster screen.
* Set REDRAW to the private [1,200-deal validation run](../../money/README.md) with correct/sf_54000.csv and clean/1qb_54000.csv. This run is separate from the published calibration. The redraw columns keep the earlier seasons through 2014 fixed. For an additional simulation, use the same prepared [active replay](../../active/README.md) inputs and [SF correction](../../ktc/SF_100.md), in separate scratch directories. Run sf_correct.py with arguments `precision 87100 300` and colin.py with `1qb 87100 300`. These generate correct/sf_87100.csv and clean/1qb_87100.csv under FRESH. All three 2015–25 series use 40 schedules per deal. New draws check the simulation, not new seasons.
* QUOTES is the cache used for the earlier market study at MaxPF a8fcc0f. The minimal [archive helper](archive/archive.sh) and [quote code](archive/quotes.py) are adapted from that commit, omitting ADP. [DynastyProcess](https://github.com/DynastyProcess/data) uses the last published board of the day or, on other dates, archived FantasyPros ranks converted by 10500 exp(−0.0235 × ECR). Before October 16, 2020 the SF board is a two-QB proxy. The [KTC daily series](https://docs.google.com/spreadsheets/d/1n5aqip8iFCpltO8deiS7q9m3u_dFvKTZpwzfZXVTpgs/edit) has a limited survivor list. Replace a date with a [captured board](https://github.com/pstiehl/Dynasty-Football-Model/tree/4543b3bf55c468b7ca02b56197e05b381f467194/data/consensus/history) where available. Only 11 SF captures and no 1QB captures fall in these offseasons. This cannot correct missing players on other days. Use linked positive dated quotes only. No price interpolation, synthetic zero prices or current market eligibility. Positions can reflect updated metadata. No claim that an offer would clear.

To regenerate quote tables in a fresh private folder, set B to that folder, ARCH to its public subdirectory and QUOTES to B, then run `bash archive/archive.sh` and `python archive/quotes.py`. Recovered boards depend on the dated repositories and the community spreadsheet, which can change. Using the cached sources reproduced the full filtered RB quote data, including missing links, for all four series.

|Board|Jan 15–Aug 31 dates|RB quotes|Linked|
|---|---:|---:|---:|
|DP SF, 2019–25|239|37,734|37,389|
|DP 1QB, 2019–25|315|47,738|47,002|
|KTC SF, 2020–25|1,296|109,761|109,761|
|KTC 1QB, 2020–25|1,297|109,450|109,450|

These counts include repeated players. Earliest 1QB DP quotes from November 2018 are outside the January–August window. Price dates in 2025 can only buy one completed season here.

## Run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python panel.py
python outcome.py discover
python market.py discover
python outcome.py confirm
python market.py confirm
python decision.py
python support.py
python audit.py
python redraw.py
python -m pytest -q test_capital.py
```

The private sibling's `explore/payout/rb_capital.py` on `codex/rb-capital` produces only the supplementary [forecast contrast](already.csv). The primary study needs no college inputs.

## Reading the files

* [Coverage](coverage.csv) checks player-season availability. [Raw discovery](raw-discover.csv) and [confirmation](raw-confirm.csv) give tier means before adjustment. The year field names the time observed, h the number of subsequent purchased seasons. The entry year limits are inclusive.
* [Early](effects-discover.csv) and [later estimates](effects-confirm.csv) include every spec and contrast. Main is binary with both groups in each contributing entry class. Tiers is the joint three-tier regression. Strong restricts both sides to positive PAR. Drafted excludes undrafted players. Games4 lowers the appearance minimum. Disjoint shortens discovery to avoid any shared outcome season. The reported effects use class fixed effects and a pseudoinverse, excluding unidentified contrasts from percentiles. Valid_draws counts identified draws. Sparse flags fewer than four classes, fewer than ten residual degrees of freedom or less than 95% valid draws. Within limits use the secondary within-class, within-tier bootstrap. Omit limits show leave-one-class-out extrema. The 24 primary discovery p-values use class-cluster t tests with finite-sample corrections. Only those primary rows receive a q-value. [Early](overlap-discover.csv) and [later neighbors](overlap-confirm.csv) pair on current production with calipers. Their ranges cluster on the late back's entry class. Peer reuse can understate uncertainty.
* [Early](archives-discover.csv) and [later archives](archives-confirm.csv) count dates and eligible links. [Support](support.csv) traces the same-draft players through the production and cost screens. [Market discovery](market-discover.csv) and [confirmation](market-confirm.csv) contain both peer pools, including unsupported results. Price picks the nearest production peer independent of price. Similar adds production calipers. Swap picks the closest eligible price within 5%. Cheaper forbids spending more. Strict also requires production calipers on a swap. All_output drops the production ceiling. The expanded pool allows year 1–3 higher picks. The y1, y2, y3 columns show their experience mix. Source labels separate captured, published, native SF and pre-draft dates. The four-season column is descriptive. The two-season 2022 start sits between the splits.
* In market files, usd is high minus late, hit counts a tie as half, ratio is late price divided by high on the log scale then exponentiated. Limits with year in the name resample whole purchased years. The primary limits combine t uncertainty across years and participants on both sides. They can extend beyond feasible hit rates. A blank interval usually means one year, a blank estimate no match. Unsupported tests receive p=1. The [screen](screen.csv) includes all 16 discovery q-values and later checks. [Early](annual-discover.csv) and [later year rows](annual-confirm.csv) include empty years. Desk promotion and withdrawal follow the [frozen criteria](PLAN.md).
* [Direct](direct.csv) compares all 48 regressions with explicit class dummy variables and refits after removing each participant. [Mechanism](mechanism.csv) decomposes the later two-year RB outcome. [Influence](influence.csv) removes one player at a time and rematches, and also checks the first matching quote. The audit independently reconstructs prices and choices using per-day lookups. [Independent simulation](independent.csv) holds these matches fixed. None of the follow-up checks can qualify a market card.
