"""Fit the player model on past NFL seasons and write maxpf/params.json. Every number it prints is from seasons held
out one at a time unless it says otherwise.

usage: python3 -I fit/fit_params.py <nflverse_data_dir> <out_json>

Pieces (all scale-free, so they carry over to any league's scoring):
  preseason   level = base * age factor (see levels.py), by position
  rookie      a rookie's level as a share of the position's pool average, by NFL draft slot
  uncertainty how far a player's true level can sit from the projection, as a share of it, by tier
  inseason    this season's games (recent ones weighted up, partly usage-based expected points) blended with the
              preseason level, which counts as K games; how fast the uncertainty narrows
  noise       how single games scatter around a player's level (quantiles of points / level), by position and tier
  availability the chance of missing the next game after playing, of staying out after missing, and of playing
               given the injury report
"""
import json, sys, os
import numpy as np
import pandas as pd
from scipy.optimize import least_squares, minimize, brentq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
from maxpf.model import miss_nodes                  # pure: reads no fitted file
from history import (weekly, seasons, pool_means, team_games, injuries, roster_status, roster_teams, status_at, POS,
                     POOL_N, MIN_G)
import levels as L

DATA, OUT = sys.argv[1], sys.argv[2]
FIRST, LAST = 2012, 2025            # inputs from 2012; targets 2015-2025
REG_WEEKS = 14                      # fantasy regular season
NQ = 201
TIERS = [0.8, 1.2]                  # level / pool average: below 0.8, 0.8-1.2, above 1.2

d = weekly(DATA, FIRST, LAST)
s = seasons(d)
pm = pool_means(s)
P = {}


