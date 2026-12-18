"""KTC (crowdsourced dynasty values, .5 PPR) against projected title odds over the next seasons in Colin's two leagues:
Super Dynasty on KTC's superflex values with one TE premium (TE+), Die Nasty on its 1QB values. Veteran value points come
from one_method.py, including the adjustment for small seasons. recal.apply preserves
those rows and recal.discount applies the 8% annual discount.

KTC's lists: its full 1QB top 500 with each player's superflex value, and all its picks (ktc_lists.py,
ktc_2026-11-30.csv; until Nov 30, 2026 only the top 47 superflex players a page fetch shows).

The TE premium: a page fetch serves only KTC's no-premium values; the site raises TEs to TE+ in the browser, with the
formula in its own code (processTEPLab in its site script): 1.1 x base + 250 x (rank / list length) + 50, capped at
9,998, other positions unchanged. tep_value() applies it, the rank being the player's place in KTC's superflex list,
picks included. Colin: one TE premium is the fairest match for Super Dynasty's +0.75 a catch. Die Nasty has no TE
premium.

What KTC pays: KTC's value against title odds isn't a straight line. Through every veteran KTC lists, it rises fastest
at the bottom (a player with 1 point of title odds is already worth about 2,600 in superflex, 3,600 in 1QB) and keeps
rising more slowly to the top; against the square root of title odds it is close to straight. pays() fits it there:
a local straight-line fit at each point through the quarter of the veterans nearest in title odds (lowess, tricube
weights), then made to only rise (isotonic). A player's gap is his KTC value minus the curve at his title odds.
Rookies of the 2026 class (KTC marks them) and players with fewer than 4 games over 2025-26 stay out of the fit.

usage: python3 compare_ktc.py [--league sf|1qb] [--tep 1|0]   (run where dynasty_title*.csv and dynasty_title_check*.csv are)
Outputs: ktc_vs_dynasty_title_tep.csv (Super Dynasty, TE+), ktc_vs_dynasty_title.csv (no premium, for reference),
ktc_vs_dynasty_title_1qb.csv (Die Nasty): every veteran in the fit, with his title odds, KTC value and gap.
"""
import argparse
import re
import sys

import numpy as np
import pandas as pd

import os
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import nflweek
AGE_DIR = Path(os.environ.get('KTC_AGE_DIR', HERE))

import recal

# KTC's lists as of the latest refresh (refresh.sh writes current/ktc.csv; ktc_2026-11-30.csv was the first)
KTC_FILE = os.environ.get('KTC_FILE') or f'{HERE}/current/ktc.csv'
LIST_LEN = 500          # players and picks in KTC's list (the rank term moves a top TE by a few points at most)
MIN_GAMES = 4
FRAC = 0.25             # share of the veterans in each local fit

norm = lambda s: re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', re.sub(r"[^a-z ]", '', str(s).lower())).strip()
# the same player under different names: KTC, nflverse (the projections) and Sleeper (the rosters)
ALIAS = {'chigoziem okonkwo': 'chig okonkwo', 'kenneth gainwell': 'kenny gainwell', 'joshua palmer': 'josh palmer',
         'gabriel davis': 'gabe davis', 'matt hibner': 'matthew hibner', 'zonovan knight': 'bam knight'}
canon = lambda s: ALIAS.get(norm(s), norm(s))


def tep_value(K, tier=1):
    """KTC's TE premium values from its base values (tier 1 = TE+, 2 = TE++, 3 = TE+++)."""
    mult, r = {1: (1.1, 250), 2: (1.2, 350), 3: (1.3, 450)}[tier]
    te = K.pos == 'TE'
    v = K.ktc.astype(float).copy()
    v[te] = np.minimum(9998, np.round(mult * K.ktc[te] + K['rank'][te] / LIST_LEN * r + 0.2 * r))
    return v


def load_ktc(league, tep=1):
    """KTC's players and picks in a league's format: name, pos, ktc (TE+ in Super Dynasty), ktc_base, rank, rookie, key."""
    K = pd.read_csv(KTC_FILE)
    col = 'sf' if league == 'sf' else 'oneqb'
    K['ktc'] = K[col]; K['ktc_base'] = K[col]; K['rank'] = K[col + '_rank']
    if league == 'sf' and tep:
        K['ktc'] = tep_value(K, tep).round().astype(int)
    K['key'] = K.name.map(canon)
    return K


def pays(x, y, frac=FRAC, n=81):
    """What KTC pays at each level of title odds: lowess in the square root of title odds, made to only rise.
    Returns the curve on a grid of title odds (gx, gy); at() reads it."""
    from sklearn.isotonic import IsotonicRegression
    u = np.sqrt(np.asarray(x, float)); y = np.asarray(y, float)
    gu = np.linspace(0, u.max(), n)
    k = max(10, int(round(frac * len(u)))); fit = []
    for g in gu:
        d = np.abs(u - g); h = np.sort(d)[k - 1] * 1.0001
        w = np.clip(1 - (d / h) ** 3, 0, None) ** 3
        X = np.c_[np.ones(len(u)), u - g]; W = X * w[:, None]
        fit.append(np.linalg.solve(W.T @ X, W.T @ y)[0])
    gy = IsotonicRegression().fit(gu, np.array(fit)).predict(gu)
    return gu ** 2, gy


