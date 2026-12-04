"""His team's quarterback in the boosted half (Dec 4, 2026; Colin: "Yes" to testing a QB link for receivers).

boosted.QB_NOW_FEATS and QB_NEXT_FEATS (dynasty_title.py --qb=now|next): for backs, receivers and tight ends,
- now: his team's main passer through the week cut (most attempts), that passer's level above the QB level and his age:
  what the page knows in season, where an old or weak passer is likely to change;
- next: his team's passer in week 1 of the next season, that passer's level and age at the base season (missing for a
  rookie or a passer with no games), whether he is the same passer, whether he is a rookie: known before the season
  starts, so it could only serve the offseason page (week 17, where the page sits from late December to September)
  once starting jobs are settled.
Held out as everything else (base seasons 2014-2020, players in ten groups, the page's whole chain refitted a base
season at a time; weights_test.py's measures), at week 12, the page's in-season cut: "now", then "now" and "next"
together (what knowing next season's passer is worth); and both at week 17, where the offseason page sits. Each at the page's boosted share for the week, at a share chosen on the other seasons, and the boosted half
alone against the page's boosted half alone; then squared error for backs, receivers and tight ends whose passer
changed against those whose didn't.

usage: python3 qb_test.py    (after dynasty_title.py sf|1qb --week=12 --boost=0|1 --seeds=1, and --boost=1 with
                              --qb=now and with --qb=now,next; the same at --week=17 with --qb=now,next)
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

RUNS = [(12, '_qbnow', 'his passer now'), (12, '_qbnownext', 'his passer now and next season\'s'),
        (17, '_qbnownext', 'his passer now and next season\'s')]
se = lambda O: float(np.mean((O.r5d - O.a5d) ** 2))


def qb_flags(lg, wk):
    """Whether each tested back, receiver and tight end's team had a different week-1 passer the next season."""
    sys.argv = ['dynasty_title.py', lg, f'--week={wk}', '--seeds=1', '--qb=now,next']
    import importlib
    import dynasty_title as T
    T = importlib.reload(T)
    F = boosted.qb_cols(T.B[(T.B.t >= 2014) & (T.B.t <= 2020)].copy(), T.d, T.LV, T.WEEK_NOW)
    return F.set_index(['player_id', 't']).qbn_same


def run(lg, suf, wk, tag, label):
    w = boosted.share_at(wk)
    Dp, Dq = CT.load(suf, wk), CT.load(suf, wk, tag)
    page = WT.evaluate(CT.version(Dp, w=w))
    pg = page.reset_index(drop=True)

    def show(name, O, base=pg):
        print(CT.line(name, WT.measures(O), WT.boot(O.reset_index(drop=True), base, n=400)))

    print(f'{lg}, week {wk}, {label} (the page\'s boosted share {w:g}): {len(Dp[0])} player-seasons held out')
    print(CT.line('page', WT.measures(page)))
    qb = WT.evaluate(CT.version(Dq, w=w))
    show(f'with the passer, share {w:g}', qb)
    full = {s: WT.evaluate(CT.version(Dq, w=s)) for s in CT.SHARES}
    print('  with the passer, share: trade acc ' + ' '.join(f'{s:g}:{WT.measures(O)["acc"] * 100:.2f}' for s, O in full.items()))
    N, pk, _ = CT.nested(Dq, list(CT.SHARES), lambda D_, s: CT.version(D_, w=s), full)
    show('with the passer, share chosen', N)
    print(f'    picks: {CT.picks(pk)}')
    show('boosted alone: passer vs page', full[1.0], WT.evaluate(CT.version(Dp, w=1.0)).reset_index(drop=True))
    print('  squared error page -> with the passer by position: ' + '  '.join(
        f'{p} {se(page[page.pos == p]):.1f}->{se(qb[qb.pos == p]):.1f}' for p in ('QB', 'RB', 'WR', 'TE')))
    try:
        same = qb_flags('sf' if suf == '' else '1qb', wk)
        k = list(zip(page.player_id, page.t))
        s = np.array([same.get(x, np.nan) for x in k])
        for lab, m in (('passer changed', s == 0), ('same passer', s == 1)):
            m = m & page.pos.isin(['RB', 'WR', 'TE']).values
            print(f'  backs, receivers, tight ends, {lab} next season ({m.sum()}): squared error {se(page[m]):.1f} -> {se(qb[m]):.1f}')
    except Exception as e:                                  # the split is a description; the test stands without it
        print('  (split by passer change unavailable:', e, ')')
    print(flush=True)


