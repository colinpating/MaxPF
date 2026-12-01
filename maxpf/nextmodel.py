"""Next season's player inputs from the model fit/fit_next.py fitted (next_params.json, next_trees.json.gz). What the fair
tests in fit/README.md ("What the trade check teaches the next-season projection") found worth adding:

- level: half MaxPF's preseason form, with touchdowns at usage (each season's points a game less a fitted share of its
  touchdowns over what his targets, carries and throws usually produce), half a boosted model that also sees usage, team
  scoring, draft slot and contract. Both are fitted for the point of the season the app runs at.
- availability: the chance of no games next season and his games from the player's own record (games over his teams'
  games, last three seasons) and his draft slot and NFL years, each mixed with a boosted model.

The boosted models were fitted in nflverse half-PPR, so a player's boosted level comes over to league scoring through his
plain preseason form in both scorings (league over half-PPR); the touchdown form is computed in league scoring directly.

Data (the files the fit used, as CSV where nflverse has one): weekly player stats and ffopportunity's usage-based expected
points for this season so far and the two before, the schedule, OverTheCap contracts (parquet only: needs pyarrow), the
players file. Whatever is missing falls back: no contracts or trees, the touchdown form and own availability alone; no
stats, the preseason form (nextseason.build).
"""
import gzip
import io
import json
import os
from functools import lru_cache

import numpy as np
import pandas as pd

from . import usage

HERE = os.path.dirname(os.path.abspath(__file__))
REL = 'https://github.com/nflverse/nflverse-data/releases/download'
STATS_URL = REL + '/stats_player/stats_player_week_{season}.csv'
CONTRACTS_URL = REL + '/contracts/historical_contracts.parquet'
POS = ('QB', 'RB', 'WR', 'TE')
USE = ['targets', 'receiving_air_yards', 'carries', 'rushing_yards', 'attempts', 'passing_yards']
TM = ['tm_targets', 'tm_carries', 'tm_receiving_air_yards']
STATS_COLS = ['player_id', 'position', 'season', 'week', 'season_type', 'team', 'fantasy_points', 'fantasy_points_ppr'] + USE
TEAM_GAMES = 17                        # next season's games a team


@lru_cache(maxsize=1)
def params():
    with open(os.path.join(HERE, 'next_params.json')) as f:
        return json.load(f)


@lru_cache(maxsize=1)
def trees():
    with gzip.open(os.path.join(HERE, 'next_trees.json.gz'), 'rt') as f:
        T = json.load(f)
    return {c: {k: _arrays(v) for k, v in d.items()} for c, d in T.items()}


def _arrays(ts):
    return [{k: np.asarray(v, float if k in ('t', 'v') else int) for k, v in t.items()} for t in ts]


def forest(ts, X):
    """Sum of the trees' outputs for each row of X: LightGBM's prediction for a regression model, missing values
    included (a NaN goes the side the tree learned for it; where the tree saw none, it counts as 0)."""
    X = np.asarray(X, float)
    out = np.zeros(len(X))
    for t in ts:
        out += _tree(t, X)
    return out


def _tree(t, X):
    v = t['v']
    if not len(t['f']):
        return np.full(len(X), v[0])
    f, th, dl, mt, lc, rc = t['f'], t['t'], t['d'].astype(bool), t['m'], t['l'], t['r']
    res = np.empty(len(X))
    idx, node = np.arange(len(X)), np.zeros(len(X), int)
    while len(idx):
        x = X[idx, f[node]]
        nan = np.isnan(x)
        x = np.where(nan & (mt[node] != 2), 0.0, x)
        miss = ((mt[node] == 1) & (np.abs(x) <= 1e-35)) | ((mt[node] == 2) & nan)
        nxt = np.where(np.where(miss, dl[node], x <= th[node]), lc[node], rc[node])
        leaf = nxt < 0
        res[idx[leaf]] = v[~nxt[leaf]]
        idx, node = idx[~leaf], nxt[~leaf]
    return res


