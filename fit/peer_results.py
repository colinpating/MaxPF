"""Offline aggregate tables for peer_replay. Never print a manager, league ID or row."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def read(root, check=True):
    files = list(Path(root).glob('*.csv'))
    frame = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    frame['ok'] = (frame.ppts_gap.abs() <= .025) & (frame.fpts_gap.abs() <= .025)
    if check:
        frame = frame[frame.ok].copy()
    frame['target'] = np.where(frame.variant == 'winter', frame.winter, frame.actual)
    frame['pferr'] = frame.pf - frame.starter
    # Nine- and eleven-starter lineups cannot be compared to ten submitted starters.
    frame.loc[(frame.skill != 10) | (frame.variant == 'winter'), 'pferr'] = np.nan
    return frame


def prior_offset(rows, y, omit=None):
    """Equal weight per history within NFL year, equal weight per earlier year."""
    base = rows[(rows.season < y) & (rows.variant == 'revised') & rows.active]
    if omit is not None:
        base = base[base.history != omit]
    annual = (base.actual - base.pred).groupby([base.season, base.history]).mean().groupby(level=0).mean()
    return annual.mean()


def calibrate(rows):
    parts = []
    for (y, family), g in rows[rows.variant == 'revised'].groupby(['season', 'history']):
        offset = prior_offset(rows, y, family)
        if np.isfinite(offset):
            parts.append(g.assign(variant='offset', pred=g.pred + offset, lo=g.lo + offset,
                                  hi=g.hi + offset, pferr=np.nan))
    return pd.concat([rows, *parts], ignore_index=True)


def per_league(data):
    # Keep the verified teams paired, even when a teammate is excluded.
    t = data.copy()
    t['err'] = t.pred - t.target
    t['mse'] = t.err ** 2
    t['started_mse'] = t.pferr ** 2
    t['covered'] = (t.lo <= t.target) & (t.hi >= t.target)
    key = ['season', 'variant', 'history']
    by = t.groupby(key)
    t['a'] = by.target.rank()
    t['b'] = by.pred.rank()
    g = by[['target', 'pred', 'err', 'mse', 'covered', 'dispersion', 'started_mse', 'pferr']].mean()
    g['actual_sd'] = by.target.std(ddof=0)
    g['rank'] = by[['a', 'b']].corr().xs('a', level=-1).b
    g['teams'] = by.size()
    return g.reset_index()


def table(frame):
    measures = per_league(frame)
    result = measures.groupby(['season', 'variant']).mean(numeric_only=True).drop(columns='history')
    result['rmse'] = np.sqrt(result.pop('mse'))
    result['starter_rmse'] = np.sqrt(result.pop('started_mse'))
    result['teams'] = measures.groupby(['season', 'variant']).teams.sum()
    result['leagues'] = measures.groupby(['season', 'variant']).size()
    return result.round(3)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory', type=Path)
    a = ap.parse_args()
    full = read(a.directory, check=False)
    base = full[full.variant == 'revised']
    print('Pairs, histories, teams and reconciled teams', base.pair.nunique(), base.history.nunique(),
          len(base), base.ok.sum())
    print('Aggregate prior flags', base.drop_duplicates('pair')[['filled', 'managed', 'active']].sum())
    clean = calibrate(full[full.ok])
    print('All verified', table(clean).to_string(), sep='\n')
    print('Active', table(clean[clean.active]).to_string(), sep='\n')
    active = per_league(clean[clean.active])
    s = active[active.variant == 'revised']
    print('Active histories', s.history.nunique(), 'negative league means', (s.err < 0).groupby(s.season).sum())
    scores = active.pivot(index=['season', 'history'], columns='variant', values='started_mse')
    if 'learn' in scores:
        diffs = (scores.learn - scores.revised).dropna()
        print('Lower starter error', (diffs < 0).groupby(level=0).agg(['sum', 'size']))
    years = active.groupby(['season', 'variant'])[['mse', 'started_mse', 'err']].mean()
    summary = years.groupby(level=1).mean()
    print('Equal years', summary.assign(rmse=summary.mse ** .5, starter=summary.started_mse ** .5).round(2))
    for year in sorted(base.season.unique())[1:]:
        print('Prior offset', year, round(prior_offset(clean, year), 2))
    first_seen = clean.groupby('history').season.transform('min')
    for label, subset in [
            ('Including gaps', full), ('Lower activity', clean[~clean.active]),
            ('Ten starters', clean[clean.active & (clean.skill == 10)]),
            ('Half PPR', clean[clean.active & (clean.ppr == .5)]),
            ('Ten starters, half PPR', clean[clean.active & (clean.ppr == .5) & (clean.skill == 10)]),
            ('Ten starters, both catch weights', clean[clean.active & (clean.ppr == .5)
                                                       & (clean.premium == .5) & (clean.skill == 10)]),
            ('First appearance', clean[clean.active & (clean.season == first_seen)]),
            ('Both catch weights', clean[clean.active & (clean.ppr == .5) & (clean.premium == .5)]),
            ('Full PPR', clean[clean.active & (clean.ppr == 1.)]),
            ('High turnover', clean[clean.active & (clean.new >= 48) & (clean.moved >= 36)]),
            ('Bench 9–11', clean[clean.active & clean.bench.between(9, 11)]),
            ('Five rounds', clean[clean.active & (clean.rounds == 5)])]:
        if not subset.empty:
            print(label, table(subset[subset.variant == 'revised']).to_string(), sep='\n')


if __name__ == '__main__':
    main()
