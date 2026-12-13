"""Fair tests of the trade check's ideas for MaxPF's next-season player levels (Dec 1, 2026; Colin: "Can we learn anything
from our trade model that's worth incorporating into our max pf model? Again make sure don't make the mistake of comparing
old model optimized to non optimized new idea").

Every idea is fitted the same way as the current model, on the same held-out design: target seasons 2015-2025 held out
one at a time and players split into ten groups, so neither a player's own seasons nor the held-out season train his
projection (the trade check's fair_test.py design). The current model is refitted on every fold too, so it never sees the
season it's scored on (params.json was fitted on all of them). Each challenger gets its own fit, settings chosen inside the
training folds or on the other seasons, never on the season it's scored on.

What's scored, for the players a 12-team dynasty league would roster (top 48 QB, 108 RB, 120 WR, 48 TE by the current
model's level, as fit_params.py's availability fits use) and for MaxPF's own design rows (the rostered-level pool):
- points a game next season, players with 4+ games (MaxPF's yardstick: R2 and squared error);
- games next season (0 for players who didn't play), the share of their team's games;
- season points (points a game times games), what a roster gets from the player.

Two timings: inputs at the end of the base season (`full`, as fit_params.py and backtest_next.py) and the base season cut at
week 12 (`w12`, as the next-season tab runs now, in November; the trade check cuts every base season there).

Since Dec 1, 2026 also cut before week 1 and after weeks 3, 6, 9 and 15, for the app's version (fit_next.py), which is
fitted at each of them (before week 1 and week 3: the pool average is last season's, as the app does until ten players
a position have 4+ games).

usage:
  python3 -I fit/next_fair.py build <nflverse_dir> <out_dir>          # the rows, every cut
  python3 -I fit/next_fair.py run <out_dir> [full|w12|w0|w3|w6|w9|w15] # every method, held out; writes preds_<t>.parquet
  python3 -I fit/next_fair.py report <out_dir> [<cut>]
"""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
from history import weekly, seasons, pool_means, team_games, POS, POOL_N, MIN_G
import levels as L

FIRST_T, LAST_T = 2015, 2025
CUT = {'full': 99, 'w12': 12, 'w0': 0, 'w3': 3, 'w6': 6, 'w9': 9, 'w15': 15}
ROSTERABLE = {'QB': 48, 'RB': 108, 'WR': 120, 'TE': 48}
NF, SEED = 10, 2026
# The level next season is fitted per game played (Dec 13, 2026), as MaxPF's preseason level is (fit/levels.py): every
# player-season with a game, weighted by its games (capped at 17). The simulator multiplies the level by the games a
# player plays, and those who play more score more, so a level fitted to the player-season average (4+ games, each
# once) came up 2-5% short per game played next season, held out. NEXT_PER_GAME=0 fits the version before.
PER_GAME = os.environ.get('NEXT_PER_GAME', '1') != '0'


def level_rows(X):
    """The rows a level is fitted on and each one's weight (games next season, capped at 17; 1 before Dec 13)."""
    ok = X.y.notna() & (X.gy >= (1 if PER_GAME else MIN_G))
    return ok, (np.minimum(X.gy, 17.0) if PER_GAME else pd.Series(1.0, index=X.index))


def td_luck(raw, first, last):
    """Half-PPR points from touchdowns above what usage predicts, per player-game (ffopportunity)."""
    rows = []
    for y in range(first, last + 1):
        e = pd.read_parquet(f'{raw}/ep_weekly_{y}.parquet')
        e = e[e.player_id.notna()].copy()
        f = lambda c: pd.to_numeric(e[c], errors='coerce').fillna(0.0)
        e['tdl'] = 4 * (f('pass_touchdown') - f('pass_touchdown_exp')) + 6 * (f('rush_touchdown') - f('rush_touchdown_exp')) \
            + 6 * (f('rec_touchdown') - f('rec_touchdown_exp'))
        e['season'] = e.season.astype(int); e['week'] = e.week.astype(int); e['player_id'] = e.player_id.astype(str)
        rows.append(e[['season', 'week', 'player_id', 'tdl']])
    return pd.concat(rows).groupby(['season', 'week', 'player_id'], as_index=False).tdl.sum()


