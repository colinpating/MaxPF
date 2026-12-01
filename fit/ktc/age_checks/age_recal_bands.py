# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_recal_bands.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""Do the recalibration's age-band cells (each position's factor by age band, first three seasons) earn their keep?
Held out a base season at a time on the page's projection, each version with its whole chain refitted:
the page (cells shrunk toward the position's factor with 30 players' weight); QBs without age cells; no age cells for
anyone; and one rule for everyone that shrinks each cell by how noisy it is (empirical Bayes), not by its count."""
import sys
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
import fair_test as F, recal
T = F.T
R = F.load()
P = 0.5 * F.method_P(R, 'Mr') + 0.5 * F.method_P(R, 'g_tw')
orig = recal.factors
INFO = {}

def make(mode):
    def factors(C):
        cal, cell = orig(C)
        yg = recal.young(C.exp)
        V = C[~yg].assign(band=pd.cut(C[~yg].age, recal.BANDS, labels=recal.LAB))
        if mode in ('noqb', 'none'):
            for (p, b) in list(cell):
                if b in recal.LAB and (mode == 'none' or p == 'QB'):
                    cell[(p, b)] = cal[p]
        elif mode == 'eb':
            st = {}
            for (p, b), g in V.groupby(['pos', 'band'], observed=True):
                r = g.act3.sum() / g.pred3.sum()
                v = ((g.act3 - r * g.pred3) ** 2).sum() / g.pred3.sum() ** 2
                st[(p, b)] = (r / cal[p], v / cal[p] ** 2)
            x = np.array([a for a, _ in st.values()]); s2 = np.array([b for _, b in st.values()])
            tau2 = max(0.0, x.var() - s2.mean())
            for k, (xc, s2c) in st.items():
                B = tau2 / (tau2 + s2c) if tau2 + s2c > 0 else 0.0
                cell[k] = cal[k[0]] * (1 + B * (xc - 1))
            INFO['tau2'] = tau2; INFO['cells'] = {k: round(cell[k] / cal[k[0]], 2) for k in st}
        return cal, cell
    return factors

res = {}
for nm, mode in [('page', None), ('QBs without age cells', 'noqb'), ('no age cells for anyone', 'none'), ('one rule, shrunk by noise', 'eb')]:
    recal.factors = orig if mode is None else make(mode)
    res[nm] = F.evaluate(R, lambda excl: P)
recal.factors = orig
base = res['page']
print(F.fmt_line('page', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
print('QBs, actual/projected (squared error) by age at the base season, held out:')
for nm, O in res.items():
    b = pd.cut(O.age, [0, 27, 30, 45], labels=['<27', '27-30', '30+'])
    q = O.pos == 'QB'
    print(f'  {nm[:28]:28s}', ' '.join(f'{a} {O.a5d[q & (b == a)].sum() / O.r5d[q & (b == a)].sum():.2f} ({np.mean((O.r5d[q & (b == a)] - O.a5d[q & (b == a)]) ** 2):.1f})' for a in ['<27', '27-30', '30+']),
          '| QB rank %.3f' % np.mean([F.spearmanr(g.r5d, g.a5d)[0] for _, g in O[q].groupby('t')]))
# the one-rule cells, fitted on every base season
D = R.assign(**{f'p{h}': P[:, h - 1] for h in F.H5})
qq = D.pos.eq('QB').values
for h in F.H5:
    D[f'p{h}'] = np.where(qq, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
make('eb')(D.assign(pred3=D.p1 + D.p2 + D.p3, act3=D.a1 + D.a2 + D.a3))
print('one rule, all seasons: between-cell spread %.4f; cells x' % INFO['tau2'], {f'{p} {b}': v for (p, b), v in INFO['cells'].items()})
_, cell0 = orig(D.assign(pred3=D.p1 + D.p2 + D.p3, act3=D.a1 + D.a2 + D.a3))
