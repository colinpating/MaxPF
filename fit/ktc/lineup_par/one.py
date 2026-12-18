"""Private raw-PAR comparison against the compact trial. No title conversion or replay files needed."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inputs import Inputs, K
import veterans

sys.path.insert(0, str(K))
import one_method as model


def panel(i):
    if i.lv != model.LV or any([i.rule(lg, y) for y in range(2027, 2032)] != rules
                               for lg, rules in model.RULE.items()):
        raise ValueError("Refresh the scoring and replacement rules together")
    current = pd.read_csv(veterans.i_path())
    return model.panel(i.week, current)[0]


def run(i):
    b = panel(i)
    result = {}
    for lg in model.RULE:
        x = model.project(b, lg)
        x.columns = [k[1:] for k in model.YEARS]
        x['estimate'] = x.to_numpy() @ i.w
        x['pos'] = b[b.t == model.NOW].drop_duplicates('player_id').set_index('player_id').pos
        result[lg] = x
    pd.concat(result, names=['league']).to_csv(i.out/'veterans.csv')
    return result


def compare(i):
    b = panel(i)
    # Use the same raw weekly files in both arms. The trimmed stats used
    # for the rookie draft may classify two-way players differently.
    weekly = model.weekly()
    weekly = weekly[(weekly.season < model.NOW) | (weekly.week <= i.week)]
    i.whole = i.aggregate(weekly)
    i.cut = i.aggregate(weekly[weekly.week <= i.week])
    compact = veterans.panels(i)
    rows = []
    for base in range(2016, 2025):
        for lg in model.RULE:
            new = model.project(b, lg, base)
            n = min(5, 2025-base)
            assert new.shape[1] == n
            old = actual = 0
            for j in range(n):
                r = i.rule(lg, 2027+j)
                x = veterans.forecast(i, compact, r, j+1, base).set_index('player_id')
                if j == 0:
                    ids = x.index
                assert x.index.equals(ids)
                old += x.estimate * i.w[j]
                actual += i.annual(i.lookup(ids, x.t+j+1), x.pos, r) * i.w[j]
            positions = b[(b.t == base) & (b.h == 1)].set_index('player_id').pos
            assert positions.reindex(ids).eq(x.pos).all()
            pred = new.reindex(ids).to_numpy() @ i.w[:n]
            assert np.isfinite(pred).all()
            rows.append(pd.DataFrame(dict(league=lg, base=base, pos=x.pos, actual=actual,
                                          compact=old, one=pred)))
    d = pd.concat(rows)
    for window, part in [('five seasons', d[d.base <= 2020]), ('partial', d[d.base > 2020])]:
        for lg, group in part.groupby('league'):
            e = group[['compact', 'one']].sub(group.actual, axis=0)
            print(window, lg, len(e), 'compact -> one', 'RMSE', np.sqrt(e.pow(2).mean()).round(3).tolist(),
                  'bias', e.mean().round(3).tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('prospect', 'out', 'latest'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    compare(Inputs(args.prospect, args.out, args.latest, args.out))
