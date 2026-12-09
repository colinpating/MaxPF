"""The superflex spot in the lineup rule: a starting QB first, or whatever adds the most title odds? (Dec 8, 2026;
Colin: "How come in list view it shows Mendoza worth 2 and herber worth 2 but in graph view it only shows 2.4 title odds
for my qb spots", then "Ok" to putting a starting QB first, checked first.) Specified before running.

The page scores a team (title odds by team, the trade box, the trade finder) through its best lineup each season:
QB, RB, RB, WR, WR, TE, then the flex spots from backs, receivers, tight ends and picks, then the superflex spot from
anyone left, each pick by title odds, and the four best backups at a quarter. A player's title odds are measured against
his own position's line, so in the superflex spot a team's second QB, just over the QB line, loses to a back or a pick
with more title odds, though in a real lineup the QB plays there (he scores more points). Colin's lineup: picks took
the superflex spot every season, and his QBs counted 2.4 against Herbert's 2.0 and Mendoza's 2.1 on their own.

Version B: the superflex spot goes first to his best remaining QB with at least 0.1 points of title odds that season
(a starter: a backup's is about zero), else as now. Version A: as built.

Yardstick: MaxPF's superflex replays (fit/calibrate_levels.py, Super Dynasty's lineup and scoring, 2015-2025, weekly
waiver pickups at the usage-matched ranks QB 4, RB 8, WR 5, TE 12). Each draft's twelve teams play 40 schedules; a team's
title odds are its share of titles. Each team is also scored by the rule, from its players' title odds that season as
those replays measured them (fit/leagues/superflex_levels.json's runs; players CSV /tmp/full_sf_w1_players.csv). The
rule that tracks the teams' real title odds better is the better lineup rule. Measures, within each draft: rank
correlation between the rule's score and the team's title odds (primary); the share of the title odds at stake between
pairs of teams that the rule puts on the right side (what a trade needs); 95% ranges from resampling whole seasons.
Rule: switch to B unless it tracks title odds worse with its range below zero (real lineups start the QB there, so a
tie goes to B).

usage: python3 -I sflex_test.py <nfl_data_dir> <sleeper_dir> <superflex.json> <players.csv> <drafts> [schedules]
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

data, sd, cfg, players_csv, D = sys.argv[1:6]
K = sys.argv[6] if len(sys.argv) > 6 else '40'
os.environ.setdefault('CL_WAIVERS', '1'); os.environ.setdefault('CL_WAIVER_RANK', 'QB:4,RB:8,WR:5,TE:12')
os.environ.setdefault('CL_SEASONS', ','.join(str(s) for s in range(2015, 2026)))
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'calibrate_levels.py')
sys.argv = ['calibrate_levels.py', data, sd, cfg, '/tmp/sflex_tmp', D, K]
src = open(path).read()
g = {'__name__': 'sflex_test', '__file__': path}
exec(compile(src[:src.index("if __name__ == '__main__':")], path, 'exec'), g)
NT, POS = g['NT'], g['POS']
V = pd.read_csv(players_csv)
VAL = {(int(r.season), r.pid): float(r.d_title) for r in V.itertuples()}
SL = dict(QB=1, RB=2, WR=2, TE=1, FLEX=3, SF=1)
BENCH_N, BENCH_SHARE, START = 4, 0.25, 0.001             # 0.1 points of title odds


def score(vals, poss, qb_first):
    order = np.argsort(-vals, kind='stable'); used = np.zeros(len(vals), bool); tot = 0.0

    def fill(ok, n):
        nonlocal tot
        for i in order:
            if n <= 0:
                return
            if not used[i] and ok(i):
                used[i] = True; tot += vals[i]; n -= 1
    for p in ('QB', 'RB', 'WR', 'TE'):
        fill(lambda i, p=p: poss[i] == p, SL[p])
    fill(lambda i: poss[i] in ('RB', 'WR', 'TE'), SL['FLEX'])
    n0 = used.sum()
    if qb_first:
        fill(lambda i: poss[i] == 'QB' and vals[i] >= START, SL['SF'])
    if used.sum() == n0:
        fill(lambda i: True, SL['SF'])
    bench = [i for i in order if not used[i]][:BENCH_N]
    return tot + BENCH_SHARE * vals[bench].sum(), int(sum(used[i] and poss[i] != 'QB' for i in order) - SL['RB'] - SL['WR'] - SL['TE'] - SL['FLEX'])


def pair_acc(a, s):
    num = den = 0.0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            d = a[i] - a[j]
            if d == 0:
                continue
            den += abs(d); num += abs(d) * (np.sign(s[i] - s[j]) == np.sign(d))
    return num / den if den else np.nan


rows = []
for S in g['SEASONS']:
    rng = np.random.default_rng(10_000 + S)
    P = g['build_pool'](S); reg = 14 if S >= 2021 else 13
    pts, played, exp = g['week_arrays'](S, P, list(range(1, reg + 4)))
    pos = P.pos.values
    vals_all = np.array([VAL.get((S, pid), 0.0) for pid in P.pid.values])
    for d in range(int(D)):
        owner = g['draft'](P, rng)
        teams = [np.where(owner == t)[0] for t in range(NT)]
        PT, EX, PS = pts, exp, pos
        if g['WAIVERS']:
            wp, we = g['waiver_line'](owner, pos, pts, exp)
            PT, EX, PS = np.concatenate([pts, wp], 1), np.concatenate([exp, we], 1), np.concatenate([pos, np.array(POS)])
        ACT0 = np.zeros((len(pts), NT))
        for t in range(NT):
            cols = np.concatenate([teams[t], np.arange(len(pos), len(pos) + len(POS))]) if g['WAIVERS'] else teams[t]
            ACT0[:, t] = g['lineups'](cols, PS, PT, EX)[1][0]
        champ = g['champions'](ACT0[None], g['opponents'](rng, reg), reg)[0]
        title = np.array([(champ == t).mean() for t in range(NT)])
        sA, sB, nonqb = [], [], 0
        for t in range(NT):
            v, ps = vals_all[teams[t]], pos[teams[t]]
            a, xa = score(v, ps, False); b, _ = score(v, ps, True)
            sA.append(a); sB.append(b); nonqb += xa > 0
        rows.append(dict(season=S, draft=d, rA=spearmanr(sA, title)[0], rB=spearmanr(sB, title)[0],
                         pA=pair_acc(title, sA), pB=pair_acc(title, sB), changed=int(np.sum(np.abs(np.array(sA) - np.array(sB)) > 1e-12)),
                         nonqb_sf=nonqb))
    print(S, 'done', flush=True)

R = pd.DataFrame(rows)
by = R.groupby('season')[['rA', 'rB', 'pA', 'pB', 'changed', 'nonqb_sf']].mean()
rng = np.random.default_rng(7)
seas = by.index.values
boot = {m: [] for m in ('r', 'p')}
for _ in range(4000):
    s = by.loc[rng.choice(seas, len(seas))]
    boot['r'].append((s.rB - s.rA).mean()); boot['p'].append((s.pB - s.pA).mean())
print(f"\nSuper Dynasty replays, {len(R)} drafts of 12 teams, 2015-2025")
print(f"teams whose score changes: {R.changed.mean() / NT:.0%}; teams whose superflex spot held a non-QB as built: {R.nonqb_sf.mean() / NT:.0%}")
print(f"rank correlation with the teams' title odds: A {by.rA.mean():.4f}, B {by.rB.mean():.4f}; B - A {(by.rB - by.rA).mean():+.4f} "
      f"({np.percentile(boot['r'], 2.5):+.4f} to {np.percentile(boot['r'], 97.5):+.4f})")
print(f"title odds at stake on the right side between pairs of teams: A {by.pA.mean():.4f}, B {by.pB.mean():.4f}; B - A {(by.pB - by.pA).mean():+.4f} "
      f"({np.percentile(boot['p'], 2.5):+.4f} to {np.percentile(boot['p'], 97.5):+.4f})")
print(by.round(4).to_string())