def r2(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


# ---------------------------------------------------------------- preseason level
X = pd.concat([L.design(s, pm, S) for S in range(2015, LAST + 1)], ignore_index=True)
X = X[X.position.isin(POS)].reset_index(drop=True)
X['pred'], X['pred_pp'] = np.nan, np.nan
pre = {}
THETA = {}
rows = []
for pos in POS:
    Xp = X[X.position == pos]
    use_age = True
    for S in sorted(Xp.season.unique()):
        te = Xp.index[Xp.season == S]
        th = L.fit(Xp[Xp.season != S], pos, use_age)
        X.loc[te, 'pred'] = L.predict(X.loc[te], th, pos, use_age)
        th = L.fit(Xp[Xp.season != S], pos, use_age, per_game=False)          # the version used until Dec 13, 2026
        X.loc[te, 'pred_pp'] = L.predict(X.loc[te], th, pos, use_age)
    th = L.fit(Xp, pos, use_age)
    THETA[pos] = th
    dd, K0, m, table = L.describe(th, pos)
    pre[pos] = {'d': round(float(dd), 4), 'K0': round(float(K0), 3), 'm': round(float(m), 4),
                'age_center': L.AGE_C, 'age_knots': L.KNOTS[pos], 'age_coef': [round(float(c), 5) for c in th[3:]],
                'age_factor_vs_26': table}
# Tested, not used: a second-year factor (players entering year 2 beat the projection on average for QB, WR, TE).
# Fitted on the other seasons and shrunk toward 1 by sample size (n / (n + 20)); printed for the record.
rk_season = s.drop_duplicates('player_id').set_index('player_id').rookie
X['yrs'] = X.season - X.player_id.map(rk_season)
X['pred0'] = X.pred
E2 = X[X.y.notna() & (X.gy >= MIN_G)]
y2 = {}
for pos in POS:
    for S in sorted(X.season.unique()):
        tr = E2[(E2.position == pos) & (E2.yrs == 1) & (E2.season != S)]
        f = tr.y.sum() / tr.pred0.sum() if len(tr) else 1.0
        f = 1 + (f - 1) * len(tr) / (len(tr) + 20)
        mk = (X.position == pos) & (X.yrs == 1) & (X.season == S)
        X.loc[mk, 'pred'] = X.loc[mk, 'pred0'] * f
    tr = E2[(E2.position == pos) & (E2.yrs == 1)]
    f = tr.y.sum() / tr.pred0.sum()
    y2[pos] = round(float(1 + (f - 1) * len(tr) / (len(tr) + 20)), 4)
    # tested Nov 27 2026: held-out R2 flat or slightly worse at every position, so not stored (not used)
E2 = X[X.y.notna() & (X.gy >= MIN_G)]
print('Second-year factor (held-out seasons): ' + ', '.join(
    f"{pos} {y2[pos]:.3f} (year-2 R2 {r2(E2[(E2.position == pos) & (E2.yrs == 1)].y, E2[(E2.position == pos) & (E2.yrs == 1)].pred0):.2f}"
    f" -> {r2(E2[(E2.position == pos) & (E2.yrs == 1)].y, E2[(E2.position == pos) & (E2.yrs == 1)].pred):.2f}; all R2 "
    f"{r2(E2[E2.position == pos].y, E2[E2.position == pos].pred0):.3f} -> {r2(E2[E2.position == pos].y, E2[E2.position == pos].pred):.3f})" for pos in POS))
rows = []
for pos in POS:
    E = X[(X.position == pos) & X.y.notna() & (X.gy >= MIN_G)]
    last = np.where(E.g1 >= MIN_G, E.p1, E.p2)
    rows.append({'pos': pos, 'n': len(E), 'R2 last season': round(r2(E.y, last), 3), 'R2 model': round(r2(E.y, E.pred0), 3),
                 'typical miss': round(float(np.sqrt(((E.y - E.pred0) ** 2).mean())), 2), 'd': pre[pos]['d'], 'K0': round(pre[pos]['K0'], 1),
                 'm': round(pre[pos]['m'], 2)})
X['pred'] = X.pred0                                     # the model as used: no second-year factor
print('Preseason level, held-out seasons 2015-2025 (players with 4+ games in the target season)')
print(pd.DataFrame(rows).to_string(index=False))
P['preseason'] = pre

# Fitted per game played (since Dec 13, 2026) against per player-season (before): the simulator multiplies a level by
# the games a player plays, so what has to come out right is points in the games played. Players a deep dynasty league
# would roster (top 48 QB / 108 RB / 120 WR / 48 TE by the preseason level), fantasy weeks 1-14, held-out seasons.
G14 = d[d.week <= REG_WEEKS].groupby(['player_id', 'season']).agg(g14=('pts', 'size'), t14=('pts', 'sum')).reset_index()
R14 = X[X.pred.notna()].merge(G14, on=['player_id', 'season'], how='left').fillna({'g14': 0, 't14': 0.0})
R14 = R14[R14.groupby(['season', 'position']).pred_pp.rank(ascending=False, method='first')
          <= R14.position.map({'QB': 48, 'RB': 108, 'WR': 120, 'TE': 48})]


def per_game_check(x, c):
    m4 = x.g14 >= MIN_G
    return {'points a game played / level': x.t14.sum() / (x.g14 * x[c]).sum(),
            'squared miss a game played': ((x.t14 / np.maximum(x.g14, 1) - x[c]) ** 2 * x.g14).sum() / x.g14.sum(),
            'R2 per player (4+ games)': r2(x.t14[m4] / x.g14[m4], x[c][m4])}


print('\nPreseason level per game played (used) against per player-season (until Dec 13, 2026): rosterable players, weeks '
      '1-14, held-out seasons')
tab = {(pos, lab): per_game_check(R14[R14.position == pos], c) for pos in POS for lab, c in (('per player', 'pred_pp'), ('per game', 'pred'))}
print(pd.DataFrame(tab).T.round(3).to_string())
per = R14.groupby('season').apply(lambda x: per_game_check(x, 'pred')['squared miss a game played']
                                  - per_game_check(x, 'pred_pp')['squared miss a game played'], include_groups=False)
print(f'  squared miss a game played, per game - per player: {per.mean():+.3f} +- {2 * per.std() / np.sqrt(len(per)):.3f} '
      f'(2 se over seasons), better in {(per < 0).sum()} of {len(per)} seasons; points a game played / level by season '
      f'(per player -> per game): ' + ', '.join(f'{S} {per_game_check(x, "pred_pp")["points a game played / level"]:.2f}->'
                                                 f'{per_game_check(x, "pred")["points a game played / level"]:.2f}'
                                                 for S, x in R14.groupby('season')))

# ---------------------------------------------------------------- weekly scatter around a player's level
# Tables of points / level for one game, which the simulator reads as 201 quantiles joined by straight lines. Since
# Dec 13 2026 (the league replay's split of the miss, fit/replay/README.md), three fixes to the plain quantiles:
#  - End steps. The top step ran up to the single biggest game on record, so deep-bench tables drew 2-6% above their
#    mean. Each end step now averages what that end's share of the games averages; the mean as drawn is 1.
#  - The leave-one-out average a game is divided by is itself noisy, which widens the table (the sqrt((n-1)/n) shrink
#    takes care of the spread, not of the long top tail the division adds). Each table is the one that, put through the
#    same construction on seasons of the same lengths and averages, gives back the observed table.
#  - By level, not three tiers. A deep-bench receiver at 0.15 of the position average scatters about twice as much as
#    one at 0.7 (sd 1.6 vs 0.8), and tier 0 pooled them, weighted to the former; the replay's rosters ran about 20 points
#    a team-season above their real MaxPF on that alone. The simulator reads the table at each player's level / average,
#    between the bins' tables ('scatter'); the tier tables ('noise', 'weekly_cv') stay for K/DEF-free fallbacks and for
#    the game-noise share in the uncertainty fits below.
w = d.merge(s[['player_id', 'season', 'g']], on=['player_id', 'season'])
w = w[w.g >= 8].copy()
grp = w.groupby(['player_id', 'season'])
tot, n = grp.pts.transform('sum'), grp.pts.transform('size')
w['loo'] = (tot - w.pts) / (n - 1)                                   # level from his other games that season
w['lvl'] = tot / n
ps = w.groupby(['player_id', 'season', 'position'], as_index=False).agg(L=('pts', 'mean'), n=('pts', 'size'))
ps['M'] = [pm.get((a, b), np.nan) for a, b in zip(ps.season, ps.position)]
ps['r'] = ps.L / ps.M
ps['tier'] = np.digitize(ps.r, TIERS)
w = w[w.loo > 0.5]
w['M'] = [pm.get((a, b), np.nan) for a, b in zip(w.season, w.position)]
w['tier'] = np.digitize(w.lvl / w.M, TIERS)
shrink = np.sqrt((n.loc[w.index] - 1) / n.loc[w.index])             # the other games' mean is itself noisy
w['eps'] = np.maximum(1 + (w.pts / w.loo - 1) * shrink, 0)
qs = np.linspace(0, 1, NQ)
SCATTER_EDGES = {'QB': [0.6, 0.8, 1.0, 1.2], 'RB': [0.3, 0.45, 0.6, 0.75, 0.9, 1.1, 1.35],
                 'WR': [0.3, 0.45, 0.6, 0.75, 0.9, 1.1, 1.35], 'TE': [0.3, 0.45, 0.6, 0.75, 0.9, 1.1, 1.35]}


def trap(q):
    """The mean of a table as the simulator draws it (straight lines between the quantiles)."""
    return float((q[0] / 2 + q[1:-1].sum() + q[-1] / 2) / (len(q) - 1))


def scatter_table(e):
    """Quantiles of points / level from a sample: end steps averaging what the sample's ends average, mean 1 as drawn."""
    e = np.sort(np.asarray(e, float))
    m = e.mean()
    q = np.quantile(e, qs) / m
    k = max(int(round(len(e) / (NQ - 1))), 1)                        # games in one end step
    q[-1] = max(2 * e[-k:].mean() / m - q[-2], q[-2])
    q[0] = max(min(2 * e[:k].mean() / m - q[1], q[1]), 0.0)
    return q / trap(q)


def draw_table(q, u):
    u = u * (len(q) - 1)
    lo = np.floor(u).astype(int)
    return q[lo] + (u - lo) * (q[np.minimum(lo + 1, len(q) - 1)] - q[lo])


def sd_of(q):
    return float(draw_table(q, (np.arange(100000) + 0.5) / 100000).std())


def rebuilt(T, L, n, rng, reps=6):
    """The table this construction gives from seasons drawn with true table T (L, n: each player-season's average and
    games): leave-one-out ratio, shrink, the loo > 0.5 cut."""
    mx = n.max()
    mask = np.arange(mx)[None, :] < n[:, None]
    out = []
    for _ in range(reps):
        pts = L[:, None] * draw_table(T, rng.random((len(n), mx))) * mask
        loo = (pts.sum(1, keepdims=True) - pts) / (n[:, None] - 1)
        ok = mask & (loo > 0.5)
        e = np.maximum(1 + (pts / np.where(ok, loo, 1.0) - 1) * np.sqrt((n[:, None] - 1) / n[:, None]), 0)[ok]
        out.append(scatter_table(e))
    return np.mean(out, 0)


def deconvolved(e, g, rng):
    """The table the construction turns into the observed one: 8 rounds of correcting each quantile by observed /
    rebuilt. The observed table if that doesn't settle (rebuilt sd more than 5% off; a handful of player-seasons)."""
    Qo = scatter_table(e)
    L, n = g.L.values.astype(float), g.n.values.astype(int)
    T = Qo.copy()
    for _ in range(8):
        R = rebuilt(T, L, n, rng)
        T = np.where(R > 0.05, T * np.clip(Qo / np.maximum(R, 1e-9), 0.5, 2.0), T + (Qo - R))
        T = np.maximum.accumulate(np.maximum(T, 0.0))
        T = T / trap(T)
    ok = abs(sd_of(rebuilt(T, L, n, rng)) / sd_of(Qo) - 1) <= 0.05
    return (T if ok else Qo), Qo, ok


rng_sc = np.random.default_rng(13)
noise, cv, scat = {}, {}, {}
print('\nWeekly scatter (points / level), sd as the simulator draws it: plain quantiles -> end steps fixed -> '
      'leave-one-out noise out; by tier, then by level / position average (r)')
for pos in POS:
    noise[pos] = {'tiers': TIERS, 'q': []}
    cv[pos] = []
    x, g_ = w[w.position == pos], ps[ps.position == pos]
    line = []
    for t in range(len(TIERS) + 1):
        e = x[x.tier == t].eps.values
        T, Qo, ok = deconvolved(e, g_[g_.tier == t], rng_sc)
        noise[pos]['q'].append([round(float(v), 4) for v in T])
        cv[pos].append(round(sd_of(T), 4))
        plain = np.quantile(e, qs) / e.mean()
        line.append(f'tier {t}: n={len(e)} sd {sd_of(plain):.2f} -> {sd_of(Qo):.2f} -> {sd_of(T):.2f}{"" if ok else " (kept)"}')
    print(' ', pos, ' | '.join(line))
    edges = SCATTER_EDGES[pos]
    scat[pos] = {'edges': edges, 'r': [], 'q': []}
    wb, pb = np.digitize(x.lvl / x.M, edges), np.digitize(g_.r, edges)
    line = []
    for b in range(len(edges) + 1):
        e, gb = x.eps.values[wb == b], g_[pb == b]
        T, Qo, ok = deconvolved(e, gb, rng_sc)
        rc = float(np.average(gb.r, weights=gb.n))                   # the bin's level / average, weighted by games
        scat[pos]['r'].append(round(rc, 4))
        scat[pos]['q'].append([round(float(v), 4) for v in T])
        line.append(f'r {rc:.2f}: n={len(e)} sd {sd_of(T):.2f} zero {np.mean(draw_table(T, (np.arange(20000) + .5) / 20000) < 0.1):.0%}'
                    f'{"" if ok else " (kept)"}')
    print('   ', ' | '.join(line))
P['noise'] = noise
P['weekly_cv'] = cv                  # sd of points / level, per tier
P['scatter'] = scat

# ---------------------------------------------------------------- uncertainty of the preseason level, by tier
# How far a player's true level can sit from the projection, as a share of it: the spread of (actual / projected - 1)
# over full seasons, less the part game-to-game noise explains. Stars' levels are steadier than depth players', so
# each tier gets its own.
E = X[X.y.notna() & (X.gy >= MIN_G)].copy()
E['rel'] = E.y / E.pred - 1
E['M1'] = [pm.get((a - 1, b), np.nan) for a, b in zip(E.season, E.position)]
E['tier'] = np.digitize(E.pred / E.M1, TIERS)
E['wcv'] = [cv[a][t] for a, t in zip(E.position, E.tier)]
unc = {}
print('\nPreseason level uncertainty (sd as a share of the level), after game-to-game noise, by tier 0 / 1 / 2:')
for pos in POS:
    unc[pos] = []
    for t in range(3):
        e = E[(E.position == pos) & (E.tier == t)]
        unc[pos].append(round(float(np.sqrt(max(e.rel.var() - (e.wcv ** 2 / e.gy).mean(), 0.0025))), 4))
    e = E[E.position == pos]
    pooled = np.sqrt(max(e.rel.var() - (e.wcv ** 2 / e.gy).mean(), 0.01))
    print(f'  {pos}: {" / ".join(f"{v:.2f}" for v in unc[pos])}  (one value for all tiers: {pooled:.2f}; '
          f'n = {" / ".join(str(int(((E.position == pos) & (E.tier == t)).sum())) for t in range(3))})')
P['level_rel_sd'] = unc

# ---------------------------------------------------------------- rookies (when the NFL draft slot isn't known)
rk = s[(s.season == s.rookie) & s.season.between(2013, LAST) & (s.draft_round <= 3) & (s.g >= 1)].copy()
rk['M'] = [pm.get((a - 1, b), np.nan) for a, b in zip(rk.season, rk.position)]
rk['ratio'] = rk.ppg / rk.M
rook = {}
print('\nRookie level (rounds 1-3) as a share of the pool average: mean, sd, n')
for pos in POS:
    r = rk[rk.position == pos].ratio
    rook[pos] = {'ratio': round(float(r.mean()), 4), 'rel_sd_unknown_pick': round(float(r.std() / r.mean()), 4)}
    print(f'  {pos}: {r.mean():.2f}, sd {r.std():.2f}, n {len(r)}')
P['rookie'] = rook

# ---------------------------------------------------------------- rookies by NFL draft slot
def pava(v, w, increasing=True):
    """Weighted pool-adjacent-violators: the closest monotone sequence."""
    v = list(v) if increasing else [-x for x in v]
    blocks = [[x, wt, 1] for x, wt in zip(v, w)]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] > blocks[i + 1][0] + 1e-12:
            a, b = blocks[i], blocks[i + 1]
            blocks[i] = [(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1], a[2] + b[2]]
            del blocks[i + 1]
            i = max(i - 1, 0)
        else:
            i += 1
    out = [x for x, _, c in blocks for _ in range(c)]
    return out if increasing else [-x for x in out]


