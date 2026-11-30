"""KTC (crowdsourced superflex, .5 PPR, TE premium off; top 47, Nov 29 2026) against projected title odds over the next
seasons in Colin's superflex league, with each position's projections recalibrated on the held-out check."""
import re
import numpy as np, pandas as pd

C = pd.read_csv('dynasty_title_check.csv')
# per position: actual = b x predicted over three seasons, held out by season (through the origin, so the best weigh most)
cal = {p: float((g.act3 * g.pred3).sum() / (g.pred3 ** 2).sum()) for p, g in C.groupby('pos')}
top = {p: (g.groupby('t', group_keys=False).apply(lambda s: s.nlargest(12, 'pred3'))) for p, g in C.groupby('pos')}
print('recalibration (actual / predicted, three seasons):', {p: round(v, 3) for p, v in cal.items()},
      '| top 12 a season after it:', {p: f"{cal[p] * t.pred3.mean():.0f} vs {t.act3.mean():.0f}" for p, t in top.items()})
O = pd.read_csv('dynasty_title.csv')
yrs = [c for c in O.columns if re.fullmatch(r't20\d\d', c)]
# and by age within each position (the held-out check under-projected the young and over-projected backs and receivers
# past 30), each cell shrunk toward its position's factor with 30 players' weight
BANDS = [0, 24, 27, 30, 45]; LAB = ['<24', '24-27', '27-30', '30+']
C['band'] = pd.cut(C.age, BANDS, labels=LAB)
cellf = {}
for (p, b), g in C.groupby(['pos', 'band'], observed=True):
    m = 30 * g.pred3.mean()
    cellf[(p, b)] = (g.act3.sum() + cal[p] * m) / (g.pred3.sum() + m)
print('by age:', {f'{p} {b}': round(v, 2) for (p, b), v in cellf.items()})
O['band'] = pd.cut(O.age - 0.25, BANDS, labels=LAB)
f = [cellf.get((p, b), cal[p]) for p, b in zip(O.pos, O.band)]
for c in yrs:
    O[c] = O[c] * np.array(f)
O['title3'] = O[yrs[:3]].sum(axis=1); O['title5'] = O[yrs].sum(axis=1)
norm = lambda s: re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', re.sub(r"[^a-z ]", '', s.lower())).strip()
K = pd.read_csv('ktc_sf_top47_2026-11-29.csv')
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
# position averages and KTC per point of five-season title odds
g = V.groupby('pos').agg(n=('ktc', 'size'), ktc=('ktc', 'mean'), age=('age', 'mean'), title3=('title3', 'mean'), title5=('title5', 'mean'))
g['ktc_per_point5'] = g.ktc / g.title5
print(g.round(1).to_string())
# one line for all four positions: the price of a point, and who sits furthest above or below it
b1 = np.polyfit(V.title5, V.ktc, 1)
V['fair'] = np.polyval(b1, V.title5); V['gap'] = V.ktc - V.fair
print(f'one line for all: KTC = {b1[1]:.0f} + {b1[0]:.0f} x five-season title odds')
cols = ['name', 'pos', 'age', 'ktc', 't2027', 'title3', 'title5', 'gap']
print('KTC furthest above the line (dearest for their title odds):'); print(V.sort_values('gap', ascending=False).head(10)[cols].round(1).to_string(index=False))
print('KTC furthest below the line (cheapest):'); print(V.sort_values('gap').head(10)[cols].round(1).to_string(index=False))
V.to_csv('ktc_vs_dynasty_title.csv', index=False)
print(M[M.rookie][['name', 'pos', 'ktc', 'title5']].round(1).to_string(index=False))
