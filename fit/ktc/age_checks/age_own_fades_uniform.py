# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_own_fades_uniform.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""Two more versions of 'every position its own age adjustment', held out as before: (a) own multipliers only past 28,
where aging bites; (b) the shared factors fitted without backs, backs their own (backs vs everyone else)."""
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

def make(bands_own, shared_without_rb):
    def fit(H):
        cal, cell = recal.factors(H.assign(pred3=H.p1 + H.p2 + H.p3, act3=H.a1 + H.a2 + H.a3))
        f = recal.row_factor(cal, cell, H)
        ab = pd.cut(H.age, recal.SA_BANDS, labels=recal.SA_LABELS)
        keep = ~H.pos.eq('RB').values if shared_without_rb else np.ones(len(H), bool)
        g = {}
        for a in recal.SA_LABELS:
            m = (ab == a).values & keep
            g[a] = [round(float((H[f'a{h}'].values[m].sum() + W * (H[f'p{h}'].values[m] * f[m]).sum()) /
                                ((1 + W) * (H[f'p{h}'].values[m] * f[m]).sum())), 3) for h in F.H5]
        own = {}
        for p in (['RB'] if shared_without_rb else F.POSL):
            own[p] = {}
            for a in recal.SA_LABELS:
                if a not in bands_own and (p != 'RB' or ALL_SAME):
                    own[p][a] = g[a]; continue
                m = ((ab == a) & H.pos.eq(p)).values
                num = sum(H[f'a{h}'].values[m].sum() for h in F.H5)
                den = sum((H[f'p{h}'].values[m] * f[m]).sum() * g[a][h - 1] for h in F.H5)
                k = (num + W * den) / ((1 + W) * den) if den > 0 else 1.0
                own[p][a] = [round(float(x * k), 3) for x in g[a]]
        sa = {'bands': recal.SA_BANDS, 'labels': recal.SA_LABELS, 'factors': g, 'factors_pos': own}
        r5 = (np.column_stack([H[f'p{h}'].values for h in F.H5]) * f[:, None] * recal.season_age_matrix(sa, H.age, H.pos)).sum(1)
        a5 = sum(H[f'a{h}'].values for h in F.H5)
        below, above = np.linalg.lstsq(np.c_[np.minimum(r5, 15), np.maximum(0, r5 - 15)], a5, rcond=None)[0]
        sa['top'] = {'knee': 15, 'below': round(float(below), 3), 'above': round(float(above), 3)}
        return sa
    return fit

ALL_SAME = True
V = {'page: shared, RBs own': orig, 'every position its own from 25': make(['25-28', '28+'], False),
     'every position its own past 28': make(['28+'], False)}
res = {}
for nm, fn in V.items():
    recal.fit_chain = fn
    res[nm] = F.evaluate(R, lambda excl: P)
recal.fit_chain = orig
base = res['page: shared, RBs own']
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
