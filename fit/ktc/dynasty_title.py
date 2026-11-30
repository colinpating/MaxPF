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

Since Nov 30, 2026 (Colin: Jonah Coleman, a 4th-round rookie with 6 games, came out the No. 2 back):
- Every past season is cut at week 12, where 2026 is, so a 2026 player's comparables had as many games behind their
  numbers as he has (before, a full past season stood against 11 weeks of 2026).
- The production level is pulled toward the position's typical level by 12 games' weight (3:2:1 weighted, so four
  games of the latest season): six games at 14.9 a game count as 12.0. Held out, short runs at high levels had been
  over-projected by a fifth to a third against everyone else; ranking accuracy is unchanged (0.558 either way).
- recal.py recalibrates players in their first two seasons by draft round (see there).
- Quarterbacks mix the comparables with their recent seasons held flat, 70:30: held out, comparables alone ranked QBs
  0.561 (Super Dynasty) and 0.411 (Die Nasty), recent form alone 0.543 and 0.435, the mix 0.574 and 0.440 (flat from
  50:50 to 80:20). Backs, receivers and tight ends gain nothing from it.

- Players with about three full seasons behind their level (81 weighted games as of week 12, near-perfect attendance)
  take half their projection from smooth age curves (Colin: "use age curve... when we have more data on who a player
  is"): his level moved along his position's curve of year-to-year change, the chance of a 6-game season from age and
  level, a normal spread around it, title odds above the level. Held out (curve_blend_check.py --strict: base seasons
  2016-2020, five seasons, curves fitted without the projected players' own later seasons), the curves ranked these
  players better than the comparables (Super Dynasty 0.648 against 0.627 at half weight, Die Nasty 0.477 against
  0.427) while everyone together ranked the same (0.567 and 0.567; 0.506 and 0.504); starting at 60 or 70 games cost
  more overall than it gained. About 21 such players a season then, 12 now, and half of Super Dynasty's gain is
  Travis Kelce and Tom Brady, so a lean, not a verdict. The curves have little pull back toward the pack, so they lift
  the very best most (Jahmyr Gibbs).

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
WEEK_NOW, POSS_NOW = 12, 11    # 2026 through week 12: 11 games; every past base season is cut at the same week
SHRINK = 12                    # weighted games (3:2:1) of the position's typical level mixed into each player's level
QB_MIX = 0.7                   # quarterbacks: this much comparables, the rest recent seasons held flat
CURVE_FROM, CURVE_W = 81, 0.5  # players with about three full seasons behind their level: half from the age curves
H = 5
BW = dict(level={'QB': 2.0, 'RB': 1.5, 'WR': 1.5, 'TE': 1.5}, age=1.5, avail=0.2)

d = weekly('/tmp/nfl/raw', 2012, 2026)
d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])].copy()
d['pts_lg'] = d.pts + np.where(d.position == 'TE', TE_BONUS * d.receptions.fillna(0), 0.0)
pos = d.groupby('player_id').position.agg(lambda s: s.value_counts().index[0])
info = d.groupby('player_id').agg(name=('player_display_name', 'last'), birth=('birth_date', 'first'),
                                  rookie=('rookie_season', 'first'), pick=('draft_pick', 'first'))
info['pos'] = pos


def seasons(x):
    return x.groupby(['player_id', 'season']).agg(g=('pts', 'size'), pts=('pts_lg', 'sum')).reset_index()


FULL = seasons(d)
FULL['pos'] = FULL.player_id.map(pos)
# each season's title odds, percentage points: the straight line at the measured levels, or the replays' curve
FULL['value'] = (K * np.maximum(0.0, FULL.pts - FULL.pos.map(LV) * FULL.g) if LINE
                 else curve.title_odds(FULL.pts.values, FULL.g.values, FULL.pos.values, LG))