def usage(raw, first, last):
    cols = ['player_id', 'season', 'week', 'season_type', 'team', 'targets', 'receiving_air_yards', 'carries', 'rushing_yards',
            'attempts', 'passing_yards']
    W = []
    for y in range(first, last + 1):
        s = pd.read_parquet(f'{raw}/stats_player_week_{y}.parquet', columns=cols)
        s = s[s.season_type == 'REG'].drop(columns='season_type')
        tm = s.groupby(['team', 'week'])[['targets', 'carries', 'receiving_air_yards']].sum().add_prefix('tm_').reset_index()
        W.append(s.merge(tm, on=['team', 'week'], how='left'))
    W = pd.concat(W, ignore_index=True)
    W['player_id'] = W.player_id.astype(str); W['season'] = W.season.astype(int); W['week'] = W.week.astype(int)
    return W.drop(columns='team')


def contracts(raw):
    c = pd.read_parquet(f'{raw}/contracts.parquet', columns=['gsis_id', 'year_signed', 'years', 'value', 'apy_cap_pct', 'guaranteed', 'draft_year'])
    c = c[c.gsis_id.notna() & (c.year_signed > 1990)].copy()
    c['gsis_id'] = c.gsis_id.astype(str)
    return c.sort_values(['gsis_id', 'year_signed', 'value'])


