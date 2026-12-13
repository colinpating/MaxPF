"""Stage 2 of fit/next_fair.py: the ideas fitted on the other seasons' held-out predictions (a season's settings never see it),
then everything scored against the current model (squared error, 90% ranges over resampled players, seasons better).

usage: python3 -I fit/next_fair_stage2.py <out_dir> [full|w12|w0|w3|w6|w9|w15]      (after next_fair.py run)
"""
import os
import numpy as np, pandas as pd, sys
OUT = sys.argv[1]
t = sys.argv[2] if len(sys.argv) > 2 else 'full'
P = pd.read_parquet(f'{OUT}/preds_{t}.parquet')
POS = ['QB', 'RB', 'WR', 'TE']
SEAS = sorted(P.season.unique())
def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
ppg_rows = lambda D: D.roster & (D.gy >= 4)
P['flat'] = np.where(P.g1 + 0.5 * P.g2 + 0.25 * P.g3 > 0, (P.p1 * P.g1 + 0.5 * P.p2 * P.g2 + 0.25 * P.p3 * P.g3) / np.maximum(P.g1 + 0.5 * P.g2 + 0.25 * P.g3, 1e-9), 0.0)

def by_season(fit, apply, base):
    """For each season, fit on the other seasons' rows (fit(D_other) -> params), apply to this season's rows."""
    out = pd.Series(np.nan, index=P.index)
    for S in SEAS:
        o, s = P.season != S, P.season == S
        prm = fit(P[o])
        out[s] = apply(P[s], prm)
    return out

# blends of the current model and the boosted model: one weight for all, or one per position, chosen on the other seasons
PER_GAME = os.environ.get('NEXT_PER_GAME', '1') != '0'      # as next_fair.py: blend weights per game played (Dec 13, 2026)


def fit_w(D, a='inc', b='gbm', per_pos=False):
    D = D[D.roster & (D.gy >= 1) & D.y.notna()] if PER_GAME else D[ppg_rows(D)]
    grid = np.linspace(0, 1, 21)
    def best(E):
        g = np.minimum(E.gy, 17.0) if PER_GAME else 1.0
        return grid[np.argmin([(g * (E.y - ((1 - w) * E[a] + w * E[b])) ** 2).sum() for w in grid])]
    return {p: best(D[D.position == p]) for p in POS} if per_pos else best(D)
def app_w(D, w, a='inc', b='gbm'):
    ww = D.position.map(w).values if isinstance(w, dict) else w
    return (1 - ww) * D[a] + ww * D[b]
P['mix'] = by_season(lambda D: fit_w(D), lambda D, w: app_w(D, w), 'inc')
P['mix_pos'] = by_season(lambda D: fit_w(D, per_pos=True), lambda D, w: app_w(D, w), 'inc')
P['mix_td'] = by_season(lambda D: fit_w(D, 'td'), lambda D, w: app_w(D, w, 'td'), 'td')

# multiplicative corrections on a base column: factors by group, actual over projected, pulled toward 1 by n / (n + 20)
def fit_f(D, base, key):
    D = D[ppg_rows(D)]
    out = {}
    for k, g in D.groupby(key(D)):
        f = g.y.sum() / g[base].sum()
        out[k] = 1 + (f - 1) * len(g) / (len(g) + 20)
    return out
def app_f(D, f, base, key):
    k = key(D)
    return D[base] * np.array([f.get(x, 1.0) for x in k])