def build():
    """One row per player and base season t: production through week 12 of t with the full seasons t-1 and t-2,
    age, share of games played, draft pick and NFL seasons before t; outcomes t+1..t+5 (full seasons)."""
    base = seasons(d[d.week <= WEEK_NOW]).rename(columns={'season': 't'})
    f = FULL[['player_id', 'season', 'g', 'pts']]
    p1 = f.rename(columns={'season': 't', 'g': 'g1', 'pts': 'p1'}).assign(t=lambda z: z.t + 1)
    p2 = f.rename(columns={'season': 't', 'g': 'g2', 'pts': 'p2'}).assign(t=lambda z: z.t + 2)
    B = base.merge(p1, on=['player_id', 't'], how='left').merge(p2, on=['player_id', 't'], how='left')
    # players hurt all of 2026 so far keep their 2025 and 2024 lines
    hurt = FULL[(FULL.season == 2025) & ~FULL.player_id.isin(FULL[FULL.season == 2026].player_id)][['player_id']]
    hurt = hurt.assign(t=2026, g=0, pts=0.0).merge(p1, on=['player_id', 't'], how='left').merge(p2, on=['player_id', 't'], how='left')
    B = pd.concat([B, hurt], ignore_index=True)
    B[['g1', 'g2', 'p1', 'p2']] = B[['g1', 'g2', 'p1', 'p2']].fillna(0)
    B['n'] = 3 * B.g + 2 * B.g1 + B.g2                       # three seasons, the latest counted three times
    B['level_raw'] = (3 * B.pts + 2 * B.p1 + B.p2) / B.n.replace(0, np.nan)
    I = info.reindex(B.player_id)
    B['name'], B['pos'] = I.name.values, I.pos.values
    ok = (B.g + B.g1 >= 4) & B.level_raw.notna()
    typical = (B.level_raw * B.n)[ok].groupby(B.pos[ok]).sum() / B.n[ok].groupby(B.pos[ok]).sum()
    B['level'] = (B.n * B.level_raw + SHRINK * B.pos.map(typical)) / (B.n + SHRINK)
    B['age'] = (pd.to_datetime(B.t.astype(str) + '-09-01') - pd.to_datetime(I.birth.values)).dt.days.values / 365.25
    B['pick'] = I.pick.fillna(300).values                    # undrafted: 300
    B['exp'] = B.t - I.rookie.values                         # NFL seasons before t (0: a rookie in t)
    poss_prev = np.where((B.g1 > 0) | (B.t - 1 >= I.rookie.values), POSS, 0)
    B['avail'] = (B.g + B.g1) / (POSS_NOW + poss_prev)
    B['g_prev'] = B.g1
    for h in range(1, H + 1):
        y = FULL[['player_id', 'season', 'value']].rename(columns={'season': 't', 'value': f'y{h}'}).assign(t=lambda z: z.t - h)
        B = B.merge(y, on=['player_id', 't'], how='left')
        B[f'y{h}'] = B[f'y{h}'].fillna(0.0)
    return B.dropna(subset=['level', 'age']).reset_index(drop=True), typical


B, TYPICAL = build()

# ---- smooth age curves, for players with about three full seasons behind them ----
_F = FULL.copy()
_F['age'] = [(pd.Timestamp(f'{s}-09-01') - pd.to_datetime(info.birth.get(p))).days / 365.25 if pd.notna(info.birth.get(p)) else np.nan
             for p, s in zip(_F.player_id, _F.season)]
_F = _F.dropna(subset=['age'])
_F['ppg'] = _F.pts / _F.g
_ix = _F.set_index(['player_id', 'season'])
_tr = []
for _r in _F[(_F.g >= 6) & (_F.season <= 2024)].itertuples():       # 2025 to 2026 isn't over yet
    _q = _ix.loc[(_r.player_id, _r.season + 1)] if (_r.player_id, _r.season + 1) in _ix.index else None
    _tr.append(dict(pid=_r.player_id, pos=_r.pos, s=_r.season, age=_r.age, ppg=_r.ppg, g=_r.g, back=_q is not None and _q.g >= 6,
                    ppg1=_q.ppg if _q is not None and _q.g >= 6 else np.nan, g1=_q.g if _q is not None else 0))
TR = pd.DataFrame(_tr)
CURVE_AGES = np.arange(17, 48)


