"""Replacement levels measured, not picked: for any league setup, what a player at each position really adds.

A player's value to a team is its best lineup with him less its best lineup without him, each week. Points above a
replacement level (his points less L a game in the games he plays, a season below zero counting as zero) is the
shortcut, and L is the number that has to be right. This measures it. Replay past NFL seasons (2015-2025) as the
league with real weekly points: per season, D drafts of the league's rosters (each team holds as many QBs, RBs, WRs
and TEs as a team in the real league does: the real teams' counts, shuffled), each played under K random schedules.
Managers start the lineup that is best on their projection for the week among the players who play: the MaxPF model's
in-season level, blended for 2020-2025 with Sleeper's projection for that week as the live model blends it
(rescaled by position to our levels, players without an injury tag). Regular season of 14 weeks (13 before 2021, when
the NFL season was a week shorter), then a 6-team bracket.

Every player who plays in a season goes to a random team in each draft (leaving the team that drafted him, which adds
the best undrafted player at his position), and we record what that team gains: started points (all weeks), MaxPF
(the best lineup in hindsight, regular season) and title odds. Then, for each position:
  started, maxpf   L that makes points above L match the points he added (least squares over player-seasons)
  title            the same against title odds, title odds = k x (points above L)^g with one k and g for all positions
                   (g above 1: big seasons buy more titles per point)
95% ranges from refitting on whole seasons drawn with replacement.

usage: python3 -I fit/calibrate_levels.py <nflverse_data_dir> <sleeper_dir> <league.json> <out_prefix> [drafts] [schedules]
league.json: {"name": ..., "teams": 12, "slots": ["QB", "RB", ...], "playoff_teams": 6, "te_bonus": 0.75, "ppr": 0.5,
              "rosters": [{"QB": 3, "RB": 9, "WR": 10, "TE": 4}, ...]}   (one per real team; see tools/publish.py)
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from history import weekly, seasons, pool_means, injuries, POS
from maxpf import model, usage
from maxpf.lineup import parse_slots, count_vectors, best_and_started

DATA, SDIR, CFG, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
D = int(sys.argv[5]) if len(sys.argv) > 5 else 150
K = int(sys.argv[6]) if len(sys.argv) > 6 else 40
C = json.load(open(CFG))
SEASONS = [int(x) for x in os.environ['CL_SEASONS'].split(',')] if os.environ.get('CL_SEASONS') else list(range(2015, 2026))
SLOTS = parse_slots(C['slots'])
NT, NP = int(C.get('teams', 12)), int(C.get('playoff_teams', 6))
TE_BONUS, PPR = float(C.get('te_bonus', 0.0)), float(C.get('ppr', 0.5))
ROSTERS = [{p: int(r.get(p, 0)) for p in POS} for r in C['rosters']]
REPL_N = {'QB': 2 * NT if any('QB' in f for f in SLOTS.flex) else NT, 'RB': 3 * NT, 'WR': 7 * NT // 2, 'TE': NT + NT // 6}
NOISE = 1.5                     # draft-value noise, points a game
WAIVERS = os.environ.get('CL_WAIVERS', '0') == '1'     # in-season pickups (Dec 8, 2026): see waiver_line
_wr = os.environ.get('CL_WAIVER_RANK', '3')   # one rank for every position, or by position: QB:1,RB:6,WR:6,TE:5
WAIVER_RANK = {p: int(v) for p, v in (x.split(':') for x in _wr.split(','))} if ':' in _wr else {p: int(_wr) for p in ('QB', 'RB', 'WR', 'TE')}
SLEEPER_FROM = 2020
W_NEXT = {p: v['w_next'] for p, v in model.params()['sleeper_next'].items()}
STAT = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
        'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2}

# ---- real weekly points in the league's scoring (nflverse standard plus ppr a catch, plus the TE bonus) ----
d = weekly(DATA, 2012, max(SEASONS))
rec = d.receptions.fillna(0)
d['pts'] = d.pts + (PPR - 0.5) * rec + np.where(d.position == 'TE', TE_BONUS * rec, 0.0)
d['xpts'] = d.xpts + (PPR - 0.5) * rec + np.where(d.position == 'TE', TE_BONUS * rec, 0.0)
s = seasons(d)
pm = pool_means(s)
meta = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'birth_date', 'rookie_season', 'last_season', 'draft_year',
                                                   'draft_round', 'draft_pick', 'position', 'display_name']]
meta = meta.drop_duplicates('gsis_id').set_index('gsis_id')
meta['birth_date'] = pd.to_datetime(meta.birth_date, errors='coerce')
S_IDX = s.set_index(['player_id', 'season'])


def sleeper_projections():
    """{(gsis, season, week): Sleeper's projected points in this scoring}, and injury tags {(gsis, season, week)}."""
    nf = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']]
    nf['espn_id'] = [str(int(v)) if pd.notna(v) else '' for v in pd.to_numeric(nf.espn_id, errors='coerce')]
    nf = nf.astype(str).replace({'None': '', 'nan': '', 'NaT': ''})
    match = usage.Matcher(nf)
    sp = pd.read_csv(f'{SDIR}/sleeper_players.csv.gz', dtype=str).fillna('')
    gsis = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
    pr = pd.read_csv(f'{SDIR}/sleeper_projections.csv.gz', dtype={'player_id': str}, low_memory=False)
    pr = pr[pr.position.isin(POS) & pr.season.between(SLEEPER_FROM, max(SEASONS))].copy()
    pr['player_id'] = pr.player_id.map(gsis)
    pr = pr.dropna(subset=['player_id'])
    num = lambda k: pd.to_numeric(pr[k], errors='coerce').fillna(0) if k in pr else 0.0
    pr['sproj'] = sum(num(k) * v for k, v in STAT.items()) + num('rec') * (PPR + np.where(pr.position == 'TE', TE_BONUS, 0.0))
    pr = pr.groupby(['player_id', 'season', 'week'], as_index=False).sproj.max()
    inj = injuries(DATA, SLEEPER_FROM, max(SEASONS))
    inj = inj[inj.report_status.isin(['Questionable', 'Doubtful', 'Out'])]
    return ({(a, int(b), int(c)): float(v) for a, b, c, v in zip(pr.player_id, pr.season, pr.week, pr.sproj)},
            set(zip(inj.gsis_id, inj.season.astype(int), inj.week.astype(int))))


SPROJ, TAGGED = sleeper_projections()


def build_pool(S):
    cand = set(s[s.season.between(S - 3, S - 1)].player_id) | set(s[s.season == S].player_id)
    rook = set(meta[(meta.draft_year == S) & meta.position.isin(POS)].index)
    rows = []
    for pid in sorted(cand | rook):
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
        pos = pos or ((pid, S) in S_IDX.index and S_IDX.loc[(pid, S)].position) or m.position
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
    """Points (weeks x players), whether he played, and what a manager projects for him that week (0 if he sits out)."""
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
    ours = np.zeros((W, n))
    for i, x in enumerate(P.itertuples()):
        gl = sorted(games.get(x.pid, []))
        tier = model.tier_of(x.pos, x.pre, x.M)
        for w in weeks:
            ours[w - 1, i] = model.inseason_level(x.pos, x.pre, x.rel, [q for q in gl if q[0] < w], W=x.W, rookie=x.rookie,
                                                  started=w > 1, tier=tier)[0]
    exp = ours.copy()
    if S >= SLEEPER_FROM:
        pos = P.pos.values
        for w in weeks:
            sp = np.array([SPROJ.get((pid, S, w), 0.0) for pid in P.pid])
            ok = (sp > 0.5) & np.array([(pid, S, w) not in TAGGED for pid in P.pid]) & played[w - 1]
            for p in POS:
                m = ok & (pos == p)
                if m.sum() >= 5 and sp[m].sum() > 0:
                    fac = ours[w - 1, m].sum() / sp[m].sum()
                    exp[w - 1, m] = (1 - W_NEXT[p]) * ours[w - 1, m] + W_NEXT[p] * sp[m] * fac
    return pts, played, exp * played


def waiver_line(owner, pos, pts, exp):
    """In-season pickups (Dec 8, 2026; Colin, on the replay rosters): each week, the free agent a team short at a position
    could pick up there, the WAIVER_RANK[position]-th best undrafted player by that week's projection among those who play
    (other teams claim too, so not the very best). Every team can start him in place of its own players, chosen by
    projection like them. Set the ranks so replay teams start a pickup about as often as real teams do
    (fit/waiver_usage.py): matching the projections of the pickups real teams started (fit/waiver_history.py) put the
    1QB QB pickup at the best free agent, and replay teams then started a waiver QB 26 times per 100 team-weeks, against
    4 in Die Nasty. By usage (points from started pickups per team-week): 1QB QB:5,RB:7,WR:6,TE:8; superflex
    QB:4,RB:8,WR:5,TE:12. Returns his points and projection, (weeks, positions in POS order)."""
    W = pts.shape[0]
    wp, we = np.zeros((W, len(POS))), np.zeros((W, len(POS)))
    for j, p in enumerate(POS):
        free = np.where((owner < 0) & (pos == p))[0]
        if not len(free):
            continue
        e = exp[:, free]
        pick = np.argsort(-e, axis=1, kind='stable')[:, min(WAIVER_RANK[p], len(free)) - 1]
        we[:, j] = e[np.arange(W), pick]; wp[:, j] = pts[np.arange(W), free[pick]]
    return wp, we


def draft(P, rng):
    """Snake draft on preseason value with some noise; each team fills the position counts of one real team."""
    quota = [dict(ROSTERS[k]) for k in rng.permutation(len(ROSTERS))[:NT]]
    v = P.value.values + rng.standard_normal(len(P)) * NOISE
    order = list(np.argsort(-v, kind='stable'))
    pos = P.pos.values
    owner = np.full(len(P), -1)
    left = [sum(q.values()) for q in quota]
    for r in range(max(left)):
        for t in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1)):
            if left[t] <= 0:
                continue
            for k, i in enumerate(order):
                if quota[t][pos[i]] > 0:
                    owner[i] = t; quota[t][pos[i]] -= 1; left[t] -= 1; order.pop(k)
                    break
    return owner