young = lambda D: np.where(D.yrs.isin([1, 2]), np.where(D['round'] <= 1, 'r1', np.where(D['round'] <= 3, 'r23', 'r4+')), 'vet')
young_pos = lambda D: np.where(D.yrs.isin([1, 2]), D.position + np.where(D['round'] <= 1, 'r1', np.where(D['round'] <= 3, 'r23', 'r4+')), 'vet')
rbage = lambda D: np.where(D.position == 'RB', pd.cut(D.age.fillna(25), [0, 28, 29.5, 31, 99], labels=['<28', '28-29.5', '29.5-31', '31+']).astype(str), 'other')
recal = lambda D: D.position + pd.cut(D.age.fillna(26), [0, 24, 27, 30, 99], labels=['<24', '24-27', '27-30', '30+']).astype(str)
for name, base, key in (('young', 'inc', young), ('young_pos', 'inc', young_pos), ('rbage', 'inc', rbage), ('recal', 'inc', recal),
                        ('mix_young', 'mix', young), ('mix_recal', 'mix', recal), ('mix_rbage', 'mix', rbage)):
    P[name] = by_season(lambda D, b=base, k=key: fit_f(D, b, k), lambda D, f, b=base, k=key: app_f(D, f, b, k), base)

# the top pulled in: above a knee (a share of M), a fitted slope, by position
def fit_top(D, base):
    D = D[ppg_rows(D)]
    out = {}
    for p in POS:
        E = D[D.position == p]
        best = (np.inf, None)
        for k in (1.0, 1.2, 1.4, 1.6):
            x = E[base] / E.M
            over = np.maximum(x - k, 0) * E.M
            under = E[base] - over
            # y ~ under + s * over (least squares for s)
            r = E.y - under
            s = (r * over).sum() / max((over * over).sum(), 1e-9)
            s = float(np.clip(s, 0.2, 1.5))
            err = ((r - s * over) ** 2).sum()
            if err < best[0]:
                best = (err, (k, s))
        out[p] = best[1]
    return out
def app_top(D, prm, base):
    res = D[base].copy()
    for p, (k, s) in prm.items():
        m = D.position == p
        over = np.maximum(D.loc[m, base] / D.loc[m, 'M'] - k, 0) * D.loc[m, 'M']
        res[m] = D.loc[m, base] - over + s * over
    return res
P['top'] = by_season(lambda D: fit_top(D, 'inc'), lambda D, prm: app_top(D, prm, 'inc'), 'inc')
P['mix_top'] = by_season(lambda D: fit_top(D, 'mix'), lambda D, prm: app_top(D, prm, 'mix'), 'mix')

# QBs: part recent seasons held flat (no pull toward average, no aging), the weight chosen on the other seasons
def fit_qb(D, base):
    D = D[ppg_rows(D) & (D.position == 'QB')]
    grid = np.linspace(0, 0.6, 13)
    return grid[np.argmin([((D.y - ((1 - w) * D[base] + w * D.flat)) ** 2).sum() for w in grid])]
def app_qb(D, w, base):
    r = D[base].copy(); m = D.position == 'QB'
    r[m] = (1 - w) * D.loc[m, base] + w * D.loc[m, 'flat']
    return r
P['qbflat'] = by_season(lambda D: fit_qb(D, 'inc'), lambda D, w: app_qb(D, w, 'inc'), 'inc')
P['mix_qbflat'] = by_season(lambda D: fit_qb(D, 'mix'), lambda D, w: app_qb(D, w, 'mix'), 'mix')

# games: mixes of the challengers, the weight chosen on the other seasons
def fit_gw(D, a, b):
    D = D[D.roster]; grid = np.linspace(0, 1, 21)
    return grid[np.argmin([((D.gy - ((1 - w) * D[a] + w * D[b])) ** 2).sum() for w in grid])]
P['g_mix'] = by_season(lambda D: fit_gw(D, 'g_dur', 'g_gbm'), lambda D, w: (1 - w) * D.g_dur + w * D.g_gbm, 'g_dur')
# backs near 30, on games
def fit_rbg(D, base):
    D = D[D.roster]; out = {}
    for k, g in D.groupby(rbage(D)):
        f = g.gy.sum() / g[base].sum(); out[k] = 1 + (f - 1) * len(g) / (len(g) + 20)
    return out