rk = s[(s.season == s.rookie) & s.season.between(2013, LAST)].merge(
    pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'draft_pick']].drop_duplicates('gsis_id'), left_on='player_id', right_on='gsis_id', how='left')
allr = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'position', 'rookie_season', 'draft_pick']].drop_duplicates('gsis_id')
allr = allr[allr.position.isin(POS) & allr.rookie_season.between(2013, LAST) & allr.draft_pick.notna()].copy()
g1 = s[s.season == s.rookie].set_index('player_id')
allr['g'] = [float(g1.g.get(a, 0)) if a in g1.index else 0.0 for a in allr.gsis_id]
allr['ppg'] = [float(g1.ppg.get(a, np.nan)) if a in g1.index else np.nan for a in allr.gsis_id]
allr['M'] = [pm.get((int(y) - 1, q), np.nan) for y, q in zip(allr.rookie_season, allr.position)]
EDGES = [1, 11, 33, 65, 101, 151, 300]
allr['bin'] = pd.cut(allr.draft_pick, EDGES, right=False)
rbp = {}
print('\nRookie year by NFL draft pick: level as a share of the pool average (those who played), and chance of no games')
for pos in POS:
    x = allr[allr.position == pos]
    rows_ = []
    for b, y in x.groupby('bin', observed=False):
        pl = y[y.g >= 1]
        ratio = float((pl.ppg * pl.g).sum() / (pl.M * pl.g).sum()) if len(pl) >= 6 else None
        rows_.append({'from': int(b.left), 'to': int(b.right) - 1, 'n': len(y), 'ratio': None if ratio is None else round(ratio, 4),
                      'no_games': round(float((y.g == 0).mean()), 4) if len(y) >= 8 else None})
    for k in ('ratio', 'no_games'):                       # thin bins borrow from the nearest bin with data
        vals = [r[k] for r in rows_]
        for i in range(len(vals)):
            if vals[i] is None:
                later = [v for v in vals[i:] if v is not None]
                earlier = [v for v in vals[:i] if v is not None]
                vals[i] = earlier[-1] if earlier else later[0]
        vals = pava(vals, [max(r['n'], 1) for r in rows_], increasing=(k == 'no_games'))   # later picks: no better
        for r, v in zip(rows_, vals):
            r[k] = round(float(v), 4)
    rbp[pos] = rows_
    print(' ', pos, '  '.join(f"{r['from']}-{r['to']}: {r['ratio']:.2f}, no games {r['no_games']:.0%} (n={r['n']})" for r in rows_))
P['rookie_by_pick'] = rbp

# ---------------------------------------------------------------- in-season level
# level = (n * this season + K * preseason level) / (n + K), where
#   this season = alpha * points per game + (1 - alpha) * usage-based expected points per game, recent games weighted
#                 up (half-life HALF_LIFE games)
#   K           = K1 * (W + W0) / (W_typical + W0) for veterans (W: games behind the preseason level, older seasons
#                 discounted; W_typical = two full seasons), Kr for rookies (preseason level from the NFL draft slot)
#   not played yet, season under way: level * f0[tier]
# Target: points per game over the rest of the fantasy regular season (week k+1 to 14), players with 2+ such games,
# checkpoints k = 1..13. Printed R2 is from seasons held out one at a time.
HALF_LIFE = 6.0
rbp_ratio = lambda pos, pick: next((b['ratio'] for b in rbp[pos] if b['from'] <= pick <= b['to']), rbp[pos][-1]['ratio'])
pre_v = X[['player_id', 'season', 'position', 'pred', 'g1', 'g2', 'g3']].dropna(subset=['pred']).copy()
pre_v['W'] = [min(a, 17) + P['preseason'][q]['d'] * min(b, 17) + P['preseason'][q]['d'] ** 2 * min(c, 17)
              for q, a, b, c in zip(pre_v.position, pre_v.g1, pre_v.g2, pre_v.g3)]
pre_v['rookie'] = False
rkp = allr[allr.rookie_season.between(2015, LAST)].copy()
rkp = rkp.assign(player_id=rkp.gsis_id, season=rkp.rookie_season.astype(int))
rkp['pred'] = [rbp_ratio(q, k) * pm.get((y - 1, q), np.nan) for q, k, y in zip(rkp.position, rkp.draft_pick, rkp.season)]
rkp = rkp.assign(W=0.0, rookie=True)[['player_id', 'season', 'position', 'pred', 'W', 'rookie']]
pre_all = pd.concat([pre_v[['player_id', 'season', 'position', 'pred', 'W', 'rookie']], rkp], ignore_index=True)
pre_all = pre_all[pre_all.pred > 0].drop_duplicates(['player_id', 'season'])
G = d[d.week <= REG_WEEKS][['player_id', 'season', 'week', 'pts', 'xpts']]


def checkpoints(h):
    out = []
    for k in range(1, REG_WEEKS):
        a = G[G.week <= k]
        w = np.ones(len(a)) if h is None else 0.5 ** ((k - a.week.values) / h)
        agg = a.assign(w=w, wp=w * a.pts.values, wx=w * a.xpts.values).groupby(['player_id', 'season']).agg(
            n=('pts', 'size'), sw=('w', 'sum'), swp=('wp', 'sum'), swx=('wx', 'sum')).reset_index()
        t = G[G.week > k].groupby(['player_id', 'season']).agg(y=('pts', 'mean'), ny=('pts', 'size')).reset_index()
        z = pre_all.merge(t, on=['player_id', 'season']).merge(agg, on=['player_id', 'season'], how='left')
        z = z[z.ny >= 2].fillna({'n': 0, 'sw': 1.0, 'swp': 0.0, 'swx': 0.0})
        z['c'], z['xc'], z['k'] = z.swp / z.sw, z.swx / z.sw, k
        out.append(z)
    return pd.concat(out, ignore_index=True)


Z_eq, Z_rc = checkpoints(None), checkpoints(HALF_LIFE)
M1_of = lambda z: np.array([pm.get((a - 1, b), np.nan) for a, b in zip(z.season, z.position)])
for z in (Z_eq, Z_rc):
    z['ptier'] = np.digitize(z.pred / M1_of(z), TIERS)

# not played yet, season under way: actual / preseason level when they do play (last such checkpoint per player),
# by tier, pulled toward 1 by sample size (n / (n + 20)), all positions together
z0 = Z_rc[(Z_rc.n == 0) & (Z_rc.k >= 2)].sort_values('k').groupby(['player_id', 'season']).tail(1)
f0 = []
for t in range(3):
    x = z0[z0.ptier == t]
    raw_ = x.y.sum() / x.pred.sum() if len(x) else 1.0
    f0.append(round(float(1 + (raw_ - 1) * len(x) / (len(x) + 20)), 4))
print('\nIn season, not played yet once the season is under way: they score ' + ', '.join(
    f'{f0[t]:.2f} (tier {t}, n={int((z0.ptier == t).sum())})' for t in range(3)) + ' of their preseason level when they play')
P['not_yet_played'] = f0


def level_of(par, z, pos):
    a = par.get('alpha', 1.0)
    obs = a * z.c + (1 - a) * z.xc
    Wt = 17 * (1 + P['preseason'][pos]['d'])
    K = np.where(z.rookie, par.get('Kr', par['K1']), par['K1'] * ((z.W + par['W0']) / (Wt + par['W0']) if 'W0' in par else 1.0))
    lv = (z.n * obs + K * z.pred) / (z.n + K)
    if par.get('f0'):
        lv = np.where((z.n == 0) & (z.k >= 2), lv * np.asarray(f0)[z.ptier.values], lv)
    return np.asarray(lv)


INIT = {'K1': 6.0, 'Kr': 3.0, 'W0': 10.0, 'alpha': 0.6}
BND = {'K1': (0.3, 40), 'Kr': (0.1, 40), 'W0': (0.5, 300), 'alpha': (-0.5, 1.5)}


def fit_level(z, pos, keys, use_f0):
    def loss(v):
        par = dict(zip(keys, v), f0=use_f0)
        return ((z.y.values - level_of(par, z, pos)) ** 2).mean()
    r = minimize(loss, [INIT[k] for k in keys], bounds=[BND[k] for k in keys], method='L-BFGS-B')
    return dict(zip(keys, r.x))


def held_out(z, pos, keys, use_f0):
    pred = np.full(len(z), np.nan)
    for S in sorted(z.season.unique()):
        te = (z.season == S).values
        par = fit_level(z[~te], pos, keys, use_f0)
        pred[te] = level_of(dict(par, f0=use_f0), z[te], pos)
    return pred


