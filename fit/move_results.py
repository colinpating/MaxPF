"""Aggregate the movement experiment without publishing individual peer data."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def read(root, count):
    files = sorted(Path(root).glob('*.csv'))
    if len(files) != count:
        raise ValueError('Incomplete panel')
    data = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    cases = data.groupby(['year', 'history', 'variant'])
    if len(cases) != count * data.variant.nunique() or not (cases.size() == 12).all():
        raise ValueError('Incomplete team rows')
    for field, total in [('top1', 1), ('top3', 3), ('playoff', 6)]:
        np.testing.assert_allclose(cases[field].sum(), total)
    data['team'] = cases.cumcount()
    return data


def metrics(data, local=False):
    keys = ['year', 'history', 'variant']
    # Measure spread and pick probabilities with all 12 teams. Drop native score
    # mismatches from paired score errors. Also check entirely verified leagues.
    full = data.groupby(keys)
    result = full[['sd', 'playoff_brier', 'top1_brier', 'top3_brier']].mean()
    result['actual_sd'] = full.actual.std(ddof=0)
    x = data[data.verified].copy()
    x['bias'] = x.mx - x.actual
    x['mse'] = x.bias ** 2
    x['centered'] = (x.bias - x.groupby(keys).bias.transform('mean')) ** 2
    x['pfe'] = x.pf - x.starter
    if not local:
        x.loc[x.skill != 10, 'pfe'] = np.nan
    x['pf_mse'] = x.pfe ** 2
    x['coverage'] = (x.actual >= x.lo) & (x.actual <= x.hi)
    x['width'] = x.hi - x.lo
    x['interval_score'] = x.width + 10*((x.lo - x.actual).clip(lower=0) + (x.actual - x.hi).clip(lower=0))
    x['forecast'] = x.groupby(keys).mx.rank()
    x['target'] = x.groupby(keys).actual.rank()
    rank = x.groupby(keys)[['forecast','target']].corr().xs('forecast',level=-1).target
    cols = ['bias', 'mse', 'centered', 'pfe', 'pf_mse', 'coverage', 'width', 'interval_score']
    result = result.join(x.groupby(keys)[cols].mean())
    result['rank'] = rank
    result['teams'] = x.groupby(keys).size()
    return result.reset_index()


def summarize(table, group):
    trend = table.groupby(group).mean(numeric_only=True)
    for field in ('mse', 'centered', 'pf_mse'):
        trend[field] = np.sqrt(trend[field])
    cols = ['bias','mse','centered','rank','pfe','pf_mse','sd','actual_sd','coverage','width',
            'interval_score','playoff_brier','top1_brier','top3_brier']
    return trend[cols].rename(columns=dict(mse='rmse', centered='centered_rmse', pf_mse='starter_rmse'))


def shrink(panel, earlier):
    """Compare point error with simple mean reversion fit on prior histories only."""
    x = earlier[earlier.active & earlier.verified].copy()
    by = x.groupby(['year', 'history'])
    x['dx'] = x.mx - by.mx.transform('mean')
    x['dy'] = x.actual - by.actual.transform('mean')
    x['xy'], x['xx'] = x.dx * x.dy, x.dx ** 2
    moments = by[['xy', 'xx']].mean().reset_index()
    rows = []
    for (y, h), group in panel[panel.variant == 'base'].groupby(['year', 'history']):
        train = moments[(moments.year < y) & (moments.history != h)]
        pooled = train.groupby('year')[['xy', 'xx']].mean().mean()
        slope = np.clip(pooled.xy / pooled.xx, 0., 1.)
        if not np.isfinite(slope):
            raise ValueError('No independent shrinkage sample')
        m = group.mx.mean()
        err = (m + slope * (group.mx - m) - group.actual)[group.verified]
        rows.append(dict(year=y, history=h, slope=slope, mse=err.pow(2).mean()))
    return pd.DataFrame(rows)


def paired(table, reps=3000):
    """Paired differences with whole linked histories resampled together."""
    rng = np.random.default_rng(720)
    wide = table.pivot(index=['year', 'history'], columns='variant', values='mse')
    out = []
    histories = wide.index.get_level_values('history')
    unique, idx = np.unique(histories, return_inverse=True)
    weights = rng.multinomial(len(unique), np.full(len(unique), 1/len(unique)), size=reps)[:, idx]
    annual = []
    for year in wide.index.get_level_values('year').unique():
        take = wide.index.get_level_values('year') == year
        w = weights[:, take]
        annual.append(w @ wide.to_numpy()[take] / np.maximum(w.sum(axis=1)[:, None], 1))
    valid = np.all(np.array(annual) > 0, axis=(0, 2))
    boot = pd.DataFrame(np.sqrt(np.mean(annual, axis=0)[valid]), columns=wide.columns)
    point = wide.groupby(level=0).mean().mean() ** .5
    for a, b in [('wire','base'), ('skip','base'), ('moves','base'), ('moves','random'),
                 ('both','moves'), ('own','moves'), ('early','base'), ('late','base')]:
        lo, hi = np.percentile(boot[a] - boot[b], [2.5, 97.5])
        out.append(dict(comparison=a+' minus '+b, delta=point[a]-point[b], lo=lo, hi=hi,
                        improved=(wide[a] < wide[b]).sum(), leagues=len(wide)))
    return pd.DataFrame(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--group', choices=['main','five','local'], default='main')
    args = p.parse_args()
    x = read(args.directory, {'main':23, 'five':7, 'local':3}[args.group])
    t = metrics(x, local=args.group == 'local')
    keys = ['year', 'history', 'variant'] if args.group == 'local' else ['year', 'variant']
    print(summarize(t, keys).round(4).to_string())
    if args.group != 'local':
        print(paired(t).round(2).to_string(index=False))
    if args.group == 'main':
        print('Fully verified leagues')
        print(summarize(t[t.teams == 12], keys).loc[(slice(None), ['base', 'moves', 'both']), :].round(4).to_string())
        source = args.directory.parent / 'draft-regular-1700-400'
        rows = pd.concat([pd.read_csv(source / f'{k}.csv') for k in range(36)])
        train = rows.assign(verified=(rows.ppts_gap.abs() <= .025) & (rows.fpts_gap.abs() <= .025),
                            year=rows.season, mx=rows.pred)
        s = shrink(x, train).groupby('year')[['slope','mse']].mean()
        print('Mean reversion control')
        print(s.assign(rmse=s.mse**.5).round(3).to_string())


if __name__ == '__main__':
    main()
