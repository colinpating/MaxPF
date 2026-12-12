"""Fit how much Sleeper's projection for the next game moves a player's in-season level, from Sleeper's past weekly
projections (2020-2025) against what really happened. Writes params['sleeper_next'] into maxpf/params.json (run after
fit_params.py, which keeps it).

Sleeper's numbers are first rescaled so that, by position and week, they average the same as our levels over the
players they cover (as-is, Sleeper's QBs run about 6% high in this scoring and would lift every team together); the
app rescales over the same players (every player Sleeper projects, not the league's rosters: fit/README.md). Only
players without an injury tag that week (nflverse injury report) are blended: for the others the injury model already
gives a chance of sitting, and Sleeper's number may discount the injury too.

The projections come from the "Collect Sleeper projections" GitHub job, which keeps
sleeper_projections.csv.gz and sleeper_players.csv.gz on the repo's data branch:
    git fetch origin data && git show FETCH_HEAD:sleeper_projections.csv.gz > <dir>/sleeper_projections.csv.gz
    git show FETCH_HEAD:sleeper_players.csv.gz > <dir>/sleeper_players.csv.gz

For checkpoints after weeks 3, 6, 9 and 11 of each season: the refined in-season level, and Sleeper's projection for
week k+1 rescored in the fit's half-PPR. Level for a game = (1 - w) * our level + w * Sleeper, w_next for the next
game and w_later for the games after it, only where Sleeper projects the player to play. Caveat: Sleeper keeps the
last projection before each game, so late-week news is in it; the app reads the projection when it runs.

usage: python3 -I fit/fit_sleeper.py <nflverse_data_dir> <dir with the two Sleeper files> [params.json]
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
from history import weekly, seasons, pool_means, injuries, POS
import levels as LV
from maxpf import model, usage

DATA, SDIR = sys.argv[1], sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, os.pardir, 'maxpf', 'params.json')
P = model.params()
REG, CHECKS, FIRST, LAST = 14, (3, 6, 9, 11), 2020, 2025
HALF = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
        'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2}

d = weekly(DATA, 2012, LAST)
s = seasons(d)
pm = pool_means(s)

# preseason levels: veterans held out by season, rookies from their NFL draft slot
X = pd.concat([LV.design(s, pm, S) for S in range(FIRST, LAST + 1)], ignore_index=True)
X['pred'] = np.nan
for pos in POS:
    Xp = X[X.position == pos]
    for S in sorted(Xp.season.unique()):
        th = LV.fit(Xp[Xp.season != S], pos, True)
        idx = Xp.index[Xp.season == S]
        X.loc[idx, 'pred'] = LV.predict(X.loc[idx], th, pos, True)
X['W'] = [min(a, 17) + P['preseason'][q]['d'] * min(b, 17) + P['preseason'][q]['d'] ** 2 * min(c, 17)
          for q, a, b, c in zip(X.position, X.g1, X.g2, X.g3)]
pre = X[['player_id', 'season', 'position', 'pred', 'W']].dropna().assign(rookie=False)
pl = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'position', 'rookie_season', 'draft_pick']].drop_duplicates('gsis_id')
pl = pl[pl.position.isin(POS) & pl.rookie_season.between(FIRST, LAST) & pl.draft_pick.notna()]
rk = pd.DataFrame({'player_id': pl.gsis_id.values, 'season': pl.rookie_season.astype(int).values, 'position': pl.position.values})
rk['pred'] = [model.rookie_ratio(q, k) * pm.get((y - 1, q), np.nan) for q, k, y in zip(rk.position, pl.draft_pick, rk.season)]
pre = pd.concat([pre, rk.assign(W=0.0, rookie=True)], ignore_index=True).dropna(subset=['pred'])
pre = pre[pre.pred > 0].drop_duplicates(['player_id', 'season'])
G = d[(d.week <= REG) & d.season.between(FIRST, LAST)][['player_id', 'season', 'week', 'position', 'pts', 'xpts']]

# Sleeper's projections, matched to nflverse ids and rescored in half-PPR
nf = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']]
nf['espn_id'] = [str(int(v)) if pd.notna(v) else '' for v in pd.to_numeric(nf.espn_id, errors='coerce')]
nf = nf.astype(str).replace({'None': '', 'nan': '', 'NaT': ''})
match = usage.Matcher(nf)
sp = pd.read_csv(f'{SDIR}/sleeper_players.csv.gz', dtype=str).fillna('')
gsis = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
pr = pd.read_csv(f'{SDIR}/sleeper_projections.csv.gz', dtype={'player_id': str}, low_memory=False)
pr = pr[pr.position.isin(POS) & pr.season.between(FIRST, LAST)].copy()
pr['player_id'] = pr.player_id.map(gsis)
print(f'Sleeper projection rows matched to nflverse: {pr.player_id.notna().mean():.1%}')
pr = pr.dropna(subset=['player_id'])
pr['sproj'] = sum(pd.to_numeric(pr[k], errors='coerce').fillna(0) * v for k, v in HALF.items())
pr = pr.groupby(['player_id', 'season', 'week'], as_index=False).sproj.max()

rows = []
for k in CHECKS:
    a = G[G.week <= k]
    w = 0.5 ** ((k - a.week.values) / 6.0)
    agg = a.assign(w=w, wp=w * a.pts.values, wx=w * a.xpts.values).groupby(['player_id', 'season']).agg(
        n=('pts', 'size'), sw=('w', 'sum'), swp=('wp', 'sum'), swx=('wx', 'sum')).reset_index()
    z = pre.merge(agg, on=['player_id', 'season'], how='left').fillna({'n': 0, 'sw': 1.0, 'swp': 0.0, 'swx': 0.0})
    lv = []
    for r in z.itertuples():
        games_w = r.swp / r.sw if r.n else 0.0
        q = P['inseason'][r.position]
        K = q['Kr'] if r.rookie else q['K1'] * (r.W + q['W0']) / (17 * (1 + P['preseason'][r.position]['d']) + q['W0'])
        obs = q['alpha'] * games_w + (1 - q['alpha']) * (r.swx / r.sw if r.n else 0.0)
        v = (r.n * obs + K * r.pred) / (r.n + K)
        if r.n == 0:
            v *= P['not_yet_played'][model.tier_of(r.position, r.pred, pm.get((r.season - 1, r.position), np.nan))]
        lv.append(v)
    z['level'] = lv
    fut = G[G.week > k].merge(z[['player_id', 'season', 'level']], on=['player_id', 'season'])
    fut = fut.merge(pr[pr.week == k + 1][['player_id', 'season', 'sproj']], on=['player_id', 'season'], how='left')
    fut['k'], fut['ahead'] = k, fut.week - k
    rows.append(fut)
F = pd.concat(rows, ignore_index=True)
F = F[F.level > 0.5].copy()
# injury tag for the next game; rescale Sleeper per season, checkpoint and position over the players it covers
inj = injuries(DATA, FIRST, LAST)
inj = inj[inj.report_status.isin(['Questionable', 'Doubtful', 'Out'])][['gsis_id', 'season', 'week']].drop_duplicates()
inj = inj.rename(columns={'gsis_id': 'player_id'}).assign(tagged=True)
F['wk1'] = F.k + 1
F = F.merge(inj.rename(columns={'week': 'wk1'}), on=['player_id', 'season', 'wk1'], how='left')
F['tagged'] = F.tagged.fillna(False).astype(bool)
F['ok'] = (F.sproj > 0.5) & ~F.tagged
u = F[F.ok].drop_duplicates(['player_id', 'season', 'k'])
fac = (u.groupby(['season', 'k', 'position'])['level'].sum() / u.groupby(['season', 'k', 'position'])['sproj'].sum()).rename('fac')
F = F.merge(fac.reset_index(), on=['season', 'k', 'position'], how='left')
F['S'] = np.where(F.ok, F.sproj * F.fac, F.level)                    # no usable projection: our level
print('Sleeper rescaled by (ours / Sleeper): ' + ', '.join(f'{q} {v:.2f}' for q, v in F[F.ok].groupby('position').fac.mean().items()))


def r2(y, p):
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def fitw(x, m):
    f = lambda v: ((x.pts.values[m] - ((1 - v[0]) * x.level.values[m] + v[0] * x.S.values[m])) ** 2).mean()
    return minimize(f, [0.5], bounds=[(0, 1)], method='L-BFGS-B').x[0]


out = {}
print('Held out by season, all players (no usable projection: our level): R2 for the next game, later games, and points')
print('per game over the rest of the regular season')
for pos in POS:
    x = F[F.position == pos].reset_index(drop=True)
    nx = (x.ahead == 1).values
    held = np.full(len(x), np.nan)
    for S_ in sorted(x.season.unique()):
        tr, te = (x.season != S_).values, (x.season == S_).values
        wn, wl = fitw(x, tr & nx), fitw(x, tr & ~nx)
        held[te] = np.where(nx[te], (1 - wn) * x.level.values[te] + wn * x.S.values[te], (1 - wl) * x.level.values[te] + wl * x.S.values[te])
    wn, wl = fitw(x, nx), fitw(x, ~nx)
    x['blend'] = np.where(nx, (1 - wn) * x.level + wn * x.S, (1 - wl) * x.level + wl * x.S)
    x['held'] = held
    g = x.groupby(['player_id', 'season', 'k']).agg(y=('pts', 'mean'), L=('level', 'mean'), B=('blend', 'mean'), H=('held', 'mean'),
                                                     ok=('ok', 'max'), ny=('pts', 'size'))
    g = g[g.ny >= 2]
    # the level's uncertainty with Sleeper in, relative to without: needed spread once game-to-game noise over the
    # games left is taken out, tier 1-2 players with a usable projection
    M1 = np.array([pm.get((y_ - 1, pos), np.nan) for y_ in g.index.get_level_values(1)])
    tier = np.digitize(g.L / M1, P['tier_cuts'])
    noise = np.array([P['weekly_cv'][pos][t] ** 2 for t in tier]) / g.ny.values
    m = (tier >= 1) & g.ok.values
    need = lambda col: max(((g.y.values / g[col].values - 1) ** 2)[m].mean() - noise[m].mean(), 1e-6)
    out[pos] = {'w_next': round(float(wn), 3), 'w_later': round(float(wl), 3), 'sd_scale': round(float(np.sqrt(need('B') / need('L'))), 3)}
    print(f"  {pos}: next game {r2(x.pts[nx], x.level[nx]):.3f} -> {r2(x.pts[nx], held[nx]):.3f} | later games "
          f"{r2(x.pts[~nx], x.level[~nx]):.3f} -> {r2(x.pts[~nx], held[~nx]):.3f} | rest of season {r2(g.y, g.L):.3f} -> {r2(g.y, g.H):.3f} "
          f"| {out[pos]}")

Pj = json.load(open(OUT))
Pj['sleeper_next'] = out
json.dump(Pj, open(OUT, 'w'), indent=1)
print('wrote sleeper_next to', OUT)