def fit_curve(pos, hold=None, drop=()):
    """The position's age curve (smoothed year-to-year change in points a game for players who kept playing), the
    spread around it, the chance of a 6-game season next year (logistic in age, age squared and level) and games
    when playing; leaving out transitions from base season hold, and those of the players in drop from hold on
    (their own futures, when they are the ones being projected)."""
    from scipy.optimize import minimize
    D = TR[(TR.pos == pos) & (TR.s != hold)]
    if len(drop):
        D = D[~(D.pid.isin(drop) & (D.s >= hold))]
    Bk = D[D.back]
    w = 2 / (1 / Bk.g + 1 / Bk.g1)
    dd = (Bk.ppg1 - Bk.ppg).values
    curve = {}
    for a in CURVE_AGES:
        k = np.exp(-0.5 * ((Bk.age.values - (a + 0.5)) / 2.0) ** 2) * w.values
        X = np.c_[np.ones(len(Bk)), Bk.age.values - (a + 0.5)]
        WX = X * k[:, None]
        curve[a] = float(np.linalg.solve(X.T @ WX + 1e-9 * np.eye(2), WX.T @ dd)[0])
    at = lambda a: curve[min(max(int(np.floor(a)), CURVE_AGES[0]), CURVE_AGES[-1])]
    pred = Bk.ppg.values + np.array([at(a) for a in Bk.age.values])
    sd = float(np.sqrt(np.average((Bk.ppg1.values - pred) ** 2, weights=w)))
    x = np.c_[np.ones(len(D)), D.age.values - 27, (D.age.values - 27) ** 2, D.ppg.values - LV[pos]]
    y = D.back.values.astype(float)
    beta = minimize(lambda b: -np.sum(y * (x @ b) - np.logaddexp(0, x @ b)) + 0.01 * b @ b, np.zeros(4), method='BFGS').x
    return at, sd, beta, float(Bk.g1.mean())


def curve_projection(m, x, H=5):
    """Title odds for seasons 1..H from the age curve: his level moved along it, the chance he's still playing,
    a normal spread, title odds above the level (the replays' straight line)."""
    from scipy.stats import norm
    at, sd, beta, games = m
    lv = LV[x.pos]
    level, age, alive, out = x.level, x.age, 1.0, []
    for h in range(1, H + 1):
        alive *= 1 / (1 + np.exp(-(beta @ np.array([1, age - 27, (age - 27) ** 2, level - lv]))))
        level = level + at(age)
        age += 1
        z = (level - lv) / sd
        out.append(alive * games * K * ((level - lv) * norm.cdf(z) + sd * norm.pdf(z)))
    return out


def with_curve(pr, x, m):
    """Half the projection from the age curve once about three full seasons stand behind his level."""
    if x.n < CURVE_FROM or not LINE:
        return pr
    cv = curve_projection(m, x, len(pr))
    return [(1 - CURVE_W) * a + CURVE_W * b for a, b in zip(pr, cv)]


def predict(comps, h, x):
    """Kernel-weighted average of the comparable players' value h seasons later, adjusted for where he sits within
    them by slopes in production and in age taken over a neighbourhood twice as wide (steadier than purely local
    slopes). The age slope (since Nov 30, 2026; Colin: "are we not building actual age curves?") keeps an older
    player's projection from leaning toward his younger comparables, who outnumber his older ones: held out, players
    28 and up were projected 0.79 of the way right over five seasons without it, 0.82 with it (Die Nasty 0.77, 0.81),
    ranking unchanged; horizon_check.py's season-by-age correction takes the rest."""
    c = comps[comps.t <= 2025 - h]
    y, L, A = c[f'y{h}'].values, c.level.values, c.age.values

    def kern(widen):
        return np.exp(-0.5 * (((L - x.level) / (BW['level'][x.pos] * widen)) ** 2 + ((A - x.age) / (BW['age'] * widen)) ** 2
                              + ((c.avail.values - x.avail) / (BW['avail'] * widen)) ** 2))
    for widen in (1.0, 1.5, 2.25):
        w = kern(widen)
        if w.sum() ** 2 / (w ** 2).sum() >= 12:
            break
    w2 = kern(widen * 2)
    mL, mA, my = np.average(L, weights=w2), np.average(A, weights=w2), np.average(y, weights=w2)
    X = np.c_[L - mL, A - mA]
    WX = X * w2[:, None]
    bL, bA = np.linalg.solve(X.T @ WX + 1e-9 * np.eye(2), WX.T @ (y - my))
    return max(0.0, float(np.average(y, weights=w) + bL * (x.level - np.average(L, weights=w)) + bA * (x.age - np.average(A, weights=w))))