# ---------------------------------------------------------------- data
def _csv(url, name, fetch, max_age, **kw):
    return pd.read_csv(io.BytesIO(usage._cached(url, name, max_age, fetch)), low_memory=False, **kw)


def load(season, week, fetch=None, fetch_csv=None):
    """The files for base season `season` (to `week`) and the two seasons before it: {'stats', 'ep', 'games',
    'contracts', 'players'}. A file that can't be had is None (the base season's before week 1 isn't needed)."""
    from . import schedule
    D = {}
    st, ep = [], []
    for y in (season - 2, season - 1, season):
        age = 6 * 3600 if y == season else 7 * 86400
        if y == season and week <= 0:
            continue
        st.append(_csv(STATS_URL.format(season=y), f'stats_player_week_{y}.csv', fetch, age, usecols=STATS_COLS))
        try:
            ep.append(_csv(usage.EP_URL.format(season=y), f'ep_weekly_{y}.csv', fetch, age))
        except Exception:      # usage file missing or late: expected points = actual, no touchdown adjustment that season
            pass
    D['stats'] = pd.concat(st, ignore_index=True)
    D['ep'] = pd.concat(ep, ignore_index=True) if ep else None
    D['games'] = schedule.games(fetch_csv)
    try:
        raw = usage._cached(CONTRACTS_URL, 'historical_contracts.parquet', 86400, fetch)
        D['contracts'] = pd.read_parquet(io.BytesIO(raw), columns=['gsis_id', 'year_signed', 'years', 'value', 'apy_cap_pct',
                                                                    'guaranteed', 'draft_year'])
    except Exception:          # no pyarrow, or the file: the boosted models need it
        D['contracts'] = None
    raw = usage._cached(usage.PLAYERS_URL, 'nflverse_players.csv', 24 * 3600, fetch)
    D['players'] = pd.read_csv(io.BytesIO(raw), usecols=['gsis_id', 'birth_date', 'rookie_season', 'draft_round', 'draft_pick'],
                               low_memory=False)
    return D


def td_luck(ep, scoring):
    """Points from touchdowns above what usage predicts, per row of ffopportunity weekly data, in this scoring."""
    f = lambda c: pd.to_numeric(ep[c], errors='coerce').fillna(0.0).to_numpy(float) if c in ep else np.zeros(len(ep))
    return (float(scoring.get('pass_td') or 0) * (f('pass_touchdown') - f('pass_touchdown_exp'))
            + float(scoring.get('rush_td') or 0) * (f('rush_touchdown') - f('rush_touchdown_exp'))
            + float(scoring.get('rec_td') or 0) * (f('rec_touchdown') - f('rec_touchdown_exp')))


def _ep_frame(ep):
    keep = ['position'] + [c for col, _ in usage.COMPONENTS for c in (col, f'{col}_exp')]
    e = ep.loc[ep.player_id.notna(), [c for c in keep if c in ep]].copy()
    e.insert(0, 'player_id', ep.loc[ep.player_id.notna(), 'player_id'].astype(str))
    e.insert(1, 'season', pd.to_numeric(ep.loc[ep.player_id.notna(), 'season'], errors='coerce'))
    e.insert(2, 'week', pd.to_numeric(ep.loc[ep.player_id.notna(), 'week'], errors='coerce'))
    return e[e.season.notna() & e.week.notna()].astype({'season': int, 'week': int}).copy()


