# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_own_fades.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""Every position its own age adjustment? Held out a base season at a time on the page's projection (half Marcel, half
boosted), each version with its whole chain refitted: shared season-by-age factors with RBs' own multiplier (the page),
every position its own multiplier per age band (on the shared season pattern), and every position its own factors by
season and band."""
import sys
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
import fair_test as F, recal
T = F.T
R = F.load()
P = 0.5 * F.method_P(R, 'Mr') + 0.5 * F.method_P(R, 'g_tw')
orig = recal.fit_chain
W = recal.SA_SHRINK

def variant(positions, mode, w=W):
    def fit(H):
        cal, cell = recal.factors(H.assign(pred3=H.p1 + H.p2 + H.p3, act3=H.a1 + H.a2 + H.a3))
        f = recal.row_factor(cal, cell, H)
        ab = pd.cut(H.age, recal.SA_BANDS, labels=recal.SA_LABELS)
        g = {}
        for a in recal.SA_LABELS:
            m = (ab == a).values
            g[a] = [round(float((H[f'a{h}'].values[m].sum() + W * (H[f'p{h}'].values[m] * f[m]).sum()) /
                                ((1 + W) * (H[f'p{h}'].values[m] * f[m]).sum())), 3) for h in F.H5]
        own = {}
        for p in positions:
            own[p] = {}
            for a in recal.SA_LABELS:
                m = ((ab == a) & H.pos.eq(p)).values
                if mode == 'band':
                    num = sum(H[f'a{h}'].values[m].sum() for h in F.H5)
                    den = sum((H[f'p{h}'].values[m] * f[m]).sum() * g[a][h - 1] for h in F.H5)
                    k = (num + w * den) / ((1 + w) * den) if den > 0 else 1.0
                    own[p][a] = [round(float(x * k), 3) for x in g[a]]
                else:
                    own[p][a] = []
                    for h in F.H5:
                        nr, dr = H[f'a{h}'].values[m].sum(), (H[f'p{h}'].values[m] * f[m]).sum()
                        own[p][a].append(round(float((nr + w * dr * g[a][h - 1]) / ((1 + w) * dr)), 3) if dr > 0 else g[a][h - 1])
        sa = {'bands': recal.SA_BANDS, 'labels': recal.SA_LABELS, 'factors': g, 'factors_pos': own}
        r5 = (np.column_stack([H[f'p{h}'].values for h in F.H5]) * f[:, None] * recal.season_age_matrix(sa, H.age, H.pos)).sum(1)
        a5 = sum(H[f'a{h}'].values for h in F.H5)
        below, above = np.linalg.lstsq(np.c_[np.minimum(r5, 15), np.maximum(0, r5 - 15)], a5, rcond=None)[0]
        sa['top'] = {'knee': 15, 'below': round(float(below), 3), 'above': round(float(above), 3)}
        return sa
    return fit

V = {'page: shared, RBs own': orig,
     'every position its own (per band)': variant(['QB', 'RB', 'WR', 'TE'], 'band'),
     'every position, pulled harder (w=1)': variant(['QB', 'RB', 'WR', 'TE'], 'band', 1.0),
     'every position by season and band': variant(['QB', 'RB', 'WR', 'TE'], 'season')}
res = {}
for nm, fn in V.items():
    recal.fit_chain = fn
    res[nm] = F.evaluate(R, lambda excl: P)
recal.fit_chain = orig
base = res['page: shared, RBs own']
print(F.fmt_line('page (RBs own)', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
print('actual/projected and squared error by position, players 28+ at the base season (and under 25):')
for nm, O in res.items():
    s = []
    for p in F.POSL:
        for lab, m in [('28+', (O.pos == p) & (O.age >= 28)), ('<25', (O.pos == p) & (O.age < 25))]:
            s.append(f'{p}{lab} {O.a5d[m].sum() / O.r5d[m].sum():.2f}/{np.mean((O.r5d[m] - O.a5d[m]) ** 2):.1f}')
    print(f'  {nm[:34]:34s}', ' '.join(s))
D = R.assign(**{f'p{h}': P[:, h - 1] for h in F.H5})
q = D.pos.eq('QB').values
for h in F.H5:
    D[f'p{h}'] = np.where(q, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
sa = V['every position its own (per band)'](D)
print('fitted on every base season (per band): shared 28+', sa['factors']['28+'])
for p in F.POSL:
    print(f'   {p}:', {a: sa['factors_pos'][p][a][0] / sa['factors'][a][0] for a in sa['labels']})
