# Nov 30, 2026 (evening): one of the age checks in fit/ktc/README.md, "Fair tests" > Age. Run: python3 age_bend_projection.py [sf|1qb]
# (needs fair_test.py's caches in /tmp/nfl/ktc). Results as of that evening are in the README; the page has changed since.
"""Let the projection's age fits bend (Colin: "Yes" to building the RB fix inside the projection; one rule for every
position). Held out exactly as fair_test.py (base seasons 2014-2020, players in ten groups, each version with its own
chain refitted).
  Ms: Marcel-style with age as a broken line (slopes change at 25, 28 and 31) in both points a game and games, instead
      of a straight line in points a game and a parabola in games; every position, fitted by least squares as before.
  g_ah: the boosted model also told the age he'll be in each season ahead (age + h), not just his age now.
Held out, both halves had backs past 28 far too high in raw form (Marcel 2x at 28-29.5 and 4x at 29.5-31 of what they
produced, boosted 1.4x and 3x), and backs still going at 31+ too low (0.6x, 0.5x)."""
import sys, os, time
lg = sys.argv[1]
sys.argv = ['x', lg, 'none']
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import numpy as np, pandas as pd
from scipy.stats import norm
import fair_test as F, boosted
T = F.T
H = range(1, 6)
OUT = f'/tmp/nfl/ktc/agebend_{lg}.pkl'
KN = [25, 28, 31]

def agebasis(D):
    age = D.age.values.astype(float)
    return np.column_stack([age - 27] + [np.maximum(0, age - k) for k in KN])

def px(D):
    return np.c_[np.ones(len(D)), D.level.values, agebasis(D)]

def gx(D, lv):
    return np.c_[np.ones(len(D)), D.avail.values, agebasis(D), D.level.values - lv]

def mfit(pool, h, lv):
    q = pool[pool.t <= 2025 - h]
    g = np.linalg.lstsq(gx(q, lv), q[f'gm{h}'].values, rcond=None)[0]
    r = q[q[f'pg{h}'].notna()]
    b = np.linalg.lstsq(px(r), r[f'pg{h}'].values, rcond=None)[0]
    return g, b, float(np.std(r[f'pg{h}'].values - px(r) @ b))

def mpred(fits, X, lv):
    out = []
    for g, b, sd in fits:
        games = np.clip(gx(X, lv) @ g, 0, 17)
        ppg = px(X) @ b
        z = (ppg - lv) / sd
        out.append(games * T.K * ((ppg - lv) * norm.cdf(z) + sd * norm.pdf(z)))
    return np.array(out).T

FEATS_AH = boosted.GFEATS + ['age_h']
def gfit(D):
    import lightgbm as lgb
    st = boosted.stacked(D)
    st = st.assign(age_h=st.age + st.h)
    return lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **boosted.SETTINGS).fit(st[FEATS_AH], st.yy, categorical_feature=['posc'])

def gpred(mdl, X):
    return np.column_stack([np.maximum(0, mdl.predict(X.assign(h=h, age_h=X.age + h)[FEATS_AH])) for h in H])

B = F.base_table()
B = B.assign(posc=B.pos.map({p: i for i, p in enumerate(F.POSL)}))
if not os.path.exists(OUT):
    t0 = time.time()
    rows = []
    for t in range(F.T0, F.T1 + 1):
        for k in range(F.NF):
            tr = B[(B.t != t) & (B.fold != k)]
            te = B[(B.t == t) & (B.fold == k) & B.test]
            if not len(te):
                continue
            G = gpred(gfit(tr), te)
            Ms = np.zeros((len(te), 5))
            for p in F.POSL:
                q = (te.pos == p).values
                if q.any():
                    Ms[q] = mpred([mfit(tr[tr.pos == p], h, T.LV[p]) for h in H], te[q], T.LV[p])
            rows.append(pd.DataFrame(np.c_[Ms, G], index=te.index, columns=[f'Ms{h}' for h in H] + [f'g_ah{h}' for h in H]))
        print(f'  base season {t} ({time.time() - t0:.0f}s)', flush=True)
    pd.concat(rows).to_pickle(OUT)
X = pd.read_pickle(OUT)
L1 = pd.read_pickle(f'/tmp/nfl/ktc/fair_{lg}_l1.pkl')
R0 = B.loc[L1.index].join(L1).join(pd.read_pickle(f'/tmp/nfl/ktc/fair_{lg}_gbm.pkl')).join(X)
R = R0.reset_index(drop=True)
assert (R.t.values == F.load().t.values).all()
M = lambda m: F.method_P(R, m)
V = {'page (Mr + g_tw)': 0.5 * M('Mr') + 0.5 * M('g_tw'), 'Ms + g_tw': 0.5 * M('Ms') + 0.5 * M('g_tw'),
     'Mr + g_ah': 0.5 * M('Mr') + 0.5 * M('g_ah'), 'Ms + g_ah': 0.5 * M('Ms') + 0.5 * M('g_ah'),
     'Ms alone': M('Ms'), 'Mr alone': M('Mr')}
res = {nm: F.evaluate(R, lambda excl, P=P: P) for nm, P in V.items()}
base = res['page (Mr + g_tw)']
print(F.fmt_line('page (Mr + g_tw)', F.measures(base)))
for nm, O in res.items():
    if O is base:
        continue
    print(F.fmt_line(nm[:22], F.measures(O), F.boot(O, base, n=500)).replace('vs page', 'vs page now'), '|', nm)
print('produced/projected by age at the base season, held out (after each version\'s chain):')
for nm, O in res.items():
    b = pd.cut(O.age, [0, 25, 28, 29.5, 31, 45], labels=['<25', '25-28', '28-29.5', '29.5-31', '31+'])
    s = ' | '.join(f'{p} ' + ' '.join(f'{O.a5d[(O.pos == p) & (b == a)].sum() / max(O.r5d[(O.pos == p) & (b == a)].sum(), 1e-9):.2f}' for a in ['<25', '25-28', '28-29.5', '29.5-31', '31+']) for p in F.POSL)
    print(f'  {nm[:18]:18s} {s}')
pd.to_pickle(res, f'/tmp/nfl/ktc/agebend_res_{lg}.pkl')