def targeted(lg, suf, wk=17, k=20.0):
    """Exploratory (Dec 4): the passer as one fitted multiplier instead of boosted inputs. Backs and receivers whose
    team starts a passer at least a point a game worse (or a rookie) the next season get seasons 1-2 times a factor:
    their actual over projected title odds relative to everyone else's at their position group, from the other base
    seasons, pulled toward 1 by k player-seasons; then the page's whole chain as usual."""
    w = boosted.share_at(wk)
    D = CT.load(suf, wk)
    base = CT.version(D, w=w)
    sys.argv = ['dynasty_title.py', 'sf' if suf == '' else '1qb', f'--week={wk}', '--seeds=1']
    import importlib
    import dynasty_title as T
    T = importlib.reload(T)
    Fq = boosted.qb_cols(T.B[(T.B.t >= 2014) & (T.B.t <= 2020)].copy(), T.d, T.LV, T.WEEK_NOW).set_index(['player_id', 't'])
    k_ = list(zip(base.player_id, base.t))
    dq = np.array([Fq.qbn_lvl.get(x, np.nan) - Fq.qb_lvl.get(x, np.nan) for x in k_])
    new = np.array([Fq.qbn_new.get(x, 0.0) for x in k_]) == 1
    same = np.array([Fq.qbn_same.get(x, 1.0) for x in k_]) == 1
    flag = base.pos.isin(['RB', 'WR']).values & ~same & ((dq < -1) | new)
    grp = base.pos.isin(['RB', 'WR']).values
    alt = base.copy()
    fac = {}
    for t in sorted(base.t.unique()):
        o = (base.t != t).values
        for h in (1, 2):
            rf = base[f'a{h}'].values[o & flag].sum() / max(base[f'p{h}'].values[o & flag].sum(), 1e-9)
            rr = base[f'a{h}'].values[o & grp & ~flag].sum() / max(base[f'p{h}'].values[o & grp & ~flag].sum(), 1e-9)
            n = (o & flag).sum(); f = 1 + (rf / rr - 1) * n / (n + k)
            m = (base.t == t).values & flag
            alt.loc[m, f'p{h}'] = alt.loc[m, f'p{h}'] * f
            fac.setdefault(h, []).append(round(f, 2))
    page = WT.evaluate(base); A = WT.evaluate(alt)
    print(f'{lg}, week {wk}, a worse next-season passer as a multiplier (exploratory): {flag.sum()} of {grp.sum()} backs and receivers flagged; '
          f'factors by held-out season, season 1 {fac[1]}, season 2 {fac[2]}')
    print(CT.line('page', WT.measures(page)))
    print(CT.line('with the multiplier', WT.measures(A), WT.boot(A.reset_index(drop=True), page.reset_index(drop=True), n=400)))
    fl = np.array([x in set(map(tuple, base[flag][['player_id', 't']].values)) for x in zip(page.player_id, page.t)])
    print(f'  flagged: squared error {se(page[fl]):.1f} -> {se(A[fl]):.1f}\n', flush=True)


if __name__ == '__main__' and '--targeted' in sys.argv:
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        targeted(lg, suf)
    sys.exit()
if __name__ == '__main__':
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk, tag, label in RUNS:
            if os.path.exists(f'{CT.W}/dynasty_title_check{suf}_boost1_s1_wk{wk}{tag}.csv') and os.path.exists(f'{CT.W}/dynasty_title_check{suf}_boost0_s1_wk{wk}.csv'):
                run(lg, suf, wk, tag, label)
            else:
                print(f'{lg}, week {wk}: no {tag} check yet\n')