def weekly_half(D):
    """One row per player-game with a stat line (QB, RB, WR, TE, regular season), as fit/history.py's weekly() and
    next_fair.build: half-PPR points, expected points, touchdowns over expectation, usage and the team's usage."""
    s = D['stats'].copy()
    s = s[s.season_type == 'REG']
    s['season'] = s.season.astype(int); s['week'] = s.week.astype(int); s['player_id'] = s.player_id.astype(str)
    s[USE] = s[USE].apply(pd.to_numeric, errors='coerce').fillna(0.0)
    tm = s.groupby(['season', 'team', 'week'])[['targets', 'carries', 'receiving_air_yards']].sum().add_prefix('tm_').reset_index()
    s = s[s.position.isin(POS)].merge(tm, on=['season', 'team', 'week'], how='left')
    s[TM] = s[TM].fillna(0.0)
    s['pts'] = (pd.to_numeric(s.fantasy_points, errors='coerce') + pd.to_numeric(s.fantasy_points_ppr, errors='coerce')) / 2
    if D.get('ep') is not None and len(D['ep']):
        e = _ep_frame(D['ep'])
        e['luck'] = usage.luck(e, usage.HALF_PPR)
        e['tdl'] = td_luck(e, usage.HALF_PPR)
        e = e.groupby(['season', 'week', 'player_id'], as_index=False)[['luck', 'tdl']].sum()
        s = s.merge(e, on=['season', 'week', 'player_id'], how='left')
    else:
        s['luck'], s['tdl'] = np.nan, np.nan
    s['xpts'] = s.pts - s.luck.fillna(0.0)
    s['tdl'] = s.tdl.fillna(0.0)
    return s.sort_values(['season', 'week']).reset_index(drop=True)


def _seasons(d):
    """Player-season totals (fit/history.py's seasons(), plus the sums next_fair.build adds)."""
    pn = params()['pool_n']
    g = d.groupby(['player_id', 'season'])
    s = g.agg(position=('position', 'last'), g=('pts', 'size'), ppg=('pts', 'mean'), xpts=('xpts', 'sum'), tdl=('tdl', 'sum'),
              **{c: (c, 'sum') for c in USE + TM}, team=('team', lambda x: x.mode().iat[0])).reset_index()
    s['rk'] = s[s.g >= params()['min_g']].groupby(['season', 'position']).ppg.rank(ascending=False, method='first')
    s['pool'] = s.rk <= s.position.map(pn)
    return s