_combo_cache = {}


def lineups(cols, pos, pts, exp, extra=None, zero=None):
    """(MAX, ACT), each (B, weeks), for a batch of variants of one team: extra = (pos, pts (B, W), exp (B, W)) adds one
    player; zero = (B,) column (in cols' order) to drop, or -1."""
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
    """Champion (B, K) from started points (B, weeks, teams), seeded by wins then points for. Six teams: 1 and 2 rest,
    3 v 6 and 4 v 5, then 1 v the 4/5 winner and 2 v the 3/6 winner, then the final. Four teams: 1 v 4, 2 v 3, final."""
    Bn = ACT.shape[0]
    wins = np.zeros((Bn, K, NT))
    for w in range(reg):
        a = ACT[:, w, :]
        wins += a[:, None, :] > a[:, opp[:, w, :]]
    pf = ACT[:, :reg, :].sum(1)
    seed = np.argsort(-(wins + pf[:, None, :] / 1e5), axis=-1, kind='stable')[..., :NP]
    sc = lambda team, w: np.take_along_axis(np.broadcast_to(ACT[:, w, None, :], (Bn, K, NT)), team[..., None], -1)[..., 0]
    game = lambda x, y, w: np.where(sc(x, w) >= sc(y, w), x, y)
    s_ = [seed[..., i] for i in range(NP)]
    if NP == 6:
        f1, f2 = game(s_[0], game(s_[3], s_[4], reg), reg + 1), game(s_[1], game(s_[2], s_[5], reg), reg + 1)
    elif NP == 4:
        f1, f2 = game(s_[0], s_[3], reg + 1), game(s_[1], s_[2], reg + 1)
    else:
        raise ValueError('playoff_teams must be 4 or 6')
    return game(f1, f2, reg + 2)