def build(raw, out):
    d = weekly(raw, 2012, LAST_T)
    d = d.merge(td_luck(raw, 2012, LAST_T), on=['season', 'week', 'player_id'], how='left')
    d['tdl'] = d.tdl.fillna(0.0)
    U = usage(raw, 2012, LAST_T)
    d = d.merge(U, on=['player_id', 'season', 'week'], how='left')
    num = ['targets', 'receiving_air_yards', 'carries', 'rushing_yards', 'attempts', 'passing_yards', 'tm_targets', 'tm_carries', 'tm_receiving_air_yards']
    d[num] = d[num].fillna(0.0)
    tg = team_games(raw, 2012, LAST_T)
    sch = pd.read_parquet(f'{raw}/sched.parquet')
    sch = sch[(sch.game_type == 'REG') & sch.home_score.notna()]
    pf = pd.concat([sch[['season', 'week', 'home_team', 'home_score']].set_axis(['season', 'week', 'team', 'pf'], axis=1),
                    sch[['season', 'week', 'away_team', 'away_score']].set_axis(['season', 'week', 'team', 'pf'], axis=1)])
    C = contracts(raw)
    cd = {k: g[['year_signed', 'years', 'value', 'apy_cap_pct', 'guaranteed', 'draft_year']].values for k, g in C.groupby('gsis_id')}
    meta = d.drop_duplicates('player_id').set_index('player_id')[['birth_date', 'rookie_season', 'draft_round', 'draft_pick']]
    full = seasons(d)
    extra = d.groupby(['player_id', 'season']).agg(xpts=('xpts', 'sum'), tdl=('tdl', 'sum'), **{c: (c, 'sum') for c in num},
                                                  team=('team', lambda x: x.mode().iat[0])).reset_index()
    full = full.merge(extra, on=['player_id', 'season'])
    pmf, nf = pool_means(full), full[full.pool].groupby(['season', 'position']).size()
    for name, W in CUT.items():
        dc = d[d.week <= W]
        if len(dc):
            cut = seasons(dc).merge(dc.groupby(['player_id', 'season']).agg(xpts=('xpts', 'sum'), tdl=('tdl', 'sum'), **{c: (c, 'sum') for c in num},
                                    team=('team', lambda x: x.mode().iat[0])).reset_index(), on=['player_id', 'season'])
        else:                   # before week 1: no base season yet
            cut = full.iloc[:0].copy()
        # the base season's pool average so far; before ten players a position have 4+ games, the season before's (as the
        # app's M_now does)
        pm1 = pool_means(cut)
        npool = cut[cut.pool].groupby(['season', 'position']).size() if len(cut) else pd.Series(dtype=float)
        pm1 = {(s, p): (pm1[(s, p)] if npool.get((s, p), 0) >= 10 else pmf.get((s - 1, p), np.nan))
               for s in range(FIRST_T - 1, LAST_T) for p in POS}
        tpf = pf[pf.week <= W].groupby(['season', 'team']).pf.mean()
        rows = []
        for S in range(FIRST_T, LAST_T + 1):
            p1 = cut[cut.season == S - 1].set_index('player_id')
            p2 = full[full.season == S - 2].set_index('player_id')
            p3 = full[full.season == S - 3].set_index('player_id')
            cur = full[full.season == S].set_index('player_id')
            ids = (set(p1.index) | set(p2.index) | set(p3.index))
            design = set(p1[p1.pool].index) | set(p2[p2.pool].index.difference(p1[p1.g >= MIN_G].index))
            for pid in ids:
                r = {'player_id': pid, 'season': S, 'design': pid in design}
                pos = None
                for j, P in ((1, p1), (2, p2), (3, p3)):
                    if pid in P.index:
                        x = P.loc[pid]
                        pos = pos or x.position
                        r[f'p{j}'], r[f'g{j}'] = float(x.ppg), float(min(x.g, 17))
                        r[f'x{j}'] = float(x.xpts) / float(x.g)
                        r[f'tdl{j}'] = float(x.tdl) / float(x.g)
                        for c in num:
                            r[f'{c}{j}'] = float(x[c])
                        tw = tg.get((S - j, x.team), [])
                        r[f'tg{j}'] = float(len([w for w in tw if w <= (W if j == 1 else 99)]))
                        if j == 1:
                            r['team1'] = x.team
                    else:
                        r[f'p{j}'], r[f'g{j}'], r[f'x{j}'], r[f'tdl{j}'] = 0.0, 0.0, 0.0, 0.0
                        for c in num:
                            r[f'{c}{j}'] = 0.0
                        r[f'tg{j}'] = np.nan
                if pos not in POS:
                    continue
                r['position'] = pos
                m = meta.loc[pid]
                r['age'] = (pd.Timestamp(f'{S}-09-01') - m.birth_date).days / 365.25 if pd.notna(m.birth_date) else np.nan
                r['rookie'] = float(m.rookie_season) if pd.notna(m.rookie_season) else np.nan
                r['pick'] = float(m.draft_pick) if pd.notna(m.draft_pick) else np.nan
                r['round'] = float(m.draft_round) if pd.notna(m.draft_round) else np.nan
                r['M'] = float(pm1.get((S - 1, pos), np.nan))
                r['tm_ppg'] = float(tpf.get((S - 1, r.get('team1')), np.nan)) if r.get('team1') else np.nan
                v = cd.get(pid)
                if v is not None and (v[:, 0] <= S - 1).any():
                    c = v[v[:, 0] <= S - 1][-1]
                    r['c_apy'], r['c_left'] = c[3], float(np.clip(c[0] + c[1] - 1 - (S - 1), -1, 6))
                    r['c_rookie'] = float(c[0] == c[5]); r['c_gtd'] = c[4] / c[2] if c[2] and c[2] > 0 else np.nan
                else:
                    r['c_apy'] = r['c_left'] = r['c_rookie'] = r['c_gtd'] = np.nan
                if pid in cur.index:
                    x = cur.loc[pid]
                    r['y'], r['gy'], r['pts_y'] = float(x.ppg), float(x.g), float(x.pts)
                    r['tg_y'] = float(len(tg.get((S, x.team), []))) or 17.0
                else:
                    r['y'], r['gy'], r['pts_y'] = np.nan, 0.0, 0.0
                    r['tg_y'] = 16.0 if S <= 2020 else 17.0
                rows.append(r)
        R = pd.DataFrame(rows)
        R['yrs'] = R.season - R.rookie
        R.to_parquet(os.path.join(out, f'rows_{name}.parquet'))
        print(name, len(R), 'rows;', int(R.design.sum()), 'design rows;', int((R.design & (R.gy >= MIN_G)).sum()), 'design rows with 4+ games')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'build':
        os.makedirs(sys.argv[3], exist_ok=True)
        build(sys.argv[2], sys.argv[3])


