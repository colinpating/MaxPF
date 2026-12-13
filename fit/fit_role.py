"""Roles: Sleeper's week-1 projection, QB roles before the season, and deep-bench roles before and during it, fitted
on 2020-2025 and held out by season (Dec 12-13, 2026; the league replay's MaxPF gaps, fit/replay/README.md). Writes
params['sleeper_pre'], ['qb_role_pre'], ['depth_role_pre'] and ['depth_role_in'] into maxpf/params.json (or the file
named third).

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
3. Deep bench (Dec 13): tier 0 (level under 0.8 of the position average) mixes backs, receivers and tight ends with a
   job, who play about 80% of their team's games, with players Sleeper doesn't project at all, who play under a third;
   the tier chain gave them all about 71%. By Sleeper's projection (half-PPR points; bands at 0.5, 1.5, 3 and 4.5), the
   chance of playing the next game and the miss rate after a game played: before week 1 (depth_role_pre) and after
   weeks 3, 6, 9 and 11 (depth_role_in, the rate the player's own record is then shrunk toward).

Population: every QB, RB, WR and TE on an NFL roster (active or reserve) at week 1 with an NFL game in one of the three
seasons before, plus drafted rookies; "rosterable" is the subset a 12-team dynasty league might hold: top 48 QB / 90
RB / 120 WR / 42 TE by our preseason level, or in NFL years 1-3 with an NFL draft pick in the top 150. Target: half-PPR
points in weeks 1-14. Expected points as the engine makes them: the chance of playing each team game from the chain
(the week-1 chance by injury report and tier, then miss and stay-out rates by tier), each simulated season drawing the
player's own miss rate around his tier's or role's (model.miss_spread, since Dec 13), times the level, times the chance
the season isn't lost.

Held out by season, squared miss of points in weeks 1-14 against the projection without Sleeper or roles (mean over
2020-2025, +- 2 se; Dec 13 refit, levels per game played): rosterable players 2,256 -> 1,836 (-420 +- 139, better in
all six seasons; bias +3.6 -> +2.1 points), QBs 4,776 -> 3,299 (-1,486 +- 658, all six; bias +13.9 -> +4.5), years
2-3 -292 +- 138 (six), rookies -249 +- 86 (six), veterans -167 +- 67 (six). The deep-bench roles alone, against the
Dec 12 projection: rosterable -98 +- 9 (six); in season, games over the weeks left after week 6 -0.67 +- 0.10 (six).
Sleeper's offseason projections are rougher than the final week-1 ones fitted here (Sleeper keeps the last one before
the game), so early in the summer the blend knows less than this says.

usage: python3 -I fit/fit_role.py <nflverse_data_dir> <dir with sleeper_projections.csv.gz and sleeper_players.csv.gz>
       [params.json]
ROLE_FIT_SEASONS=2020-2022 fits the written values on those seasons only (the league replay's out-of-sample run).
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize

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
sproj_wk = pr.groupby(['gsis', 'season', 'week']).sproj.max().to_dict()        # in season (part 2c)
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
def play_probs(n, pf, run0, h, stay, strength=None):
    """Chance of playing each of n team games: first game pf, then the chain (h after a game played, stay-out by run).
    strength: the player's own miss rate varies around h like a Beta with that many games' worth behind it, as the
    simulator draws it once a season (model.miss_spread, since Dec 13, 2026); None: h for everyone."""
    out = np.zeros(n)
    if n == 0:
        return out
    hs = model.miss_nodes(h, strength)[:, None]
    dist = np.zeros((len(hs), 7))           # run length 0..6 (6 = 6+) before the game
    out[0] = pf
    dist[:, 0], dist[:, min(run0 + 1, 6)] = pf, 1 - pf
    so = np.array([stay[min(r, 5) - 1] for r in range(1, 7)])[None, :]
    for i in range(1, n):
        p_play = dist[:, :1] * (1 - hs) + (dist[:, 1:] * (1 - so)).sum(1, keepdims=True)
        out[i] = float(p_play.mean())
        new = np.zeros_like(dist)
        new[:, :1] = p_play
        new[:, 1:2] = dist[:, :1] * hs
        new[:, 2:] += dist[:, 1:6] * so[:, :5]
        new[:, 6:] += dist[:, 6:] * so[:, 5:]
        dist = new
    return out


A_OWN = model.miss_spread() or 16          # games' worth behind a tier's or role's miss rate (fit/fit_params.py)
W_OWN = model.params().get('own_miss_weight') or [1.0] * 3      # what a miss counts in the own record, by tier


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
        p = play_probs(len(r.weeks), pf, run0, h, a['stay_out'], A_OWN) * (1 - lost)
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
        w = (model.params().get('own_miss_weight') or [1.0] * 3)[min(t, 2)]       # as model.own_miss
        pp = sum(x and y for x, y in zip(r.seq, r.seq[1:])); pm = w * sum(x and not y for x, y in zip(r.seq, r.seq[1:]))
        h, c = (A * h_prior + pm) / (A + pp + pm), A + pp + pm
    else:
        h, c = h_prior, A
    if r.run:                                          # no tag (these rows): cleared, mostly, as the app (model.back_game)
        pf, run0 = model.back_game('QB', t, r.run, ever=any(r.seq)), r.run
    else:
        pf = model.first_game(None, 'QB', t, week1=r.k == 0)[0] if rates is None else rates[r.role][0]
        pf, run0 = (min(1.0, pf * (1 - h) / (1 - h_prior)) if r.k > 0 else pf), 0
    lost = model.season_out('QB', t, r.age) if r.k == 0 else 0.0
    p = play_probs(r.n_left, pf, run0, h, a['stay_out'], c) * (1 - lost)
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

# ---- 2b. Deep-bench backs, receivers and tight ends by role (Dec 13, 2026). Tier 0 (level below 0.8 of the position
# average) mixes players with a job, who play about 80% of their team's games, with players Sleeper doesn't project at
# all, who play under a third; the tier chain gave them all about 71%. Sleeper's week-1 projection (half-PPR points)
# says which: by band, the chance of playing week 1 and the miss rate after a game played, fitted so the chain (tier-0
# stay-out rates, the season-lost chance on top) gives each band's real games over weeks 1-14. Players with an injury
# tag keep the tag's chance. Before week 1 only, like the QB roles.
DEPTH_POS, DEPTH_CUTS = ('RB', 'WR', 'TE'), [0.5, 1.5, 3.0, 4.5]
X['first'] = [float(len(wk) > 0 and (pid, y, wk[0]) in played) for pid, y, wk in zip(X.pid, X.season, X.weeks)]
X['band'] = np.digitize(np.where(X.has_proj, X.sproj, 0.0), DEPTH_CUTS, right=True)    # 0: none or 0.5 or less
t0 = tier_of(X.ours, X.M)
depth = (X.pos.isin(DEPTH_POS) & (t0 == 0) & X.tag.isna() & (X.weeks.str.len() > 0)).values
lost0 = np.array([model.season_out(p, 0, a) for p, a in zip(X.pos, X.age)])


def depth_rates(m):
    """{band: (chance of playing week 1, miss rate after a game played, n)} from rows m."""
    out = {}
    for b in range(len(DEPTH_CUTS) + 1):
        mb = m & depth & (X.band.values == b)
        g, lo = X[mb], lost0[mb]
        pf = float(np.clip(g['first'].mean() / (1 - lo.mean()), 0.01, 1.0))

        def gap(h):
            return sum(play_probs(len(r.weeks), pf, 0, h, model.availability(r.pos, 0)['stay_out'], A_OWN).sum() * (1 - l_)
                       for r, l_ in zip(g.itertuples(), lo)) - g.g.sum()
        h = brentq(gap, 0.0, 0.95) if gap(0.0) > 0 > gap(0.95) else (0.0 if gap(0.0) <= 0 else 0.95)
        out[b] = (pf, float(h), int(mb.sum()))
    return out


pf_d, h_d = np.full(len(X), np.nan), np.full(len(X), np.nan)
for S in range(FIRST, LAST + 1):
    rt = depth_rates((X.season != S).values)
    m = depth & (X.season == S).values
    pf_d[m] = [rt[b][0] for b in X.band.values[m]]
    h_d[m] = [rt[b][1] for b in X.band.values[m]]
DEPTH = depth_rates(X.season.isin(FIT_S).values)
labels = ['none or <=0.5'] + [f'{a}-{b}' for a, b in zip(DEPTH_CUTS, DEPTH_CUTS[1:])] + [f'over {DEPTH_CUTS[-1]}']
print(f'\nTier-0 RBs, WRs and TEs with no injury tag, by Sleeper\'s week-1 projection (half-PPR), seasons {FIT_S[0]}-{FIT_S[-1]}: '
      'chance of playing week 1 / miss rate after a game played / share of team games played (n); tier chain now: '
      + ', '.join(f'{q} {model.first_game(None, q, 0, week1=True)[0]:.2f} / {model.availability(q, 0)["miss_after_play"]:.3f}' for q in DEPTH_POS))
for b, lab in enumerate(labels):
    g = X[depth & (X.band.values == b) & X.season.isin(FIT_S).values]
    print(f'  {lab:>14s}: {DEPTH[b][0]:.2f} / {DEPTH[b][1]:.3f} / {g.g.sum() / g.weeks.str.len().sum():.2f} (n={DEPTH[b][2]})')

# ---- 2c. The same in season. After weeks 3, 6, 9 and 11, a tier-0 back, receiver or tight end with no injury tag, by
# Sleeper's projection for the next week (skipped when his team is on its bye then: Sleeper projects nothing for him):
# the band's chance of playing the next game and its miss rate after a game played replace the tier's as the starting
# point the player's own record is shrunk toward (own_miss_prior games' worth), fitted so the engine's chain gives each
# band's real games over the weeks left to 14.
def depth_expect(r, h_prior, pf_base):
    """Expected games over the weeks left, as the app's in-season chain makes them (stay-out rates by tier)."""
    a = model.availability(r.pos, r.tier)
    pp = sum(x and y for x, y in zip(r.seq, r.seq[1:]))
    pm = W_OWN[min(r.tier, 2)] * sum(x and not y for x, y in zip(r.seq, r.seq[1:]))          # as model.own_miss
    h, c = ((A_OWN * h_prior + pm) / (A_OWN + pp + pm), A_OWN + pp + pm) if len(r.seq) >= 2 else (h_prior, A_OWN)
    if r.run:                                          # no tag (these rows): cleared, mostly, as the app (model.back_game)
        pf, run0 = model.back_game(r.pos, r.tier, r.run, ever=any(r.seq)), r.run
    else:
        pf, run0 = min(1.0, pf_base * (1 - h) / (1 - h_prior)), 0
    return play_probs(r.n_left, pf, run0, h, a['stay_out'], c).sum()