ins, ins_nx, ins_pred = {}, {}, {}
print('In season: held-out R2 for the rest of the season (weeks k+1 to 14), checkpoints 1-13 together and at 3/6/9/11')
for pos in POS:
    ze = Z_eq[Z_eq.position == pos].reset_index(drop=True)
    zr = Z_rc[Z_rc.position == pos].reset_index(drop=True)
    variants = [('before: preseason level as K1 games', ze, ['K1'], False),
                ('no usage data (fallback)', zr, ['K1', 'Kr', 'W0'], True),
                ('new', zr, ['K1', 'Kr', 'W0', 'alpha'], True)]
    for name, z, keys, uf in variants:
        pred = held_out(z, pos, keys, uf)
        par = fit_level(z, pos, keys, uf)
        wk = ' '.join(f'{k}: {r2(z.y[z.k == k], pred[(z.k == k).values]):.3f}' for k in (3, 6, 9, 11))
        print(f'  {pos} {name:36s} R2 {r2(z.y, pred):.3f} [{wk}]  ' + ', '.join(f'{k} {v:.2f}' for k, v in par.items()))
        if name == 'new':
            ins[pos] = {**{k: round(float(v), 4) for k, v in par.items()}, 'half_life': HALF_LIFE}
            ins_pred[pos] = z.assign(lv=pred)
        elif name.startswith('no usage'):
            ins_nx[pos] = {**{k: round(float(v), 4) for k, v in par.items()}, 'half_life': HALF_LIFE}

# How fast the level's uncertainty narrows: sd = preseason sd * sqrt(Ku / (Ku + n)), with Ku set so the predicted
# spread of rest-of-season points per game (level uncertainty plus game-to-game noise over the games left) matches
# the real spread, for tier 1-2 players (the ones who carry a team's MaxPF).
for pos in POS:
    x = rkp[(rkp.position == pos)].merge(s[['player_id', 'season', 'g', 'ppg']], on=['player_id', 'season'])
    x = x[x.g >= MIN_G]
    rel = x.ppg / x.pred - 1
    t_ = np.digitize(x.pred / M1_of(x), TIERS)
    wc = np.array([cv[pos][t] for t in t_])
    rook[pos]['rel_sd'] = round(float(np.sqrt(max(rel.var() - (wc ** 2 / x.g).mean(), 0.0025))), 4)
print('\nRookie level uncertainty with the NFL draft slot known: ' + ', '.join(f"{q} {rook[q]['rel_sd']:.2f}" for q in POS))
print('In-season narrowing of the level uncertainty (Ku games); predicted vs real spread at weeks 3 / 6 / 9 / 11, tiers 1-2:')
for pos in POS:
    for par_set in (ins, ins_nx):
        par = par_set[pos]
        z = Z_rc[(Z_rc.position == pos)].reset_index(drop=True)
        lv = level_of(dict(par, f0=True), z, pos)
        z = z.assign(lv=lv)
        z = z[z.lv > 0.3].copy()
        z['tier'] = np.digitize(z.lv / M1_of(z), TIERS)
        dd_, K0 = P['preseason'][pos]['d'], P['preseason'][pos]['K0']
        base = np.where(z.rookie, rook[pos]['rel_sd'], np.asarray(unc[pos])[z.ptier.values])
        scale = np.where(z.rookie, 1.0, np.sqrt((17 + dd_ * 17 + K0) / (z.W + K0)))
        z['psd'] = np.minimum(base * scale, 0.8)
        z['noise2'] = [cv[pos][t] ** 2 for t in z.tier] / z.ny
        z['rel2'] = (z.y / z.lv - 1) ** 2
        m = (z.tier >= 1).values
        gap = lambda K: (z.rel2.values[m] - z.noise2.values[m] - z.psd.values[m] ** 2 * K / (K + z.n.values[m])).sum()
        g_lo, g_hi = gap(0.05), gap(500.0)                 # more Ku: more level uncertainty, smaller gap
        Ku = brentq(gap, 0.05, 500.0) if g_lo > 0 > g_hi else (500.0 if g_hi >= 0 else 0.05)
        par['Ku'] = round(float(Ku), 3)
        if par_set is ins:
            cells = []
            for k in (3, 6, 9, 11):
                c_ = z[(z.k == k) & (z.tier >= 1)]
                real = np.sqrt(max(c_.rel2.mean() - c_.noise2.mean(), 0))
                pred_ = np.sqrt((c_.psd ** 2 * Ku / (Ku + c_.n)).mean())
                cells.append(f'{pred_:.2f} vs {real:.2f}')
            print(f'  {pos}: Ku {Ku:.1f}; ' + ' | '.join(cells))
P['inseason'] = ins
P['inseason_no_x'] = ins_nx

# ---------------------------------------------------------------- season-wide swing in scoring (Dec 13, 2026)
# Some seasons score more than others across the whole NFL (rule changes, offense trends, weather, injuries to passers):
# held out, points a game played / level by season ran from 0.95 to 1.13 preseason. Every team in a league moves
# together, so the draft order doesn't care, but a team's MaxPF range does. Measured as each season's ratio of points
# scored to projected (projected points a game x games played) over the players a lineup might use, the spread of its
# log across seasons less what sampling the players alone gives (bootstrap within a season): before week 1 (the
# preseason level, weeks 1-14) and after weeks 3, 6, 9 and 11 (the in-season level, the weeks left). The in-season
# level learns part of the season from its games, so the swing left shrinks: sd_k = sd0 * K / (K + k).
def swing_sd(parts, rng_):
    """parts: [(season, scored, projected) arrays per player] -> (sd across seasons, sampling sd, sd net of sampling)."""
    logs, samp = [], []
    for y_, p_ in parts:
        logs.append(np.log(y_.sum() / p_.sum()))
        ix = rng_.integers(0, len(y_), (300, len(y_)))
        samp.append(np.var(np.log(y_[ix].sum(1) / p_[ix].sum(1))))
    between, within = np.var(logs, ddof=1), np.mean(samp)
    return np.sqrt(between), np.sqrt(within), np.sqrt(max(between - within, 0.0)), logs


rng_sw = np.random.default_rng(13)
x0 = R14[R14.g14 > 0]
sw_rows = {0: swing_sd([(g.t14.values, (g.pred * g.g14).values) for _, g in x0.groupby('season')], rng_sw)}
SWZ = pd.concat(ins_pred.values(), ignore_index=True)
SWZ = SWZ[SWZ.lv >= 0.5 * M1_of(SWZ)]
for k in (3, 6, 9, 11):
    zk = SWZ[SWZ.k == k]
    sw_rows[k] = swing_sd([(( g.y * g.ny).values, (g.lv * g.ny).values) for _, g in zk.groupby('season')], rng_sw)
ks = np.array(sorted(sw_rows)); sds = np.array([sw_rows[k][2] for k in ks])
sd0 = sw_rows[0][2]
Ksw = minimize(lambda v: ((sds[1:] - sd0 * v[0] / (v[0] + ks[1:])) ** 2).sum(), [6.0], bounds=[(0.5, 200.0)]).x[0]
print('\nSeason-wide swing in scoring, held out (log of points scored / projected, players a lineup might use): sd across '
      'seasons, of which sampling, net; by checkpoint')
for k in ks:
    a_, b_, c_, logs_ = sw_rows[k]
    print(f'  {"preseason" if k == 0 else f"after week {k}"}: {a_:.3f}, sampling {b_:.3f}, net {c_:.3f} (fitted '
          f'{sd0 * Ksw / (Ksw + k):.3f}); by season ' + ' '.join(f'{np.exp(v):.2f}' for v in logs_))
print(f'  sd_k = {sd0:.3f} x K / (K + k), K = {Ksw:.1f} weeks')
P['season_swing'] = {'sd0': round(float(sd0), 4), 'K': round(float(Ksw), 3)}

# ---------------------------------------------------------------- availability
# Players a deep dynasty league would roster (top N by preseason level, not just the starter-level pool), with the
# tier of their preseason level, so deep-bench players get their own (lower) chances of playing.
tg = team_games(DATA, FIRST, LAST)
meta = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'last_season', 'birth_date']].drop_duplicates('gsis_id').set_index('gsis_id')
cands = []
for S in range(2015, LAST + 1):
    prev = {j: s[s.season == S - j].set_index('player_id') for j in (1, 2, 3)}
    ids = set().union(*[set(prev[j].index) for j in (1, 2, 3)])
    rows_ = []
    for pid in ids:
        r = {'player_id': pid, 'season': S}
        for j in (1, 2, 3):
            if pid in prev[j].index:
                x = prev[j].loc[pid]
                r[f'p{j}'], r[f'g{j}'] = float(x.ppg), float(min(x.g, 17))
                r.setdefault('position', x.position)
                if pd.isna(r.get('age', np.nan)) and pd.notna(x.age):
                    r['age'] = float(x.age) + j
            else:
                r[f'p{j}'], r[f'g{j}'] = 0.0, 0.0
        rows_.append(r)
    c = pd.DataFrame(rows_)
    c = c[c.position.isin(POS)]
    c['M'] = [pm.get((S - 1, q), np.nan) for q in c.position]
    c['lvl'] = np.nan
    for pos in POS:
        mk = c.position == pos
        c.loc[mk, 'lvl'] = L.predict(c[mk].assign(age=c[mk].age.fillna(27.0)), THETA[pos], pos, True)
    c['tier'] = np.digitize(c.lvl / c.M, TIERS)
    cands.append(c)
