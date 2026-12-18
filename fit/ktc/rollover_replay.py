"""Compare Week 14 and the completed-season refit on the retention study's cohort.

Run python fit/ktc/rollover_replay.py with RAW pointing to a full nflverse cache.
Year-end snapshots use only the schedule and counted weeks from that year and earlier.
"""

from pathlib import Path
import numpy as np
import pandas as pd

import nflweek
import one_method as model
from recal import weights
from fit.history import weekly as history


def value_points(par, k, discount, pos):
    f = par * k
    return f * (1 + pos.map(discount).values[:, None] * (1 - f / 2).clip(min=0))


def page_inputs(lines, base, week):
    """Reconstruct dynasty_title's overrides from the same dated weekly history.

    Only the forecast rows use these overrides. In particular a UDFA can
    have a rookie year earlier than his first appearance in the scoring data.
    """
    d = lines[(lines.season < base) | ((lines.season == base) & (lines.week <= week))]
    d = d[d.player_id.isin(d[d.season >= base - 1].player_id)]
    g = d.groupby('player_id')
    meta = g.agg(rookie=('rookie_season', 'first'), pick=('draft_pick', 'first'), birth=('birth_date', 'first'))
    meta['pos'] = g.position.agg(lambda s: s.value_counts().index[0])
    meta['exp'] = base - meta.rookie
    meta['pick'] = meta.pick.fillna(300)
    return meta.dropna(subset=['birth']).reset_index()


def replay(base, schedule, titles, lines):
    snapshot = schedule[schedule.season <= base]
    end = nflweek.from_schedule(snapshot)
    assert end.season == end.through == base and end.complete
    nflweek.check_stats(end)
    empty = pd.DataFrame(columns=['player_id', 'pos', 'pick', 'exp'])
    before, whole = model.panel(14, empty, base=base)
    after, _ = model.panel(end.week, empty, base=base, complete=True, eligible_week=14)
    page14, _ = model.panel(14, page_inputs(lines, base, 14), base=base)
    full, _ = model.panel(end.week, page_inputs(lines, base, end.week), base=base, complete=True)
    assert (before.t + before.h)[before.games.notna()].max() == base - 1
    assert (after.t + after.h)[after.games.notna()].max() == base
    for league, title in titles.items():
        # Identical, dated title mapping for the matched comparison, as in the original replay.
        slope = model.rate(whole, league, base=base)
        disc = model.discounts(before, league, slope, base=base)
        p = model.project(before, league, base)
        q = model.project(after, league, base, complete=True)
        assert p.index.equals(q.index)
        pos = before[(before.t == base) & (before.h == 1)].set_index('player_id').pos.loc[p.index]
        early = value_points(p.values, slope, disc, pos)
        late = value_points(q.values, slope, disc, pos)
        # Also check the shipping path, where later appearances can change eligibility,
        # historical inputs and the low-value adjustment. Compare common players only.
        orig = model.project(page14, league, base).loc[p.index]
        origpos = page14[(page14.t == base) & (page14.h == 1)].set_index('player_id').pos.loc[p.index]
        initial = value_points(orig.values, slope, disc, origpos)
        fresh = model.project(full, league, base, complete=True).loc[p.index]
        fullpos = full[(full.t == base) & (full.h == 1)].set_index('player_id').pos.loc[p.index]
        rebuilt = value_points(fresh.values, slope, model.discounts(full, league, slope), fullpos)
        last = min(base + 5, 2025)
        years = list(range(base + 1, last + 1))
        truth = title.reindex(pd.MultiIndex.from_product([p.index, years])).fillna(0).values.reshape(len(p), -1)
        w = weights(years)
        yield pd.DataFrame(
            {
                k: (v[:, : len(w)] - truth) @ w
                for k, v in [('week14', early), ('matched', late), ('page14', initial), ('refresh', rebuilt)]
            }
        ).assign(league=league, base=base)


def main():
    schedule = pd.read_parquet(Path(nflweek.RAW) / 'sched.parquet')
    # Same legacy metadata source as dynasty_title.py. The current year
    # is cut again inside page_inputs and no scoring columns are taken from here.
    lines = history(nflweek.RAW, 2012, 2024)
    lines = lines[lines.week <= 17]
    print('RMSE (bias) in study Week 14, matched refit, page Week 14, page refit order')
    title = {
        lg: pd.read_csv(Path(model.K) / f'replay_title_odds_{lg}.csv').set_index(['pid', 'season']).d_title * 100
        for lg in model.RULE
    }
    for bases in [range(2021, 2025), range(2016, 2021)]:
        rows = []
        for base in bases:
            for x in replay(base, schedule, title, lines):
                print(base, x.league.iloc[0], len(x), stats(x), flush=True)
                rows.append(x)
        for lg, d in pd.concat(rows).groupby('league'):
            print(bases, lg, len(d), stats(d), flush=True)


def stats(x):
    values = x[['week14', 'matched', 'page14', 'refresh']]
    return ' '.join(f'{a:.5f} ({b:+.5f})' for a, b in zip(np.sqrt((values**2).mean()), values.mean()))


if __name__ == '__main__':
    main()