rows = []
for r in X[X.pos.isin(DEPTH_POS)].itertuples():
    team = team_of.get((r.pid, r.season)) or rteam.get((r.pid, r.season))
    wk_all = [w for w in tg.get((r.season, team), []) if w <= REG]
    g_ = gl.get((r.pid, r.season))
    for k in (3, 6, 9, 11):
        if status_at(rstat, r.pid, r.season, k + 1) != 'team' or report.get((r.pid, r.season, k + 1)):
            continue
        past, left = [w for w in wk_all if w <= k], [w for w in wk_all if w > k]
        if not left or not past or left[0] != k + 1:          # on his bye next week: the tier chain, as now
            continue
        games = [] if g_ is None else [(w, p, x) for w, p, x in zip(g_.week, g_.pts, g_.xpts) if w <= k]
        lvl, _ = model.inseason_level(r.pos, r.ours, 0.3, games, W=r.W, rookie=r.W == 0 and r.yexp == 0, started=k >= 2,
                                      tier=model.tier_of(r.pos, r.ours, r.M))
        tier = model.tier_of(r.pos, lvl, r.M)
        if tier != 0:
            continue
        seq = [(r.pid, r.season, w) in played for w in past]
        run = 0
        for v in reversed(seq):
            if v:
                break
            run += 1
        fut = [(r.pid, r.season, w) in played for w in left]
        rows.append({'season': r.season, 'k': k, 'pid': r.pid, 'pos': r.pos, 'dyn': r.dyn, 'tier': tier, 'seq': seq,
                     'run': run, 'n_left': len(left), 'first': float(fut[0]), 'g': sum(fut),
                     'band': int(np.digitize(sproj_wk.get((r.pid, r.season, k + 1), 0.0), DEPTH_CUTS, right=True))})