C = pd.concat(cands, ignore_index=True)
C = C.join(meta, on='player_id')
# keep players a deep dynasty league would roster (12 teams x ~26 spots): top N by preseason level at each position
ROSTERABLE = {'QB': 48, 'RB': 108, 'WR': 120, 'TE': 48}
C['rk'] = C.groupby(['season', 'position']).lvl.rank(ascending=False, method='first')
C = C[C.rk <= C.position.map(ROSTERABLE)].reset_index(drop=True)
played = set(map(tuple, d[['player_id', 'season', 'week']].values))
team_of = d.groupby(['player_id', 'season']).team.agg(lambda x: x.mode().iat[0]).to_dict()
first_wk = d.groupby(['player_id', 'season']).week.min().to_dict()
games_in = d.groupby(['player_id', 'season']).size().to_dict()
tier_of = {(a, b): t for a, b, t in zip(C.player_id, C.season, C.tier)}
pos_of = dict(zip(zip(C.player_id, C.season), C.position))
final_wk = {}                                                     # each season's last regular-season NFL week
for (y, t), w in tg.items():
    final_wk[y] = max(final_wk.get(y, 0), max(w))
SEASONS = sorted({y for (_, y) in first_wk if FIRST + 3 <= y <= LAST})


def transitions(keep):
    """The weekly chain's counts over player-seasons in `keep`: after a game played, played or missed the next; after
    a run of misses, still out or back. Into each season's final NFL week (starters rest, the hurt are shut down) apart
    from the rest: fantasy seasons end before it, and pooling it in made every other week look worse (Dec 12, 2026)."""
    tr = {(pos, t, f): {'pp': 0, 'pm': 0, 'out': np.zeros((6, 2))} for pos in POS for t in range(3) for f in (0, 1)}
    for (pid, y), fw in first_wk.items():
        key = (pid, y)
        if key not in tier_of or y not in keep:
            continue
        weeks = [x for x in tg.get((y, team_of[key]), []) if x >= fw]
        seq = [(pid, y, x) in played for x in weeks]
        run = 0                                                   # misses in a row, ending at game i
        for i in range(len(seq) - 1):
            run = 0 if seq[i] else run + 1
            t_ = tr[(pos_of[key], tier_of[key], int(weeks[i + 1] == final_wk[y]))]
            if seq[i]:
                t_['pp' if seq[i + 1] else 'pm'] += 1
            else:
                t_['out'][min(run, 5), 1 if seq[i + 1] else 0] += 1   # col 0: still out, col 1: back
    return tr


def chain(tr, final):
    """{pos: [{miss_after_play, stay_out} by tier]} from transitions into the weeks before the final one (final=0), or
    into every week (final=None: the version used until Dec 12, 2026)."""
    out = {}
    for pos in POS:
        out[pos] = []
        for t in range(3):
            parts = [tr[(pos, t, f)] for f in ((0, 1) if final is None else (final,))]
            pp, pm = sum(x['pp'] for x in parts), sum(x['pm'] for x in parts)
            o = sum(x['out'] for x in parts)
            stay = [(o[j, 0] / o[j].sum()) if o[j].sum() > 30 else None for j in range(1, 6)]
            for j in range(len(stay)):
                if stay[j] is None:
                    stay[j] = stay[j - 1] if j else 0.6
            out[pos].append({'miss_after_play': round(float(pm / (pm + pp)), 4), 'stay_out': [round(float(v), 4) for v in stay]})
    return out


def final_week(tr, base):
    """The final NFL week against the rest, pooled over positions (it's thin): the miss rate after a game played as a
    multiple of the rest of the season's, by tier, and the chance of staying out after 1, 2, 3, 4, 5+ misses."""
    mult = []
    for t in range(3):
        pp = sum(tr[(p, t, 1)]['pp'] for p in POS); pm = sum(tr[(p, t, 1)]['pm'] for p in POS)
        pp0 = sum(tr[(p, t, 0)]['pp'] for p in POS); pm0 = sum(tr[(p, t, 0)]['pm'] for p in POS)
        mult.append(round(float((pm / (pm + pp)) / (pm0 / (pm0 + pp0))), 3))
    o = sum(tr[(p, t, 1)]['out'] for p in POS for t in range(3))
    stay = [o[j, 0] / o[j].sum() if o[j].sum() > 30 else None for j in range(1, 6)]
    for j in range(len(stay)):
        if stay[j] is None:
            stay[j] = stay[j - 1] if j else 0.8
    return {'miss_mult': mult, 'stay_out': [round(float(v), 4) for v in stay]}


# who started each season healthy: on a team at week 1 (not on a reserve list) and not on the week-1 injury report
rstat = roster_status(DATA, FIRST, LAST)
team_any = {**roster_teams(DATA, FIRST, LAST), **team_of}         # players with no games: the team whose roster they were on
inj = injuries(DATA, FIRST, LAST)
report = {(a, b, c): s_ for a, b, c, s_ in zip(inj.gsis_id, inj.season, inj.week, inj.report_status)
          if s_ in ('Out', 'Doubtful', 'Questionable')}
C['age_band'] = pd.cut(C.age.fillna(27) + 0, [0, 25.5, 29.5, 99], labels=['<=25', '26-29', '30+'])
C['zero'] = [(games_in.get((a, b), 0) == 0) for a, b in zip(C.player_id, C.season)]
C['wk1'] = [rstat.get((a, b, 1), 'off') for a, b in zip(C.player_id, C.season)]
C['rep1'] = [report.get((a, b, 1), '') for a, b in zip(C.player_id, C.season)]
C['start'] = np.where(C.wk1 == 'reserve', 'reserve', np.where(C.wk1 == 'off', 'no team',
                      np.where(C.rep1 != '', C.rep1, 'healthy')))
C['played1'] = [(a, b, 1) in played for a, b in zip(C.player_id, C.season)]
# nflverse's weekly rosters list nearly every player who played in week 1 as on a team from 2016 on (99-100%), but only
# 78-87% in 2012-2015 (2015: 330 players, 79%), which put dozens of healthy 2015 players on reserve lists or on no
# team (Dec 13, 2026). The pieces that read a player's roster status (start of season, the held-out checks, the own
# record's check) use the seasons whose rosters are complete; the weekly chain reads only games played and keeps all.
w1_ok = {y: np.mean([status_at(rstat, a, y, 1) == 'team' for a in set(d[(d.season == y) & (d.week == 1)].player_id)])
         for y in SEASONS}
RSTAT_OK = [y for y in SEASONS if w1_ok[y] >= 0.95]
print('\nSeasons whose weekly rosters list 95%+ of week-1 players as on a team (used for roster status): '
      f'{RSTAT_OK[0]}-{RSTAT_OK[-1]}; left out ' + ', '.join(f'{y} ({w1_ok[y]:.0%})' for y in SEASONS if y not in RSTAT_OK))
alive_all = C[C.last_season.fillna(0) >= C.season]                # the version until Dec 12 fit on every season
alive = alive_all[alive_all.season.isin(RSTAT_OK)]
BANDS = ['<=25', '26-29', '30+']


def season_out_old(x):
    """No games all season (not retired), by position, tier and age, every player: the version used until Dec 12."""
    out = {}
    for pos in POS:
        tab = x[x.position == pos].pivot_table(index='tier', columns='age_band', values='zero', aggfunc='mean', observed=False)
        out[pos] = {str(t): {str(a): round(float(tab.loc[t, a]), 4) if t in tab.index and pd.notna(tab.loc[t, a]) else 0.1
                             for a in tab.columns} for t in range(3)}
    return out


def start_of_season(x, av):
    """From players who started the season healthy: no games all season (not retired), by tier and age, positions
    pooled (a few percent, too thin to split), and the chance of playing week 1 if not. From players who started it on a
    reserve list: the chance of no games all season beyond what the chain already gives a player out long (three games
    missed, as the app starts them), by tier, so that the two together match how often they played none."""
    h = x[x.start == 'healthy']
    tab = h.pivot_table(index='tier', columns='age_band', values='zero', aggfunc='mean', observed=False)
    so = {str(t): {a: round(float(tab.loc[t, a]), 4) if t in tab.index and pd.notna(tab.loc[t, a]) else 0.0 for a in BANDS}
          for t in range(3)}
    wk1 = h[~h.zero].groupby('tier').played1.mean()
    r = x[x.start == 'reserve']
    n = [len(tg.get((y, team_any.get((pid, y))), [])) for pid, y in zip(r.player_id, r.season)]
    p_chain = np.array([av[q][t]['stay_out'][3] * av[q][t]['stay_out'][4] ** max(k - 2, 0) for q, t, k in zip(r.position, r.tier, n)])
    res = []
    for t in range(3):
        m = (r.tier == t).to_numpy()
        pd_, pc = (r.zero.to_numpy()[m].mean(), p_chain[m].mean()) if m.any() else (0.0, 0.0)
        res.append(round(float(max(0.0, (pd_ - pc) / (1 - pc))), 4))
    return ({pos: so for pos in POS}, [round(float(wk1.get(t, 0.95)), 4) for t in range(3)], res)


