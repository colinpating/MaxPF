"""Dynasty title odds: each veteran's title odds over the next seasons, from comparable players carried forward.

Comparable players: the same position, seasons 2013-2025, weighted by how close they were in production (points a game
over the last three seasons, counted 3:2:1 from the latest), age and share of games played. What they went on to produce 1-5
seasons later (nothing for a player out of the league) is averaged with those weights (locally linear in production, so
the very best aren't pulled toward the middle). Each season is valued at the league's measured levels and turned into
title odds at the replays' straight-line rate, the unit the prospect model and MaxPF use:
  sf  (Super Dynasty): QB 14.80, RB 9.02, WR 9.78, TE 9.09 with the TE premium (+0.75 a catch); 0.0712 per 100 points
  1qb (Die Nasty):     QB 18.02, RB 9.02, WR 9.78, TE 7.77, half PPR for everyone;              0.0862 per 100 points
--curve puts each season on the replays' big-season curve instead (curve.py), before averaging. Not adopted: tested in
the prospect model on Nov 29, the curve's lower levels ranked players' title odds over three seasons slightly worse
than the line, whose higher bar already rewards big seasons (NFL-prospect-model NEXT_STEPS.md, "Big-season target").

usage: python3 dynasty_title.py [sf|1qb] [--curve]   (writes /tmp/nfl/ktc/dynasty_title[_1qb][_curve].csv and the check)
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf'); sys.path.insert(0, '/home/claude/maxpf/fit'); sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
from history import weekly
import curve

CURVE = '--curve' in sys.argv
LINE = not CURVE
LG = next((a for a in sys.argv[1:] if not a.startswith('--')), 'sf')
assert LG in ('sf', '1qb'), LG
LV = dict(QB=14.79725, RB=9.018, WR=9.7785, TE=9.09225) if LG == 'sf' else dict(QB=18.01575, RB=9.018, WR=9.7785, TE=7.77475)
K = 0.0712 if LG == 'sf' else 0.0862
TE_BONUS = 0.75 if LG == 'sf' else 0.0      # extra points a catch for tight ends
SUF = '' if LG == 'sf' else '_1qb'
POSS = 16                      # games a full fantasy season (weeks 1-17, a bye)
POSS_NOW = 11                  # 2026 through week 12
H = 5
BW = dict(level={'QB': 2.0, 'RB': 1.5, 'WR': 1.5, 'TE': 1.5}, age=1.5, avail=0.2)

d = weekly('/tmp/nfl/raw', 2012, 2026)
d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])].copy()
d['pts_lg'] = d.pts + np.where(d.position == 'TE', TE_BONUS * d.receptions.fillna(0), 0.0)
pos = d.groupby('player_id').position.agg(lambda s: s.value_counts().index[0])
S = d.groupby(['player_id', 'season']).agg(name=('player_display_name', 'last'), g=('pts', 'size'), pts=('pts_lg', 'sum'),
                                             birth=('birth_date', 'first'), rookie=('rookie_season', 'first')).reset_index()
S['pos'] = S.player_id.map(pos)
# each season's title odds, percentage points: the straight line at the measured levels, or the replays' curve
S['value'] = (K * np.maximum(0.0, S.pts - S.pos.map(LV) * S.g) if LINE
              else curve.title_odds(S.pts.values, S.g.values, S.pos.values, LG))
idx = S.set_index(['player_id', 'season'])

# one row per player and base season t: production over t-1 and t, age, games played; outcomes t+1..t+5
rows = []
for (pid, t), r in idx.iterrows():
    prev = idx.loc[(pid, t - 1)] if (pid, t - 1) in idx.index else None
    prev2 = idx.loc[(pid, t - 2)] if (pid, t - 2) in idx.index else None
    g0, p0 = (prev.g, prev.pts) if prev is not None else (0, 0.0)
    g00, p00 = (prev2.g, prev2.pts) if prev2 is not None else (0, 0.0)
    poss_t = POSS_NOW if t == 2026 else POSS
    poss_prev = POSS if (prev is not None or (pd.notna(r.rookie) and t - 1 >= r.rookie)) else 0
    den = 3 * r.g + 2 * g0 + g00          # three seasons, the latest counted three times, the one before twice
    rows.append(dict(player_id=pid, name=r['name'], pos=r.pos, t=t, g=r.g, g_prev=g0, level=(3 * r.pts + 2 * p0 + p00) / den if den else np.nan,
                     avail=(r.g + g0) / (poss_t + poss_prev), age=(pd.Timestamp(int(t), 9, 1) - pd.to_datetime(r.birth)).days / 365.25 if pd.notna(r.birth) else np.nan,
                     **{f'y{h}': float(idx.loc[(pid, t + h)].value) if (pid, t + h) in idx.index else 0.0 for h in range(1, H + 1)}))
B = pd.DataFrame(rows).dropna(subset=['level', 'age'])
# the base for 2026 players: 2026 so far with 2025 (players hurt all of 2026 keep their 2025 line)
hurt = S[(S.season == 2025) & ~S.player_id.isin(S[S.season == 2026].player_id)]
for _, r in hurt.iterrows():
    p24 = idx.loc[(r.player_id, 2024)] if (r.player_id, 2024) in idx.index else None
    lv = (2 * r.pts + (p24.pts if p24 is not None else 0.0)) / (2 * r.g + (p24.g if p24 is not None else 0))
    B = pd.concat([B, pd.DataFrame([dict(player_id=r.player_id, name=r['name'], pos=r.pos, t=2026, g=0, g_prev=r.g, level=lv,
                                         avail=r.g / (POSS_NOW + POSS), age=(pd.Timestamp(2026, 9, 1) - pd.to_datetime(r.birth)).days / 365.25 if pd.notna(r.birth) else np.nan)])])


def predict(comps, h, x):
    """Kernel-weighted average of the comparable players' value h seasons later, adjusted for where he sits within
    them by a slope in production taken over a neighbourhood twice as wide (steadier than a purely local slope)."""
    c = comps[comps.t <= 2025 - h]
    y, L = c[f'y{h}'].values, c.level.values

    def kern(widen):
        return np.exp(-0.5 * (((L - x.level) / (BW['level'][x.pos] * widen)) ** 2 + ((c.age.values - x.age) / (BW['age'] * widen)) ** 2
                              + ((c.avail.values - x.avail) / (BW['avail'] * widen)) ** 2))
    for widen in (1.0, 1.5, 2.25):
        w = kern(widen)
        if w.sum() ** 2 / (w ** 2).sum() >= 12:
            break
    w2 = kern(widen * 2)
    m2, y2 = np.average(L, weights=w2), np.average(y, weights=w2)
    slope = np.sum(w2 * (L - m2) * (y - y2)) / np.sum(w2 * (L - m2) ** 2)
    return max(0.0, float(np.average(y, weights=w) + slope * (x.level - np.average(L, weights=w))))


if __name__ == '__main__':
    comps_all = {p: B[(B.pos == p) & (B.t <= 2024) & (B.t >= 2013)] for p in LV}
    # held out by base season: players with any value in t-1..t, predicted from the other seasons' players
    chk = []
    for t in range(2016, 2023):
        for p in LV:
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level > LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            for _, x in tg.iterrows():
                cx = c[c.player_id != x.player_id]          # none of his own seasons
                pr = [predict(cx, h, x) for h in (1, 2, 3)]
                gn = POSS * min(1.0, x.avail)
                naive = (K * max(0.0, x.level - LV[p]) * gn if LINE else float(curve.title_odds(x.level * gn, gn, p, LG)[0]))
                chk.append(dict(player_id=x.player_id, pos=p, t=t, name=x['name'], age=x.age, pred3=sum(pr), naive3=3 * naive,
                                act3=x.y1 + x.y2 + x.y3))
    C = pd.DataFrame(chk)
    from scipy.stats import spearmanr
    print('held out by base season 2016-2022: rank correlation with what they produced over the next three seasons')
    for p in list(LV) + ['all']:
        cc = C if p == 'all' else C[C.pos == p]
        r1 = np.mean([spearmanr(g.pred3, g.act3)[0] for _, g in cc.groupby('t')])
        r0 = np.mean([spearmanr(g.naive3, g.act3)[0] for _, g in cc.groupby('t')])
        top = cc.groupby('t', group_keys=False).apply(lambda g: g.nlargest(12, 'pred3'))
        print(f'   {p:4s} n {len(cc):5d}  comparable players {r1:.3f}  last two seasons held flat {r0:.3f} | '
              f'top 12 a season: predicted {top.pred3.mean():.1f}, actual {top.act3.mean():.1f}')
    # by age: are the projections calibrated for young and old players at each position?
    C['ageband'] = pd.cut(C.age, [0, 24, 27, 30, 45], labels=['<24', '24-27', '27-30', '30+'])
    print((C.groupby(['pos', 'ageband'], observed=True)[['pred3', 'act3']].mean().round(1)).unstack('ageband').to_string())
    C.to_csv(f'/tmp/nfl/ktc/dynasty_title_check{SUF}{"_curve" if CURVE else ""}.csv', index=False)
    # everyone now: 2027-2031
    now = B[(B.t == 2026)].copy()
    out = []
    for _, x in now.iterrows():
        pr = [predict(comps_all[x.pos], h, x) for h in range(1, H + 1)]
        out.append(dict(player_id=x.player_id, name=x['name'], pos=x.pos, g=int(x.g), g_prev=int(x.g_prev), age=round(x.age + 0.25, 1), level=round(x.level, 2), avail=round(x.avail, 2),
                        **{f'v{2026 + h}': round(v, 3) for h, v in zip(range(1, H + 1), pr)}))
    O = pd.DataFrame(out)
    for h in range(1, H + 1):
        O[f't{2026 + h}'] = O[f'v{2026 + h}'].round(2)          # percentage points of title odds
    O['title3'] = O[['t2027', 't2028', 't2029']].sum(axis=1).round(1)
    O['title5'] = O[[f't{y}' for y in range(2027, 2032)]].sum(axis=1).round(1)
    O.sort_values('title5', ascending=False).to_csv(f'/tmp/nfl/ktc/dynasty_title{SUF}{"_curve" if CURVE else ""}.csv', index=False)
    print(O.sort_values('title5', ascending=False).head(25)[['name', 'pos', 'age', 'level', 'avail', 't2027', 't2028', 't2029', 'title3', 'title5']].to_string(index=False))
