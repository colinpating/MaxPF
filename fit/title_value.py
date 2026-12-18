"""Does the NFL prospect model's value buy titles at the same rate at every position? (Nov 29, 2026)

The prospect model (colinpating/NFL-prospect-model) values a drafted player by his points above the average backup at
his position over his first three NFL seasons, in Colin's superflex league with 1.00 per TE catch: QBs above the 12 best QBs left
out of the lineups (QB25-36), backs and receivers above the 24 best left out, TEs above TE13-24. This replays
2015-2025 as that league with real weekly points and asks what each drafted QB, RB, WR and TE did for a team's title
odds in his first three seasons.

For each season: draft 12 rosters of 26 from preseason levels, with some noise so rosters differ (D drafts), and play
each draft under K random schedules. Managers start the lineup that is best on the MaxPF model's in-season levels
among the players who play that week; 14 regular-season weeks (13 before 2021, when the NFL season was a week
shorter), then a 6-team bracket over the next three weeks. For each test player and draft, a random team gets him;
he leaves the team that drafted him, which adds the best undrafted player at his position. Title odds added: the
team's chance of winning the title with him less its chance without, over the K schedules, averaged over the drafts.
Also the points he adds to the team's started lineups (all weeks) and to its MaxPF (regular season).

Primary metric, set before running: title odds added per 100 points of the model's value, QBs against RBs, WRs and
TEs together, with ranges from resampling whole draft classes. Hypothesis: the same rate (ratio 1).

usage: python3 -I fit/title_value.py <nflverse_data_dir> <prospect_model_dir> <out_csv> [drafts] [schedules] [qb_repl_n] [qb_cap]
       TV_LEAGUE=1qb for the 1QB league (2 flex, no TE premium; the model's 1QB QB value); TV_SEASONS=2023,2024 for a subset
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from history import weekly, seasons, pool_means, POS
from maxpf import model
from maxpf.lineup import parse_slots, count_vectors, best_and_started

DATA, PM, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
D = int(sys.argv[4]) if len(sys.argv) > 4 else 60
K = int(sys.argv[5]) if len(sys.argv) > 5 else 40
QB_REPL_N = int(sys.argv[6]) if len(sys.argv) > 6 else 24
SEASONS = [int(x) for x in os.environ['TV_SEASONS'].split(',')] if os.environ.get('TV_SEASONS') else list(range(2015, 2026))
LEAGUE = os.environ.get('TV_LEAGUE', 'superflex')                # or 1qb: Colin's other league (K and DEF left out)
SLOTS = parse_slots(['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX'] if LEAGUE == 'superflex'
                    else ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX'])
NT, NP, ROSTER = 12, 6, 26
CAPS = {'QB': int(sys.argv[7]) if len(sys.argv) > 7 else 4, 'RB': 9, 'WR': 10, 'TE': 4}
REPL_N = {'QB': QB_REPL_N, 'RB': 36, 'WR': 42, 'TE': 14}     # draft values: points above this rank at each position
TE_BONUS = 0.50 if LEAGUE == 'superflex' else 0.0          # TE catches count 1.00 in the superflex league
NOISE = 1.5                                                  # draft-value noise, points a game

# ---- data: real weekly points in the league's scoring, preseason and in-season levels ----
d = weekly(DATA, 2012, 2025)
te = d.position == 'TE'
d.loc[te, 'pts'] += TE_BONUS * d.loc[te, 'receptions'].fillna(0)
d.loc[te, 'xpts'] += TE_BONUS * d.loc[te, 'receptions'].fillna(0)
s = seasons(d)
pm = pool_means(s)
meta = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'birth_date', 'rookie_season', 'last_season', 'draft_year',
                                                   'draft_round', 'draft_pick', 'position', 'display_name']]
meta = meta.drop_duplicates('gsis_id').set_index('gsis_id')
meta['birth_date'] = pd.to_datetime(meta.birth_date, errors='coerce')
S_IDX = s.set_index(['player_id', 'season'])


def test_players():
    """Drafted QBs, RBs, WRs and TEs in the prospect model, with its value for each of their first three seasons."""
    picks = pd.read_csv(f'{PM}/data/nfl/draft_picks.csv', low_memory=False)[['season', 'pick', 'gsis_id']].dropna()
    picks = picks.drop_duplicates(['season', 'pick']).set_index(['season', 'pick']).gsis_id
    out = []
    for pos in ('qb', 'rb', 'wr', 'te'):
        pl = pd.DataFrame(json.load(open(f'{PM}/outputs/{pos}_players.json'))['rows'])[['player', 'draft_class', 'pick']]
        rows = pd.DataFrame(json.load(open(f'{PM}/outputs/{pos}_nfl.json'))['rows'])
        rows['draft_class'] = rows.season - rows.nfl_year + 1
        col = ({'qb': 'value_superflex', 'te': 'value_tep'} if LEAGUE == 'superflex' else {'qb': 'value_1qb'}).get(pos, 'value')
        rows = rows.merge(pl, on=['player', 'draft_class'])
        rows = rows[(rows.nfl_year <= 3) & rows.season.isin(SEASONS) & ~rows.partial.astype(bool)]
        rows['gsis'] = [picks.get((int(c), int(p))) if pd.notna(p) else None for c, p in zip(rows.draft_class, rows.pick)]
        out.append(rows.assign(pos=pos.upper(), model_value=rows[col])[['gsis', 'player', 'pos', 'draft_class', 'pick',
                                                                       'season', 'nfl_year', 'played', 'ppg', 'model_value']])
    t = pd.concat(out, ignore_index=True)
    return t[t.gsis.notna()].reset_index(drop=True)


def build_pool(S, extra):
    """Preseason levels for everyone who could be on a roster in season S: last three seasons' players, this
    season's drafted rookies, and the test players."""
    cand = set(s[s.season.between(S - 3, S - 1)].player_id)
    rook = set(meta[(meta.draft_year == S) & meta.position.isin(POS)].index)
    rows = []
    for pid in sorted(cand | rook | set(extra)):
        if pid not in meta.index:
            continue
        m = meta.loc[pid]
        if pd.notna(m.last_season) and m.last_season < S:
            continue
        hist, pos = [], None
        for j in (1, 2, 3):
            if (pid, S - j) in S_IDX.index:
                x = S_IDX.loc[(pid, S - j)]
                hist.append((float(x.ppg), float(x.g))); pos = pos or x.position
            else:
                hist.append((0.0, 0.0))
        pos = pos or m.position
        if pos not in POS:
            continue
        age = (pd.Timestamp(f'{S}-09-01') - m.birth_date).days / 365.25 if pd.notna(m.birth_date) else np.nan
        start = m.rookie_season if pd.notna(m.rookie_season) else (m.draft_year if pd.notna(m.draft_year) else S - 3)
        yexp = max(0, int(S - start))
        M = float(pm.get((S - 1, pos), np.nan))
        pick = float(m.draft_pick) if pd.notna(m.draft_pick) and yexp == 0 else (300.0 if yexp == 0 else None)
        lvl, rel = model.preseason_level(pos, hist, age, M, yexp, pick=pick)
        rows.append({'pid': pid, 'name': m.display_name, 'pos': pos, 'pre': float(lvl), 'rel': float(rel), 'M': M,
                     'W': model.history_weight(pos, hist), 'rookie': yexp == 0})
    P = pd.DataFrame(rows)
    repl = {p: P[P.pos == p].pre.nlargest(REPL_N[p]).min() for p in POS}
    P['value'] = P.pre - P.pos.map(repl)
    return P.reset_index(drop=True)