def status_and_healthy(keep):
    """Chance of playing given the injury report, and given no listing (having played one of the last two games), by
    tier: from every week (all=True, the version used until Dec 12) or from weeks before the final one."""
    out = {}
    for all_weeks in (True, False):
        i_ = inj[inj.season.isin(keep) & np.array([(a, b) in tier_of for a, b in zip(inj.gsis_id, inj.season)])]
        if not all_weeks:
            i_ = i_[i_.week != i_.season.map(final_wk)]
        pl = pd.Series([(a, b, c) in played for a, b, c in zip(i_.gsis_id, i_.season, i_.week)], index=i_.index)
        st_ = pl.groupby(i_.report_status).agg(['mean', 'size'])
        listed = set(map(tuple, i_[['gsis_id', 'season', 'week']].values))
        ok = np.zeros((3, 2))
        for (pid, y), fw in first_wk.items():
            if (pid, y) not in tier_of or y not in keep:
                continue
            t = tier_of[(pid, y)]
            for w in tg.get((y, team_of[(pid, y)]), []):
                if not all_weeks and w == final_wk[y]:
                    continue
                if w > fw and (pid, y, w) not in listed and ((pid, y, w - 1) in played or (pid, y, w - 2) in played):
                    ok[t, 0] += 1; ok[t, 1] += (pid, y, w) in played
        sp = {k: round(float(v), 4) for k, v in st_['mean'].items() if k in ('Questionable', 'Doubtful', 'Out')}
        sp['healthy'] = [round(float(ok[t, 1] / ok[t, 0]), 4) for t in range(3)]
        out[all_weeks] = (sp, st_)
    return out


# Players on a team with no injury tag, week by week (Dec 13, 2026). The tier chain's chance of staying out after a miss is
# fitted on every player who missed a game, most of them hurt and on the injury report; the app uses it for one with no
# tag too, who has been cleared. And the healthy chance of playing the next game (status_and_healthy) counted players
# moved to a reserve list or cut as not listed. In season after week 6 that left the engine's games short for healthy
# players (MaxPF about 24 a team low in the simulated leagues, 8 of 10 seasons; the replay 13-32 low in all four).
# Every team game before the final NFL week (from the team's second on) of a rosterable player in a season whose
# weekly rosters are complete, on a team then and not on the injury report: the team games missed in a row just before
# it (0: played the last one), whether he had played earlier that season, and whether he played it.
WS = []
for pid, y, pos, t in zip(alive.player_id, alive.season, alive.position, alive.tier):
    wk = tg.get((y, team_any.get((pid, y))), [])
    run, ever = None, False
    for i, w in enumerate(wk):
        if w == final_wk[y]:
            break
        if i and status_at(rstat, pid, y, w) == 'team' and not report.get((pid, y, w)):
            WS.append((y, pos, t, run, ever, (pid, y, w) in played, pid, w))
        p_ = (pid, y, w) in played
        run = 0 if p_ else (run or 0) + 1
        ever = ever or p_
WS = pd.DataFrame(WS, columns=['season', 'position', 'tier', 'run', 'ever', 'play', 'pid', 'week'])
WS['band'] = WS.run.clip(upper=3)
# the same rows by player and week, for fit/fit_return.py (Sleeper's projection for the game: Dec 14, 2026)
WS.drop(columns='band').to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cleared_rows.csv.gz'), index=False)
# on a reserve list in season (from week 2 on): the team's games left in the fantasy regular season and how many he played
RS = []
for pid, y, pos, t in zip(alive.player_id, alive.season, alive.position, alive.tier):
    wk = tg.get((y, team_any.get((pid, y))), [])
    for i, w in enumerate(wk):
        if i and w <= REG_WEEKS and status_at(rstat, pid, y, w) == 'reserve':
            left = [x for x in wk if w <= x <= REG_WEEKS]
            RS.append((y, pos, t, len(left), sum((pid, y, x) in played for x in left)))
RS = pd.DataFrame(RS, columns=['season', 'position', 'tier', 'n', 'act'])
MIN_CELL = 30


def cleared(keep, av):
    """From seasons `keep`: (healthy, back, reserve). healthy: {pos: [by tier]} the chance a player on a team with no tag
    who played his team's last game plays the next. back: {pos: {'played': [[after 1, 2, 3+ team games missed] by tier],
    'none': [...]}} the same after missing the team's last games, for one who had played that season or not. Thin cells
    (under 30) take the position's tier pooled over runs, then all positions' cell, then the tier below. reserve: [by
    tier] the chance a player on a reserve list in season plays no more games beyond what the chain (av, out three games
    already, as the app starts him) gives, set so the two together give the games they played."""
    w = WS[WS.season.isin(keep)]
    h0 = w[w.run == 0]
    healthy = {pos: [round(float(h0[(h0.position == pos) & (h0.tier == t)].play.mean()), 4) for t in range(3)] for pos in POS}
    r = w[w.run > 0]

    def cell(x):
        return float(x.play.mean()) if len(x) >= MIN_CELL else None
    back = {}
    for pos in POS:
        back[pos] = {}
        for e, lab in ((True, 'played'), (False, 'none')):
            rows_ = []
            for t in range(3):
                mine = r[(r.position == pos) & (r.tier == t) & (r.ever == e)]
                allp = r[(r.tier == t) & (r.ever == e)]
                row = []
                for b in (1, 2, 3):
                    v = cell(mine[mine.band == b])
                    v = cell(mine) if v is None else v
                    v = cell(allp[allp.band == b]) if v is None else v
                    v = cell(allp) if v is None else v
                    row.append(v)
                rows_.append(row)
            for t in range(3):
                for j in range(3):
                    if rows_[t][j] is None:
                        rows_[t][j] = rows_[t - 1][j] if t else 0.5
            back[pos][lab] = [[round(v, 4) for v in row] for row in rows_]
    x = RS[RS.season.isin(keep)]
    ch = np.array([exp_games(n, 0.0, 3, av[q][t]['miss_after_play'], av[q][t]['stay_out']) for q, t, n in zip(x.position, x.tier, x.n)])
    reserve = [round(float(max(0.0, 1 - x.act[(x.tier == t).values].sum() / ch[(x.tier == t).values].sum())), 4) for t in range(3)]
    return healthy, back, reserve


def exp_games(n, pf, run0, h, stay, lost=0.0, strength=None):
    """Expected games played out of the player's team's next n games under the weekly chain, as the simulator plays it: the
    first game with chance pf (run0 games already missed), then the miss rate after a game played and the chance of
    staying out after 1, 2, ... 5+ misses; times the chance of not being lost for the season. strength: his own miss
    rate varies around h like a Beta with that many games' worth behind it, as the simulator draws it once a season
    (model.miss_spread); None: h for everyone."""
    if n <= 0:
        return 0.0
    hs = miss_nodes(h, strength)
    pm = np.column_stack([hs, np.tile(np.asarray(stay, float), (len(hs), 1))])      # (nodes, run 0..5+)
    dist = np.zeros((len(hs), 6)); dist[:, 0] = pf; dist[:, min(run0 + 1, 5)] += 1 - pf
    total = np.full(len(hs), float(pf))
    for _ in range(n - 1):
        now = (dist * (1 - pm)).sum(1)
        total += now
        miss = dist * pm
        dist = np.zeros_like(dist); dist[:, 0] = now
        dist[:, 1:] += miss[:, :5]; dist[:, 5] += miss[:, 5]
    return (1 - lost) * float(total.mean())


STATUS = {'Out': 'Out', 'Doubtful': 'Doubtful', 'Questionable': 'Questionable'}


def predict(x, k, new, av, sp, so=None, wk1=None, res=None, strength=None, clr=None):
    """Expected games in weeks k+1..14 for player-seasons x, as the app would project them after week k (k = 0:
    preseason), from the status that week (reserve list: out long, else the injury report) and, in season, the run of
    games just missed. strength: each player's own miss rate drawn around the tier's (exp_games). clr: in season, the
    cleared tables (healthy, back, reserve: see cleared), since the evening of Dec 13, 2026."""
    out = []
    for pid, y, pos, t, age_b in zip(x.player_id, x.season, x.position, x.tier, x.age_band):
        weeks = [w for w in tg.get((y, team_any.get((pid, y))), []) if k < w <= REG_WEEKS]
        st = status_at(rstat, pid, y, k + 1)
        rep = report.get((pid, y, k + 1), '')
        a = av[pos][t]
        lost, run0 = 0.0, 0
        if st == 'reserve':
            pf, run0 = 0.0, 3
            if new and k == 0:
                lost = res[t]
            elif clr and k > 0:
                lost = clr[2][t]
        elif rep:
            pf = {'Out': 0.0, 'Doubtful': sp.get('Doubtful', 0.01), 'Questionable': sp.get('Questionable', 0.61)}[rep]
        else:
            pf = sp['healthy'][t]
            if k == 0:
                lost = so[pos][str(t)][str(age_b)]
                if new:
                    pf = wk1[t]
            else:
                past = [w for w in tg.get((y, team_any.get((pid, y))), []) if w <= k]
                run = 0
                for w in reversed(past):
                    if (pid, y, w) in played:
                        break
                    run += 1
                if clr:
                    pf = clr[0][pos][t]
                if run and clr:
                    ever = any((pid, y, w) in played for w in past)
                    pf, run0 = clr[1][pos]['played' if ever else 'none'][t][min(run, 3) - 1], run
                elif run:
                    pf, run0 = 1 - a['stay_out'][min(run, 5) - 1], run
        out.append(exp_games(len(weeks), pf, run0, a['miss_after_play'], a['stay_out'], lost, strength))
    return np.array(out)


