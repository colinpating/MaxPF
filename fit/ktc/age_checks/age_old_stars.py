# Nov 30, 2026 (night): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_old_stars.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that night are in the README; the page has changed since.
"""Old stars in the calibration: after the page's chain, a multiplier for stars past 28 (level 3+ points a game above
replacement at the base season), fitted like the other multipliers (actual over projected, pulled toward 1 with the
quarter weight) on the other base seasons; by position, or one for everyone; top pull-in refitted."""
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

def make(by_pos, edges=(28,)):
    def keyf(D):
        star = D.level.values > D.pos.map(T.LV).values + 3
        old = D.age.values > edges[0]
        return np.where(star & old, (D.pos.values if by_pos else np.array(['all'] * len(D))), '')
    def fit(tr):
        sa = recal.fit_chain(tr)
        cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
        f = recal.row_factor(cal, cell, tr)
        Pm = np.column_stack([tr[f'p{h}'].values for h in H]) * f[:, None] * recal.season_age_matrix(sa, tr.age, tr.pos)
        Am = np.column_stack([tr[f'a{h}'].values for h in H])
        k = keyf(tr)
        sa['star'] = {}
        for key in set(k) - {''}:
            m = k == key
            den, num = Pm[m].sum(), Am[m].sum()
            sa['star'][key] = (num + W * den) / ((1 + W) * den) if den > 0 else 1.0
        mult = np.array([sa['star'].get(x, 1.0) for x in k])
        r5 = (Pm * mult[:, None]).sum(1)
        below, above = np.linalg.lstsq(np.c_[np.minimum(r5, 15), np.maximum(0, r5 - 15)], Am.sum(1), rcond=None)[0]
        sa['top'] = {'knee': 15, 'below': below, 'above': above}
        return sa
    def apply(tr, te, sa):
        cal, cell = recal.factors(tr.assign(pred3=tr.p1 + tr.p2 + tr.p3, act3=tr.a1 + tr.a2 + tr.a3))
        Rm = np.column_stack([te[f'p{h}'].values for h in H]) * recal.row_factor(cal, cell, te)[:, None] * recal.season_age_matrix(sa, te.age, te.pos)
        Rm = Rm * np.array([sa['star'].get(x, 1.0) for x in keyf(te)])[:, None]
        r = Rm.sum(1); tp = sa['top']
        kk = np.where(r > 0, (tp['below'] * np.minimum(r, 15) + tp['above'] * np.maximum(0, r - 15)) / np.where(r > 0, r, 1), tp['below'])
        return Rm * kk[:, None]
    return fit, apply

V = {'page': None, 'old stars by position': True, 'old stars, one for all': False}
res, fitted = {}, {}
for nm, bp in V.items():
    F.chain_fit, F.chain_apply = (page_fit, page_apply) if bp is None else make(bp)
    res[nm] = F.evaluate(R, lambda excl: P)
F.chain_fit, F.chain_apply = page_fit, page_apply
base = res['page']
print(F.fmt_line('page', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
star = R.level.values > R.pos.map(T.LV).values + 3
for nm, O in res.items():
    m = star & (O.age.values > 28)
    print(f'  {nm[:24]:24s} stars past 28: produced/projected {O.a5d[m].sum() / O.r5d[m].sum():.2f} (n {m.sum()}), sq err {np.mean((O.r5d[m] - O.a5d[m]) ** 2):.1f}; '
          + ' '.join(f'{p} {O.a5d[m & (O.pos == p).values].sum() / O.r5d[m & (O.pos == p).values].sum():.2f}' for p in F.POSL))
D = R.assign(**{f'p{h}': P[:, h - 1] for h in H})
qq = D.pos.eq('QB').values
for h in H:
    D[f'p{h}'] = np.where(qq, T.QB_MIX * D[f'p{h}'] + (1 - T.QB_MIX) * D[f'F{h}'], D[f'p{h}'])
raw = pd.read_csv(f'/tmp/nfl/ktc/dynasty_title{"" if lg == "sf" else "_1qb"}.csv')
now = T.B[T.B.t == 2026][['player_id', 'name', 'pos', 'age', 'pick', 'exp', 'level']].merge(raw[['player_id'] + [f'v{y}' for y in range(2027, 2032)]], on='player_id')
now = now.assign(**{f'p{h}': now[f'v{2026 + h}'] for h in H})
vals = {}
for nm, bp in V.items():
    fit, apply = (page_fit, page_apply) if bp is None else make(bp)
    sa = fit(D)
    if bp is not None:
        print(f'  {nm}: multipliers fitted on every base season', {k: round(v, 2) for k, v in sa['star'].items()})
    vals[nm] = apply(D, now, sa) @ F.DISC
now['page'], now['bypos'], now['one'] = vals['page'], vals['old stars by position'], vals['old stars, one for all']
now['star'] = (now.level > now.pos.map(T.LV) + 3) & (now.age > 28)
Z = now[now.star & (now.page >= 3)].sort_values('page', ascending=False)
print('  today, stars past 28 (page / by position / one for all):', '; '.join(f'{r.name} {r.page:.1f}/{r.bypos:.1f}/{r.one:.1f}' for r in Z.head(14).itertuples()))
