"""Walk forward the age term in MaxPF's next-season scoring form.

PYTHONHASHSEED=0 python fit/check_age_form.py <rows_dir> [nflverse_dir]
Pass the raw directory once to build the four needed cuts. No production writes.
"""
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_fair as n
from ktc.one_method import KNOTS


def constrained(train, test, ridge):
    """Same TD-adjusted form, refit decay, prior and TD weight with shared age knots.

    Center the log multiplier at 27 as in levels.py. Also allow an intercept
    so a flat early career need not be pinned to exactly one.
    """
    ok, games = n.level_rows(train)
    tr = train[ok]
    w = np.sqrt(games[ok].to_numpy() / games[ok].mean())

    def features(d):
        age = d.age.fillna(27).to_numpy()[:, None]
        bends = np.maximum(age - KNOTS, 0) - np.maximum(27 - np.array(KNOTS), 0)
        return (d[['g1','g2','g3']].to_numpy(), d[['p1','p2','p3']].to_numpy(),
                d[['tdl1','tdl2','tdl3']].to_numpy(), bends)

    def predict(b, data):
        g, p, t, a = data
        decay, prior, mean, td, offset = b[:5]
        weights = g * [1, decay, decay**2]
        base = ((weights * (p - td*t)).sum(1) + prior*mean) / (weights.sum(1) + prior)
        return base * np.exp(offset + a @ b[5:])

    data = features(tr)
    y = (tr.y / tr.M).to_numpy()
    def residual(b):
        return np.r_[w * (predict(b, data) - y), ridge*b[5:], 2*b[4]]

    lo = [.05, .5, .1, 0, -.5] + [-np.inf]*len(KNOTS)
    hi = [1.5, 40, 1, 1, .5] + [0]*len(KNOTS)
    result = least_squares(residual, [.5, 6, .8, .5, 0]+[0]*len(KNOTS), bounds=(lo, hi))
    if not result.success:
        raise RuntimeError(result.message)
    return predict(result.x, features(test))


def forecasts(rows, inputs, season):
    train = rows[rows.season < season-1].copy()  # base season still in progress
    test = inputs[(inputs.season == season) & inputs.roster & (inputs.gy > 0)].copy()
    for pos in n.POS:
        fit = train[(train.position == pos) & train.design]
        plain = n.lev_fit(fit, pos)
        for d in (train, test):
            mask = d.position == pos
            d.loc[mask, 'lvl'] = n.lev_pred(d[mask], plain, pos)
        m = test.position == pos
        test.loc[m, 'live'] = n.lev_pred(test[m], n.lev_fit(fit, pos, td=True), pos, td=True)
        for penalty in (2, 8, 32):
            test.loc[m, str(penalty)] = constrained(fit, test[m], penalty)

    # Preserve the plain level feature and the identical boosted leg on both sides.
    ok, weights = n.level_rows(train)
    tree = lgb.LGBMRegressor(verbose=-1, n_jobs=1, random_state=7, **n.SET)
    tree.fit(train.loc[ok, n.FEATS], (train.y/train.M)[ok], sample_weight=weights[ok])
    test['tree'] = test.lvl * np.clip(tree.predict(test[n.FEATS]) / test.lvl, .2, 5.)
    return test


def score(rows, tree):
    def error(name, w):
        return ((1-w)*rows[name] + w*rows.tree)*rows.M - rows.y

    def stats(e):
        games = rows.loc[e.index, 'gy']
        return np.sqrt(np.average(e*e, weights=games)), np.average(e, weights=games)

    early = rows.season <= 2021

    def choose(names):
        return min((stats(error(k, w)[early])[0], k, w)
                   for k in names for w in np.linspace(0, 1, 21))[1:]

    a, b = choose(['live']), choose(['2', '8', '32'])
    print('development selections', a, b)
    # The published tree weights saw these years. Use them only for sensitivity.
    for label, settings in [('refit', [a, b]), ('fixed weights', [('live', tree), (b[0], tree)])]:
        print(label, 'RMSE, bias', [stats(error(*setting)[~early]) for setting in settings])
    return pd.DataFrame({'season': rows.season, 'games': rows.gy,
                         'old': error(*a), 'new': error(*b),
                         'fixed_old': error('live', tree), 'fixed_new': error(b[0], tree)})


if __name__ == '__main__':
    root = Path(sys.argv[1])
    if len(sys.argv) > 2:
        root.mkdir(exist_ok=True, parents=True)
        n.CUT = {'w12': 12, 'w15': 15, 'full': 99, 'w14': 14}
        n.build(sys.argv[2], root)

    def read(cut):
        return n.prep(pd.read_parquet(root/f'rows_{cut}.parquet'))

    # Interpolate both fits on the very same Week 14 inputs, as nextmodel.project does.
    target = read('w14')
    errors = []
    for cut, weight in [('w12', .4), ('w15', .5), ('full', .4)]:
        print(cut)
        rows = read(cut)
        inputs = rows if cut == 'full' else target
        result = pd.concat([forecasts(rows, inputs, year) for year in range(2018, 2026)])
        errors.append(score(result, weight))
    a, b = errors[:2]
    assert a[['season', 'games']].equals(b[['season', 'games']])
    cols = ['old', 'new', 'fixed_old', 'fixed_new']
    print(cols)
    e = (a[cols] + 2*b[cols])/3
    for mask in [a.season >= 2022] + [a.season == y for y in range(2022, 2026)]:
        x, g = e[mask], a.games[mask]
        assert np.isfinite(x).all().all()
        print('Week 14', a.season[mask].min(), a.season[mask].max(), len(x),
              'RMSE', np.sqrt(np.average(x*x, axis=0, weights=g)),
              'bias', np.average(x, axis=0, weights=g))