P['g_rbage'] = by_season(lambda D: fit_rbg(D, 'g_inc'), lambda D, f: D.g_inc * np.array([f.get(x, 1.0) for x in rbage(D)]), 'g_inc')
P['g_mix_rbage'] = by_season(lambda D: fit_rbg(D, 'g_mix'), lambda D, f: D.g_mix * np.array([f.get(x, 1.0) for x in rbage(D)]), 'g_mix')
P.to_parquet(f'{OUT}/stage2_{t}.parquet')

# ---------------------------------------------------------------- scores
def boot_ids(D, n=400, seed=1):
    ids = D.player_id.unique(); rng = np.random.default_rng(seed)
    return ids, [rng.choice(ids, len(ids)) for _ in range(n)]
def comp(D, col, base, target):
    e0, e1 = (D[target] - D[base]) ** 2, (D[target] - D[col]) ** 2
    g = pd.DataFrame({'p': D.player_id, 'd': e1 - e0}).groupby('p').d.sum()
    _, bs = boot_ids(D)
    tot = e0.sum()
    v = [g.reindex(b).sum() / tot * 100 for b in bs]
    seas = pd.DataFrame({'s': D.season, 'd': e1 - e0}).groupby('s').d.sum()
    return 100 * (e1.sum() - e0.sum()) / tot, np.percentile(v, 5), np.percentile(v, 95), int((seas < 0).sum()), len(seas)
A = P[ppg_rows(P)]; B = P[P.design & (P.gy >= 4)]; C = P[P.roster]
print(t, '| points a game (roster rows, 4+ games): squared error vs the current model, 90% range over players, seasons better')
for c in ['td', 'gbm', 'mix', 'mix_pos', 'mix_td', 'young', 'young_pos', 'rbage', 'recal', 'top', 'qbflat', 'mix_young', 'mix_recal', 'mix_rbage', 'mix_top', 'mix_qbflat'] + (['inc_full'] if A.inc_full.notna().all() else []):
    a = comp(A, c, 'inc', 'y'); b = comp(B, c, 'inc', 'y')
    print(f'  {c:11s} R2 {r2(A.y, A[c]):.3f} (inc {r2(A.y, A.inc):.3f})  {a[0]:+.2f}% ({a[1]:+.2f}, {a[2]:+.2f}) better in {a[3]}/{a[4]} | design rows {b[0]:+.2f}% ({b[1]:+.2f}, {b[2]:+.2f})',
          '  ' + ' '.join(f'{p} {r2(A[A.position == p].y, A[A.position == p][c]):.3f}' for p in POS))
print('games (roster rows, incl. no games): squared error vs the current structure')
for c in ['g_dur', 'g_gbm', 'g_mix', 'g_rbage', 'g_mix_rbage']:
    a = comp(C, c, 'g_inc', 'gy')
    print(f'  {c:11s} MSE {((C.gy - C[c]) ** 2).mean():.2f} (inc {((C.gy - C.g_inc) ** 2).mean():.2f})  {a[0]:+.2f}% ({a[1]:+.2f}, {a[2]:+.2f}) better in {a[3]}/{a[4]}')
print('season points (roster rows): points a game x games, against what they scored')
C = C.assign(pts_inc=C.inc * C.g_inc)
for pp, gg in (('mix', 'g_inc'), ('inc', 'g_mix'), ('mix', 'g_mix'), ('mix_young', 'g_mix'), ('mix', 'g_dur'), ('mix_young', 'g_mix_rbage')):
    C[f'pts_{pp}_{gg}'] = C[pp] * C[gg]
    a = comp(C, f'pts_{pp}_{gg}', 'pts_inc', 'pts_y')
    print(f'  {pp:9s} x {gg:12s} {a[0]:+.2f}% ({a[1]:+.2f}, {a[2]:+.2f}) better in {a[3]}/{a[4]};  R2 {r2(C.pts_y, C[f"pts_{pp}_{gg}"]):.3f} (current {r2(C.pts_y, C.pts_inc):.3f})')