def flat(x):
    """A season's title odds if he repeats his recent seasons: his level (unshrunk) over a full share of games."""
    gn = POSS * min(1.0, x.avail)
    return K * max(0.0, x.level_raw - LV[x.pos]) * gn if LINE else float(curve.title_odds(x.level_raw * gn, gn, x.pos, LG)[0])


if __name__ == '__main__':
    print('typical levels the small samples are pulled toward:', {p: round(v, 2) for p, v in TYPICAL.items()})
    comps_all = {p: B[(B.pos == p) & (B.t <= 2024) & (B.t >= 2013)] for p in LV}
    # held out by base season: players with any value in t-1..t, predicted from the other seasons' players
    chk = []
    for t in range(2016, 2023):
        for p in LV:
            c = comps_all[p][comps_all[p].t != t]
            tg = comps_all[p][(comps_all[p].t == t) & (comps_all[p].level_raw > LV[p] - 4) & (comps_all[p].g + comps_all[p].g_prev >= 4)]
            cm = fit_curve(p, t, drop=set(tg.player_id))     # none of their own seasons from t on
            for _, x in tg.iterrows():
                cx = c[c.player_id != x.player_id]          # none of his own seasons
                pr = with_curve([predict(cx, h, x) for h in (1, 2, 3)], x, cm)
                naive = flat(x)
                if p == 'QB':
                    pr = [QB_MIX * v + (1 - QB_MIX) * naive for v in pr]
                chk.append(dict(player_id=x.player_id, pos=p, t=t, name=x['name'], age=x.age, n=x.n, pick=x.pick, exp=x.exp,
                                level=x.level_raw, pred3=sum(pr), naive3=3 * naive, act3=x.y1 + x.y2 + x.y3))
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
    curves = {p: fit_curve(p) for p in LV}
    out = []
    for _, x in now.iterrows():
        pr = with_curve([predict(comps_all[x.pos], h, x) for h in range(1, H + 1)], x, curves[x.pos])
        if x.pos == 'QB':
            pr = [QB_MIX * v + (1 - QB_MIX) * flat(x) for v in pr]
        out.append(dict(player_id=x.player_id, name=x['name'], pos=x.pos, g=int(x.g), g_prev=int(x.g_prev), n=int(x.n), age=round(x.age + 0.25, 1),
                        level=round(x.level_raw, 2), level_used=round(x.level, 2), avail=round(x.avail, 2), pick=int(x.pick),
                        exp=int(x.exp) if pd.notna(x.exp) else None, **{f'v{2026 + h}': round(v, 3) for h, v in zip(range(1, H + 1), pr)}))
    O = pd.DataFrame(out)
    for h in range(1, H + 1):
        O[f't{2026 + h}'] = O[f'v{2026 + h}'].round(2)          # percentage points of title odds
    O['title3'] = O[['t2027', 't2028', 't2029']].sum(axis=1).round(1)
    O['title5'] = O[[f't{y}' for y in range(2027, 2032)]].sum(axis=1).round(1)
    O.sort_values('title5', ascending=False).to_csv(f'/tmp/nfl/ktc/dynasty_title{SUF}{"_curve" if CURVE else ""}.csv', index=False)
    print(O.sort_values('title5', ascending=False).head(25)[['name', 'pos', 'age', 'level', 'level_used', 'avail', 't2027', 't2028', 't2029', 'title3', 'title5']].to_string(index=False))
