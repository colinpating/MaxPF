"""KTC (crowdsourced superflex, .5 PPR; top 47, Nov 29 2026) against projected title odds over the next seasons in
Colin's superflex league, with each position's projections recalibrated on the held-out check to the title odds the
replays measured (recal.py), and later seasons discounted 8% a year (recal.discount).

The base comparison is KTC's TE+ (one TE premium), the setting closest to the league's +0.75 a catch for tight ends.
A page fetch serves only KTC's no-premium values; the site raises TEs to TE+ in the browser, with the formula in its
own code (processTEPLab in its site script): 1.1 x base + 250 x (rank / list length) + 50, capped at 9,998, other
positions unchanged. tep_value() applies it; the no-premium run is kept for reference (--tep 0).

usage: python3 compare_ktc.py [--tep 1|0]      (run where dynasty_title.csv and dynasty_title_check.csv are)
"""
import argparse
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import recal

KTC_FILE = 'ktc_sf_top47_2026-11-29.csv'
LIST_LEN = 500          # players and picks in KTC's full list (the rank term moves a top TE by a few points at most)


def tep_value(K, tier=1):
    """KTC's TE premium values from its base values (tier 1 = TE+, 2 = TE++, 3 = TE+++)."""
    mult, r = {1: (1.1, 250), 2: (1.2, 350), 3: (1.3, 450)}[tier]
    te = K.pos == 'TE'
    v = K.ktc.astype(float).copy()
    v[te] = np.minimum(9998, np.round(mult * K.ktc[te] + K['rank'][te] / LIST_LEN * r + 0.2 * r))
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tep', type=int, default=1)
    a = ap.parse_args()
    C = pd.read_csv('dynasty_title_check.csv')
    O0, cal, cell = recal.apply(pd.read_csv('dynasty_title.csv'), C, '/home/claude/maxpf/fit/ktc/replay_title_odds_sf.csv',
                                '/home/claude/maxpf/fit/ktc/season_age_sf.json')
    print('recalibration (actual / predicted, three seasons):', {p: round(v, 3) for p, v in cal.items()})
    print('by age, and by draft round for players in their first two seasons:', {f'{p} {b}': round(v, 2) for (p, b), v in cell.items()})
    O = recal.discount(O0)
    yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
    norm = lambda s: re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', re.sub(r"[^a-z ]", '', s.lower())).strip()
    K = pd.read_csv(KTC_FILE)
    K['ktc_base'] = K.ktc
    if a.tep:
        K['ktc'] = tep_value(K, a.tep)
        print('TE values, base -> TE' + '+' * a.tep + ':', {n: f'{b} -> {t:.0f}' for n, b, t in zip(K.name, K.ktc_base, K.ktc) if b != t})
    O['key'] = O.name.map(norm); K['key'] = K.name.map(norm)
    M = K.merge(O.drop(columns=['name', 'pos', 'age']), on='key', how='left')
    rookies = ['Jeremiyah Love', 'Jonah Coleman', 'Carnell Tate', 'Fernando Mendoza']
    M['rookie'] = M.name.isin(rookies)
    print('unmatched:', M[M.title5.isna()].name.tolist())
    V = M[~M.rookie & M.title5.notna()].copy()
    for col in ('title3', 'title5'):
        X = pd.DataFrame({'const': 1.0, col: V[col], 'QB': (V.pos == 'QB') * 1.0, 'RB': (V.pos == 'RB') * 1.0, 'TE': (V.pos == 'TE') * 1.0})
        b = np.linalg.lstsq(X.values, V.ktc.values, rcond=None)[0]
        r = V.ktc.values - X.values @ b
        se = np.sqrt(np.diag((r @ r) / (len(V) - X.shape[1]) * np.linalg.inv(X.values.T @ X.values)))
        print(f'KTC = a + b x {col} + position (vs WR), {len(V)} veterans: ' + ', '.join(f'{n} {c:.0f} (se {s:.0f})' for n, c, s in zip(X.columns, b, se)),
              f'| R2 {1 - (r @ r) / ((V.ktc - V.ktc.mean()) ** 2).sum():.2f}')
    g = V.groupby('pos').agg(n=('ktc', 'size'), ktc=('ktc', 'mean'), age=('age', 'mean'), title3=('title3', 'mean'), title5=('title5', 'mean'))
    g['ktc_per_point5'] = g.ktc / g.title5
    print(g.round(1).to_string())
    b1 = np.polyfit(V.title5, V.ktc, 1)
    V['fair'] = np.polyval(b1, V.title5); V['gap'] = V.ktc - V.fair
    r = V.ktc - V.fair
    print(f'one line for all: KTC = {b1[1]:.0f} + {b1[0]:.0f} x five-season title odds, R2 {1 - (r @ r) / ((V.ktc - V.ktc.mean()) ** 2).sum():.2f}')
    cols = ['name', 'pos', 'age', 'ktc', 't2027', 'title3', 'title5', 'gap']
    print('KTC furthest above the line (dearest for their title odds):'); print(V.sort_values('gap', ascending=False).head(10)[cols].round(1).to_string(index=False))
    print('KTC furthest below the line (cheapest):'); print(V.sort_values('gap').head(10)[cols].round(1).to_string(index=False))
    V.to_csv('ktc_vs_dynasty_title' + ('_tep' if a.tep else '') + '.csv', index=False)
    print(M[M.rookie][['name', 'pos', 'ktc', 'title5']].round(1).to_string(index=False))
    # the discount rate KTC prices at: the rate whose five-season total its values follow best (veterans)
    O0['key'] = O0.name.map(norm)
    U = V[['key', 'ktc']].merge(O0[['key'] + yrs], on='key')
    fit = []
    for rate in (0.0, 0.04, 0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5):
        x = U[yrs].values @ recal.weights([c[1:] for c in yrs], rate)
        b = np.polyfit(x, U.ktc, 1); r = U.ktc - np.polyval(b, x)
        fit.append((rate, 1 - (r @ r) / ((U.ktc - U.ktc.mean()) ** 2).sum(), pd.Series(x).corr(U.ktc, method='spearman')))
    print('KTC against five-season title odds at each discount rate (veterans):',
          '; '.join(f'{r:.0%}: R2 {a:.3f}, rank {c:.3f}' for r, a, c in fit))


if __name__ == '__main__':
    main()
