"""Recalibrates the five-season projections on their own held-out check (dynasty_title_check*.csv): one factor a
position (actual over predicted, three seasons, through the origin so the best players weigh most), then one for each
age band within it, shrunk toward the position's factor with 30 players' weight. The check under-projected players
under 24 and over-projected backs and receivers past 30. Shared by compare_ktc.py and roster_titles.py.

Players in their first two NFL seasons (exp 0 or 1 at the base season) instead get a factor by draft round, all
positions together, times the position's (since Nov 30, 2026). Held out a season at a time, the age bands left young
players taken in rounds 1-3 under-projected by about a sixth and young day-3 and undrafted players over-projected by
about a quarter (Jonah Coleman, a 4th-round rookie, got the under-24 boost that fits early picks); by draft round,
both groups come out right, and young players rank better (0.538 against 0.528, Super Dynasty). Rounds: 1 (picks 1-32), 2-3 (33-100),
4 on and undrafted.

"Actual" is the title odds the replays measured for those seasons (replay_title_odds_<league>.csv, from MaxPF's
fit/title_value.py: each player-season moved to a random team, the title odds it added), the yardstick the prospect
model's title odds are fitted to, so veterans and prospects end up in the same unit. Against it the straight line runs
about 10% low in Super Dynasty and about 10% high in Die Nasty.

horizon_check.py then corrects each season by age band (season_age_<league>.json, applied in apply()): held out,
five-season totals ran about a fifth too high past 28, mostly in seasons 3-5, and about right under 25.

discount() then counts each season after 2027 at 8% less a year (2028 0.93, 2029 0.86, 2030 0.79, 2031 0.74): a title
sooner is worth more than one later, and the league, the rosters and the projections are all less certain further out.
Colin's choice (Nov 30, 2026); the data can't set it, and KTC doesn't either: its values follow the five-season
totals about as well at any rate from 0% to 20% (R2 0.545 to 0.537, compare_ktc.py)."""
import json
import re

import numpy as np
import pandas as pd

DISCOUNT = 0.08          # later seasons count 8% less a year (Colin, Nov 30, 2026); 2027 counts in full
BANDS = [0, 24, 27, 30, 45]
LAB = ['<24', '24-27', '27-30', '30+']
ROUNDS = [0, 32, 100, 400]
RLAB = ['R1', 'R2-3', 'R4+']


def young(exp):
    return pd.Series(exp, dtype=float).fillna(99).values <= 1


def factors(C):
    cal = {p: float((g.act3 * g.pred3).sum() / (g.pred3 ** 2).sum()) for p, g in C.groupby('pos')}
    yg = young(C.exp)
    C = C.assign(band=pd.cut(C.age, BANDS, labels=LAB), rd=pd.cut(C.pick, ROUNDS, labels=RLAB))
    cell = {}
    for (p, b), g in C[~yg].groupby(['pos', 'band'], observed=True):
        m = 30 * g.pred3.mean()
        cell[(p, b)] = float((g.act3.sum() + cal[p] * m) / (g.pred3.sum() + m))
    for r, g in C[yg].groupby('rd', observed=True):
        f = float(g.act3.sum() / (g.pred3 * g.pos.map(cal)).sum())
        for p in cal:
            cell[(p, r)] = cal[p] * f
    return cal, cell


def measured(C, replay):
    """The check's actual three seasons as the replays measured them (percentage points; a season not played adds 0)."""
    m = pd.read_csv(replay).set_index(['pid', 'season']).d_title * 100
    return C.assign(act3=[sum(m.get((pid, t + h), 0.0) for h in (1, 2, 3)) for pid, t in zip(C.player_id, C.t)])


def apply(O, C, replay=None, season_age=None):
    """O: dynasty_title*.csv (age is now, a quarter past the base season's September). Returns a copy with each
    season's title odds (t2027...) recalibrated, title3 and title5 recomputed, and the factor used. season_age: a
    season_age_<league>.json from horizon_check.py, each season's correction by age band (since Nov 30, 2026), then the
    top pulled in (five-season totals above the knee count at a lower rate, the rest a little more)."""
    if replay:
        C = measured(C, replay)
    cal, cell = factors(C)
    yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
    O = O.copy()
    band = pd.cut(O.age - 0.25, BANDS, labels=LAB)
    rd = pd.cut(O.pick, ROUNDS, labels=RLAB)
    yg = young(O.exp)
    f = np.array([cell.get((p, r if y else b), cal[p]) for p, b, r, y in zip(O.pos, band, rd, yg)])
    sa = json.load(open(season_age)) if season_age else None
    ab = pd.cut(O.age - 0.25, sa['bands'], labels=sa['labels']) if sa else None
    for h, c in enumerate(yrs):
        O[c] = O[c] * f * (np.array([sa['factors'][a][h] for a in ab]) if sa else 1.0)
    tp = sa.get('top') if sa else None
    if tp:                                    # the top pulled in (horizon_check.py, Nov 30)
        r = O[yrs].sum(axis=1).values
        pulled = tp['below'] * np.minimum(r, tp['knee']) + tp['above'] * np.maximum(0, r - tp['knee'])
        k = np.where(r > 0, pulled / np.where(r > 0, r, 1), tp['below'])
        for c in yrs:
            O[c] = O[c] * k
        O['top'] = k
    O['title3'] = O[yrs[:3]].sum(axis=1)
    O['title5'] = O[yrs].sum(axis=1)
    O['recal'] = f
    return O, cal, cell


def weights(years, rate=DISCOUNT, first=2027):
    """Each season's weight: 1 for the first, 1 / (1 + rate) a year after."""
    return np.array([(1 + rate) ** -(int(y) - first) for y in years])


def discount(O, rate=DISCOUNT):
    """Each season's title odds (t2027...) times its weight, title3 and title5 recomputed."""
    yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
    O = O.copy()
    for c, w in zip(yrs, weights([c[1:] for c in yrs], rate)):
        O[c] = O[c] * w
    O['title3'] = O[yrs[:3]].sum(axis=1)
    O['title5'] = O[yrs].sum(axis=1)
    return O