def run_season(S):
    rng = np.random.default_rng(S)
    P = build_pool(S)
    reg = 14 if S >= 2021 else 13
    weeks = list(range(1, reg + 4))
    pts, played, exp = week_arrays(S, P, weeks)
    pos = P.pos.values
    xi = np.where(played.any(0))[0]                              # test players: everyone who played in these weeks
    nX, W = len(xi), len(weeks)
    acc = {k: np.zeros(nX) for k in ('d_title', 'd_started', 'd_maxpf', 'rostered', 'p_base')}
    for _ in range(D):
        owner = draft(P, rng)
        teams = [np.where(owner == t)[0] for t in range(NT)]
        PT, EX, PS = pts, exp, pos
        if WAIVERS:                                              # each team also holds this week's pickup at each position
            wp, we = waiver_line(owner, pos, pts, exp)
            PT, EX, PS = np.concatenate([pts, wp], 1), np.concatenate([exp, we], 1), np.concatenate([pos, np.array(POS)])
            teams = [np.concatenate([tm, np.arange(len(pos), len(pos) + len(POS))]) for tm in teams]
        MAX0, ACT0 = np.zeros((W, NT)), np.zeros((W, NT))
        for t in range(NT):
            m, a = lineups(teams[t], PS, PT, EX)
            MAX0[:, t], ACT0[:, t] = m[0], a[0]
        u = owner[xi]
        tgt = rng.integers(0, NT, nX)
        wv = {}
        for p in POS:
            free = np.where((owner < 0) & (pos == p))[0]
            wv[p] = free[np.argmax(P.pre.values[free])] if len(free) else None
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
                    m, a = lineups(cols, PS, PT, EX, extra=ext, zero=zero)
                    MAX_u[sel], ACT_u[sel] = m, a
                sel = np.where((tgt == t) & (u != t) & (pos[xi] == p))[0]
                if len(sel):
                    m, a = lineups(teams[t], PS, PT, EX, extra=(p, pts[:, xi[sel]].T, exp[:, xi[sel]].T))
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
    T = P.iloc[xi][['pid', 'name', 'pos', 'pre']].copy()
    for k, v in acc.items():
        T[k] = v / D
    T['season'] = S
    T['pts'] = pts[:, xi].sum(0)                     # his points and games over the same weeks
    T['g'] = played[:, xi].sum(0)
    T['pts_reg'] = pts[:reg, xi].sum(0); T['g_reg'] = played[:reg, xi].sum(0)
    print(S, f'{nX} players, {T.rostered.mean():.0%} rostered, mean title odds {T.p_base.mean():.3f}', flush=True)
    return T