# In season, the player's own record this season: one who keeps playing misses less than the tier, one who has been missing
# games misses more. The player's miss rate after a game played, shrunk toward the tier's by A games' worth:
# (A x tier rate + misses after a game played) / (A + games played followed by another team game), for the chain and
# for the next game. A from held-out seasons, healthy players on a team after weeks 3, 6 and 9 (Dec 12, 2026).
own = []
CLEARED = {}                                                      # held-out tables by season (see cleared)
for S in RSTAT_OK:
    keep = set(SEASONS) - {S}
    av_ = chain(transitions(keep), 0)
    sp_ = status_and_healthy(keep)[False][0]
    CLEARED[S] = cleared(keep, av_)
    hc, bc, _ = CLEARED[S]
    x = alive[alive.season == S]
    for k in (3, 6, 9):
        for pid, y, pos, t in zip(x.player_id, x.season, x.position, x.tier):
            if status_at(rstat, pid, y, k + 1) != 'team' or report.get((pid, y, k + 1)):
                continue
            wk = tg.get((y, team_any.get((pid, y))), [])
            seq = [(pid, y, w) in played for w in wk if w <= k]
            run = 0
            for v in reversed(seq):
                if v:
                    break
                run += 1
            a = av_[pos][t]
            own.append({'season': S, 'k': k, 'tier': t, 'h': a['miss_after_play'], 'stay': a['stay_out'], 'run': run,
                        'pp': sum(seq[i] and seq[i + 1] for i in range(len(seq) - 1)),
                        'pm': sum(seq[i] and not seq[i + 1] for i in range(len(seq) - 1)),
                        'pf': 1 - a['stay_out'][min(run, 5) - 1] if run else sp_['healthy'][t],
                        'pf_new': bc[pos]['played' if any(seq) else 'none'][t][min(run, 3) - 1] if run else hc[pos][t],
                        'n': sum(k < w <= REG_WEEKS for w in wk),
                        'act': sum((pid, y, w) in played for w in wk if k < w <= REG_WEEKS)})
OWN = pd.DataFrame(own)
OWN['grp'] = np.where(OWN.run > 0, 'on a run of misses', np.where(OWN.pm > 0, 'missed earlier', 'no misses'))


def own_pred(A, spread=False, weight=None):
    """spread: the player's own rate drawn around the shrunk one, as a Beta with A games' worth plus his own record behind
    it (the simulator since Dec 13, 2026); else that rate for every simulated season. weight: [by tier] what a miss after
    a game played counts for, with the cleared tables (the next game for a player with no tag, on a run of misses or not:
    see cleared), the version since the evening of Dec 13, 2026; None: before (a miss counts one, the tier chain's
    chance of coming back, the healthy rate that counted players moved to a reserve list)."""
    out = []
    for r in OWN.itertuples():
        c = 1.0 if weight is None else weight[r.tier]
        h = r.h if A is None else (A * r.h + c * r.pm) / (A + r.pp + c * r.pm)
        if weight is None:
            pf = r.pf if r.run else r.pf * (1 - h) / (1 - r.h)
        else:
            pf = r.pf_new if r.run else min(1.0, r.pf_new * (1 - h) / (1 - r.h))
        out.append(exp_games(r.n, pf, r.run, h, r.stay, strength=(A + r.pp + c * r.pm) if spread and A else None))
    return np.array(out)


base_ = own_pred(None)
print('\nIn season, own miss rate shrunk toward the tier by A games (held-out seasons; healthy players on a team after weeks '
      f'3, 6, 9; n={len(OWN)}): tier rate alone: bias {(base_ - OWN.act).mean():+.3f} games, squared miss {((base_ - OWN.act) ** 2).mean():.3f}. '
      'Fixed: that rate in every simulated season (until Dec 13, 2026); drawn: each season draws the player\'s own rate '
      'around it, a Beta with A games\' worth plus his record behind it (players differ in how often they get hurt)')
best = (None, 0.0)
for A in (4, 8, 16, 32, 64):
    cells = []
    for spread in (False, True):
        p_ = own_pred(A, spread)
        per = pd.Series((p_ - OWN.act) ** 2 - (base_ - OWN.act) ** 2).groupby(OWN.season.values).mean()
        cells.append(f'{"drawn" if spread else "fixed"}: bias {(p_ - OWN.act).mean():+.3f}, squared miss {per.mean():+.4f} +- '
                     f'{2 * per.std() / np.sqrt(len(per)):.4f} ({(per < 0).sum()} of {len(per)} seasons better)')
        if spread and per.mean() < best[1]:
            best = (A, per.mean())
    print(f'  A={A}: ' + ' | '.join(cells))
OWN_A = best[0]
print('  used: A =', OWN_A, '(drawn)')

# Since the evening of Dec 13, 2026, with the cleared tables: the next game for a player with no tag comes from players on
# a team (cleared), on a run of misses or not; and a miss after a game played counts a weight by tier in his record, as
# deep-bench players' misses (roles lost) last and starters' (injuries) heal: in held-out seasons a tier-1 player who had
# missed a game after playing one went on to miss at the tier's rate, not the higher rate his record gave him. One weight
# for the deep bench (tier 0) and one for starters (tiers 1-2), each from held-out squared miss on its own rows, at A above.
cur_ = own_pred(OWN_A, True)
WEIGHTS = (0.0, 0.25, 0.5, 1.0)
print(f'\nIn season, the next game for players with no tag from players on a team (cleared), and a miss in the own record '
      f'counting a weight (A = {OWN_A}, drawn), against the version above (A = {OWN_A}, drawn: before the evening of '
      'Dec 13, 2026). Held-out seasons, same players; games over the weeks left to 14, expected minus played, by group')
OWN_W = [None] * 3
cand = {c: own_pred(OWN_A, True, [c] * 3) for c in WEIGHTS}
for tiers, lab in (((0,), 'deep bench (tier 0)'), ((1, 2), 'starters (tiers 1-2)')):
    m = OWN.tier.isin(tiers).to_numpy()
    best_ = (None, np.inf)
    for c in WEIGHTS:
        e, e0 = cand[c][m] - OWN.act.to_numpy()[m], cur_[m] - OWN.act.to_numpy()[m]
        per = pd.Series(e ** 2 - e0 ** 2).groupby(OWN.season.to_numpy()[m]).mean()
        grp = ', '.join(f'{g} {e[OWN.grp.to_numpy()[m] == g].mean():+.2f} (was {e0[OWN.grp.to_numpy()[m] == g].mean():+.2f})'
                        for g in ('no misses', 'missed earlier', 'on a run of misses'))
        print(f'  {lab}, weight {c}: bias {e.mean():+.3f} (was {e0.mean():+.3f}), squared miss {per.mean():+.4f} +- '
              f'{2 * per.std() / np.sqrt(len(per)):.4f} ({(per < 0).sum()} of {len(per)} seasons better); {grp}')
        if (e ** 2).mean() < best_[1]:
            best_ = (c, (e ** 2).mean())
    for t in tiers:
        OWN_W[t] = best_[0]
own_new = own_pred(OWN_A, True, OWN_W)
for t in range(3):
    m = (OWN.tier == t).to_numpy()
    print(f'  used, tier {t}: bias {(own_new[m] - OWN.act[m]).mean():+.3f} (was {(cur_[m] - OWN.act[m]).mean():+.3f}); ' + ', '.join(
        f'{g} {(own_new[m] - OWN.act[m])[OWN.grp[m] == g].mean():+.2f}' for g in ('no misses', 'missed earlier', 'on a run of misses')))
per = pd.Series((own_new - OWN.act) ** 2 - (cur_ - OWN.act) ** 2).groupby(OWN.season.values).mean()
print(f'  used: weight by tier {OWN_W}; all: bias {(own_new - OWN.act).mean():+.3f} (was {(cur_ - OWN.act).mean():+.3f}), '
      f'squared miss {per.mean():+.4f} +- {2 * per.std() / np.sqrt(len(per)):.4f} ({(per < 0).sum()} of {len(per)} seasons better)')

# held out one season at a time: games in the fantasy regular season (weeks 1-14) as the app projects them, preseason
# (rookies aren't in this population: no NFL history) and after week 6: the fit until Dec 12, 2026 (old), the Dec 12
# fit with one fixed rate (new), the same with each player's own rate drawn around it (drawn, Dec 13), and that with the
# cleared tables (cleared, since the evening of Dec 13: in season only)
print('\nAvailability, held out one season at a time (players a deep dynasty league would roster who were on a team at '
      'the checkpoint): games in weeks 1-14 (preseason) and 7-14 (after week 6, tier rates: no own record), expected minus '
      'played. old: until Dec 12, 2026; new: Dec 12, one rate for all; drawn: Dec 13, each simulated season draws the '
      f'player\'s own rate around it ({OWN_A} games\' worth); cleared: the evening of Dec 13, the next game for players with '
      'no tag from players on a team, and a reserve list\'s players out for the season more often (the same as drawn '
      'preseason)')