def week_arrays(S, P, weeks):
    """Points (weeks x players), whether he played, and the in-season level a manager would go on that week."""
    g = d[d.season == S]
    idx = {pid: i for i, pid in enumerate(P.pid)}
    n, W = len(P), len(weeks)
    pts, played = np.zeros((W, n)), np.zeros((W, n), bool)
    games = {}
    for r in g[g.player_id.isin(idx)].itertuples():
        if r.week in weeks:
            i = idx[r.player_id]
            pts[r.week - 1, i] = max(r.pts, 0.0); played[r.week - 1, i] = True
        games.setdefault(r.player_id, []).append((int(r.week), float(r.pts), float(r.xpts) if r.has_ep else None))
    exp = np.zeros((W, n))
    for i, x in enumerate(P.itertuples()):
        gl = sorted(games.get(x.pid, []))
        tier = model.tier_of(x.pos, x.pre, x.M)
        for w in weeks:
            before = [q for q in gl if q[0] < w]
            exp[w - 1, i] = model.inseason_level(x.pos, x.pre, x.rel, before, W=x.W, rookie=x.rookie, started=w > 1, tier=tier)[0]
    return pts, played, exp * played


def draft(P, rng):
    v = P.value.values + rng.standard_normal(len(P)) * NOISE
    order = list(np.argsort(-v, kind='stable'))
    pos = P.pos.values
    owner = np.full(len(P), -1)
    counts = [{p: 0 for p in POS} for _ in range(NT)]
    for r in range(ROSTER):
        for t in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1)):
            for k, i in enumerate(order):
                if counts[t][pos[i]] < CAPS[pos[i]]:
                    owner[i] = t; counts[t][pos[i]] += 1; order.pop(k)
                    break
    return owner


