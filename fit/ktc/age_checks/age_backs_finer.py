# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_backs_finer.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""Backs' age multiplier by finer bands (the cliff around 30), held out like the page's: shared fade x a backs-only
multiplier per band, pulled toward 1 with the quarter weight; top pull-in refitted."""
import sys
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
import fair_test as F, recal
T = F.T
R = F.load()
P = 0.5 * F.method_P(R, 'Mr') + 0.5 * F.method_P(R, 'g_tw')
H = np.arange(1, 6)
W = recal.SA_SHRINK
page_fit, page_apply = F.chain_fit, F.chain_apply

def make(edges, pool_last=False):
    labs = [f'{a}-{b}' for a, b in zip(edges[:-1], edges[1:])]
    def rb_band(age):
        return pd.cut(np.asarray(age, float), edges, labels=labs)
    def G(sa, D):
        Gm = recal.season_age_matrix({**sa, 'factors_rb': None}, D.age, ['X'] * len(D))   # shared for everyone
        rb = (D.pos == 'RB').values
        if rb.any():
            mult = np.array([sa['rbm'][b] for b in rb_band(D.age.values[rb])])
            Gm[rb] = Gm[rb] * mult[:, None]
        return Gm
    def fit(tr):
        sa = recal.fit_chain(tr)
        cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
        f = recal.row_factor(cal, cell, tr)
        Gs = recal.season_age_matrix({**sa, 'factors_rb': None}, tr.age, ['X'] * len(tr))
        Pm = np.column_stack([tr[f'p{h}'].values for h in H]) * f[:, None] * Gs
        Am = np.column_stack([tr[f'a{h}'].values for h in H])
        rb = (tr.pos == 'RB').values
        bb = rb_band(tr.age.values)
        sa['rbm'] = {}
        for b in labs:
            m = rb & (bb == b)
            if pool_last and b == labs[-1]:
                m = rb & (tr.age.values >= 28)
            den, num = Pm[m].sum(), Am[m].sum()
            sa['rbm'][b] = (num + W * den) / ((1 + W) * den) if den > 0 else 1.0
        r5 = (np.column_stack([tr[f'p{h}'].values for h in H]) * f[:, None] * G(sa, tr)).sum(1)
        below, above = np.linalg.lstsq(np.c_[np.minimum(r5, 15), np.maximum(0, r5 - 15)], Am.sum(1), rcond=None)[0]
        sa['top'] = {'knee': 15, 'below': below, 'above': above}
        return sa
    def apply(tr, te, sa):
        cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
        Rm = np.column_stack([te[f'p{h}'].values for h in H]) * recal.row_factor(cal, cell, te)[:, None] * G(sa, te)
        r = Rm.sum(1); tp = sa['top']
        k = np.where(r > 0, (tp['below'] * np.minimum(r, 15) + tp['above'] * np.maximum(0, r - 15)) / np.where(r > 0, r, 1), tp['below'])
        return Rm * k[:, None]
    return fit, apply

V = {'page (backs past 28 one band)': None, 'backs 28-29.5, 29.5-31; 31+ as all 28+': ([0, 25, 28, 29.5, 31, 45], True),
     'backs 28-30, 30-31; 31+ as all 28+': ([0, 25, 28, 30, 31, 45], True)}
res = {}
for nm, e in V.items():
    F.chain_fit, F.chain_apply = (page_fit, page_apply) if e is None else make(*e)
    res[nm] = F.evaluate(R, lambda excl: P)
F.chain_fit, F.chain_apply = page_fit, page_apply
base = res['page (backs past 28 one band)']
print(F.fmt_line('page', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
for nm, O in res.items():
    rb = O.pos == 'RB'
    b = pd.cut(O.age, [0, 25, 28, 29.5, 31, 45], labels=['<25', '25-28', '28-29.5', '29.5-31', '31+'])
    print(f'  backs, produced/projected: {nm[:30]:30s}', ' '.join(f'{a} {O.a5d[rb & (b == a)].sum() / O.r5d[rb & (b == a)].sum():.2f}' for a in ['<25', '25-28', '28-29.5', '29.5-31', '31+']),
          '| backs sq err %.2f' % np.mean((O.r5d[rb] - O.a5d[rb]) ** 2))
# today's values for older backs under each (fitted on every base season)
D = R.assign(**{f'p{h}': P[:, h - 1] for h in H})
qq = D.pos.eq('QB').values
for h in H:
    D[f'p{h}'] = np.where(qq, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
raw = pd.read_csv(f'/tmp/nfl/ktc/dynasty_title{"" if lg == "sf" else "_1qb"}.csv')
now = T.B[T.B.t == 2026][['player_id', 'name', 'pos', 'age', 'pick', 'exp']].merge(raw[['player_id'] + [f'v{y}' for y in range(2027, 2032)]], on='player_id')
now = now.assign(**{f'p{h}': now[f'v{2026 + h}'] for h in H})
names = ['Christian McCaffrey', 'Saquon Barkley', 'Josh Jacobs', 'Derrick Henry', 'Alvin Kamara', 'Aaron Jones', 'James Cook', 'Jonathan Taylor', 'Kenneth Walker III', "De'Von Achane", 'Bijan Robinson']
outs = {}
for nm, e in V.items():
    fit, apply = (page_fit, page_apply) if e is None else make(*e)
    outs[nm] = apply(D, now, fit(D)) @ F.DISC
ks = list(V)
now['page'], now['b4'], now['b5'] = outs[ks[0]], outs[ks[1]], outs[ks[2]]
Z = now[now.name.isin(names)].sort_values('age')
print('today (page / 29.5-31 own / 30-31 own):', '; '.join(f'{r.name} {r.age + 0.25:.1f}: {r.page:.1f} / {r.b4:.1f} / {r.b5:.1f}' for r in Z.itertuples()))