hold = []
for S in RSTAT_OK:                                                # 2015's roster status is incomplete (see RSTAT_OK)
    keep = set(SEASONS) - {S}
    tr = transitions(keep)
    old_av, new_av = chain(tr, None), chain(tr, 0)
    sh = status_and_healthy(keep)
    a_keep = alive[alive.season.isin(keep)]
    so_old = season_out_old(alive_all[alive_all.season.isin(keep)])
    so_new, wk1_new, res_new = start_of_season(a_keep, new_av)
    x = alive[(alive.season == S) & (alive.start != 'no team')]
    for k in (0, 6):
        xk = x if k == 0 else x[[status_at(rstat, a, b, k + 1) in ('team', 'reserve') for a, b in zip(x.player_id, x.season)]]
        actual = np.array([sum((a, b, w) in played for w in tg.get((b, team_any.get((a, b))), []) if k < w <= REG_WEEKS)
                           for a, b in zip(xk.player_id, xk.season)])
        po = predict(xk, k, False, old_av, sh[True][0], so_old)
        pn = predict(xk, k, True, new_av, sh[False][0], so_new, wk1_new, res_new)
        pd_ = predict(xk, k, True, new_av, sh[False][0], so_new, wk1_new, res_new, strength=OWN_A)
        pc_ = predict(xk, k, True, new_av, sh[False][0], so_new, wk1_new, res_new, strength=OWN_A, clr=CLEARED[S])
        hold.append(pd.DataFrame({'season': S, 'k': k, 'pos': xk.position.values, 'tier': xk.tier.values,
                                  'start': xk.start.values if k == 0 else
                                  np.where([status_at(rstat, a, b, k + 1) == 'reserve' for a, b in zip(xk.player_id, xk.season)], 'reserve',
                                           np.where([report.get((a, b, k + 1), '') != '' for a, b in zip(xk.player_id, xk.season)],
                                                    'listed', 'healthy')),
                                  'actual': actual, 'old': po, 'new': pn, 'drawn': pd_, 'cleared': pc_}))
H = pd.concat(hold, ignore_index=True)
H['start'] = H.start.replace({'Out': 'listed', 'Doubtful': 'listed', 'Questionable': 'listed'})


def hsum(g):
    out = {'n': len(g), 'played': g.actual.mean()}
    for c in ('old', 'new', 'drawn', 'cleared'):
        out[f'{c}: exp - played'] = (g[c] - g.actual).mean()
    for c in ('old', 'new', 'drawn', 'cleared'):
        out[f'{c}: sq miss'] = ((g[c] - g.actual) ** 2).mean()
    return pd.Series(out)


for k in (0, 6):
    print(f'  {"preseason" if k == 0 else "after week 6"}:')
    print(H[H.k == k].groupby(['start', 'tier']).apply(hsum, include_groups=False).round(3).to_string())
    g_ = H[H.k == k]
    for a_, b_ in (('new', 'old'), ('drawn', 'new')) + ((('cleared', 'drawn'),) if k else ()):
        per = g_.groupby('season').apply(lambda z: ((z[a_] - z.actual) ** 2).mean() - ((z[b_] - z.actual) ** 2).mean(),
                                         include_groups=False)
        print(f'  all: bias {b_} {(g_[b_] - g_.actual).mean():+.3f}, {a_} {(g_[a_] - g_.actual).mean():+.3f}; squared miss {a_} - {b_} '
              f'{per.mean():+.3f} +- {2 * per.std() / np.sqrt(len(per)):.3f} (2 se over seasons), better in {(per < 0).sum()} of {len(per)} seasons')
H.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'availability_heldout.csv.gz'), index=False)


# the fit, all seasons
tr = transitions(set(SEASONS))
avail = chain(tr, 0)
avail_final = final_week(tr, avail)
sh = status_and_healthy(set(SEASONS))
season_out, wk1_play, reserve_out = start_of_season(alive, avail)
healthy_now, return_play, reserve_now = cleared(set(SEASONS), avail)
print('\nAvailability by tier (0 = below 80% of the pool average, 1 = 80-120%, 2 = above), weeks before the final NFL '
      'week: chance of missing the next game after playing; chance of still being out after 1, 2, 3, 4, 5+ missed games')
for pos in POS:
    for t in range(3):
        a = avail[pos][t]
        h, stay = a['miss_after_play'], a['stay_out']
        share = 1 / (1 + h / (1 - np.mean(stay[:2])))
        print(f'  {pos} tier {t}: miss next {h:.1%}; still out {", ".join(f"{v:.0%}" for v in stay)}; long-run share ~{share:.0%} '
              f'(n={tr[(pos, t, 0)]["pp"] + tr[(pos, t, 0)]["pm"]})')
print(f'Final NFL week: miss after playing x {avail_final["miss_mult"]} (tiers 0-2); still out '
      f'{", ".join(f"{v:.0%}" for v in avail_final["stay_out"])}')
print('\nStarted the season healthy: no games all season (not retired), positions pooled, by tier and age:',
      '  '.join(f'tier {t}: ' + ', '.join(f'{a} {season_out["QB"][str(t)][a]:.1%}' for a in BANDS) for t in range(3)))
print('  ... chance of playing week 1 if not lost:', wk1_play, '| started it on a reserve list: no games all season, by tier:',
      alive[alive.start == 'reserve'].groupby('tier').zero.mean().round(3).to_dict(), '; beyond the chain:', reserve_out)
print('  counts:', alive.groupby(['start', 'tier']).size().unstack().to_dict('index'))
st = sh[False][1]
print('\nChance of playing given the injury report (weeks before the final one):')
print(st.round(3).to_string())
print('not listed (and played one of the last two games), by tier, until Dec 13, 2026:', sh[False][0]['healthy'])
print('since the evening of Dec 13: on a team, not listed, played the team\'s last game, by position and tier:', healthy_now)
print('Not listed, on a team, after missing the team\'s last 1, 2, 3+ games (by tier: had played that season / had not):')
for pos in POS:
    print(f'  {pos}: ' + '  '.join(f'tier {t}: ' + ', '.join(f'{v:.2f}' for v in return_play[pos]['played'][t]) + ' / '
                                   + ', '.join(f'{v:.2f}' for v in return_play[pos]['none'][t]) for t in range(3)))
print('  the chain\'s 1 - still out after 1, 2, 3 misses, for comparison: ' + '  '.join(
    f'{pos} ' + '/'.join(', '.join(f'{1 - v:.2f}' for v in avail[pos][t]['stay_out'][:3]) for t in range(3)) for pos in POS))
print('In season, on a reserve list: no more games this season beyond the chain, by tier:', reserve_now,
      f'(n={RS.groupby("tier").size().to_dict()}); own record: a miss after a game played counts, by tier:', OWN_W)
P['status_play'] = dict(sh[False][0], healthy_week1=wk1_play)
P['status_play']['healthy'] = healthy_now
P['return_play'] = return_play
P['reserve_out_now'] = reserve_now
P['own_miss_weight'] = OWN_W
P['availability'] = avail
P['availability_final'] = avail_final
P['season_out'] = season_out
P['season_out_reserve'] = reserve_out
P['own_miss_prior'] = OWN_A

# ---------------------------------------------------------------- next season: no games at all (retired or not)
C['age_band4'] = pd.cut(C.age.fillna(27), [0, 25.5, 29.5, 32.5, 99], labels=['<=25', '26-29', '30-32', '33+'])
nso = {}
print('\nNext season: chance of no games at all (retirement included), rosterable players, by tier and age:')
for pos in POS:
    x = C[(C.position == pos) & (C.season <= LAST)]
    tab = x.pivot_table(index='tier', columns='age_band4', values='zero', aggfunc='mean', observed=False)
    cnt = x.pivot_table(index='tier', columns='age_band4', values='zero', aggfunc='size', observed=False)
    nso[pos] = {str(t): {str(a): (round(float(tab.loc[t, a]), 4) if t in tab.index and pd.notna(tab.loc[t, a]) and cnt.loc[t, a] >= 15
                                  else None) for a in tab.columns} for t in range(3)}
    for t in range(3):                                   # thin cells borrow from the next younger band, then the tier below
        for a in ['<=25', '26-29', '30-32', '33+']:
            if nso[pos][str(t)][a] is None:
                prev = ['<=25', '26-29', '30-32', '33+'][max(0, ['<=25', '26-29', '30-32', '33+'].index(a) - 1)]
                nso[pos][str(t)][a] = nso[pos][str(t)][prev] if nso[pos][str(t)][prev] is not None else nso[pos][str(max(t - 1, 0))][a]
    print(' ', pos, '  '.join(f'tier {t}: ' + ', '.join(f'{a} {nso[pos][str(t)][a]:.0%}' for a in tab.columns) for t in range(3)))
P['next_season_out'] = nso


P['pool_n'] = POOL_N
P['tier_cuts'] = TIERS
P['reg_weeks'] = REG_WEEKS
P['fitted'] = {'inputs_from': FIRST, 'targets': f'2015-{LAST}', 'scoring': 'half-PPR (scale-free parameters)'}
# fitted separately, from Sleeper's past projections (fit/fit_sleeper.py, fit/fit_role.py and fit/fit_return.py, run after this): kept if
# already there
if os.path.exists(OUT):
    prev = json.load(open(OUT))
    for k in ('sleeper_next', 'sleeper_pre', 'qb_role_pre', 'depth_role_pre', 'depth_role_in', 'return_role'):
        if k in prev:
            P[k] = prev[k]
json.dump(P, open(OUT, 'w'), indent=1)
print('\nwrote', OUT)