# ---------------------------------------------------------------- held-out runs
FEATS = ['lvl', 'p1', 'p2', 'p3', 'g1', 'g2', 'g3', 'x1', 'x2', 'x3', 'tdl1', 'tdl2', 'tdl3', 'age', 'yrs', 'logpick', 'round',
         'a1', 'a2', 'a3', 'aw', 'wg', 'tgt_pg', 'car_pg', 'air_pg', 'rush_pg', 'att_pg', 'pyd_pg', 'tshare', 'rshare', 'ashare',
         'c_apy', 'c_left', 'c_rookie', 'c_gtd', 'tm_ppg', 'posc']
SET = dict(objective='regression', learning_rate=0.03, n_estimators=400, num_leaves=15, min_child_samples=40, subsample=0.8,
           subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0)


def prep(R):
    """Scale-free features (points as a share of the position's pool average, M), as MaxPF's parameters are."""
    R = R.copy()
    for j in (1, 2, 3):
        R[f'a{j}'] = np.where(R[f'tg{j}'] > 0, R[f'g{j}'] / R[f'tg{j}'], np.nan)
    w = np.array([1.0, 0.5, 0.25])
    G = R[['g1', 'g2', 'g3']].values * w
    R['wg'] = G.sum(1)
    tgw = np.nan_to_num(R[['tg1', 'tg2', 'tg3']].values) * w * (R[['tg1', 'tg2', 'tg3']].notna().values)
    R['aw'] = np.where(tgw.sum(1) > 0, (R[['g1', 'g2', 'g3']].values * w).sum(1) / np.where(tgw.sum(1) > 0, tgw.sum(1), 1), np.nan)
    # usage, 3:2:1 by games like the trade check's boosted model
    wu = np.array([3.0, 2.0, 1.0])
    def wsum(c):
        return (R[[f'{c}1', f'{c}2', f'{c}3']].values * wu).sum(1)
    n = np.maximum((R[['g1', 'g2', 'g3']].values * wu).sum(1), 1e-9)
    for c, k in (('targets', 'tgt_pg'), ('carries', 'car_pg'), ('receiving_air_yards', 'air_pg'), ('rushing_yards', 'rush_pg'),
                 ('attempts', 'att_pg'), ('passing_yards', 'pyd_pg')):
        R[k] = wsum(c) / n
    R['tshare'] = wsum('targets') / np.maximum(wsum('tm_targets'), 1e-9)
    R['rshare'] = wsum('carries') / np.maximum(wsum('tm_carries'), 1e-9)
    R['ashare'] = wsum('receiving_air_yards') / np.maximum(np.abs(wsum('tm_receiving_air_yards')), 1e-9)
    for c in ('p1', 'p2', 'p3', 'x1', 'x2', 'x3', 'tdl1', 'tdl2', 'tdl3'):
        R[c] = R[c] / R.M
    R['logpick'] = np.log(R.pick.fillna(300).clip(1, 300))
    R['round'] = R['round'].fillna(8)
    R['posc'] = R.position.map({p: i for i, p in enumerate(POS)})
    R['grp'] = R.player_id.map(dict(zip(np.sort(R.player_id.unique()), np.random.default_rng(SEED).integers(0, NF, R.player_id.nunique()))))
    # who a 12-team dynasty league would roster: top N a position by recent points a game (1 : 0.5 : 0.25 by games, 4+
    # weighted games), the same rows for every method
    raw = (R[['p1', 'p2', 'p3']].values * G).sum(1) / np.maximum(G.sum(1), 1e-9)
    R['raw'] = np.where(G.sum(1) >= 4, raw, np.nan)
    R['rk'] = R.groupby(['season', 'position']).raw.rank(ascending=False, method='first')
    R['roster'] = R.rk <= R.position.map(ROSTERABLE)
    return R