DI = pd.DataFrame(rows)


def depth_rates_in(q):
    """{band: (chance of playing the next game when not in a run of misses, prior miss rate after a game played)}"""
    out = {}
    for b, g in q.groupby('band'):
        pf = float(g[g.run == 0]['first'].mean())
        gap = lambda h: sum(depth_expect(r, h, pf) for r in g.itertuples()) - g.g.sum()
        h = brentq(gap, 0.005, 0.9) if gap(0.005) > 0 > gap(0.9) else (0.005 if gap(0.005) <= 0 else 0.9)
        out[b] = (pf, float(h), len(g))
    return out


DI['eg_now'] = [depth_expect(r, model.availability(r.pos, 0)['miss_after_play'], model.first_game(None, r.pos, 0)[0])
                for r in DI.itertuples()]
DI['eg_role'] = np.nan
for S in range(FIRST, LAST + 1):
    rt = depth_rates_in(DI[DI.season != S])
    m = DI.season == S
    DI.loc[m, 'eg_role'] = [depth_expect(r, rt[r.band][1], rt[r.band][0]) for r in DI[m].itertuples()]
DEPTH_IN = depth_rates_in(DI[DI.season.isin(FIT_S)])
print(f'\nIn season (after weeks 3, 6, 9, 11), tier-0 RBs, WRs and TEs with no injury tag and a game next week, by Sleeper\'s '
      f'projection for it, seasons {FIT_S[0]}-{FIT_S[-1]}: chance of playing it (not in a run of misses) / prior miss rate '
      'after a game played (n); tier chain now: ' + ', '.join(f'{q} {model.first_game(None, q, 0)[0]:.2f} / '
                                                       f'{model.availability(q, 0)["miss_after_play"]:.3f}' for q in DEPTH_POS))
