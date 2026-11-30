"""Recalibrates the five-season projections on their own held-out check (dynasty_title_check*.csv): one factor a
position (actual over predicted, three seasons, through the origin so the best players weigh most), then one for each
age band within it, shrunk toward the position's factor with 30 players' weight. The check under-projected players
under 24 and over-projected backs and receivers past 30. Shared by compare_ktc.py and roster_titles.py."""
import re

import numpy as np
import pandas as pd

BANDS = [0, 24, 27, 30, 45]
LAB = ['<24', '24-27', '27-30', '30+']


def factors(C):
    cal = {p: float((g.act3 * g.pred3).sum() / (g.pred3 ** 2).sum()) for p, g in C.groupby('pos')}
    C = C.assign(band=pd.cut(C.age, BANDS, labels=LAB))
    cell = {}
    for (p, b), g in C.groupby(['pos', 'band'], observed=True):
        m = 30 * g.pred3.mean()
        cell[(p, b)] = float((g.act3.sum() + cal[p] * m) / (g.pred3.sum() + m))
    return cal, cell


def apply(O, C):
    """O: dynasty_title*.csv (age is now, a quarter past the base season's September). Returns a copy with each
    season's title odds (t2027...) recalibrated, title3 and title5 recomputed, and the factor used."""
    cal, cell = factors(C)
    yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
    O = O.copy()
    band = pd.cut(O.age - 0.25, BANDS, labels=LAB)
    f = np.array([cell.get((p, b), cal[p]) for p, b in zip(O.pos, band)])
    for c in yrs:
        O[c] = O[c] * f
    O['title3'] = O[yrs[:3]].sum(axis=1)
    O['title5'] = O[yrs].sum(axis=1)
    O['recal'] = f
    return O, cal, cell
