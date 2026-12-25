"""Rookie forecasts on classes the fit could not lean on, and returns for the 2022-25 classes. Totals only.

Holding out one class at a time makes forecast points match scored points almost by construction, so fourteen.py cannot say
whether forecasts run low. Two tests can: fit only on earlier classes, and score 2022-25, which no fit has used.
Same arguments as fourteen.py: RAW=... python3 fit/conversion/fresh.py <prospect checkout, built> <latest.json> <orders folder>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import fourteen as F  # noqa: E402
import nflweek  # noqa: E402

om, study, tp, W = F.om, F.study, F.tp, F.W
LAST = 2025                                      # finished seasons only


def ratio(g, x='f', y='a'):
    return round(float(g[x].sum() / g[y].sum()), 2)


def split(z, x='f', y='a'):
    return dict(all=ratio(z, x, y), **{p: ratio(g, x, y) for p, g in z.groupby('pos')})


def earlier_only(data, S, league, start=2013):
    """Forecast against scored points, each class from 2013 fitted only on the classes before it."""
    rows = []
    for p, d in data.items():
        t = d[(d.cap_source == 'held out') & (d.draft_class <= 2021)]
        x, y, c = t[tp.COLS[p]].to_numpy(float), tp.targets(t, S, league), t.draft_class.values
        for k in range(start, 2022):
            if (c == k).any():
                rows.append(pd.DataFrame(dict(pos=p, cls=k, f=tp.annual_fits(x[c < k], y[c < k], x[c == k]) @ W, a=y[c == k] @ W)))
    z = pd.concat(rows)
    return dict(classes_2015_21=ratio(z[z.cls >= 2015]), from_2013=split(z))


def fresh_classes(data, S, league, rate):
    """2022-25 under the live fit, seasons through 2025: points, then prizes per $1 at today's rate and at the NFL rate."""
    R, nfl, (draft, b) = om.replay_points(league), F.NFL[league], rate['live']
    settled, _ = F.forecasts(league, rate, S)
    own = F.learn(F.pairs(settled[settled.gid.notna()], R, nfl))        # the one-rate version's small-season correction, 2008-21 only
    points, money = [], []
    for p, d in data.items():
        t = d[(d.cap_source == 'held out') & (d.draft_class <= 2021)]
        x, y = t[tp.COLS[p]].to_numpy(float), tp.targets(t, S, league)
        n = d[d.draft_class.between(2022, LAST) & d.pick.notna()]
        f, a = tp.annual_fits(x, y, n[tp.COLS[p]].to_numpy(float).clip(x.min(0), x.max(0))), tp.targets(n, S, league)
        for h in range(5):
            on = (n.draft_class + h <= LAST).values
            points.append(pd.DataFrame(dict(pos=p, f=f[on, h] * W[h], a=a[on, h] * W[h])))
        for rows, par, _ in tp.project(d[(d.draft_class <= 2021) | d.pick.notna()], S, league, rate):
            g = d.set_index('row').loc[rows]
            c = int(g.draft_class.iloc[0])
            if not 2022 <= c <= LAST:
                continue
            today, one = tp.price(par, draft, [b[p]] * len(g)), tp.price(par, nfl, [own[p]] * len(g))
            for h in range(LAST - c + 1):
                won = R.reindex(pd.MultiIndex.from_arrays([g.gsis_id, [c + h] * len(g)])).fillna(0).values
                money.append(pd.DataFrame(dict(pos=p, who=g.gsis_id.values, today=37 * today[:, h] * W[h], one=37 * one[:, h] * W[h], won=37 * won * W[h])))
    points, money = pd.concat(points), pd.concat(money)
    top = money.groupby('who').won.sum().nlargest(2).index
    return dict(points=split(points), today=split(money, 'won', 'today'), one=split(money, 'won', 'one'),
                without_top_two=dict(today=ratio(money[~money.who.isin(top)], 'won', 'today'), one=ratio(money[~money.who.isin(top)], 'won', 'one')))


def veterans(v, league):
    """Prizes per $1 of annual forecast for veterans priced after 2021-24, over the same finished seasons."""
    R, k, rows = om.replay_points(league), F.NFL[league], []
    disc = om.discounts(v, league, k)
    for t in range(2013, LAST):
        o, g = om.project(v, league, t), v[(v.t == t) & (v.h == 1)].drop_duplicates('player_id')
        for h in range(o.shape[1]):
            if not 2015 <= t + 1 + h <= LAST:
                continue
            f = o.loc[g.player_id].values[:, h] * k
            f = f * (1 + g.pos.map(disc).values * (1 - f / 2).clip(min=0))
            won = R.reindex(pd.MultiIndex.from_arrays([g.player_id, [t + 1 + h] * len(g)])).fillna(0).values
            rows.append(pd.DataFrame(dict(t=t, h=h + 1, late=g.exp.values >= 4, f=37 * f * W[h], won=37 * won * W[h])))
    z = pd.concat(rows)
    q = lambda g: ratio(g, 'won', 'f')
    late = z[z.late]
    return dict(after_2021_24=q(z[z.t >= 2021]), season_five_on=dict(before_2018=q(late[late.t < 2018]), from_2018=q(late[late.t >= 2018]), from_2021=q(late[late.t >= 2021]),
                year_five_before_2018=q(late[(late.t < 2018) & (late.h == 5)])))


def main():
    rates, S = json.loads((F.PROS / 'boards/trade_par.json').read_text()), tp.seasons()
    data = {p: tp.read(p, F.PROS / 'work', F.PROS / 'outputs') for p in tp.POS}
    cur, board = pd.read_csv(study.K / 'current/dynasty_title.csv'), pd.read_csv(study.K / 'current/prospect_recent.csv')
    B, _ = om.panel(nflweek.evidence_week(om.RAW, om.NOW), cur, expanded=True, prospects=board)
    v = B[B.g + B.prev >= 4]
    out = {lg: dict(earlier_classes_only=earlier_only(data, S, lg), classes_2022_25=fresh_classes(data, S, lg, rates[lg]), veterans=veterans(v, lg)) for lg in ('sf', '1qb')}
    Path(__file__).with_name('fresh.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
