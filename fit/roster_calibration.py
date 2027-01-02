"""Past-only scoring checks on the same verified teams as roster_policy.

These factors diagnose a shortfall. The simulation never reads these labels.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def peers(root):
    parts = [pd.read_csv(Path(root) / f'{i}.csv') for i in range(36)]
    raw = pd.concat(parts, ignore_index=True)
    data = raw[raw.active & raw.ok & (raw.variant == 'limited')].copy()
    if len(data) != 398 or data.groupby(['season', 'history']).ngroups != 34:
        raise ValueError('Expected the same primary activity screen and verified teams')
    return data


def factors(data, year, history=None):
    """Omit the entire target history. Weight years equally and leagues within year equally."""
    prior = data[data.season < year]
    if history is not None:
        prior = prior[prior.history != history]
    terms = [('pred', 'actual'), ('pf', 'starter')]
    if 'pred_base' in data:
        terms.extend([('pred_base', 'actual_base'), ('pred_draft', 'actual_draft')])
    out = {}
    for x, y in terms:
        subset = prior[prior.skill == 10] if x == 'pf' else prior
        avg = subset.groupby(['season', 'history'])[[x, y]].mean().groupby(level=0).mean()
        if avg.empty or (avg[x] <= 0).any():
            raise ValueError('Missing prior histories')
        out[x] = (avg[y] / avg[x]).mean()
    return out


def evaluate(data):
    """Predict from earlier scores. Test a common scale, then isolate the components."""
    rows = []
    for (year, h), group in data[data.season > data.season.min()].groupby(['season', 'history']):
        scale = factors(data, year, h)
        row = dict(season=year, scale=scale['pred'], lineup_scale=scale['pf'])
        if 'pred_base' in data:
            row.update(base_scale=scale['pred_base'], rookie_scale=scale['pred_draft'])
        for label, forecast in [('raw', group.pred), ('common', group.pred * scale['pred']),
                                ('lineup', group.pf), ('common_pf', group.pf * scale['pred']),
                                ('own_pf', group.pf * scale['pf'])]:
            is_pf = label in ('lineup', 'common_pf', 'own_pf')
            if is_pf and not group.skill.eq(10).all():
                continue
            err = forecast - (group.starter if is_pf else group.actual)
            row[label] = err.pow(2).mean()
            row[label + '_bias'] = err.mean()
        if 'pred_base' in data:
            for which in ('pred_base', 'pred_draft'):
                adjusted = group.pred + group[which] * (scale[which] - 1)
                row[which] = (adjusted - group.actual).pow(2).mean()
        rows.append(row)
    scores = pd.DataFrame(rows).groupby('season').mean()
    scores.loc['Equal years'] = scores.mean()
    for field in scores.columns:
        if not field.endswith(('scale', '_bias')):
            scores[field] = np.sqrt(scores[field])
    return scores


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    data = peers(args.root)
    print(evaluate(data).round(4).to_string())
    print('Outside peer histories, 2026', factors(data, 2026))