def lev_fit(X, pos, td=False):
    """MaxPF's preseason level (levels.py), optionally with touchdowns over expectation taken off each season's points a game
    at a fitted weight (the trade check's touchdowns at usage)."""
    from scipy.optimize import least_squares
    ok, g = level_rows(X)
    X, g = X[ok], g[ok].values
    w = np.sqrt(g / g.mean())                                # squared misses weighted by games, scaled to average 1
    n_age = 1 + len(L.KNOTS[pos])
    th0 = np.r_[np.log(0.5), np.log(6.0), 0.8, np.zeros(n_age), [0.5] if td else []]
    def res(th):
        r = (lev_pred(X, th, pos, td) - X.y.values / X.M.values) * w
        return np.r_[r, L.RIDGE * np.asarray(th[4:3 + n_age])]
    lo = np.r_[np.log(0.05), np.log(0.5), 0.1, -np.inf * np.ones(n_age), [0.0] if td else []]
    hi = np.r_[np.log(1.5), np.log(40.0), 1.0, np.inf * np.ones(n_age), [1.0] if td else []]
    return least_squares(res, np.clip(th0, lo + 1e-9, hi - 1e-9), bounds=(lo, hi), method='trf').x


def lev_pred(X, th, pos, td=False):
    """Level as a share of M (the rows' p_j are already shares of M)."""
    n_age = 1 + len(L.KNOTS[pos])
    d, K0, m = np.exp(th[0]), np.exp(th[1]), th[2]
    w = np.column_stack([X.g1, d * X.g2, d * d * X.g3])
    p = np.column_stack([X.p1, X.p2, X.p3])
    if td:
        p = p - th[3 + n_age] * np.column_stack([X.tdl1, X.tdl2, X.tdl3])
    base = ((w * p).sum(1) + K0 * m) / (w.sum(1) + K0)
    return np.asarray(base) * np.exp(L.age_basis(X.age.fillna(L.AGE_C), pos) @ np.asarray(th[3:3 + n_age]))


