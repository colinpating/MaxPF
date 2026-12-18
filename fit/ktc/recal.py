"""Baseline retained for comparison. Since December 17, one_method.py supplies veteran
value points and the low-value adjustment. Rows marked method=one bypass the old
calibration. The annual time discount in recal.py still applies.

Recalibrates the five-season projections on their own held-out check (dynasty_title_check*.csv): one factor a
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


SA_BANDS, SA_LABELS = [0, 25, 28, 45], ['<25', '25-28', '28+']    # the season-by-age correction's age bands
SA_SHRINK = 0.25               # its factors pulled toward 1 with a quarter of the projection's weight
KNEE = 15                      # five-season title odds above this are pulled in (10-18 about as good, horizon_check.py)


def row_factor(cal, cell, X):
    """factors()' factor for each row of X (age at the base season)."""
    rd = pd.cut(X.pick, ROUNDS, labels=RLAB)
    band = pd.cut(X.age, BANDS, labels=LAB)
    return np.array([cell.get((p, r if y else b), cal[p]) for p, b, r, y in zip(X.pos, band, rd, young(X.exp))])


RB_BANDS, RB_LABELS = [0, 25, 28, 29.5, 31, 45], ['<25', '25-28', '28-29.5', '29.5-31', '31+']   # backs' own multipliers
RB_POOLED = '31+'              # takes the multiplier of all backs past 28 (see fit_chain)


def season_age_matrix(sa, age, pos):
    """n x seasons: the season-by-age factor for each row (age at the base season); backs times their own multiplier
    by RB_BANDS where sa has one ('rb', since Nov 30 evening; 'factors_rb', backs' own factors by the shared bands, before)."""
    age = np.asarray(age, float)
    ab = pd.cut(age, sa['bands'], labels=sa['labels'])
    G = np.array([sa['factors'][a] for a in ab], dtype=float)
    isrb = np.asarray(pos) == 'RB'
    if sa.get('rb') and isrb.any():
        rbb = pd.cut(age[isrb], sa['rb']['bands'], labels=sa['rb']['labels'])
        G[isrb] = G[isrb] * np.array([sa['rb']['mult'][b] for b in rbb])[:, None]
    elif sa.get('factors_rb') and isrb.any():
        G[isrb] = np.array([sa['factors_rb'][a] for a in ab[isrb]])
    return G


