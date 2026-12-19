"""How a drafted player's value spreads over his first seven NFL seasons, by position, for valuing rookies the page has
too few NFL games to project (Nov 30, 2026; Colin: "fix Mendoza and rookie problems").

The prospect model projects a drafted player's value points over his first five NFL seasons, each after the first counting
8% less (its target since Dec 7, 2026; his first three before, and these shares with them). A rookie with fewer than 4
NFL games over 2025-26 takes that projection, spread over the seasons inside 2027-31 (a 2026 rookie's seasons 2-6, a
2025 rookie's 3-7) by what players drafted 2010-2018 at his position did (by round too, the groups were too small): each
career season's average value over the average of their first five seasons together, discounted the same way (a season
out of the league counts zero), so a projection times the shares gives his value points season by season.

usage: python3 rookie_shares.py [sf|1qb]     (writes rookie_shares_<league>.json beside it)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dynasty_title as T                      # the league's scoring and levels, from the command line
import one_method
import recal                                   # the discount (8% a year), as the prospect model's target

if __name__ == '__main__':
    I = T.info.dropna(subset=['rookie', 'pick']).copy()
    I = I[(I.rookie >= 2010) & (I.rookie <= 2018)]
    # Historical PAR shares for years six and seven. The common league rate cancels.
    lv = one_method.LV[one_method.RULE[T.LG][0]]
    d = T.FULL.set_index(['player_id', 'season'])
    V = (d.pts - d.g * d.pos.map(lv)).clip(lower=0)
    out = {}
    for pos, g in I.groupby('pos'):                 # by position only: split by round, the groups are too small and lumpy
        M = np.array([[V.get((pid, int(r) + s - 1), 0.0) for s in range(1, 8)] for pid, r in zip(g.index, g.rookie)])
        first5 = (M[:, :5] @ (1 + recal.DISCOUNT) ** -np.arange(5)).mean()   # the prospect model's window and discount
        out[pos] = {'n': int(len(g)), 'share': [round(float(x), 4) for x in M.mean(0) / first5]}
    json.dump({'about': 'career season s (1-7) value over seasons 1-5 together, each after the first counting 8% less, players drafted 2010-2018 (rookie_shares.py)', 'shares': out},
              open(os.path.join(HERE, f'rookie_shares_{T.LG}.json'), 'w'), indent=1)
    for pos, v in out.items():
        print(T.LG, pos, v['n'], v['share'])
