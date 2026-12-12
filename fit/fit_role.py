"""Role before the season: Sleeper's week-1 projection and QB roles, fitted on 2020-2025 and held out by season (Dec 12,
2026; the league replay's preseason MaxPF gap, fit/replay/README.md). Writes params['sleeper_pre'] and
params['qb_role_pre'] into maxpf/params.json (or the file named third).

The league replay found the engine under-projecting real rosters before the season, mostly through players whose role
changed: backup QBs named the starter (Jordan Love 2023, Sam Darnold 2024, Bo Nix 2024 as a rookie), young backs and
receivers who took a starting job (Kyren Williams, Puka Nacua, Chase Brown). Before week 1 the app knew only past
seasons (and the draft slot for rookies); Sleeper's projections, which know depth charts, came in only from week 1 on.

1. Level: Sleeper's week-1 projection, rescored in half-PPR and put on our scale, is blended into the preseason level:
   w_next for week 1 and w_later for the weeks after, by position. The rescale (ours / Sleeper) is taken over the top
   players in the NFL by our level (48 QB, 90 RB, 120 WR, 42 TE), not over a league's rosters: managers roster the
   players Sleeper likes, so over rostered players the rescale takes back what Sleeper adds (3-6% in the replay).
2. QB roles: a QB's tier (level against the position's average) stands in for role in the availability chain, and
   tier 0 mixes backups, who rarely play, with weak starters, who play nearly every game. Sleeper's projected pass
   attempts for week 1 say which: 20 or more is the starter, who gets the chain at tier 1 or above whatever his past
   points; another QB on a team whose starter Sleeper names plays at the fitted backup rates (chance of playing week 1,
   miss rate after a game played). On a team where Sleeper names no starter (its entry for the starter has no stats now
   and then: Tom Brady and Ben Roethlisberger in 2021, Philip Rivers in 2020), the tier chain as before.
   Tested and left out: tiers for RBs, WRs and TEs from Sleeper (no gain beyond the level blend), and QB roles in
   season (the check below is against a level without the in-season Sleeper blend, so it can't say).

Population: every QB, RB, WR and TE on an NFL roster (active or reserve) at week 1 with an NFL game in one of the three
seasons before, plus drafted rookies; "rosterable" is the subset a 12-team dynasty league might hold: top 48 QB / 90
RB / 120 WR / 42 TE by our preseason level, or in NFL years 1-3 with an NFL draft pick in the top 150. Target: half-PPR
points in weeks 1-14. Expected points as the engine makes them: the chance of playing each team game from the chain
(the week-1 chance by injury report and tier, then miss and stay-out rates by tier), times the level, times the chance
the season isn't lost.

Held out by season, squared miss of points in weeks 1-14 against the projection before (mean over 2020-2025, +- 2 se):
rosterable players 2,202 -> 1,913 (-289 +- 132, better in all six seasons; bias +0.2 -> -0.5 points), QBs 4,660 ->
3,360 (-1,308 +- 728, all six; bias +5.4 -> +0.1), years 2-3 -158 +- 85 (six), rookies -90 +- 60 (five), veterans
-80 +- 70 (five). Sleeper's offseason projections are rougher than the final week-1 ones fitted here (Sleeper keeps the
last one before the game), so early in the summer the blend knows less than this says.

usage: python3 -I fit/fit_role.py <nflverse_data_dir> <dir with sleeper_projections.csv.gz and sleeper_players.csv.gz>
       [params.json]
ROLE_FIT_SEASONS=2020-2022 fits the written values on those seasons only (the league replay's out-of-sample run).
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, os.pardir))
from history import weekly, seasons, pool_means, team_games, injuries, roster_status, roster_teams, status_at, POS, ON_TEAM, RESERVE
from maxpf import model, usage

DATA, SDIR = sys.argv[1], sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, os.pardir, 'maxpf', 'params.json')
FIRST, LAST, REG = 2020, 2025, 14
# seasons the written values are fitted on (all by default; ROLE_FIT_SEASONS=2020-2022 leaves the league replay's out)
FIT_S = [int(v) for v in os.environ.get('ROLE_FIT_SEASONS', f'{FIRST}-{LAST}').split('-')]
FIT_S = list(range(FIT_S[0], FIT_S[-1] + 1))
HALF = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
        'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2}
DYN_N = {'QB': 48, 'RB': 90, 'WR': 120, 'TE': 42}
QB_START = 20                     # Sleeper's projected pass attempts for week 1 that mark the starter

d = weekly(DATA, 2012, LAST)
s = seasons(d)
pm = pool_means(s)
tg = team_games(DATA, 2012, LAST)
rstat = roster_status(DATA, FIRST, LAST)
rteam = roster_teams(DATA, FIRST, LAST)
inj = injuries(DATA, FIRST, LAST)
report = {(a, b, c): x for a, b, c, x in zip(inj.gsis_id, inj.season, inj.week, inj.report_status)
          if x in ('Out', 'Doubtful', 'Questionable')}
pl = pd.read_parquet(f'{DATA}/players.parquet').drop_duplicates('gsis_id').set_index('gsis_id')
pl['birth_date'] = pd.to_datetime(pl.birth_date, errors='coerce')
G = d[d.week <= REG]
pts14 = G.groupby(['player_id', 'season']).pts.sum().to_dict()
g14 = G.groupby(['player_id', 'season']).size().to_dict()
team_of = d.groupby(['player_id', 'season']).team.agg(lambda x: x.mode().iat[0]).to_dict()
S_IDX = s.set_index(['player_id', 'season'])

# ---- population and our preseason projection, as the app makes it before week 1
rows = []
for S in range(FIRST, LAST + 1):
    prev = s[s.season.between(S - 3, S - 1)]
    ids = set(prev.player_id)
    rk = pl[(pl.rookie_season == S) & pl.draft_pick.notna() & pl.position.isin(POS)].index
    ids |= set(rk)
    for pid in sorted(ids):                 # sorted: ties in rank below go by this order, and set order changes by run
        st = status_at(rstat, pid, S, 1)
        if st not in ('team', 'reserve'):
            continue
        if pid not in pl.index or pl.at[pid, 'position'] not in POS:
            continue
        pos = pl.at[pid, 'position']
        rs = pl.at[pid, 'rookie_season']
        yexp = int(S - rs) if pd.notna(rs) else 5
        if yexp < 0:
            continue
        bd = pl.at[pid, 'birth_date']
        age = (pd.Timestamp(f'{S}-09-01') - bd).days / 365.25 if pd.notna(bd) else 26.0
        hist = []
        for j in (1, 2, 3):
            if (pid, S - j) in S_IDX.index:
                x = S_IDX.loc[(pid, S - j)]
                hist.append((float(x.ppg), float(x.g)))
            else:
                hist.append((0.0, 0.0))
        M = float(pm.get((S - 1, pos), np.nan))
        pick = float(pl.at[pid, 'draft_pick']) if pd.notna(pl.at[pid, 'draft_pick']) else None
        W = model.history_weight(pos, hist)
        lvl, _ = model.preseason_level(pos, hist, age, M, yexp, pick=(pick or 300.0) if (W == 0 and yexp == 0) else None)
        tag = 'IR' if st == 'reserve' else report.get((pid, S, 1))
        team = team_of.get((pid, S)) or rteam.get((pid, S)) or team_of.get((pid, S - 1))
        wk = [w for w in tg.get((S, team), []) if w <= REG]
        rows.append({'pid': pid, 'season': S, 'pos': pos, 'yexp': yexp, 'age': age, 'pick': pick, 'M': M, 'ours': lvl, 'W': W,
                     'tag': tag, 'weeks': wk, 'pts': pts14.get((pid, S), 0.0), 'g': g14.get((pid, S), 0),
                     'name': pl.at[pid, 'display_name']})
X = pd.DataFrame(rows)
X = X[X.ours > 0.05].reset_index(drop=True)
X['rank'] = X.groupby(['season', 'pos']).ours.rank(ascending=False, method='first')
X['dyn'] = (X['rank'] <= X.pos.map(DYN_N)) | ((X.yexp <= 2) & (X.pick.fillna(999) <= 150))
X['grp'] = np.select([(X.pos == 'QB'), (X.yexp == 0), (X.yexp <= 2)], ['QB', 'rookie', 'yr 2-3'], 'vet')

# ---- Sleeper's week-1 projection, matched to nflverse ids, rescored in half-PPR, rescaled to our levels
nf = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']]
nf['espn_id'] = [str(int(v)) if pd.notna(v) else '' for v in pd.to_numeric(nf.espn_id, errors='coerce')]
nf = nf.astype(str).replace({'None': '', 'nan': '', 'NaT': ''})
match = usage.Matcher(nf)
sp = pd.read_csv(f'{SDIR}/sleeper_players.csv.gz', dtype=str).fillna('')
gsis = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
pr = pd.read_csv(f'{SDIR}/sleeper_projections.csv.gz', dtype={'player_id': str}, low_memory=False)
pr = pr[pr.position.isin(POS) & pr.season.between(FIRST, LAST)].copy()
pr['gsis'] = pr.player_id.map(gsis)
pr = pr.dropna(subset=['gsis'])
pr['sproj'] = sum(pd.to_numeric(pr[k], errors='coerce').fillna(0) * v for k, v in HALF.items())
pr['satt'] = pd.to_numeric(pr.pass_att, errors='coerce').fillna(0)
satt_wk = pr.groupby(['gsis', 'season', 'week']).satt.max().to_dict()          # in season (part 2)
# each player's NFL team that week (nflverse weekly rosters), for which teams have a starting QB in Sleeper's projections
team_wk = {}
for y in range(FIRST, LAST + 1):
    r = pd.read_parquet(f'{DATA}/roster_weekly_{y}.parquet', columns=['game_type', 'week', 'gsis_id', 'team', 'status'])
    r = r[(r.game_type == 'REG') & r.gsis_id.notna() & r.status.isin(ON_TEAM + RESERVE)]
    team_wk.update({(g, y, int(w)): t for g, w, t in zip(r.gsis_id, r.week, r.team)})
start_teams = {}
for (g, y, w), a in satt_wk.items():
    if a >= QB_START and (g, y, w) in team_wk:
        start_teams.setdefault((y, w), set()).add(team_wk[(g, y, w)])


def qb_role(pid, season, week):
    """'starter' if Sleeper projects 20+ throws for the week, 'other' if it projects them for another QB on his team, else
    None: Sleeper's entries sometimes carry no stats for a team's starter too (Tom Brady and Ben Roethlisberger in
    week 1 of 2021, Philip Rivers in 2020), so a QB on a team with no projected starter keeps the tier chain."""
    a = satt_wk.get((pid, season, week))
    if a is None:
        return None
    if a >= QB_START:
        return 'starter'
    return 'other' if team_wk.get((pid, season, week)) in start_teams.get((season, week), ()) else None


pr = pr[pr.week == 1].groupby(['gsis', 'season'], as_index=False).agg(sproj=('sproj', 'max'), satt=('satt', 'max'))
X = X.merge(pr.rename(columns={'gsis': 'pid'}), on=['pid', 'season'], how='left')
X['has_proj'] = X.sproj.notna()
X['sproj'], X['satt'] = X.sproj.fillna(0.0), X.satt.fillna(0.0)
X['ok'] = (X.sproj > 0.5) & X.tag.isna()
# rescaled over the top players by our level (DYN_N), not over a league's rosters: managers roster the players Sleeper
# likes, so over rostered players the rescale would take back what Sleeper adds to them (3-6% in the league replay)
u = X[X.ok & (X['rank'] <= X.pos.map(DYN_N))]
fac = (u.groupby(['season', 'pos']).ours.sum() / u.groupby(['season', 'pos']).sproj.sum()).rename('fac')
X = X.merge(fac.reset_index(), on=['season', 'pos'], how='left')
X['S'] = np.where(X.ok, X.sproj * X.fac, X.ours)
print(f'{len(X)} player-seasons ({X.dyn.sum()} rosterable), {X.ok.mean():.0%} with a usable week-1 projection; '
      'Sleeper rescaled by ' + ', '.join(f'{q} {v:.2f}' for q, v in X.groupby('pos').fac.mean().items()))


# ---- the engine's chance of playing each team game
def play_probs(n, pf, run0, h, stay):
    """Chance of playing each of n team games: first game pf, then the chain (h after a game played, stay-out by run)."""
    out = np.zeros(n)
    if n == 0:
        return out
    dist = np.zeros(7)                      # run length 0..6 (6 = 6+) before the game
    out[0] = pf
    dist[0], dist[min(run0 + 1, 6)] = pf, 1 - pf
    for i in range(1, n):
        p_play = dist[0] * (1 - h) + sum(dist[r] * (1 - stay[min(r, 5) - 1]) for r in range(1, 7))
        out[i] = p_play
        new = np.zeros(7)
        new[0] = p_play
        new[1] = dist[0] * h
        for r in range(1, 7):
            new[min(r + 1, 6)] += dist[r] * stay[min(r, 5) - 1]
        dist = new
    return out


def expected(df, lvl1, lvll, tier, pf_over=None, h_over=None):
    """Expected points over weeks 1-14 and expected games. pf_over / h_over: a row's own chance of playing week 1 and
    miss rate after a game played (NaN: the tier's)."""
    ep, eg = np.zeros(len(df)), np.zeros(len(df))
    for i, r in enumerate(df.itertuples()):
        t = int(tier[i])
        pf, run0 = model.first_game(r.tag, r.pos, t, week1=True)
        lost = model.season_out_reserve(r.pos, t) if r.tag == 'IR' else (0.0 if r.tag else model.season_out(r.pos, t, r.age))
        a = model.availability(r.pos, t)
        h = a['miss_after_play']
        if pf_over is not None and np.isfinite(pf_over[i]):
            pf, h = pf_over[i], h_over[i]
        p = play_probs(len(r.weeks), pf, run0, h, a['stay_out']) * (1 - lost)
        lv = np.full(len(p), lvll[i])
        if len(p) and r.weeks[0] == 1:
            lv[0] = lvl1[i]
        ep[i], eg[i] = (p * lv).sum(), p.sum()
    return ep, eg


tier_of = lambda lv, M: np.digitize(np.asarray(lv) / np.asarray(M), model.params()['tier_cuts'])

# ---- 1. level: blend weights by position, held out by season (points per game played, weeks 1-14)
pg = G[G.season.between(FIRST, LAST)][['player_id', 'season', 'week', 'pts']].rename(columns={'player_id': 'pid'})
pg = pg.merge(X[['pid', 'season', 'pos', 'ours', 'S', 'ok']], on=['pid', 'season'])


def fitw(x):
    f = lambda v: ((x.pts.values - ((1 - v[0]) * x.ours.values + v[0] * x.S.values)) ** 2).mean()
    return float(minimize(f, [0.5], bounds=[(0, 1)], method='L-BFGS-B').x[0])


X['w1'], X['wl'] = np.nan, np.nan
W_ALL = {}
for pos in POS:
    for S in range(FIRST, LAST + 1):
        tr = pg[(pg.pos == pos) & (pg.season != S) & pg.ok]
        m = (X.pos == pos) & (X.season == S)
        X.loc[m, 'w1'] = fitw(tr[tr.week == 1])
        X.loc[m, 'wl'] = fitw(tr[tr.week > 1])
    a = pg[(pg.pos == pos) & pg.ok & pg.season.isin(FIT_S)]
    W_ALL[pos] = (round(fitw(a[a.week == 1]), 3), round(fitw(a[a.week > 1]), 3))
print(f'Blend weights on Sleeper, seasons {FIT_S[0]}-{FIT_S[-1]} (week 1, weeks 2-14): ' + ', '.join(f'{q} {v}' for q, v in W_ALL.items()))
X['B1'] = np.where(X.ok, (1 - X.w1) * X.ours + X.w1 * X.S, X.ours)
X['BL'] = np.where(X.ok, (1 - X.wl) * X.ours + X.wl * X.S, X.ours)

# ---- 2. QBs by role. A QB's tier (level against the pool average) mixes backups, who rarely play, with weak starters,
# who play nearly every game: tier-0 QBs play about half their games either way. Sleeper's projected pass attempts for
# the next week say which one he is (20 or more: the starter). Fitted per role, held out by season: the chance of
# playing the next game and the chance of missing a game after playing one, over the weeks left to 14 (so a benching
# or an injury later on counts); the stay-out rates stay by tier. Checkpoints before week 1 and after weeks 3, 6, 9, 11.
played = set(zip(G.player_id, G.season, G.week))
gl = {k: v for k, v in G.groupby(['player_id', 'season'])}
q3 = []
for r in X[X.pos == 'QB'].itertuples():
    team = team_of.get((r.pid, r.season)) or rteam.get((r.pid, r.season))
    wk_all = [w for w in tg.get((r.season, team), []) if w <= REG]
    g_ = gl.get((r.pid, r.season))
    for k in (0, 3, 6, 9, 11):
        if status_at(rstat, r.pid, r.season, k + 1) != 'team' or report.get((r.pid, r.season, k + 1)):
            continue
        role = qb_role(r.pid, r.season, k + 1)
        if role is None:
            continue                                             # no projection, or no starter projected on his team: tier as now
        past, left = [w for w in wk_all if w <= k], [w for w in wk_all if w > k]
        if not left:
            continue
        games = [] if g_ is None else [(w, p, x) for w, p, x in zip(g_.week, g_.pts, g_.xpts) if w <= k]
        if k == 0:
            lvl = r.BL
        else:
            lvl, _ = model.inseason_level('QB', r.ours, 0.3, games, W=r.W, rookie=r.W == 0 and r.yexp == 0, started=k >= 2,
                                          tier=model.tier_of('QB', r.ours, r.M))
        seq = [(r.pid, r.season, w) in played for w in past]
        run = 0
        for v in reversed(seq):
            if v:
                break
            run += 1
        fut = [(r.pid, r.season, w) in played for w in left]
        q3.append({'season': r.season, 'k': k, 'pid': r.pid, 'name': r.name, 'age': r.age, 'M': r.M, 'level': lvl,
                   'tier': model.tier_of('QB', lvl, r.M), 'role': role,
                   'seq': seq, 'run': run, 'n_left': len(left), 'first': fut[0],
                   'pp': sum(a and b for a, b in zip(fut, fut[1:])), 'pm': sum(a and not b for a, b in zip(fut, fut[1:])),
                   'g': sum(fut), 'pts': 0.0 if g_ is None else float(g_[g_.week > k].pts.sum())})
Q = pd.DataFrame(q3)


def role_rates(q):
    """{role: (chance of playing the next game, healthy and not in a run of misses; miss rate after a game played)},
    from the checkpoint before week 1 (the app uses roles only then: see below)."""
    out = {}
    for role, g in q[q.k == 0].groupby('role'):
        h0 = g[g.run == 0]
        out[role] = (float(h0['first'].mean()), float(g.pm.sum() / max(g.pp.sum() + g.pm.sum(), 1)))
    return out


def qb_expect(r, rates=None, floor_tier=False, hybrid=False):
    """Expected games and points over the weeks left: the chain as now (rates None), starters at tier 1 or above
    (floor_tier), or by role (rates from role_rates); own record shrunk toward the chain's rate after week 1."""
    t = max(r.tier, 1) if (floor_tier or hybrid) and r.role == 'starter' else r.tier
    if hybrid and r.role == 'starter':
        rates = None                                   # hybrid: starters on the tier chain (tier 1 or above), others by role
    a = model.availability('QB', t)
    h_prior = a['miss_after_play'] if rates is None else rates[r.role][1]
    A = model.params().get('own_miss_prior')
    if r.k > 0 and A and len(r.seq) >= 2:
        pp = sum(x and y for x, y in zip(r.seq, r.seq[1:])); pm = sum(x and not y for x, y in zip(r.seq, r.seq[1:]))
        h = (A * h_prior + pm) / (A + pp + pm)
    else:
        h = h_prior
    if r.run:
        pf, run0 = 1 - a['stay_out'][min(r.run, 5) - 1], r.run
    else:
        pf = model.first_game(None, 'QB', t, week1=r.k == 0)[0] if rates is None else rates[r.role][0]
        pf, run0 = (min(1.0, pf * (1 - h) / (1 - h_prior)) if r.k > 0 else pf), 0
    lost = model.season_out('QB', t, r.age) if r.k == 0 else 0.0
    p = play_probs(r.n_left, pf, run0, h, a['stay_out']) * (1 - lost)
    return p.sum(), p.sum() * r.level


for c in ('now', 'floor', 'role', 'hybrid'):
    Q['eg_' + c], Q['ep_' + c] = np.nan, np.nan
for S in range(FIRST, LAST + 1):
    rates = role_rates(Q[Q.season != S])
    for i in Q.index[Q.season == S]:
        r = Q.loc[i]
        Q.loc[i, ['eg_now', 'ep_now']] = qb_expect(r)
        Q.loc[i, ['eg_floor', 'ep_floor']] = qb_expect(r, floor_tier=True)
        Q.loc[i, ['eg_role', 'ep_role']] = qb_expect(r, rates)
        Q.loc[i, ['eg_hybrid', 'ep_hybrid']] = qb_expect(r, rates, hybrid=True)
RATES = role_rates(Q[Q.season.isin(FIT_S)])
print(f'\nQBs by role before week 1, seasons {FIT_S[0]}-{FIT_S[-1]}: chance of playing week 1, miss rate after a game played (weeks 1-14): '
      + ', '.join(f'{k} {v[0]:.3f} / {v[1]:.3f} (n={int(((Q.role == k) & (Q.k == 0)).sum())})' for k, v in RATES.items())
      + '; tier rates now: ' + ', '.join(f'tier {t} {model.availability("QB", t)["miss_after_play"]:.3f}' for t in range(3)))
print('QBs on a team, no injury tag for the next game, with a Sleeper projection: expected minus played games and points '
      'over the weeks left to 14; squared miss against now, mean over seasons +- 2 se (seasons better)')
for k, g in Q.groupby('k'):
    line = [f'  k={k:2d} n={len(g):3d} starters {int((g.role == "starter").sum()):3d} | bias games now {(g.eg_now - g.g).mean():+.2f}']
    for c in ('floor', 'role', 'hybrid'):
        pg_ = (((g['eg_' + c] - g.g) ** 2) - ((g.eg_now - g.g) ** 2)).groupby(g.season).mean()
        pp_ = (((g['ep_' + c] - g.pts) ** 2) - ((g.ep_now - g.pts) ** 2)).groupby(g.season).mean()
        line.append(f'{c}: bias {(g["eg_" + c] - g.g).mean():+.2f}, games {pg_.mean():+.3f} +- {2 * pg_.std() / np.sqrt(len(pg_)):.3f} '
                    f'({(pg_ < 0).sum()}), points {pp_.mean():+.0f} +- {2 * pp_.std() / np.sqrt(len(pp_)):.0f} ({(pp_ < 0).sum()})')
    print(' | '.join(line))
for role, g in Q.groupby('role'):
    print(f'  {role}: games bias now {(g.eg_now - g.g).mean():+.2f}, by role {(g.eg_role - g.g).mean():+.2f}; points bias now '
          f'{(g.ep_now - g.pts).mean():+.1f}, by role {(g.ep_role - g.pts).mean():+.1f}')
Q.drop(columns=['seq']).to_csv(os.path.join(HERE, 'role_qb_heldout.csv.gz'), index=False)
print('Used before week 1 only, as the hybrid (starters on the tier chain at tier 1 or above, other QBs by role): it cuts the '
      'squared miss in games and points in all six seasons there. The in-season rows are against the in-season level '
      'without Sleeper\'s next-game blend, which the app applies and which already lowers a backup\'s level, so they do not '
      'say whether roles would add to it in season.')

# ---- 3. the candidates against the projection as it is now, before week 1
t_ours, t_blend, t_S = tier_of(X.ours, X.M), tier_of(X.BL, X.M), tier_of(X.S, X.M)
ARMS = {
    'now: our level and tier': (X.ours, X.ours, t_ours),
    'blend level, our tier': (X.B1, X.BL, t_ours),
    'blend level, tier of blend': (X.B1, X.BL, t_blend),
    'blend level, tier of Sleeper': (X.B1, X.BL, np.where(X.ok, t_S, t_ours)),
    'blend level, higher tier': (X.B1, X.BL, np.where(X.ok, np.maximum(t_S, t_ours), t_ours)),
    # QBs only: Sleeper projects a starter's throws (20+ attempts in week 1); a starter gets at least tier-1 availability
    'blend level, starting QBs tier 1+': (X.B1, X.BL, np.where(X.ok & (X.pos == 'QB') & (X.satt >= QB_START), np.maximum(t_ours, 1), t_ours)),
}
# the design used: the level blend, and QBs with no tag by role where Sleeper names their team's starter (rates held out by season)
role1 = [qb_role(p, y, 1) if q == 'QB' else None for p, y, q in zip(X.pid, X.season, X.pos)]
has_role = X.tag.isna().values & np.array([v is not None for v in role1])
starter = has_role & np.array([v == 'starter' for v in role1])
pf_o, h_o = np.full(len(X), np.nan), np.full(len(X), np.nan)
for S in range(FIRST, LAST + 1):
    rt = role_rates(Q[Q.season != S])
    m = has_role & ~starter & (X.season == S).values
    pf_o[m], h_o[m] = rt['other'][0], rt['other'][1]
ARMS['used: blend level, QBs by role'] = (X.B1, X.BL, np.where(starter, np.maximum(t_ours, 1), t_ours), pf_o, h_o)
res = {}
for name, arm in ARMS.items():
    l1, ll, t = arm[:3]
    ep, eg = expected(X, np.asarray(l1), np.asarray(ll), np.asarray(t), *(arm[3:] or (None, None)))
    res[name] = (ep, eg)


def summary(mask, label):
    base = res['now: our level and tier'][0]
    out = []
    for name, (ep, eg) in res.items():
        e, ge = (ep - X.pts.values)[mask], (eg - X.g.values)[mask]
        per = pd.Series((ep - X.pts.values) ** 2 - (base - X.pts.values) ** 2)[mask].groupby(X.season.values[mask]).mean()
        out.append({'arm': name, 'n': int(mask.sum()), 'points bias': e.mean(), 'points sq miss': (e ** 2).mean(),
                    'vs now': per.mean(), '+-': 2 * per.std() / np.sqrt(len(per)), 'seasons better': int((per < 0).sum()),
                    'games bias': ge.mean()})
    print(f'\n{label}: expected minus scored, weeks 1-14 (half-PPR points; games); "vs now" is the squared miss against '
          'the current projection, mean over the six seasons, +- 2 se')
    print(pd.DataFrame(out).set_index('arm').round(2).to_string())


summary(X.dyn.values, 'Rosterable players')
summary(np.ones(len(X), bool), 'All players')
for grp in ('QB', 'rookie', 'yr 2-3', 'vet'):
    summary((X.dyn & (X.grp == grp)).values, f'Rosterable, {grp}')

X['exp_now'] = res['now: our level and tier'][0]
for name in list(res)[1:]:
    X['exp_' + name] = res[name][0]
X.drop(columns=['weeks']).to_csv(os.path.join(HERE, 'role_heldout.csv.gz'), index=False)



# ---- write: the blend before week 1 (as params['sleeper_next'] has it in season) and the QB roles
P = json.load(open(OUT))
P['sleeper_pre'] = {q: {'w_next': W_ALL[q][0], 'w_later': W_ALL[q][1], 'scale_n': DYN_N[q]} for q in POS}
P['qb_role_pre'] = {'start_att': QB_START, 'other': {'p_first': round(RATES['other'][0], 4),
                                                     'miss_after_play': round(RATES['other'][1], 4)}}
json.dump(P, open(OUT, 'w'), indent=1)
print('wrote sleeper_pre and qb_role_pre to', OUT)