def at(curve, x):
    """The curve at title odds x (straight between grid points in the square root of title odds; flat past its ends)."""
    gx, gy = curve
    return np.interp(np.sqrt(np.clip(np.asarray(x, float), 0, None)), np.sqrt(gx), gy)


def projections(league):
    suf = '' if league == 'sf' else '_1qb'
    O0, cal, cell = recal.apply(pd.read_csv(f'dynasty_title{suf}.csv'), pd.read_csv(f'dynasty_title_check{suf}.csv'),
                                f'{HERE}/replay_title_odds_{league}.csv',
                                f'{AGE_DIR}/season_age_{league}.json')
    return O0, recal.discount(O0)


def veterans(league, tep=1):
    """KTC's veterans matched to the league's projections: the ones the curve is fit on."""
    K = load_ktc(league, tep)
    O0, O = projections(league)
    O['key'] = O.name.map(canon)
    O = O.drop_duplicates(['key', 'pos'], keep=False)
    M = K[K.pos != 'PICK'].merge(O.drop(columns=['name', 'age']), on=['key', 'pos'], how='left')
    V = M[~M.rookie & M.title5.notna() & ((M.g + M.g_prev) >= MIN_GAMES)].copy()
    return K, M, V, O0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--league', default='sf', choices=['sf', '1qb'])
    ap.add_argument('--tep', type=int, default=1)
    a = ap.parse_args()
    tep = a.tep if a.league == 'sf' else 0
    K, M, V, O0 = veterans(a.league, tep)
    if tep:
        te = K[(K.pos == 'TE')].head(8)
        print('TE values, base -> TE' + '+' * tep + ' (top 8):', {n: f'{b} -> {t:.0f}' for n, b, t in zip(te.name, te.ktc_base, te.ktc)})
    print(f'KTC lists {len(M)} players; {M.title5.notna().sum()} matched to projections; {len(V)} veterans with {MIN_GAMES}+ games in the fit')
    print('not matched (no NFL games in the two latest seasons in the projections, or named differently):',
          M[M.title5.isna() & ~M.rookie].name.tolist())
    curve = pays(V.title5, V.ktc)
    V['fair'] = at(curve, V.title5); V['gap'] = V.ktc - V.fair
    r = V.ktc - V.fair
    tss = ((V.ktc - V.ktc.mean()) ** 2).sum()
    b1 = np.polyfit(V.title5, V.ktc, 1); r1 = V.ktc - np.polyval(b1, V.title5)
    print(f'what KTC pays (lowess on the square root of title odds): R2 {1 - (r @ r) / tss:.3f}, rank correlation '
          f'{V.title5.corr(V.ktc, method="spearman"):.3f}; a straight line would be {b1[1]:.0f} + {b1[0]:.0f} a point, R2 {1 - (r1 @ r1) / tss:.3f}')
    print('the curve at 0, 0.5, 1, 2, 5, 10, 15, 20 title odds:', np.round(at(curve, [0, 0.5, 1, 2, 5, 10, 15, 20])).astype(int).tolist())
    print('mean gap by position:', V.groupby('pos').gap.agg(['size', 'mean', 'median']).round(0).to_string().replace('\n', ' | '))
    V['ageb'] = pd.cut(V.age, [0, 24, 27, 30, 50], labels=['<24', '24-27', '27-30', '30+'])
    print('mean gap by age:', V.groupby('ageb', observed=True).gap.agg(['size', 'mean']).round(0).to_string().replace('\n', ' | '))
    cols = ['name', 'pos', 'age', 'ktc', 'title5', 'fair', 'gap']
    print('KTC furthest above the curve (dearest for their title odds):'); print(V.sort_values('gap', ascending=False).head(12)[cols].round(1).to_string(index=False))
    print('KTC furthest below the curve (cheapest):'); print(V.sort_values('gap').head(12)[cols].round(1).to_string(index=False))
    out = 'ktc_vs_dynasty_title' + ('_1qb' if a.league == '1qb' else ('_tep' if tep else '')) + '.csv'
    V.drop(columns=['ageb']).to_csv(out, index=False)
    print('wrote', out)
    # the discount rate KTC prices at: the rate whose five-season total its values follow best (veterans)
    yrs = [c for c in O0.columns if re.fullmatch(r't20\d\d', c)]
    O0['key'] = O0.name.map(canon)
    U = V[['key', 'pos', 'ktc']].merge(O0.drop_duplicates(['key', 'pos'], keep=False)[['key', 'pos'] + yrs], on=['key', 'pos'])
    fit = []
    for rate in (0.0, 0.04, 0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5):
        x = U[yrs].values @ recal.weights([c[1:] for c in yrs], rate)
        rr = U.ktc - at(pays(x, U.ktc), x)
        fit.append((rate, 1 - (rr @ rr) / ((U.ktc - U.ktc.mean()) ** 2).sum(), pd.Series(x).corr(U.ktc, method='spearman')))
    print('KTC against five-season title odds at each discount rate (veterans, curve R2 and rank correlation):',
          '; '.join(f'{r:.0%}: {s:.3f}, {c:.3f}' for r, s, c in fit))


if __name__ == '__main__':
    main()
