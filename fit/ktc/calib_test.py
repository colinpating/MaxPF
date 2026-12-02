"""Young players' calibration eased off at the top, and steadier trees (Dec 2, 2026). Colin, on Antonio Williams (a
3rd-round rookie WR at 7.3 points a game, 12.8 in Super Dynasty): "I'm still thinking something about Antonio Williams
boost seems wrong" ... then "Yes" to testing "an adjustment that eases off for young players already projected high,
plus the steadier trees".

Held out at week 12, the young players (first two NFL seasons, picks 33-140) the 50/50 rated highest came in under
their calibrated values (Super Dynasty's top quarter: 17.0 calibrated, 13.4 actual) and the lowest over (1.7, 2.3):
recal.factors scales every young player in a draft round by one factor, a ratio of sums that the best-projected set.

Versions, each through the whole chain refitted a base season at a time and scored as weights_test.py scores (trade
accuracy, squared error, rank correlation on the discounted five-season title odds; paired differences over resampled
players, 90% ranges); "chosen" settings are picked for each base season on the other six alone:
  page        the chain as it is
  taper       young players' round factor fading as their projection grows: 1 + (f - 1) K / (K + q), q his three-season
              projection times his position's factor, f refitted so each round's total still matches (no K: as now)
  fade        the same without the refit: the page's round factor, faded for the young players projected high
  young top   young players' own top pull-in: their own rates below and above a knee
  small       the boosted model with smaller, more regularized trees (boosted.ALT['small'])

Found (calib_test.txt): none better in both leagues. Trade accuracy against the page, Super Dynasty weeks 12 and 17,
then Die Nasty: taper -0.05, -0.07; -0.10, -0.09. Fade -0.01, -0.03; -0.01, -0.04. Young top +0.02, -0.02; +0.05, +0.15
(squared error +0.6% in Super Dynasty). Smaller trees -0.05, -0.02; -0.06, +0.08. The page stays.

usage: python3 calib_test.py [weeks] [--league=sf|1qb]     default 12,17 (needs dynasty_title.py --week=N --boost=0|1 --seeds=1 checks,
                                         and --gbm=small ones for the trees)
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted
import cut_test as CT
import recal
import weights_test as WT

H5 = range(1, 6)
W = '/tmp/nfl/ktc'
KS = (0.5, 1, 2, 4, 8, 16, None)            # None: no taper (the page)
KNEES = (None, 4, 6, 8, 10, 12, 15)         # None: young players share everyone's pull-in (the page)
WEEKS = [int(w) for w in (next((a for a in sys.argv[1:] if not a.startswith('--')), '12,17')).split(',')]


def pred3(X):
    return (X.p1 + X.p2 + X.p3).values


def factors_v(C, K=None, refit=True):
    """recal.factors, and with K the young players' round factors refitted for the taper (refit=False: the page's round
    factors, only faded, so young players projected high get less and the rest the same)."""
    cal, cell = recal.factors(C)
    if K is None:
        return cal, cell, None
    yg = recal.young(C.exp)
    rd = pd.cut(C.pick, recal.ROUNDS, labels=recal.RLAB).astype(str).values
    q = C.pred3.values * C.pos.map(cal).values
    w = K / (K + np.maximum(q, 0))
    fr = {}
    for r in recal.RLAB:
        m = yg & (rd == r)
        den = (q[m] * w[m]).sum() if refit else q[m].sum()
        fr[r] = float(1 + (C.act3.values[m].sum() - q[m].sum()) / den) if den > 0 else 1.0
    return cal, cell, fr


def rowf(X, p3, cal, cell, fr, K):
    """Each row's first-step factor: recal.row_factor, young players tapered when fr is given (p3: their three-season
    projections before calibration)."""
    f = recal.row_factor(cal, cell, X)
    if fr is None:
        return f
    yg = recal.young(X.exp)
    rd = pd.cut(X.pick, recal.ROUNDS, labels=recal.RLAB).astype(str).values
    c = X.pos.map(cal).values
    q = p3 * c
    w = K / (K + np.maximum(q, 0))
    fy = c * (1 + (np.array([fr.get(r, 1.0) for r in rd]) - 1) * w)
    return np.where(yg, fy, f)


def fit_chain_v(H, f, knee_y=None):
    """recal.fit_chain with the first-step factors f given; with knee_y, young players' own top pull-in too."""
    ab = pd.cut(H.age, recal.SA_BANDS, labels=recal.SA_LABELS)
    rb = H.pos.eq('RB').values
    g = {}
    for a in recal.SA_LABELS:
        m = (ab == a).values
        g[a] = []
        for h in H5:
            num, den = H[f'a{h}'].values[m].sum(), (H[f'p{h}'].values[m] * f[m]).sum()
            g[a].append(round(float((num + recal.SA_SHRINK * den) / (den + recal.SA_SHRINK * den)), 3))
    sa = {'bands': recal.SA_BANDS, 'labels': recal.SA_LABELS, 'factors': g}
    P = np.column_stack([H[f'p{h}'].values for h in H5])
    Pm = P * f[:, None] * recal.season_age_matrix(sa, H.age, H.pos)
    A5 = np.column_stack([H[f'a{h}'].values for h in H5])
    rbb = pd.cut(H.age.values, recal.RB_BANDS, labels=recal.RB_LABELS)
    mult = {}
    for b in recal.RB_LABELS:
        m = rb & ((H.age.values >= 28) if b == recal.RB_POOLED else (rbb == b))
        num, den = A5[m].sum(), Pm[m].sum()
        mult[b] = round(float((num + recal.SA_SHRINK * den) / (den + recal.SA_SHRINK * den)), 3) if den > 0 else 1.0
    sa['rb'] = {'bands': recal.RB_BANDS, 'labels': recal.RB_LABELS, 'mult': mult}
    r5 = (P * f[:, None] * recal.season_age_matrix(sa, H.age, H.pos)).sum(axis=1)
    a5 = A5.sum(axis=1)
    below, above = np.linalg.lstsq(np.c_[np.minimum(r5, recal.KNEE), np.maximum(0, r5 - recal.KNEE)], a5, rcond=None)[0]
    sa['top'] = {'knee': recal.KNEE, 'below': round(float(below), 3), 'above': round(float(above), 3)}
    if knee_y is not None:
        yg = recal.young(H.exp)
        by, ay = np.linalg.lstsq(np.c_[np.minimum(r5[yg], knee_y), np.maximum(0, r5[yg] - knee_y)], a5[yg], rcond=None)[0]
        sa['top_young'] = {'knee': knee_y, 'below': float(by), 'above': float(ay)}
    return sa