def rows(D, S0, W, pos_of=None):
    """next_fair.build's rows for target season S0 + 1, from base season S0 cut after week W: one per player with a stat
    line in S0 (to week W), S0 - 1 or S0 - 2, indexed by GSIS id. pos_of: {GSIS id: position} to use instead of
    nflverse's (the league's own)."""
    d = weekly_half(D)
    full = _seasons(d[d.season < S0])
    cut = _seasons(d[(d.season == S0) & (d.week <= W)]) if ((d.season == S0) & (d.week <= W)).any() else full.iloc[:0]
    # the base season's pool average so far; until ten players a position have 4+ games, the season before's
    M = {}
    for p in POS:
        c = cut[(cut.position == p) & cut.pool]
        f = full[(full.season == S0 - 1) & (full.position == p) & full.pool]
        M[p] = float(c.ppg.mean()) if len(c) >= 10 else float(f.ppg.mean()) if len(f) else np.nan
    G = D['games']
    G = G[G.game_type == 'REG']
    tg = {}
    for side in ('home_team', 'away_team'):
        for (y, t), w in G[G.season.between(S0 - 2, S0)].groupby(['season', side]).week:
            tg.setdefault((int(y), t), set()).update(int(x) for x in w)
    played = G[(G.season == S0) & G.home_score.notna() & (G.week <= W)]
    pf = pd.concat([played[['home_team', 'home_score']].set_axis(['team', 'pf'], axis=1),
                    played[['away_team', 'away_score']].set_axis(['team', 'pf'], axis=1)]).groupby('team').pf.mean()
    per = {1: cut, 2: full[full.season == S0 - 1], 3: full[full.season == S0 - 2]}
    ids = sorted(set().union(*[set(x.player_id) for x in per.values()]))
    R = pd.DataFrame(index=pd.Index(ids, name='player_id'))
    R['position'] = None
    for j in (3, 2, 1):                                     # the most recent season's position wins
        x = per[j].set_index('player_id')
        R.loc[x.index, 'position'] = x.position
    for j in (1, 2, 3):
        x = per[j].set_index('player_id').reindex(R.index)
        has = x.g.notna()
        R[f'p{j}'] = x.ppg.where(has, 0.0)
        R[f'g{j}'] = np.minimum(x.g, 17).where(has, 0.0)
        R[f'x{j}'] = (x.xpts / x.g).where(has, 0.0)
        R[f'tdl{j}'] = (x.tdl / x.g).where(has, 0.0)
        for c in USE + TM:
            R[f'{c}{j}'] = x[c].where(has, 0.0)
        y = S0 + 1 - j
        R[f'tg{j}'] = [float(len([w for w in tg.get((y, t), ()) if w <= (W if j == 1 else 99)])) if h else np.nan
                       for t, h in zip(x.team, has)]
        if j == 1:
            R['team1'] = x.team
    if pos_of:
        R['position'] = [pos_of.get(i, p) for i, p in zip(R.index, R.position)]
    R = R[R.position.isin(POS)]
    pl = D['players'].dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id').reindex(R.index)
    bd = pd.to_datetime(pl.birth_date, errors='coerce')
    R['age'] = (pd.Timestamp(f'{S0 + 1}-09-01') - bd).dt.days / 365.25
    R['rookie'] = pd.to_numeric(pl.rookie_season, errors='coerce')
    R['pick'] = pd.to_numeric(pl.draft_pick, errors='coerce')
    R['round'] = pd.to_numeric(pl.draft_round, errors='coerce')
    R['M'] = R.position.map(M)
    R['tm_ppg'] = R.team1.map(pf).astype(float)
    for c in ('c_apy', 'c_left', 'c_rookie', 'c_gtd'):
        R[c] = np.nan
    C = D.get('contracts')
    if C is not None:
        C = C[C.gsis_id.notna() & (C.year_signed > 1990) & (C.year_signed <= S0)].copy()
        C['gsis_id'] = C.gsis_id.astype(str)
        c = C.sort_values(['gsis_id', 'year_signed', 'value']).groupby('gsis_id').tail(1).set_index('gsis_id').reindex(R.index)
        R['c_apy'] = c.apy_cap_pct
        R['c_left'] = np.clip(c.year_signed + c.years - 1 - S0, -1, 6)
        R['c_rookie'] = np.where(c.year_signed.notna(), (c.year_signed == c.draft_year).astype(float), np.nan)
        R['c_gtd'] = np.where(c.value > 0, c.guaranteed / c.value.where(c.value > 0), np.nan)
    R['yrs'] = (S0 + 1) - R.rookie
    return R


def features(R):
    """next_fair.prep's features (scale-free: points as a share of the position's pool average, M)."""
    R = R.copy()
    for j in (1, 2, 3):
        R[f'a{j}'] = np.where(R[f'tg{j}'] > 0, R[f'g{j}'] / R[f'tg{j}'], np.nan)
    w = np.array([1.0, 0.5, 0.25])
    Gw = R[['g1', 'g2', 'g3']].to_numpy(float) * w
    R['wg'] = Gw.sum(1)
    tgv = R[['tg1', 'tg2', 'tg3']]
    tgw = np.nan_to_num(tgv.to_numpy(float)) * w * tgv.notna().to_numpy()
    R['aw'] = np.where(tgw.sum(1) > 0, Gw.sum(1) / np.where(tgw.sum(1) > 0, tgw.sum(1), 1), np.nan)
    wu = np.array([3.0, 2.0, 1.0])

    def wsum(c):
        return (R[[f'{c}1', f'{c}2', f'{c}3']].to_numpy(float) * wu).sum(1)
    n = np.maximum((R[['g1', 'g2', 'g3']].to_numpy(float) * wu).sum(1), 1e-9)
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
    return R


# ---------------------------------------------------------------- the models
def level_share(p, g, tdl, age, prm, pos):
    """MaxPF's preseason form as a share of the pool average: p, g, tdl (n, 3) for 1-3 seasons back (shares of M, games
    capped at 17), touchdowns over expectation taken off at the fitted share prm['td']."""
    P = params()
    d, K0, m = prm['d'], prm['K0'], prm['m']
    w = np.asarray(g, float) * np.array([1.0, d, d * d])
    q = np.asarray(p, float) - prm['td'] * np.asarray(tdl, float)
    base = ((w * q).sum(1) + K0 * m) / (w.sum(1) + K0)
    a = np.clip(np.where(np.isfinite(age), age, P['age_center']), 18.0, 45.0)
    basis = np.column_stack([a - P['age_center']] + [np.maximum(a - k, 0) for k in P['age_knots'][pos]])
    return base * np.exp(basis @ np.asarray(prm['age_coef']))