for b, lab in enumerate(labels):
    print(f'  {lab:>14s}: {DEPTH_IN[b][0]:.2f} / {DEPTH_IN[b][1]:.3f} (n={DEPTH_IN[b][2]})')
print('  expected minus played games over the weeks left, held out by season (now -> by role), and squared miss against now:')
for lab, m in (('all', np.ones(len(DI), bool)), ('rosterable', DI.dyn.values)):
    for k, g in DI[m].groupby('k'):
        per = (((g.eg_role - g.g) ** 2) - ((g.eg_now - g.g) ** 2)).groupby(g.season).mean()
        bias = ' '.join(f'b{b} {(x.eg_now - x.g).mean():+.2f}->{(x.eg_role - x.g).mean():+.2f}' for b, x in g.groupby('band'))
        print(f'  {lab:>10s} k={k:2d} n={len(g):4d} | {bias} | sq miss {per.mean():+.3f} +- {2 * per.std() / np.sqrt(len(per)):.3f} '
              f'({(per < 0).sum()} of {len(per)} seasons better)')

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
ARMS['blend level, QBs by role (Dec 12)'] = (X.B1, X.BL, np.where(starter, np.maximum(t_ours, 1), t_ours), pf_o, h_o)
pf_u, h_u = pf_o.copy(), h_o.copy()
pf_u[depth], h_u[depth] = pf_d[depth], h_d[depth]
ARMS['used: blend level, QBs and deep bench by role'] = (X.B1, X.BL, np.where(starter, np.maximum(t_ours, 1), t_ours), pf_u, h_u)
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
summary((X.dyn.values & depth), 'Rosterable tier-0 RBs, WRs and TEs, no injury tag')
for b, lab in enumerate(labels):
    summary((X.dyn.values & depth & (X.band.values == b)), f'  ... Sleeper week 1 {lab}')
dd = ((res['used: blend level, QBs and deep bench by role'][0] - X.pts.values) ** 2
      - (res['blend level, QBs by role (Dec 12)'][0] - X.pts.values) ** 2)
for lab, m in (('rosterable', X.dyn.values), ('all', np.ones(len(X), bool))):
    per = pd.Series(dd[m]).groupby(X.season.values[m]).mean()
    print(f'Deep bench by role against the Dec 12 projection, {lab} players: squared miss {per.mean():+.1f} +- '
          f'{2 * per.std() / np.sqrt(len(per)):.1f} (better in {(per < 0).sum()} of {len(per)} seasons)')

X['exp_now'] = res['now: our level and tier'][0]
for name in list(res)[1:]:
    X['exp_' + name] = res[name][0]
X.drop(columns=['weeks']).to_csv(os.path.join(HERE, 'role_heldout.csv.gz'), index=False)



# ---- write: the blend before week 1 (as params['sleeper_next'] has it in season) and the QB roles
P = json.load(open(OUT))
P['sleeper_pre'] = {q: {'w_next': W_ALL[q][0], 'w_later': W_ALL[q][1], 'scale_n': DYN_N[q]} for q in POS}
P['qb_role_pre'] = {'start_att': QB_START, 'other': {'p_first': round(RATES['other'][0], 4),
                                                     'miss_after_play': round(RATES['other'][1], 4)}}
P['depth_role_pre'] = {'pos': list(DEPTH_POS), 'cuts': DEPTH_CUTS, 'p_first': [round(DEPTH[b][0], 4) for b in sorted(DEPTH)],
                       'miss_after_play': [round(DEPTH[b][1], 4) for b in sorted(DEPTH)]}
P['depth_role_in'] = {'pos': list(DEPTH_POS), 'cuts': DEPTH_CUTS, 'p_next': [round(DEPTH_IN[b][0], 4) for b in sorted(DEPTH_IN)],
                      'miss_prior': [round(DEPTH_IN[b][1], 4) for b in sorted(DEPTH_IN)]}
json.dump(P, open(OUT, 'w'), indent=1)
print('wrote sleeper_pre, qb_role_pre, depth_role_pre and depth_role_in to', OUT)