def pull(r, tp):
    pulled = tp['below'] * np.minimum(r, tp['knee']) + tp['above'] * np.maximum(0, r - tp['knee'])
    return np.where(r > 0, pulled / np.where(r > 0, r, 1), tp['below'])


def apply_v(X, P, f, sa):
    """X's rows (pos, age at the base season, exp): projections P (n x 5) calibrated by f, the season-by-age
    correction and the top pull-in (young players' own if sa has one)."""
    R = P * f[:, None] * recal.season_age_matrix(sa, X.age, X.pos)
    r = R.sum(axis=1)
    k = pull(r, sa['top'])
    if 'top_young' in sa:
        yg = recal.young(X.exp)
        k = np.where(yg, pull(r, sa['top_young']), k)
    return R * k[:, None]


def chain_v(tr, te, K=None, knee_y=None, refit=True):
    tr3 = tr.assign(pred3=pred3(tr), act3=tr.a1 + tr.a2 + tr.a3)
    cal, cell, fr = factors_v(tr3, K, refit)
    sa = fit_chain_v(tr, rowf(tr, pred3(tr), cal, cell, fr, K), knee_y)
    return apply_v(te, np.column_stack([te[f'p{h}'].values for h in H5]), rowf(te, pred3(te), cal, cell, fr, K), sa)


def evaluate_v(C, K=None, knee_y=None, refit=True):
    parts = []
    for t in sorted(C.t.unique()):
        tr, te = C[C.t != t], C[C.t == t]
        rr = chain_v(tr, te, K, knee_y, refit)
        parts.append(te.assign(**{f'r{h}': rr[:, h - 1] for h in H5}))
    O = pd.concat(parts)
    O['r5d'] = O[[f'r{h}' for h in H5]].values @ WT.DISC
    O['a5d'] = O[[f'a{h}' for h in H5]].values @ WT.DISC
    return O


def nested(C, grid, run):
    full = {g: run(C, g) for g in grid}
    parts, pick = [], {}
    for t in sorted(C.t.unique()):
        sc = {g: WT.measures(run(C[C.t != t], g))['acc'] for g in grid}
        pick[int(t)] = max(sc, key=sc.get)
        O = full[pick[int(t)]]
        parts.append(O[O.t == t])
    return pd.concat(parts).loc[full[grid[0]].index], pick, full


