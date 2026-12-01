# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_one_curve_per_position.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""One aging curve per position instead of the layered calibration? The page's chain after the projection (whose
Marcel half already ages each position by its own fits): recal (each position's factor, its age-band cells over the
first three seasons, young players by draft round), then a shared later-season fade by age band with RBs' own
multiplier, then the top pull-in. Two single-layer alternatives, each fitted on the held-out rows of the other base
seasons like the page's (fair_test.evaluate):
  P1 table: each position its own factor by age band and season ahead (3 x 5), pulled toward 1 with the quarter weight;
  P2 curve: each position its own smooth curve, the yearly change after the projection's own aging linear in age,
            compounding over the seasons ahead: log factor = h t0 + t1 (h (age - 27) + h (h - 1) / 2).
Both keep the position factor, young players by draft round and the top pull-in."""
import sys
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
from scipy.optimize import least_squares
import fair_test as F, recal
T = F.T
R = F.load()
P = 0.5 * F.method_P(R, 'Mr') + 0.5 * F.method_P(R, 'g_tw')
H = np.arange(1, 6)
W = recal.SA_SHRINK
page_fit, page_apply = F.chain_fit, F.chain_apply

def base_factor(tr, X):
    cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
    for k in list(cell):
        if k[1] in recal.LAB:
            cell[k] = cal[k[0]]                      # no age-band cells: aging is the curve's job
    return recal.row_factor(cal, cell, X)

def pmat(D):
    return np.column_stack([D[f'p{h}'].values for h in H])

def amat(D):
    return np.column_stack([D[f'a{h}'].values for h in H])

def curve_g(theta, age):
    t0, t1 = theta
    x = np.asarray(age, float)[:, None] - 27
    return np.exp(H[None, :] * t0 + t1 * (H[None, :] * x + H[None, :] * (H[None, :] - 1) / 2))

def fit_aging(tr, f, mode):
    out = {}
    for p in F.POSL:
        m = (tr.pos == p).values
        Pm, Am, fm, age = pmat(tr[m]) * f[m][:, None], amat(tr[m]), f[m], tr.age.values[m]
        if mode == 'table':
            ab = pd.cut(age, recal.SA_BANDS, labels=recal.SA_LABELS)
            out[p] = {a: [round(float((Am[(ab == a), h].sum() + W * Pm[(ab == a), h].sum()) / ((1 + W) * Pm[(ab == a), h].sum())), 3)
                          if Pm[(ab == a), h].sum() > 0 else 1.0 for h in range(5)] for a in recal.SA_LABELS}
        else:
            res = least_squares(lambda th: (Am - Pm * curve_g(th, age)).ravel(), x0=[0.0, 0.0], bounds=([-0.5, -0.2], [0.5, 0.2]))
            out[p] = res.x
    return out

def g_rows(fitted, D, mode):
    G = np.ones((len(D), 5))
    for p in F.POSL:
        m = (D.pos == p).values
        if mode == 'table':
            ab = pd.cut(D.age.values[m], recal.SA_BANDS, labels=recal.SA_LABELS)
            G[m] = np.array([fitted[p][a] for a in ab])
        else:
            G[m] = curve_g(fitted[p], D.age.values[m])
    return G

def make(mode):
    def fit(tr):
        f = base_factor(tr, tr)
        ag = fit_aging(tr, f, mode)
        r5 = (pmat(tr) * f[:, None] * g_rows(ag, tr, mode)).sum(1)
        below, above = np.linalg.lstsq(np.c_[np.minimum(r5, 15), np.maximum(0, r5 - 15)], amat(tr).sum(1), rcond=None)[0]
        return ag, (below, above)
    def apply(tr, te, fitted):
        ag, (below, above) = fitted
        Rm = pmat(te) * base_factor(tr, te)[:, None] * g_rows(ag, te, mode)
        r = Rm.sum(1)
        k = np.where(r > 0, (below * np.minimum(r, 15) + above * np.maximum(0, r - 15)) / np.where(r > 0, r, 1), below)
        return Rm * k[:, None]
    return fit, apply

res = {}
for nm, mode in [('page (layered)', None), ('P1 each position a table', 'table'), ('P2 each position a curve', 'curve')]:
    if mode:
        F.chain_fit, F.chain_apply = make(mode)
    else:
        F.chain_fit, F.chain_apply = page_fit, page_apply
    res[nm] = F.evaluate(R, lambda excl: P)
F.chain_fit, F.chain_apply = page_fit, page_apply
base = res['page (layered)']
print(F.fmt_line('page (layered)', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
print('actual/projected by position and age at the base season, held out (<25 / 25-28 / 28-31 / 31+):')
for nm, O in res.items():
    b = pd.cut(O.age, [0, 25, 28, 31, 45], labels=['<25', '25-28', '28-31', '31+'])
    s = ' '.join(f'{p} ' + '/'.join(f'{O.a5d[(O.pos == p) & (b == a)].sum() / max(O.r5d[(O.pos == p) & (b == a)].sum(), 1e-9):.2f}' for a in ['<25', '25-28', '28-31', '31+']) for p in F.POSL)
    print(f'  {nm[:26]:26s} {s}')
# P2's curves fitted on every base season: the yearly change after the projection's own aging, at ages 24, 28, 32
D = R.assign(**{f'p{h}': P[:, h - 1] for h in H})
qq = D.pos.eq('QB').values
for h in H:
    D[f'p{h}'] = np.where(qq, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
f = base_factor(D, D)
th = fit_aging(D, f, 'curve')
print('P2, yearly change on top of the projection\'s own aging:', ' | '.join(f'{p}: ' + ', '.join(f'{a} {np.exp(th[p][0] + th[p][1] * (a - 27)) - 1:+.1%}' for a in (24, 28, 32)) for p in F.POSL))
