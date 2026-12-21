"""Is a point worth more to a team that's already strong? The contender test (Nov 30, 2026).

The historical trade check valued players by incremental title odds. Today's payout levels are in fit/ktc/README.md. A
stud premium for contenders would mean the same points add more title odds to a strong team than to a weak one. This
reruns those replays (2015-2025, Colin's league setups, real weekly points, 100 drafts x 40 schedules a season) and, in
each draft, records how strong the team receiving the player was before the season (its best lineup on preseason
levels, ranked 1-12 in the league) and the title odds the player added to it.

Then, by preseason rank: title odds added per 100 points above the title level (the historical straight-line rate,
fitted through the origin, a season below the level counting zero) against the rate for all teams, with 95% ranges
from resampling whole seasons; and the team's own title odds.

Results (Nov 30, 2026), rate against all teams:
  Super Dynasty: ranks 1-4 1.14 (1.11-1.17), 5-10 0.98 (0.97-1.00), 11th 0.89 (0.82-0.97), 12th 0.64 (0.56-0.71)
  Die Nasty:     ranks 1-4 1.08 (1.03-1.14), 5-10 1.02 (0.99-1.05), 11th 0.85 (0.77-0.95), 12th 0.72 (0.64-0.81)
Rerun Dec 8, 2026 with weekly waiver pickups (calibrate_levels.py, CL_WAIVERS=1 at the usage-matched ranks) and the
new levels: Super Dynasty 1.12 (1.08-1.16), 0.99 (0.97-1.02), 0.96 (0.92-1.01), 0.63 (0.56-0.70); Die Nasty 1.10
(1.06-1.13), 1.01 (0.98-1.04), 0.82 (0.75-0.89), 0.75 (0.68-0.82). The same within the ranges.
A real but modest contender edge; the weakest teams gain much less. No extra stud premium for contenders: by the size
of the season, strong and weak teams' rates have the same shape. Preseason strength predicts titles only loosely (the
top team's title odds average 13-14%, the 12th's 3-4%), which keeps the edge small. Teams whose real season went well
(title odds of 5-20% with the season known) gained twice the average rate, but no one knows that before the season.

usage: python3 -I fit/contender.py <nflverse_data_dir> <sleeper_dir> <league.json> <out_prefix> [drafts] [schedules]
         writes <out_prefix>_draws.csv.gz (one row per player-season and draft) and <out_prefix>_contender.json
       python3 -I fit/contender.py --summarize <draws.csv.gz> <superflex|1qb> <out.json>
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS = {'superflex': dict(QB=13.43071621, RB=7.84349131, WR=8.28816864, TE=7.73679126),
          '1qb': dict(QB=18.59025, RB=9.5895, WR=10.164, TE=8.42325)}
GROUPS = ([0, 4, 10, 11, 12], ['1-4', '5-10', '11', '12'])
CL = None


def run_season(S):
    rng = np.random.default_rng(S + 1000)
    P = CL.build_pool(S)
    reg = 14 if S >= 2021 else 13
    weeks = list(range(1, reg + 4))
    pts, played, exp = CL.week_arrays(S, P, weeks)
    pos = P.pos.values
    xi = np.where(played.any(0))[0]
    nX, W = len(xi), len(weeks)
    pre1 = P.pre.values[None, :].astype(float)
    out = []
    for r in range(CL.D):
        owner = CL.draft(P, rng)
        teams = [np.where(owner == t)[0] for t in range(CL.NT)]
        # preseason strength: each team's best lineup on preseason levels (points a game), ranked 1 = strongest
        strength = np.array([CL.lineups(teams[t], pos, pre1, pre1)[0][0, 0] for t in range(CL.NT)])
        rank = np.empty(CL.NT, int); rank[np.argsort(-strength, kind='stable')] = np.arange(1, CL.NT + 1)
        PT, EX, PS = pts, exp, pos
        if CL.WAIVERS:                       # weekly waiver pickups, as calibrate_levels.py's replays (Dec 8, 2026)
            wp, we = CL.waiver_line(owner, pos, pts, exp)
            PT, EX, PS = np.concatenate([pts, wp], 1), np.concatenate([exp, we], 1), np.concatenate([pos, np.array(CL.POS)])
            teams = [np.concatenate([tm, np.arange(len(pos), len(pos) + len(CL.POS))]) for tm in teams]
        MAX0, ACT0 = np.zeros((W, CL.NT)), np.zeros((W, CL.NT))
        for t in range(CL.NT):
            m, a = CL.lineups(teams[t], PS, PT, EX)
            MAX0[:, t], ACT0[:, t] = m[0], a[0]
        u = owner[xi]
        tgt = rng.integers(0, CL.NT, nX)
        wv = {}
        for p in CL.POS:
            free = np.where((owner < 0) & (pos == p))[0]
            wv[p] = free[np.argmax(P.pre.values[free])] if len(free) else None
        ACT_u, ACT_t = np.zeros((nX, W)), np.zeros((nX, W))
        for t in range(CL.NT):
            for p in CL.POS:
                sel = np.where((u == t) & (pos[xi] == p))[0]
                if len(sel):
                    cols = teams[t]
                    zero = np.array([np.where(cols == xi[j])[0][0] for j in sel])
                    w_i = wv[p]
                    ext = (p, np.repeat(pts[None, :, w_i], len(sel), 0), np.repeat(exp[None, :, w_i], len(sel), 0)) if w_i is not None else None
                    ACT_u[sel] = CL.lineups(cols, PS, PT, EX, extra=ext, zero=zero)[1]
                sel = np.where((tgt == t) & (u != t) & (pos[xi] == p))[0]
                if len(sel):
                    ACT_t[sel] = CL.lineups(teams[t], PS, PT, EX, extra=(p, pts[:, xi[sel]].T, exp[:, xi[sel]].T))[1]
        rows = np.arange(nX)
        A_act = np.repeat(ACT0[None], nX, 0)
        has_u = u >= 0
        A_act[rows[has_u], :, u[has_u]] = ACT_u[has_u]
        B_act = A_act.copy()
        same = has_u & (tgt == u)
        B_act[rows[same]] = ACT0
        other = ~same
        B_act[rows[other], :, tgt[other]] = ACT_t[other]
        opp = CL.opponents(rng, reg)
        cA, cB = CL.champions(A_act, opp, reg), CL.champions(B_act, opp, reg)
        pA = (cA == tgt[:, None]).mean(1)
        out.append(pd.DataFrame({'i': np.arange(nX), 'draft': r, 'rank': rank[tgt], 'strength': strength[tgt], 'same': same,
                                 'p_without': pA, 'd_title': (cB == tgt[:, None]).mean(1) - pA}))
    D = pd.concat(out, ignore_index=True)
    info = P.iloc[xi][['pid', 'name', 'pos']].reset_index(drop=True)
    info['pts'] = pts[:, xi].sum(0)
    info['g'] = played[:, xi].sum(0)
    D = D.join(info, on='i').drop(columns='i')
    D['season'] = S
    print(S, f'{nX} players x {CL.D} drafts', flush=True)
    return D


def summarize(D, league, B=200):
    """By preseason rank and rank group: title odds added per 100 points above the level (through the origin) against
    the rate for all teams, 95% ranges from resampling seasons, and the team's own title odds."""
    D = D[~D.same].copy()
    D['v'] = np.maximum(0.0, D.pts - D.pos.map(LEVELS[league]) * D.g) / 100
    seas = np.array(sorted(D.season.unique()))
    by = {s: D[D.season == s] for s in seas}
    rate = lambda z: (z.d_title * z.v).sum() / (z.v ** 2).sum()

    def groups(X):
        g = pd.cut(X['rank'], GROUPS[0], labels=GROUPS[1])
        k = rate(X)
        return X.groupby(g, observed=True).apply(lambda z: rate(z) / k)
    est = groups(D)
    rng = np.random.default_rng(3)
    boots = pd.DataFrame([groups(pd.concat([by[s] for s in rng.choice(seas, len(seas))])) for _ in range(B)])
    k = rate(D)
    return {'league': league, 'draws': int(len(D)), 'rate_per_100': round(100 * k, 2),
            'groups': {g: {'est': round(float(est[g]), 3), 'lo': round(float(boots[g].quantile(0.025)), 3),
                           'hi': round(float(boots[g].quantile(0.975)), 3)} for g in GROUPS[1]},
            'by_rank': {int(r): round(float(rate(z) / k), 3) for r, z in D.groupby('rank')},
            'title_odds_by_rank': {int(r): round(float(z.p_without.mean()), 4) for r, z in D.groupby('rank')},
            'multiplier': [round(float(est[GROUPS[1][np.searchsorted(GROUPS[0][1:], r, side='left')]]), 3) for r in range(1, 13)]}


if __name__ == '__main__':
    if sys.argv[1] == '--summarize':
        src, league, out = sys.argv[2:5]
        res = summarize(pd.read_csv(src), league)
        json.dump(res, open(out, 'w'), indent=1)
        print(json.dumps(res['groups']), res['multiplier'])
        sys.exit()
    sys.path.insert(0, HERE)
    ARGS = sys.argv[1:]
    sys.argv = [os.path.join(HERE, 'calibrate_levels.py')] + ARGS          # calibrate_levels reads its arguments on import
    import calibrate_levels as CL
    OUT = ARGS[3]
    with Pool(2) as pool:
        parts = pool.map(run_season, CL.SEASONS)
    D = pd.concat(parts, ignore_index=True)
    D.to_csv(OUT + '_draws.csv.gz', index=False)
    res = summarize(D, CL.C['name'])
    json.dump(res, open(OUT + '_contender.json', 'w'), indent=1)
    print(json.dumps(res, indent=1))