def value(t, L, reg=False):
    pts, g = (t.pts_reg, t.g_reg) if reg else (t.pts, t.g)
    return np.maximum(0.0, pts.values - L * g.values)


def fit_points(t, col, reg=False):
    """L for each position that makes points above L match what players added (least squares)."""
    out = {}
    for p in POS:
        x = t[t.pos == p]
        r = least_squares(lambda L: x[col].values - value(x, L[0], reg), [8.0], bounds=(0, 40))
        out[p] = float(r.x[0])
    return out


def fit_title(t, curve=True):
    """One k (and g) for all positions, L by position: title odds = k x (points above L / 100)^g."""
    def res(th):
        lk, g = th[0], (th[1] if curve else 1.0)
        Ls = dict(zip(POS, th[-4:]))
        return np.concatenate([t[t.pos == p].d_title.values - np.exp(lk) * (value(t[t.pos == p], Ls[p]) / 100) ** g for p in POS])
    x0 = [np.log(0.03)] + ([1.2] if curve else []) + [12.0, 8.0, 8.0, 6.0]
    lo = [-10] + ([0.5] if curve else []) + [0] * 4
    hi = [0] + ([3.0] if curve else []) + [40] * 4
    r = least_squares(res, x0, bounds=(lo, hi))
    th = r.x
    return {'k_per_100': float(np.exp(th[0])), 'g': float(th[1]) if curve else 1.0, **dict(zip(POS, map(float, th[-4:])))}


def summarize(T):
    seas = np.array(sorted(T.season.unique()))
    by = {y: T[T.season == y] for y in seas}
    fits = {'started': lambda t: fit_points(t, 'd_started'), 'maxpf': lambda t: fit_points(t, 'd_maxpf', reg=True),
            'title': lambda t: fit_title(t), 'title_linear': lambda t: fit_title(t, curve=False)}
    rng = np.random.default_rng(11)
    out = {}
    for name, f in fits.items():
        est = f(T)
        boots = [f(pd.concat([by[y] for y in rng.choice(seas, len(seas))])) for _ in range(100 if name.startswith('title') else 200)]
        out[name] = {k: dict(est=v, lo=float(np.percentile([b[k] for b in boots], 2.5)), hi=float(np.percentile([b[k] for b in boots], 97.5)))
                     for k, v in est.items()}
    return out


if __name__ == '__main__':
    with Pool(2) as pool:
        parts = pool.map(run_season, SEASONS)
    T = pd.concat(parts, ignore_index=True)
    T.to_csv(OUT + '_players.csv', index=False)
    res = summarize(T)
    res['league'] = {k: v for k, v in C.items() if k != 'rosters'}
    res['rosters_per_team'] = {p: float(np.mean([r[p] for r in ROSTERS])) for p in POS}
    res['runs'] = dict(seasons=SEASONS, drafts=D, schedules=K, player_seasons=int(len(T)), waivers=WAIVERS, waiver_rank=WAIVER_RANK if WAIVERS else None)
    json.dump(res, open(OUT + '.json', 'w'), indent=1)
    print(json.dumps({k: {p: round(v['est'], 2) for p, v in res[k].items()} for k in ('started', 'maxpf', 'title', 'title_linear')}, indent=1))
