"""Equal-history diagnostics and past-only calibration trials on peer_rookies output."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def read(root, expected):
    files = [Path(root) / f'{i}.csv' for i in range(expected)]
    data = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    if (len(data) != 12 * expected or data.isna().any().any()
            or len(data.groupby(['season', 'history'])) != expected
            or not (data.groupby(['season', 'history']).size() == 12).all()):
        raise ValueError('Incomplete or duplicate peers')
    ok = (data.ppts_gap.abs() <= .025) & (data.fpts_gap.abs() <= .025)
    result = data[data.active & ok].copy()
    if set(data[data.active].pair) != set(result.pair):
        raise ValueError('No verified teams left for a league')
    np.testing.assert_allclose(result.pred_base + result.pred_draft, result.pred)
    np.testing.assert_allclose(result.actual_base + result.actual_draft, result.actual)
    return result


def calibrate(data):
    """Try each correction on its own. Never train on the held history or target year."""
    leagues = data.groupby(['season', 'history']).mean(numeric_only=True).reset_index()
    leagues['base_shift'] = leagues.actual_base - leagues.pred_base
    leagues['draft_ratio'] = leagues.actual_draft / leagues.pred_draft
    leagues['eff_shift'] = (leagues.starter / leagues.actual - leagues.pf / leagues.pred).where(leagues.skill == 10)
    factors = ['base_shift', 'draft_ratio', 'eff_shift']
    rows = []
    for (year, h), teams in data.groupby(['season', 'history']):
        train = leagues[(leagues.season < year) & (leagues.history != h)]
        trial = train.groupby('season')[factors].mean().mean()
        rows.append(teams.assign(**trial))
    x = pd.concat(rows, ignore_index=True)
    x['base_only'] = x.pred + x.base_shift
    x['scaled'] = x.pred_draft * x.draft_ratio
    x['draft_only'] = x.pred_base + x.scaled
    x['lineup_only'] = x.pf + x.pred * x.eff_shift
    return x


def metrics(x, predictions):
    """Keep each team's paired errors. Centering removes each league's level error."""
    out = {}
    for field, label in predictions.items():
        err = x[field] - x[label]
        group = err.groupby([x.season, x.history])
        centered = err - group.transform('mean')
        out[field] = group.mean()
        out[field + '_mse'] = err.pow(2).groupby([x.season, x.history]).mean()
        out[field + '_centered_mse'] = centered.pow(2).groupby([x.season, x.history]).mean()
    return pd.DataFrame(out)


def spread(data):
    """Compare like-sized leagues using all 12 verified teams and per-draw spreads."""
    by = data.groupby(['season', 'history'])
    actual = by[['winter', 'retained', 'reshuffled', 'actual_base', 'actual']].std(ddof=0)
    predicted = by[['sd_winter', 'sd_only_draft', 'sd_base', 'sd_all']].first()
    full = actual.join(predicted).loc[by.size() == 12]
    annual = full.groupby(level=0)
    return annual.mean().assign(histories=annual.size())


def report(x):
    for group, tab in [('MaxPF', x), ('Starters', x[x.skill == 10])]:
        if tab.empty:
            continue
        if group == 'MaxPF':
            cols = ['pred_base', 'actual_base', 'pred_draft', 'actual_draft', 'no_waiver', 'pred', 'actual',
                    'base_shift', 'draft_ratio']
            pairs = dict(pred='actual', pred_draft='actual_draft', scaled='actual_draft',
                         base_only='actual', draft_only='actual')
        else:
            cols = ['pf_old', 'pf', 'starter', 'gross', 'draft_starts', 'pf_base', 'eff_shift']
            pairs = dict(pf_old='starter', pf='starter', lineup_only='starter')
        leagues = tab.groupby(['season', 'history']).mean(numeric_only=True)
        view = leagues[cols].copy()
        if group == 'Starters':
            for k in ('pf_old', 'pf', 'starter'):
                view[k + '_eff'] = 100 * leagues[k] / leagues['actual' if k == 'starter' else 'pred']
        errors = metrics(tab, pairs)
        if group == 'Starters':
            view['improved'] = errors.pf_mse < errors.pf_old_mse
        annual = view.groupby(level=0).mean()
        annual['histories'] = view.groupby(level=0).size()
        annual['teams'] = tab.groupby('season').size()
        if group == 'Starters':
            annual['improved'] = view.improved.groupby(level=0).sum()
        avg = errors.groupby(level=0).mean()
        # Keep later-year correction trials out of the all-year comparison.
        avg.loc['All years'] = avg.mean(skipna=False)
        mse = [k for k in avg if k.endswith('_mse')]
        avg[mse] = np.sqrt(avg[mse])
        print(group, 'league means')
        print(annual.round(3).to_string())
        print('Forecast bias and RMSE')
        print(avg.rename(columns=lambda k: k.replace('_mse', '_rmse')).round(2).to_string())


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--five', action='store_true')
    args = p.parse_args()
    rows = calibrate(read(args.directory, 7 if args.five else 36))
    report(rows)
    print('Largest predicted rookie contribution among verified teams per league')
    top = rows.loc[rows.groupby(['season', 'history']).pred_draft.idxmax()]
    print(top.groupby('season')[['pred_draft', 'actual_draft', 'pred_base', 'actual_base',
                                 'pred', 'actual']].mean().round(1).to_string())
    print('Mean within-league standard deviations, complete seasons only')
    print(spread(rows).round(1).to_string())
    if not args.five:
        for name, sample in [('Unchanged round count and all rookie picks',
                              rows[(rows.veterans == 0) & (rows.rounds == rows.expected_rounds)]),
                             ('Matching slots and reception weights', rows[rows.matching])]:
            if len(sample):
                print(name)
                report(sample)
