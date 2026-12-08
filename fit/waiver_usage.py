"""How often do teams start a waiver pickup: in Colin's real leagues, and in the replays at each waiver rank? (Dec 8, 2026)

Colin, on the 1QB replays with the best free-agent QB as the weekly pickup: "I'm looking at the projections for Dynasty,
1 quarterback league this week, and the waiver wire quarterbacks are all projecting for like 11 points or less." The
ranks first set from fit/waiver_history.py matched the projections of the pickups teams actually started, but not how
often they start one: in the replays every team can start the k-th best free agent every week, while in a real league
one team claims him. So the ranks should match usage. This measures both sides.

  real:   a start counts when the player's stint on that roster began after week 1 and he was on no roster the week
          before it began (a waiver or free-agent add, kept as long as he stays); only players Sleeper projected to
          play (above 0.5), so dead teams starting idle players don't count. Regular-season weeks played so far.
  replay: the replays' drafts (fit/calibrate_levels.py), each position's pickup at ranks 1..R added to every team that
          also holds the other positions' pickups at the given ranks; started when the lineup chosen by projection
          changes. Regular-season weeks.

usage: python3 -I fit/waiver_usage.py real <league_history_dir> <sleeper_dir>
       python3 -I fit/waiver_usage.py replay <nfl_data_dir> <sleeper_dir> <league.json> <seasons> <drafts> <ranks> [R]
         ranks: the other positions' pickups, e.g. QB:4,RB:9,WR:8,TE:5
"""
import json
import os
import sys

import numpy as np
import pandas as pd

POS = ('QB', 'RB', 'WR', 'TE')


def real(H, SD):
    L = pd.read_csv(os.path.join(H, 'leagues.csv'), dtype={'league_id': str})
    W = pd.read_csv(os.path.join(H, 'weeks.csv.gz'), dtype={'league_id': str, 'player_id': str})
    SP = pd.read_csv(os.path.join(SD, 'sleeper_players.csv.gz'), dtype=str)
    PR = pd.read_csv(os.path.join(SD, 'sleeper_projections.csv.gz'), dtype={'player_id': str}, usecols=['season', 'week', 'player_id', 'pts_half_ppr'])
    proj = PR.set_index(['player_id', 'season', 'week']).pts_half_ppr.to_dict()
    W['pos'] = W.player_id.map(SP.set_index('player_id').position.to_dict())
    name = L.set_index('league_id').name.to_dict()
    tw, rows = {}, []
    for lid, g in W.groupby('league_id'):
        lg, yr = name[lid], int(g.season.iloc[0])
        played = g.groupby('week').points.apply(lambda s: (s.fillna(0) != 0).any())
        weeks = [w for w in range(1, 15) if played.get(w, False)]
        on = {w: set(x.player_id) for w, x in g.groupby('week')}
        by = {k: set(x.player_id) for k, x in g.groupby(['week', 'roster_id'])}
        tw[lg] = tw.get(lg, 0) + g.roster_id.nunique() * len(weeks)
        for x in g[(g.starter == 1) & g.week.isin(weeks) & g.pos.isin(POS)].itertuples():
            w0 = x.week
            while w0 > 1 and x.player_id in by.get((w0 - 1, x.roster_id), set()):
                w0 -= 1
            p = proj.get((x.player_id, yr, x.week), np.nan)
            if w0 > 1 and x.player_id not in on.get(w0 - 1, set()) and p > 0.5:
                rows.append(dict(league=lg, pos=x.pos, points=x.points, proj=p))
    R = pd.DataFrame(rows)
    out = {}
    for lg, n in tw.items():
        r = R[R.league == lg]
        out[lg] = {p: dict(starts_per_100_team_weeks=round(100 * (r.pos == p).sum() / n, 1), pts_when_started=round(float(r[r.pos == p].points.mean()), 1),
                           proj_when_started=round(float(r[r.pos == p].proj.mean()), 1)) for p in POS}
        out[lg]['team_weeks'] = n
    return out


def replay(data, SD, cfg, seasons, D, ranks, R=12):
    sys.argv = ['calibrate_levels.py', data, SD, cfg, '/tmp/waiver_usage_tmp', '5', '2']
    os.environ['CL_SEASONS'] = ','.join(map(str, seasons)); os.environ['CL_WAIVERS'] = '1'
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calibrate_levels.py')
    src = open(path).read()
    g = {'__name__': 'waiver_usage', '__file__': path}
    exec(compile(src[:src.index("if __name__ == '__main__':")], path, 'exec'), g)
    NT = g['NT']
    acc = {(p, k): [0, 0, 0.0, 0.0] for p in POS for k in range(1, R + 1)}   # team-weeks, starts, projection, points
    for S in seasons:
        rng = np.random.default_rng(1000 + S)
        P = g['build_pool'](S); reg = 14 if S >= 2021 else 13
        pts, played, exp = g['week_arrays'](S, P, list(range(1, reg + 1)))
        pos = P.pos.values
        for _ in range(D):
            owner = g['draft'](P, rng)
            teams = [np.where(owner == t)[0] for t in range(NT)]
            g['WAIVER_RANK'].update(ranks)
            wp, we = g['waiver_line'](owner, pos, pts, exp)
            PT, EX, PS = np.concatenate([pts, wp], 1), np.concatenate([exp, we], 1), np.concatenate([pos, np.array(POS)])
            for j, p in enumerate(POS):
                free = np.where((owner < 0) & (pos == p))[0]
                if not len(free):
                    continue
                e = exp[:, free]; order = np.argsort(-e, axis=1, kind='stable')
                pick = [order[:, min(k, len(free)) - 1] for k in range(1, R + 1)]
                XE = np.stack([e[np.arange(reg), c] for c in pick]); XP = np.stack([pts[np.arange(reg), free[c]] for c in pick])
                others = len(pos) + np.array([i for i in range(len(POS)) if i != j])
                for t in range(NT):
                    cols = np.concatenate([teams[t], others])
                    a0 = g['lineups'](cols, PS, PT, EX)[1][0]
                    a1 = g['lineups'](cols, PS, PT, EX, extra=(p, XP, XE))[1]
                    for b in range(R):
                        s = np.abs(a1[b] - a0) > 1e-9
                        a = acc[(p, b + 1)]
                        a[0] += reg; a[1] += int(s.sum()); a[2] += float(XE[b][s].sum()); a[3] += float(XP[b][s].sum())
        print(S, flush=True)
    return {p: {k: dict(starts_per_100_team_weeks=round(100 * acc[(p, k)][1] / acc[(p, k)][0], 1),
                        proj_when_started=round(acc[(p, k)][2] / max(acc[(p, k)][1], 1), 1),
                        pts_when_started=round(acc[(p, k)][3] / max(acc[(p, k)][1], 1), 1)) for k in range(1, R + 1)} for p in POS}


if __name__ == '__main__':
    if sys.argv[1] == 'real':
        print(json.dumps(real(sys.argv[2], sys.argv[3]), indent=1))
    else:
        a = sys.argv
        ranks = {p: int(v) for p, v in (x.split(':') for x in a[7].split(','))}
        print(json.dumps(replay(a[2], a[3], a[4], [int(x) for x in a[5].split(',')], int(a[6]), ranks, int(a[8]) if len(a) > 8 else 12), indent=1))
