# Nov 30, 2026 (night): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_level_persistence.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that night are in the README; the page has changed since.
"""How much of a player's level carries forward, by age (Colin: "Yes" to building it). Held out exactly as fair_test.py,
each version with its whole chain refitted (the page's chain as it stands: recal, shared fade, backs' own multipliers).
  Mi:  Marcel-style with a level-x-age term in both fits: points a game on level, age and (level - replacement) x
       (age - 27); games on availability, age, age squared, level and the same term. Every position, least squares.
  Mi2: the same term only from 27 on ((level - replacement) x max(0, age - 27)).
  g_la: the boosted model also given (level above replacement) x (age - 27) as an input.
Why: in-sample the Marcel half had RB stars (3+ points a game above replacement) 28-30 at 1.6x what they produced and
RB/WR stars past 30 at 2.3x, while older non-stars ran 0.65x and QB stars past 30 0.74x."""
import sys, os, time
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
from scipy.stats import norm
import fair_test as F, boosted
T = F.T
H = range(1, 6)
OUT = f'/tmp/nfl/ktc/agelevel_{lg}.pkl'

def basis(kind):
    def px(D, lv):
        a = D.age.values - 27
        ia = a if kind == 'lin' else np.maximum(0, a)
        return np.c_[np.ones(len(D)), D.level.values, a, (D.level.values - lv) * ia]
    def gx(D, lv):
        a = D.age.values - 27
        ia = a if kind == 'lin' else np.maximum(0, a)
        return np.c_[np.ones(len(D)), D.avail.values, a, a ** 2, D.level.values - lv, (D.level.values - lv) * ia]
    return px, gx

def mfit(pool, h, lv, px, gx):
    q = pool[pool.t <= 2025 - h]
    g = np.linalg.lstsq(gx(q, lv), q[f'gm{h}'].values, rcond=None)[0]
    r = q[q[f'pg{h}'].notna()]
    b = np.linalg.lstsq(px(r, lv), r[f'pg{h}'].values, rcond=None)[0]
    return g, b, float(np.std(r[f'pg{h}'].values - px(r, lv) @ b))

def mpred(fits, X, lv, px, gx):
    out = []
    for g, b, sd in fits:
        games = np.clip(gx(X, lv) @ g, 0, 17)
        ppg = px(X, lv) @ b
        z = (ppg - lv) / sd
        out.append(games * T.K * ((ppg - lv) * norm.cdf(z) + sd * norm.pdf(z)))
    return np.array(out).T

FEATS_LA = boosted.GFEATS + ['lvl_age']
def gfit(D):
    import lightgbm as lgb
    st = boosted.stacked(D).assign(lvl_age=lambda z: z.lvl * (z.age - 27))
    return lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **boosted.SETTINGS).fit(st[FEATS_LA], st.yy, categorical_feature=['posc'])

def gpred(mdl, X):
    X = X.assign(lvl_age=X.lvl * (X.age - 27))
    return np.column_stack([np.maximum(0, mdl.predict(X.assign(h=h)[FEATS_LA])) for h in H])

B = F.base_table()
B = B.assign(posc=B.pos.map({p: i for i, p in enumerate(F.POSL)}))
if not os.path.exists(OUT):
    t0 = time.time()
    parts = []
    for t in range(F.T0, F.T1 + 1):
        for k in range(F.NF):
            tr = B[(B.t != t) & (B.fold != k)]
            te = B[(B.t == t) & (B.fold == k) & B.test]
            if not len(te):
                continue
            cols = {}
            for nm, kind in [('Mi', 'lin'), ('Mi2', 'hinge')]:
                px, gx = basis(kind)
                M = np.zeros((len(te), 5))
                for p in F.POSL:
                    q = (te.pos == p).values
                    if q.any():
                        lv = T.LV[p]
                        M[q] = mpred([mfit(tr[tr.pos == p], h, lv, px, gx) for h in H], te[q], lv, px, gx)
                cols[nm] = M
            cols['g_la'] = gpred(gfit(tr), te)
            parts.append(pd.DataFrame(np.hstack([cols[n] for n in ['Mi', 'Mi2', 'g_la']]), index=te.index,
                                      columns=[f'{n}{h}' for n in ['Mi', 'Mi2', 'g_la'] for h in H]))
        print(f'  base season {t} ({time.time() - t0:.0f}s)', flush=True)
    pd.concat(parts).to_pickle(OUT)
L1 = pd.read_pickle(f'/tmp/nfl/ktc/fair_{lg}_l1.pkl')
R = B.loc[L1.index].join(L1).join(pd.read_pickle(f'/tmp/nfl/ktc/fair_{lg}_gbm.pkl')).join(pd.read_pickle(OUT)).reset_index(drop=True)
assert (R.t.values == F.load().t.values).all()
M = lambda m: F.method_P(R, m)
V = {'page (Mr + g_tw)': 0.5 * M('Mr') + 0.5 * M('g_tw'),
     'Mi + g_tw': 0.5 * M('Mi') + 0.5 * M('g_tw'), 'Mi2 + g_tw': 0.5 * M('Mi2') + 0.5 * M('g_tw'),
     'Mr + g_la': 0.5 * M('Mr') + 0.5 * M('g_la'), 'Mi + g_la': 0.5 * M('Mi') + 0.5 * M('g_la'), 'Mi2 + g_la': 0.5 * M('Mi2') + 0.5 * M('g_la'),
     'Mi alone': M('Mi'), 'Mr alone': M('Mr')}
res = {nm: F.evaluate(R, lambda excl, P=P: P) for nm, P in V.items()}
base = res['page (Mr + g_tw)']
print(F.fmt_line('page (Mr + g_tw)', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base if nm != 'Mi alone' else res['Mr alone'], n=500)).replace('vs page', 'vs page now' if nm != 'Mi alone' else 'vs Mr alone'), '|', nm)
lv = R.pos.map(T.LV).values
star = R.level.values > lv + 3
print('produced/projected held out after each chain, stars (3+ above replacement) / others, by age at the base season:')
for nm in ['page (Mr + g_tw)', 'Mi + g_tw', 'Mi2 + g_tw', 'Mi + g_la']:
    O = res[nm]
    s = []
    for p in F.POSL:
        cells = []
        for lo, hi in [(0, 26), (26, 28), (28, 30), (30, 45)]:
            m = (O.pos == p).values & (O.age.values > lo) & (O.age.values <= hi)
            cells.append(f'{O.a5d[m & star].sum() / max(O.r5d[m & star].sum(), 1e-9):.2f}/{O.a5d[m & ~star].sum() / max(O.r5d[m & ~star].sum(), 1e-9):.2f}')
        s.append(f'{p} ' + ' '.join(cells))
    print(f'  {nm[:16]:16s} ' + ' | '.join(s))
pd.to_pickle({'res': res, 'R': R}, f'/tmp/nfl/ktc/agelevel_res_{lg}.pkl')