def run(out, timing):
    import lightgbm as lgb
    R = prep(pd.read_parquet(os.path.join(out, f'rows_{timing}.parquet')))
    full_rows = prep(pd.read_parquet(os.path.join(out, 'rows_full.parquet'))) if timing != 'full' else R
    for c in ('inc', 'inc_full', 'td', 'gbm', 'gbm_t', 'g_inc', 'g_dur', 'g_gbm', 'p0_inc', 'p0_dur'):
        R[c] = np.nan
    folds = [(S, g) for S in range(FIRST_T, LAST_T + 1) for g in range(NF)]
    TIERS = [0.8, 1.2]
    for k, (S, g) in enumerate(folds):
        tr = (R.season != S) & (R.grp != g)
        te = (R.season == S) & (R.grp == g)
        if not te.any():
            continue
        # the current model (fitted on MaxPF's design rows, as fit_params.py) and the touchdowns-at-usage version
        lvl = pd.Series(np.nan, index=R.index)
        for pos in POS:
            mtr = tr & (R.position == pos) & R.design
            mte = te & (R.position == pos)
            th = lev_fit(R[mtr], pos)
            sel = (tr | te) & (R.position == pos)
            lvl[sel] = lev_pred(R[sel], th, pos)
            R.loc[mte, 'inc'] = lvl[mte]
            th2 = lev_fit(R[mtr], pos, td=True)
            R.loc[mte, 'td'] = lev_pred(R[mte], th2, pos, td=True)
            if timing != 'full':      # the current params (fitted on end-of-season inputs) applied to the cut inputs
                ftr = (full_rows.season != S) & (full_rows.grp != g) & (full_rows.position == pos) & full_rows.design
                th3 = lev_fit(full_rows[ftr], pos)
                R.loc[mte, 'inc_full'] = lev_pred(R[mte], th3, pos)
        # the in-fold level as a feature (rows outside this fold's training get it from the fold's fit)
        X = R.assign(lvl=lvl)
        ok, gw = level_rows(X)
        ok = tr & ok
        for name, obj in (('gbm', 'regression'), ('gbm_t', 'tweedie')):
            st = dict(SET, objective=obj, **({'tweedie_variance_power': 1.3} if obj == 'tweedie' else {}))
            yy = X.loc[ok, 'y'] / X.loc[ok, 'M']
            mdl = lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **st).fit(
                X.loc[ok, FEATS], yy.clip(lower=0) if obj == 'tweedie' else yy, sample_weight=gw[ok].values)
            R.loc[te, name] = np.maximum(0, mdl.predict(X.loc[te, FEATS]))
        # games: the current structure (position x tier x age band: no games at all; share of the team's games otherwise),
        # with the player's own availability (logistic and linear by position), and a boosted model on the share
        X['tier'] = np.digitize(X.lvl, TIERS)
        X['band'] = pd.cut(X.age.fillna(27), [0, 25.5, 29.5, 32.5, 99], labels=False)
        X['zero'] = (X.gy == 0).astype(float)
        X['share'] = np.where(X.gy > 0, X.gy / X.tg_y, np.nan)
        trr = tr & X.roster
        p0 = X[trr].groupby(['position', 'tier', 'band']).zero.mean()
        p0p = X[trr].groupby(['position', 'tier']).zero.mean()
        sh = X[trr & (X.gy > 0)].groupby(['position', 'tier']).share.mean()
        def inc_g(Z):
            a = np.array([p0.get((p, t, b), p0p.get((p, t), 0.1)) for p, t, b in zip(Z.position, Z.tier, Z.band)])
            s = np.array([sh.get((p, t), 0.8) for p, t in zip(Z.position, Z.tier)])
            return (1 - a) * s * Z.tg_y.values
        R.loc[te, 'g_inc'] = inc_g(X[te])
        R.loc[te, 'p0_inc'] = [p0.get((p, t_, b), p0p.get((p, t_), 0.1)) for p, t_, b in zip(X[te].position, X[te].tier, X[te].band)]
        from sklearn.linear_model import LogisticRegression, LinearRegression
        def dmat(Z):
            M_ = pd.get_dummies(Z[['tier', 'band']].astype(str)).astype(float)
            M_['aw'] = Z.aw.fillna(Z.aw.median() if Z.aw.notna().any() else 0.8).values
            M_['lwg'] = np.log1p(Z.wg.values)
            return M_
        for pos in POS:
            a, b = trr & (X.position == pos), te & (X.position == pos)
            if not b.any():
                continue
            Da, Db = dmat(X[a]), dmat(X[b]).reindex(columns=dmat(X[a]).columns, fill_value=0.0)
            lr = LogisticRegression(C=1.0, max_iter=2000).fit(Da, X.loc[a, 'zero'])
            pz = lr.predict_proba(Db)[:, 1]
            pos_sh = a & (X.gy > 0)
            Dc = dmat(X[pos_sh]).reindex(columns=Da.columns, fill_value=0.0)
            ln = LinearRegression().fit(Dc, X.loc[pos_sh, 'share'])
            R.loc[b, 'g_dur'] = (1 - pz) * np.clip(ln.predict(Db), 0.05, 1.0) * X.loc[b, 'tg_y'].values
            R.loc[b, 'p0_dur'] = pz
        okg = tr & X.roster
        mg = lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7, **SET).fit(X.loc[okg, FEATS], X.loc[okg, 'gy'] / X.loc[okg, 'tg_y'])
        R.loc[te, 'g_gbm'] = np.clip(mg.predict(X.loc[te, FEATS]), 0, 1) * X.loc[te, 'tg_y']
        if k % 22 == 0:
            print(f'fold {k + 1}/{len(folds)}', flush=True)
    # back to points a game
    for c in ('inc', 'inc_full', 'td', 'gbm', 'gbm_t'):
        R[c] = R[c] * R.M
    keep = ['player_id', 'season', 'position', 'design', 'roster', 'grp', 'age', 'yrs', 'round', 'pick', 'M', 'y', 'gy', 'pts_y', 'tg_y',
            'p1', 'g1', 'p2', 'g2', 'p3', 'g3', 'aw', 'wg', 'inc', 'inc_full', 'td', 'gbm', 'gbm_t', 'g_inc', 'g_dur', 'g_gbm', 'p0_inc', 'p0_dur', 'tier']
    R['tier'] = np.digitize(R.inc / R.M, TIERS)
    R[keep].to_parquet(os.path.join(out, f'preds_{timing}.parquet'))
    print('wrote', os.path.join(out, f'preds_{timing}.parquet'))


if __name__ == '__main__' and sys.argv[1] == 'run':
    run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'full')