_combo_cache = {}


def lineups(cols, pos, pts, exp, extra=None, zero=None):
    """MaxPF and started points by week for one team, for a batch of variants: extra = (pos, pts (B, W), exp (B, W))
    adds one player; zero = (B,) column (in cols' order) to drop, or -1. Returns (MAX, ACT), each (B, W)."""
    sc, ex = pts[:, cols], exp[:, cols]
    ps = list(pos[cols])
    B = 1 if extra is None and zero is None else (len(extra[1]) if extra is not None else len(zero))
    sc = np.broadcast_to(sc, (B,) + sc.shape).copy(); ex = np.broadcast_to(ex, (B,) + ex.shape).copy()
    if zero is not None:
        for b, j in enumerate(zero):
            if j >= 0:
                sc[b, :, j] = 0.0; ex[b, :, j] = 0.0
    if extra is not None:
        sc = np.concatenate([sc, extra[1][:, :, None]], -1); ex = np.concatenate([ex, extra[2][:, :, None]], -1)
        ps = ps + [extra[0]]
    ps = np.array(ps)
    pos_idx = {p: np.where(ps == p)[0] for p in POS}
    key = tuple(len(pos_idx[p]) for p in POS)
    if key not in _combo_cache:
        _combo_cache[key] = count_vectors(SLOTS, dict(zip(POS, key)))
    return best_and_started(sc, ex, pos_idx, SLOTS, _combo_cache[key])