def fit_chain(H):
    """The season-by-age correction and the top pull-in, fitted on held-out rows H (pos, age at the base season, pick,
    exp, p1-p5 projected, a1-a5 the replays' measured title odds), after factors() fitted on H's first three seasons;
    as horizon_check.py fitted them and fair_test.chain_fit tests them. dynasty_title.py writes the result to
    season_age_<league>.json (since Nov 30, 2026, evening). Returns {'bands', 'labels', 'factors', 'rb', 'top'}.
    Backs get their own multiplier on the shared season pattern (Nov 30, evening): held out, every projection method had
    backs past 28 about a third too high (the shared factors are mostly other positions), and RBs on the Marcel-style
    projection made it visible (Christian McCaffrey 8.7 to 15.1). One multiplier for backs per age band (actual over
    projected, pulled toward 1 with the same quarter weight): backs past 28 from 0.68 to 0.82 of projection (Die Nasty
    0.69 to 0.87), everyone else unchanged. Then finer bands past 28 (Colin: "Yes" to fixing backs near 30): held out,
    backs 29.5-31 at the base season produced about a quarter of their projection (Forte, McCoy, DeMarco Murray, Arian
    Foster), while the few still playing past 31 beat their small projections 2-3 times (Frank Gore, Adrian Peterson);
    one band past 28 averaged the two. Backs 28-29.5 and 29.5-31 now get their own, and those past 31 keep the multiplier
    of all backs past 28, since survivors who beat near-zero projections shouldn't set an old star's value (their own
    would have doubled Derrick Henry). Held out: backs 29.5-31 from 0.27 to 0.53 of projection (0.19 to 0.42), trade
    accuracy +0.03 and +0.05 points, ranked better in 96% and 98% of resamples. Bending the projection's own age fits
    (Marcel's age as a broken line, the boosted model told each season's age) didn't fix them and did slightly worse."""
    cal, cell = factors(H.assign(pred3=H.p1 + H.p2 + H.p3, act3=H.a1 + H.a2 + H.a3))
    f = row_factor(cal, cell, H)
    ab = pd.cut(H.age, SA_BANDS, labels=SA_LABELS)
    rb = H.pos.eq('RB').values
    g = {}
    for a in SA_LABELS:
        m = (ab == a).values
        g[a] = []
        for h in range(1, 6):
            num, den = H[f'a{h}'].values[m].sum(), (H[f'p{h}'].values[m] * f[m]).sum()
            g[a].append(round(float((num + SA_SHRINK * den) / (den + SA_SHRINK * den)), 3))
    sa = {'bands': SA_BANDS, 'labels': SA_LABELS, 'factors': g}
    Pm = np.column_stack([H[f'p{h}'].values for h in range(1, 6)]) * f[:, None] * season_age_matrix(sa, H.age, H.pos)
    A5 = np.column_stack([H[f'a{h}'].values for h in range(1, 6)])
    rbb = pd.cut(H.age.values, RB_BANDS, labels=RB_LABELS)
    mult = {}
    for b in RB_LABELS:
        m = rb & ((H.age.values >= 28) if b == RB_POOLED else (rbb == b))
        num, den = A5[m].sum(), Pm[m].sum()
        mult[b] = round(float((num + SA_SHRINK * den) / (den + SA_SHRINK * den)), 3) if den > 0 else 1.0
    sa['rb'] = {'bands': RB_BANDS, 'labels': RB_LABELS, 'mult': mult}
    r5 = (np.column_stack([H[f'p{h}'].values for h in range(1, 6)]) * f[:, None] * season_age_matrix(sa, H.age, H.pos)).sum(axis=1)
    a5 = sum(H[f'a{h}'].values for h in range(1, 6))
    below, above = np.linalg.lstsq(np.c_[np.minimum(r5, KNEE), np.maximum(0, r5 - KNEE)], a5, rcond=None)[0]
    return {**sa, 'top': {'knee': KNEE, 'below': round(float(below), 3), 'above': round(float(above), 3)}}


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
    raw = O[yrs].values.copy()
    band = pd.cut(O.age - 0.25, BANDS, labels=LAB)
    rd = pd.cut(O.pick, ROUNDS, labels=RLAB)
    yg = young(O.exp)
    f = np.array([cell.get((p, r if y else b), cal[p]) for p, b, r, y in zip(O.pos, band, rd, yg)])
    sa = json.load(open(season_age)) if season_age else None
    G = season_age_matrix(sa, O.age - 0.25, O.pos) if sa else None      # RBs' own factors since Nov 30, evening
    for h, c in enumerate(yrs):
        O[c] = O[c] * f * (G[:, h] if sa else 1.0)
    tp = sa.get('top') if sa else None
    if tp:                                    # the top pulled in (horizon_check.py, Nov 30)
        r = O[yrs].sum(axis=1).values
        pulled = tp['below'] * np.minimum(r, tp['knee']) + tp['above'] * np.maximum(0, r - tp['knee'])
        k = np.where(r > 0, pulled / np.where(r > 0, r, 1), tp['below'])
        for c in yrs:
            O[c] = O[c] * k
        O['top'] = k
    if 'method' in O:                         # one_method.py's rows are PAR in value points already: as they came (Dec 17, 2026)
        one = (O.method == 'one').values
        O.loc[one, yrs] = raw[one]
        f = np.where(one, 1.0, f)
        if 'top' in O:
            O.loc[one, 'top'] = 1.0
    O['title3'] = O[yrs[:3]].sum(axis=1)
    O['title5'] = O[yrs].sum(axis=1)
    O['recal'] = f
    return O, cal, cell


def weights(years, rate=DISCOUNT, first=None):
    """Each season's weight: 1 for the first, 1 / (1 + rate) a year after."""
    years = list(map(int, years))
    if first is None:
        first = years[0]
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
