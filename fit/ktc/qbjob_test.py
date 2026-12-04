"""A quarterback's own job (Dec 4, 2026; Colin: "Ok yes" to testing it, after ktc_history.py found the page's worst buys
were quarterbacks without a job the next season: Russell Wilson, Carson Wentz, Joshua Dobbs, Jacoby Brissett, Davis Mills).

Two kinds of information, each built two ways and held out as every test (base seasons 2014-2020, players in ten groups,
the page's whole chain refitted a base season at a time; weights_test.py's measures, over everyone and over QBs alone):
- role, known in season: his share of his team's pass attempts in its last four games through the week cut, and over
  the season (boosted.QB_ROLE_FEATS);
- start, known before the next season starts, so only for the offseason page (week 17, where the page sits from late
  December to September) once jobs are settled: he threw the most passes for his team (any team) in its first game of the
  next season (boosted.QB_START_FEATS). An upper bound on what the offseason page could know, since jobs settle through
  the spring and summer.
Built as boosted inputs (dynasty_title.py --qbjob=role|role,start) at the page's share, a share chosen on the other
seasons, and the boosted half alone; and as a targeted multiplier: QBs without the job (start: not next season's week-1
passer; role: under half his team's attempts in its last four games) get each season ahead times a factor, their
actual over projected title odds against the other QBs', from the other base seasons, pulled toward 1 by k QB-seasons.

usage: python3 qbjob_test.py   (after dynasty_title.py sf|1qb --week=12|17 --boost=0|1 --seeds=1 and --boost=1 with
                                --qbjob=role (week 12) and --qbjob=role,start (weeks 12 and 17))
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted
import cut_test as CT
import weights_test as WT

se = lambda O: float(np.mean((O.r5d - O.a5d) ** 2))
_JOBS = {}


def jobs(lg, wk):
    """qr_share4 and qs_start for every base row (QBs; NaN for others), from the page's own base rows at that week."""
    if (lg, wk) not in _JOBS:
        sys.argv = ['dynasty_title.py', lg, f'--week={wk}', '--seeds=1']
        import importlib
        import dynasty_title as T
        T = importlib.reload(T)
        F = boosted.qbjob_cols(T.B[(T.B.t >= 2014) & (T.B.t <= 2020)].copy(), T.d, T.WEEK_NOW)
        _JOBS[(lg, wk)] = F.set_index(['player_id', 't'])[['qr_share4', 'qr_share', 'qs_start']]
    return _JOBS[(lg, wk)]


def qb_line(name, O, base):
    q = (O.pos == 'QB').values
    m, mb = WT.measures(O[q]), WT.measures(base[q])
    return (f'    QBs alone: trade acc {mb["acc"] * 100:.2f}% -> {m["acc"] * 100:.2f}%, sq err {mb["mse"]:.1f} -> {m["mse"]:.1f}, '
            f'rank {mb["rank"]:.3f} -> {m["rank"]:.3f}  ({name})')


def boosted_run(lg, suf, wk, tag, label):
    w = boosted.share_at(wk)
    Dp, Dq = CT.load(suf, wk), CT.load(suf, wk, tag)
    page = WT.evaluate(CT.version(Dp, w=w))
    pg = page.reset_index(drop=True)
    print(f'{lg}, week {wk}, {label} as boosted inputs (the page\'s share {w:g}): {len(Dp[0])} player-seasons, {(page.pos == "QB").sum()} QB')
    print(CT.line('page', WT.measures(page)))
    qb = WT.evaluate(CT.version(Dq, w=w))
    print(CT.line(f'with it, share {w:g}', WT.measures(qb), WT.boot(qb.reset_index(drop=True), pg, n=400)))
    print(qb_line(f'share {w:g}', qb, page))
    full = {s: WT.evaluate(CT.version(Dq, w=s)) for s in CT.SHARES}
    N, pk, _ = CT.nested(Dq, list(CT.SHARES), lambda D_, s: CT.version(D_, w=s), full)
    print(CT.line('with it, share chosen', WT.measures(N), WT.boot(N.reset_index(drop=True), pg, n=400)))
    print(f'    picks: {CT.picks(pk)}')
    print(CT.line('boosted alone: with it vs page', WT.measures(full[1.0]),
                  WT.boot(full[1.0].reset_index(drop=True), WT.evaluate(CT.version(Dp, w=1.0)).reset_index(drop=True), n=400)))
    print(flush=True)
    return page, qb


def targeted(lg, suf, wk, kind, k=20.0):
    w = boosted.share_at(wk)
    base = CT.version(CT.load(suf, wk), w=w)
    J = jobs('sf' if suf == '' else '1qb', wk)
    key = list(zip(base.player_id, base.t))
    qb = (base.pos == 'QB').values
    if kind == 'start':
        v = np.array([J.qs_start.get(x, np.nan) for x in key]); flag = qb & (v == 0)
        lab = 'not next season\'s week-1 passer'
    else:
        v = np.array([J.qr_share4.get(x, np.nan) for x in key]); flag = qb & (v < 0.5)
        lab = 'under half his team\'s attempts in its last four games'
    alt = base.copy(); fac = {}
    for t in sorted(base.t.unique()):
        o = (base.t != t).values
        for h in range(1, 6):
            rf = base[f'a{h}'].values[o & flag].sum() / max(base[f'p{h}'].values[o & flag].sum(), 1e-9)
            rr = base[f'a{h}'].values[o & qb & ~flag].sum() / max(base[f'p{h}'].values[o & qb & ~flag].sum(), 1e-9)
            n = (o & flag).sum(); f = 1 + (rf / rr - 1) * n / (n + k)
            m = (base.t == t).values & flag
            alt.loc[m, f'p{h}'] = alt.loc[m, f'p{h}'] * f
            fac.setdefault(h, []).append(round(float(f), 2))
    page, A = WT.evaluate(base), WT.evaluate(alt)
    print(f'{lg}, week {wk}, targeted multiplier for QBs {lab}: {flag.sum()} of {qb.sum()} QB-seasons flagged; factors by held-out '
          f'season, ' + '; '.join(f'season {h} {min(fac[h]):.2f}-{max(fac[h]):.2f}' for h in range(1, 6)))
    print(CT.line('page', WT.measures(page)))
    print(CT.line('with the multiplier', WT.measures(A), WT.boot(A.reset_index(drop=True), page.reset_index(drop=True), n=400)))
    print(qb_line('multiplier', A, page))
    fl = pd.Series(flag, index=base.index).reindex(page.index).values
    if True:
        print(f'    flagged QBs: squared error {se(page[fl]):.1f} -> {se(A[fl]):.1f}; '
              f'five-season value, projected (page) {page.r5d[fl].mean():.2f}, with it {A.r5d[fl].mean():.2f}, actual {page.a5d[fl].mean():.2f}')
    print(flush=True)


if __name__ == '__main__':
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        boosted_run(lg, suf, 12, '_qbjobrole', 'his role now')
        boosted_run(lg, suf, 12, '_qbjobrolestart', 'his role now and next season\'s start')
        boosted_run(lg, suf, 17, '_qbjobrolestart', 'his role now and next season\'s start')
        targeted(lg, suf, 12, 'role')
        targeted(lg, suf, 17, 'role')
        targeted(lg, suf, 17, 'start')