def _avail_design(cols, tier, band, aw, wg, fill, lp, y12):
    out = np.zeros((len(tier), len(cols)))
    for i, c in enumerate(cols):
        if c.startswith('tier_'):
            out[:, i] = (tier.astype(str) == c[5:])
        elif c.startswith('band_'):
            out[:, i] = (band.astype(str) == c[5:])
        elif c == 'aw':
            out[:, i] = np.where(np.isfinite(aw), aw, fill)
        elif c == 'lwg':
            out[:, i] = np.log1p(wg)
        elif c == 'lp':
            out[:, i] = lp
        elif c == 'y12':
            out[:, i] = y12
        elif c == 'lp_y12':
            out[:, i] = lp * y12
        else:
            raise ValueError(f'unknown availability column {c}')
    return out


def cut_predict(F, cut, with_trees=True):
    """For feature rows F (features(rows(...))), one cut's models: plain form (share of M), boosted level (share of M),
    chance of no games from his own availability and draft slot (p0_dur) and from the boosted classifier (p0_gbm), games
    from each (of a 17-game season)."""
    P = params()
    c = P['by_cut'][cut]
    out = pd.DataFrame(index=F.index)
    lvl = np.full(len(F), np.nan)
    for pos in POS:
        m = (F.position == pos).to_numpy()
        if m.any():
            Z = F[m]
            lvl[m] = level_share(Z[['p1', 'p2', 'p3']], Z[['g1', 'g2', 'g3']], np.zeros((m.sum(), 3)), Z.age.to_numpy(float),
                                 c['level'][pos]['plain'], pos)
    out['lvl'] = lvl
    F = F.assign(lvl=lvl)
    X = F[P['features']].to_numpy(float)
    T = trees()[cut] if with_trees else None
    out['gbm'] = np.maximum(0, forest(T['level'], X)) if T else np.nan
    out['g_gbm'] = np.clip(forest(T['games'], X), 0, 1) * TEAM_GAMES if T else np.nan
    out['p0_gbm'] = 1 / (1 + np.exp(-forest(T['zero'], X))) if T else np.nan
    tier = np.digitize(lvl, P['tiers'])
    band = pd.cut(F.age.fillna(27), P['bands'], labels=False).to_numpy()
    lp = F.logpick.to_numpy(float)
    y12 = (F.yrs.fillna(5).to_numpy(float) <= 2).astype(float)
    p0, g_dur = np.full(len(F), np.nan), np.full(len(F), np.nan)
    for pos in POS:
        m = (F.position == pos).to_numpy()
        if not m.any():
            continue
        a = c['avail'][pos]
        Xd = _avail_design(a['cols'], tier[m], band[m], F.aw.to_numpy(float)[m], F.wg.to_numpy(float)[m], a['aw_fill'],
                           lp[m], y12[m])
        z = Xd @ np.asarray(a['zero']['coef']) + a['zero']['intercept']
        p0[m] = 1 / (1 + np.exp(-z))
        sh = np.clip(Xd @ np.asarray(a['share']['coef']) + a['share']['intercept'], 0.05, 1.0)
        g_dur[m] = (1 - p0[m]) * sh * TEAM_GAMES
    out['p0_dur'], out['g_dur'] = p0, g_dur
    return out


def bracket(week):
    """The two fitted cuts around `week` (0 = before week 1, 18 = after the season) and the weight on the second."""
    cuts = sorted(params()['cuts'].items(), key=lambda kv: kv[1])
    w = float(np.clip(week, 0, 18))
    for (a, wa), (b, wb) in zip(cuts, cuts[1:]):
        if wa <= w <= wb:
            return a, b, (w - wa) / (wb - wa) if wb > wa else 0.0
    return cuts[-1][0], cuts[-1][0], 0.0