def young_bands(O, label):
    """Young players picked 33-140: projections before calibration, after, and actual, by quarter of the before."""
    y = (O.exp.fillna(99) <= 1).values & O.pick.between(33, 140).values
    q = pd.DataFrame(dict(before=O[[f'p{h}' for h in H5]].sum(axis=1).values[y], after=O[[f'r{h}' for h in H5]].sum(axis=1).values[y],
                          actual=O[[f'a{h}' for h in H5]].sum(axis=1).values[y]))
    q['band'] = pd.qcut(q.before, 4, labels=['low', '2nd', '3rd', 'top'])
    g = q.groupby('band', observed=True)[['before', 'after', 'actual']].mean()
    return f'    {label:28s} ' + '  '.join(f'{b}: {r.before:.1f} -> {r.after:.1f} (actual {r.actual:.1f})' for b, r in g.iterrows())


def run(lg, suf, wk):
    w = boosted.share_at(wk)
    C = CT.version(CT.load(suf, wk), w=w)
    page = WT.evaluate(C)
    O0 = evaluate_v(C)
    assert np.allclose(O0.r5d.values, page.r5d.values), 'the copied chain does not reproduce the page'
    pg = page.reset_index(drop=True)

    def show(name, O):
        print(CT.line(name, WT.measures(O), WT.boot(O.reset_index(drop=True), pg, n=400)))

    print(f'{lg}, week {wk} (boosted share {w:g}): {len(C)} player-seasons held out')
    print(CT.line('page', WT.measures(page)))
    N, pk, full = nested(C, list(KS), lambda C_, K: evaluate_v(C_, K=K))
    print('  taper K, trade acc: ' + ' '.join(f'{"none" if k is None else k}:{WT.measures(O)["acc"] * 100:.2f}' for k, O in full.items()))
    show('taper, K chosen', N)
    print(f'    picks: {CT.picks(pk)}')
    Nf, pk_f, full_f = nested(C, list(KS), lambda C_, K: evaluate_v(C_, K=K, refit=False))
    print('  fade K (no refit), trade acc: ' + ' '.join(f'{"none" if k is None else k}:{WT.measures(O)["acc"] * 100:.2f}' for k, O in full_f.items()))
    show('fade, K chosen', Nf)
    print(f'    picks: {CT.picks(pk_f)}')
    Nt, pk_t, full_t = nested(C, list(KNEES), lambda C_, kn: evaluate_v(C_, knee_y=kn))
    print('  young top, knee, trade acc: ' + ' '.join(f'{"none" if k is None else k}:{WT.measures(O)["acc"] * 100:.2f}' for k, O in full_t.items()))
    show('young top, knee chosen', Nt)
    print(f'    picks: {CT.picks(pk_t)}')
    grid = [g for g in itertools.product(KS, KNEES) if g[0] is not None and g[1] is not None]
    Nb, pk_b, _ = nested(C, grid, lambda C_, g: evaluate_v(C_, K=g[0], knee_y=g[1]))
    show('taper and young top, chosen', Nb)
    print(f'    picks: {CT.picks(pk_b)}')
    print(young_bands(page, 'young, page:'))
    print(young_bands(N, 'young, taper chosen:'))
    print(young_bands(Nf, 'young, fade chosen:'))
    print(young_bands(Nt, 'young, young top chosen:'))
    f = f'{W}/dynasty_title_check{suf}_boost1_s1_wk{wk}_gsmall.csv'
    if os.path.exists(f):
        Cs = CT.version(CT.load(suf, wk, '_gsmall'), w=w)
        S = WT.evaluate(Cs)
        show('small trees (page chain)', S)
        Ns, pk_s, _ = nested(Cs, list(KS), lambda C_, K: evaluate_v(C_, K=K))
        show('small trees and taper, chosen', Ns)
        print(f'    picks: {CT.picks(pk_s)}')
        print(young_bands(S, 'young, small trees:'))
    print(flush=True)


if __name__ == '__main__':
    only = next((a.split('=')[1] for a in sys.argv if a.startswith('--league=')), None)
    for key, lg, suf in (('sf', 'Super Dynasty', ''), ('1qb', 'Die Nasty', '_1qb')):
        if only and key != only:
            continue
        for wk in WEEKS:
            run(lg, suf, wk)