def opponents(rng, reg):
    """K random round-robin schedules: opp[k, week, team]."""
    opp = np.zeros((K, reg, NT), int)
    for k in range(K):
        teams = list(rng.permutation(NT))
        for w in range(reg):
            r = w % (NT - 1)
            tt = [teams[0]] + teams[1:][r:] + teams[1:][:r]
            for i in range(NT // 2):
                a, b = tt[i], tt[NT - 1 - i]
                opp[k, w, a], opp[k, w, b] = b, a
    return opp


def champions(ACT, opp, reg):
    """ACT (B, weeks, teams) started points; opp (K, reg, teams). Champion (B, K): best record (points for breaks ties)
    seeds 6; 1 and 2 have a bye; 3 v 6 and 4 v 5, then 1 v the 4/5 winner and 2 v the 3/6 winner, then the final."""
    Bn = ACT.shape[0]
    wins = np.zeros((Bn, K, NT))
    for w in range(reg):
        a = ACT[:, w, :]
        wins += a[:, None, :] > a[:, opp[:, w, :]]
    pf = ACT[:, :reg, :].sum(1)
    key = wins + pf[:, None, :] / 1e5
    seed = np.argsort(-key, axis=-1, kind='stable')[..., :NP]               # (B, K, 6): team at seeds 1..6
    def sc(team, w):
        return np.take_along_axis(np.broadcast_to(ACT[:, w, None, :], (Bn, K, NT)), team[..., None], -1)[..., 0]
    def game(x, y, w):
        return np.where(sc(x, w) >= sc(y, w), x, y)
    s = [seed[..., i] for i in range(NP)]
    w45, w36 = game(s[3], s[4], reg), game(s[2], s[5], reg)
    f1, f2 = game(s[0], w45, reg + 1), game(s[1], w36, reg + 1)
    return game(f1, f2, reg + 2)


def run_season(S):
    rng = np.random.default_rng(S)
    T = TEST[TEST.season == S]
    P = build_pool(S, set(T.gsis))
    reg = 14 if S >= 2021 else 13
    weeks = list(range(1, reg + 4))
    pts, played, exp = week_arrays(S, P, weeks)
    pos = P.pos.values
    idx = {pid: i for i, pid in enumerate(P.pid)}
    T = T[T.gsis.isin(idx)].copy()
    xi = np.array([idx[g] for g in T.gsis])
    nX, W = len(T), len(weeks)
    acc = {k: np.zeros(nX) for k in ('d_title', 'd_started', 'd_maxpf', 'rostered', 'p_base')}
    qb_rostered = []
    for _ in range(D):
        owner = draft(P, rng)
        qb_rostered.append(int(((owner >= 0) & (pos == 'QB')).sum()))
        teams = [np.where(owner == t)[0] for t in range(NT)]
        MAX0, ACT0 = np.zeros((W, NT)), np.zeros((W, NT))
        for t in range(NT):
            m, a = lineups(teams[t], pos, pts, exp)
            MAX0[:, t], ACT0[:, t] = m[0], a[0]
        u = owner[xi]
        tgt = rng.integers(0, NT, nX)
        # waiver pickup by position: the best undrafted player there on preseason level
        wv = {}
        for p in POS:
            free = np.where((owner < 0) & (pos == p))[0]
            wv[p] = free[np.argmax(P.pre.values[free])] if len(free) else None
        # team u without X (plus the waiver player), and team t with X
        MAX_u, ACT_u = np.zeros((nX, W)), np.zeros((nX, W))
        MAX_t, ACT_t = np.zeros((nX, W)), np.zeros((nX, W))
        for t in range(NT):
            for p in POS:
                sel = np.where((u == t) & (pos[xi] == p))[0]
                if len(sel):
                    cols = teams[t]
                    zero = np.array([np.where(cols == xi[j])[0][0] for j in sel])
                    w_i = wv[p]
                    ext = (p, np.repeat(pts[None, :, w_i], len(sel), 0), np.repeat(exp[None, :, w_i], len(sel), 0)) if w_i is not None else None
                    m, a = lineups(cols, pos, pts, exp, extra=ext, zero=zero)
                    MAX_u[sel], ACT_u[sel] = m, a
                sel = np.where((tgt == t) & (u != t) & (pos[xi] == p))[0]
                if len(sel):
                    ext = (p, pts[:, xi[sel]].T, exp[:, xi[sel]].T)
                    m, a = lineups(teams[t], pos, pts, exp, extra=ext)
                    MAX_t[sel], ACT_t[sel] = m, a
        rows = np.arange(nX)
        A_act = np.repeat(ACT0[None], nX, 0); A_max = np.repeat(MAX0[None], nX, 0)
        has_u = u >= 0
        A_act[rows[has_u], :, u[has_u]] = ACT_u[has_u]; A_max[rows[has_u], :, u[has_u]] = MAX_u[has_u]
        B_act, B_max = A_act.copy(), A_max.copy()
        same = has_u & (tgt == u)
        B_act[rows[same]] = ACT0; B_max[rows[same]] = MAX0
        other = ~same
        B_act[rows[other], :, tgt[other]] = ACT_t[other]; B_max[rows[other], :, tgt[other]] = MAX_t[other]
        opp = opponents(rng, reg)
        cA, cB = champions(A_act, opp, reg), champions(B_act, opp, reg)
        acc['d_title'] += (cB == tgt[:, None]).mean(1) - (cA == tgt[:, None]).mean(1)
        acc['p_base'] += (cA == tgt[:, None]).mean(1)
        acc['d_started'] += B_act[rows, :, tgt].sum(1) - A_act[rows, :, tgt].sum(1)
        acc['d_maxpf'] += B_max[rows, :reg, tgt].sum(1) - A_max[rows, :reg, tgt].sum(1)
        acc['rostered'] += has_u
    for k, v in acc.items():
        T[k] = v / D
    T['own_pts'] = pts[:, xi].sum(0)
    T['qbs_rostered'] = float(np.mean(qb_rostered))
    print(S, f'{nX} test players, {len(P)} in the pool, {T.rostered.mean():.0%} rostered, {np.mean(qb_rostered):.1f} QBs rostered, '
             f'mean title odds {T.p_base.mean():.3f}', flush=True)
    return T


TEST = test_players()

if __name__ == '__main__':
    with Pool(2) as pool:
        parts = pool.map(run_season, list(SEASONS))
    out = pd.concat(parts, ignore_index=True)
    out.to_csv(OUT, index=False)
    print('wrote', OUT, len(out))