def project(entries, season, week, scoring, M_league, D, pos_of=None):
    """Next season (season + 1) for league players. entries: [{'pid', 'pos', 'gsis', 'age' (at this season's Sept 1),
    'hist' ([(league points a game, games)] for 1 and 2 seasons back), 'c', 'n' (this season so far)}]; M_league:
    {pos: this season's pool average in league scoring}. Returns ({pid: {...}}, notes)."""
    P = params()
    notes = []
    a, b, t = bracket(week)
    R = rows(D, season, week, pos_of=pos_of)
    F = features(R)
    trees_ok = D.get('contracts') is not None
    if not trees_ok:
        notes.append("Contracts file unavailable (it needs pyarrow), so next season's levels use the touchdown-adjusted "
                     'form alone and games the players’ own availability alone.')
    pred = {k: cut_predict(F, k, with_trees=trees_ok) for k in {a, b}}
    # touchdowns over expectation in league scoring, per player-season (the base season to `week`)
    tdl = {}
    if D.get('ep') is not None and len(D['ep']):
        e = _ep_frame(D['ep'])
        e = e[(e.season < season) | (e.week <= week)]
        e['tdl'] = td_luck(e, scoring)
        tdl = e.groupby(['player_id', 'season']).tdl.sum().to_dict()
    out = {}
    for x in entries:
        pos, gs = x['pos'], x.get('gsis')
        if pos not in POS:
            continue
        M = M_league[pos]
        hist = [(x['c'], x['n'])] + list(x['hist'][:2])
        p = np.array([[h[0] / M if M else 0.0 for h in hist]])
        g = np.array([[min(h[1], 17) for h in hist]])
        td = np.array([[tdl.get((gs, season - j), 0.0) / hist[j][1] / M if hist[j][1] > 0 and M else 0.0 for j in range(3)]])
        age = np.array([x['age'] + 1 if x.get('age') is not None and np.isfinite(x['age']) else np.nan])
        res = {}
        for k in {a, b}:
            c = P['by_cut'][k]
            L0 = float(level_share(p, g, np.zeros_like(td), age, c['level'][pos]['plain'], pos)[0]) * M
            Ltd = float(level_share(p, g, td, age, c['level'][pos]['td'], pos)[0]) * M
            r = {'plain': L0, 'td': Ltd, 'level': L0, 'p0': None, 'games': None}
            if gs in F.index and F.loc[gs, 'position'] == pos:
                q = pred[k].loc[gs]
                r['level'] = Ltd
                if trees_ok and q.lvl > 0:
                    r['boosted'] = L0 * float(np.clip(q.gbm / q.lvl, 0.2, 5.0))
                    r['level'] = (1 - c['w_level']) * Ltd + c['w_level'] * r['boosted']
                    r['games'] = float((1 - c['w_games']) * q.g_dur + c['w_games'] * q.g_gbm)
                    r['p0'] = float((1 - c['w_zero']) * q.p0_dur + c['w_zero'] * q.p0_gbm)
                else:
                    r['games'], r['p0'] = float(q.g_dur), float(q.p0_dur)
            res[k] = r
        ra, rb = res[a], res[b]
        mix = lambda f: None if ra[f] is None or rb[f] is None else (1 - t) * ra[f] + t * rb[f]
        o = {'level': mix('level'), 'plain': mix('plain'), 'td': mix('td'), 'p_lost': mix('p0'), 'games': mix('games'),
             'matched': ra['p0'] is not None}
        if 'boosted' in ra and 'boosted' in rb:
            o['boosted'] = mix('boosted')
        if o['matched']:
            o['p_lost'] = float(np.clip(o['p_lost'], 0.0, 0.98))
            o['share'] = float(np.clip(o['games'] / max((1 - o['p_lost']) * TEAM_GAMES, 1e-6), 0.2, 0.995))
        out[x['pid']] = o
    return out, notes
