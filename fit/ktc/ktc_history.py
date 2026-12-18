"""Does KTC move toward the trade check? (Dec 4, 2026; Colin: "Yes" to testing it)

KTC's lists have been scraped twice a day since April 26, 2025 (flamjammy/dynastykit-ktc-scraper; every scrape is in
its git history), so the page can be rebuilt as it would have stood on a past date and set against KTC that day and a
year later. Two dates:
- April 27, 2025 (after the 2025 NFL draft; the page sits at week 17 of 2024 all offseason): outcomes the whole 2025
  season, and KTC a year later (April 27, 2026).
- December 4, 2025 (week 13 of 2025, where the page is today): outcomes 2026 through week 13, and KTC a year later
  (December 3, 2026).
The page is rebuilt with only what was known then: every fit (the Marcel-style pieces, the boosted model) on outcome
seasons through 2024, the last complete one at both dates. The recalibration (recal.apply with the page's season-by-age
file and a check at the same week) was fitted on held-out base seasons 2014-2020 with outcomes through 2025: a small
leak, the same for every player.

Set up before running (TESTING.md's spirit):
- Hypothesis: where the page and KTC disagree, KTC later moves toward the page, and the players the page favours produce
  more than their KTC price says.
- Gap: KTC's value minus what KTC pays for the page's title odds (compare_ktc.pays, fitted on that day's veterans).
- Measures, fixed up front: (1) the change in KTC over the year against the page's gap (rank correlation; also with KTC's
  own level held fixed, since high values drift down), and the share of the gap closed (slope); (2) the page's buys
  and sells (the fifth KTC undervalues most and overvalues most by the page): their KTC change; (3) the next season's
  title odds (the line, in the page's unit) against the page's first season and against KTC (rank correlation), and the
  share of value-weighted disagreements the page got right; (4) a 50/50 blend of the page and KTC (average percentile)
  on (3).

usage: python3 ktc_history.py <sf|1qb> --base=2024 --week=17 --ktc0=history/ktc_2025-04-27.csv --ktc1=history/ktc_2026-04-27.csv
                              --check=<check csv> [--seeds=3]
       python3 ktc_history.py <sf|1qb> --base=2025 --week=12 --ktc0=history/ktc_2025-12-04.csv --ktc1=history/ktc_2026-12-03.csv ...
(history/: ktc_lists.py on the scraper's commit nearest each date, `git show <commit>:docs/ktc_sf.csv` and ktc_1qb.csv;
--check: the page's held-out check at that week, dynasty_title.py --week=N --boost=0 and --boost=1 mixed at
boosted.share_at(N); run where /tmp/nfl/raw has nflverse's files, with OMP_WAIT_POLICY=PASSIVE when anything else runs)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
arg = lambda k, d=None: next((a.split('=', 1)[1] for a in sys.argv if a.startswith(f'--{k}=')), d)
LGA = next(a for a in sys.argv[1:] if not a.startswith('--'))
BASE, WEEK = int(arg('base')), int(arg('week'))
KTC0, KTC1, CHECK = arg('ktc0'), arg('ktc1'), arg('check')
SEEDS = int(arg('seeds', '3'))
STARTERS = '--starters' in sys.argv
STARTPROB = '--startprob' in sys.argv     # qbstart.py's chance instead of the known starters (fitted on labels known then)
LAST = 2024                    # the last complete outcome season at both dates
sys.argv = ['dynasty_title.py', LGA, f'--week={WEEK}', f'--seeds={SEEDS}']
import boosted
import dynasty_title as T
import recal
import compare_ktc as CK


def stacked_cut(D, target='y'):
    rows = []
    for h in range(1, 6):
        q = D[D.t <= LAST - h]
        rows.append(q.assign(h=h, yy=q[f'{target}{h}'].values))
    return pd.concat(rows)


boosted.stacked = stacked_cut
F = boosted.add_features(T.B[(T.B.t >= 2013) & (T.B.t <= BASE)], T.d, T.LV, T.TE_BONUS, T.WEEK_NOW)
P = F[F.t <= LAST - 1].copy()
X = F[(F.t == BASE) & (F.g + F.g1 > 0)].copy()
G = boosted.fit_predict(P, X, SEEDS)
w = boosted.share_at(WEEK)
rows = []
for p in T.LV:
    q = (X.pos == p).values
    pool = T.B[(T.B.pos == p) & (T.B.t >= 2013)]
    fits = [T.marcel_fit(pool[pool.t <= LAST - h], h, T.LV[p]) for h in range(1, 6)]
    M = T.marcel(fits, X[q], T.LV[p])
    pr = (1 - w) * M + w * G[q]
    for i, (_, x) in enumerate(X[q].iterrows()):
        v = pr[i]
        if p == 'QB':
            v = T.QB_MIX * v + (1 - T.QB_MIX) * T.flat(x)
        rows.append(dict(player_id=x.player_id, name=x['name'], pos=p, age=x.age + 0.25, pick=x.pick, exp=x.exp,
                         g=x.g, g_prev=x.g1, level=x.level_raw, y1=x.y1, **{f't{2026 + h}': v[h - 1] for h in range(1, 6)}))
O = pd.DataFrame(rows)
CK_ = pd.read_csv(CHECK)
if STARTERS:     # QBs who weren't next season's week-1 passer scaled down as dynasty_title.py --starters does
    J = boosted.qbjob_cols(T.B[(T.B.t >= 2014) & (T.B.t <= 2020) | (T.B.t == BASE)].copy(), T.d, T.WEEK_NOW).set_index(['player_id', 't']).qs_start
    st = np.array([J.get(k, np.nan) for k in zip(CK_.player_id, CK_.t)]); qb_ = (CK_.pos == 'QB').values; fl_ = qb_ & (st == 0)
    stO = np.array([J.get((p, BASE), np.nan) for p in O.player_id]); flO = (O.pos == 'QB').values & (stO == 0)
    fac = []
    for h in range(1, 6):
        rf = CK_[f'a{h}'].values[fl_].sum() / max(CK_[f'p{h}'].values[fl_].sum(), 1e-9)
        rr = CK_[f'a{h}'].values[qb_ & ~fl_].sum() / max(CK_[f'p{h}'].values[qb_ & ~fl_].sum(), 1e-9)
        f = 1 + (rf / rr - 1) * fl_.sum() / (fl_.sum() + T.START_K); fac.append(round(f, 2))
        CK_.loc[fl_, f'p{h}'] *= f; O.loc[flO, f't{2026 + h}'] *= f
    print(f'starters: {flO.sum()} QBs not their team\'s week-1 passer in {BASE + 1} scaled by {fac}')
if STARTPROB:
    import qbstart as QS
    J = boosted.qbjob_cols(T.B[(T.B.t >= 2014) & (T.B.t <= 2020)].copy(), T.d, T.WEEK_NOW).set_index(['player_id', 't']).qs_start
    st = np.array([J.get(k, np.nan) for k in zip(CK_.player_id, CK_.t)]); qb_ = (CK_.pos == 'QB').values
    SF = QS.features(T.B[(T.B.t >= 2013) & (T.B.t <= BASE)], T.d, T.WEEK_NOW, T.LV)
    tr = SF[(SF.t <= LAST - 1) & SF.start_next.notna()]           # next season's start known by then
    mdl = QS.Logit().fit(tr[QS.FEATS], tr.start_next)
    now = SF[SF.t == BASE]
    pr = dict(zip(now.player_id, mdl.predict(now[QS.FEATS])))
    pO = np.array([pr.get(p, np.nan) if pos == 'QB' else np.nan for p, pos in zip(O.player_id, O.pos)])
    fac = []
    for h in range(1, 6):
        rf = CK_[f'a{h}'].values[qb_ & (st == 0)].sum() / max(CK_[f'p{h}'].values[qb_ & (st == 0)].sum(), 1e-9)
        rr = CK_[f'a{h}'].values[qb_ & (st == 1)].sum() / max(CK_[f'p{h}'].values[qb_ & (st == 1)].sum(), 1e-9)
        n_ = (qb_ & (st == 0)).sum(); f = 1 + (rf / rr - 1) * n_ / (n_ + T.START_K); fac.append(round(float(f), 2))
        q = np.where(np.isnan(pO), 1.0, pO)
        O[f't{2026 + h}'] = O[f't{2026 + h}'] * (q + (1 - q) * f)
    show = O.assign(p=pO)[O.pos == 'QB'].sort_values('p')
    print(f'starter chance (logistic, labels through {LAST}): factors {fac}; lowest:',
          '; '.join(f'{r.name} {r.p:.2f}' for r in show.head(12).itertuples()))
O0, _, _ = recal.apply(O, CK_, f'{HERE}/replay_title_odds_{LGA}.csv', f'{HERE}/season_age_{LGA}.json')
O = recal.discount(O0)
O['p1'] = O0.t2027                                         # next season, recalibrated, the page's unit

# KTC that day and a year later
tep = 0  # standard SF and 1QB


def ktc(path):
    CK.KTC_FILE = path
    K = CK.load_ktc(LGA, tep)
    return K[K.pos != 'PICK'].drop_duplicates(['key', 'pos'], keep=False)


K0, K1 = ktc(KTC0), ktc(KTC1)
O['key'] = O.name.map(CK.canon)
O = O.drop_duplicates(['key', 'pos'], keep=False)
V = K0[~K0.rookie][['key', 'pos', 'name', 'ktc']].merge(O.drop(columns=['name']), on=['key', 'pos'])
V = V[(V.g + V.g_prev) >= CK.MIN_GAMES].copy()
floor = K1.ktc.min()
V['ktc1'] = V.key.map(K1.set_index('key').ktc).fillna(floor)      # off KTC's list a year later: its lowest value
curve = CK.pays(V.title5, V.ktc)
V['fair'] = CK.at(curve, V.title5)
V['under'] = V.fair - V.ktc                                       # > 0: the page says KTC undervalues him
V['dk'] = V.ktc1 - V.ktc
lab_ = lambda p: os.path.basename(p) if os.path.basename(p) != 'ktc.csv' else p.split('/')[-2]
print(f'{LGA}, base {BASE} week {WEEK}, KTC {lab_(KTC0)} -> {lab_(KTC1)}: {len(V)} veterans '
      f'({(V.ktc1 == floor).sum()} off the list a year later), boosted share {w:g}')
print('   by position', V.pos.value_counts().to_dict())


def rc(a, b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def partial(a, b, c):
    """Rank correlation of a and b with c held fixed (residuals of ranks on ranks)."""
    ra, rb, rcc = [pd.Series(v).rank().values for v in (a, b, c)]
    res = lambda y: y - np.polyval(np.polyfit(rcc, y, 1), rcc)
    return float(np.corrcoef(res(ra), res(rb))[0, 1])


rng = np.random.default_rng(7)


def boot(f, n=2000):
    vals = [f(rng.integers(0, len(V), len(V))) for _ in range(n)]
    return np.percentile(vals, [5, 95])


u, dk, k0 = V.under.values, V.dk.values, V.ktc.values
lo, hi = boot(lambda i: rc(u[i], dk[i]))
lo2, hi2 = boot(lambda i: partial(u[i], dk[i], k0[i]))
slope = np.polyfit(u, dk, 1)[0]
print(f'(1) KTC change over the year against the page\'s gap: rank correlation {rc(u, dk):+.3f} (90% {lo:+.3f} to {hi:+.3f}); '
      f'with KTC\'s level held fixed {partial(u, dk, k0):+.3f} ({lo2:+.3f} to {hi2:+.3f}); share of the gap closed {slope:+.2f}')
for p in T.LV:
    m = (V.pos == p).values
    if m.sum() > 15:
        print(f'      {p} ({m.sum()}): {rc(u[m], dk[m]):+.3f}, level fixed {partial(u[m], dk[m], k0[m]):+.3f}')
qq = pd.qcut(V.under, 5, labels=False)
srt = V.sort_values('ktc')
V['y_at_price'] = srt.y1.rolling(15, center=True, min_periods=5).mean().reindex(V.index)   # players priced alike
for lab, m in (('buys (the fifth KTC undervalues most)', qq == 4), ('middle three fifths', qq.between(1, 3)), ('sells (the fifth KTC overvalues most)', qq == 0)):
    print(f'(2) {lab}: {m.sum()} players, KTC {V.ktc[m].mean():.0f} -> {V.ktc1[m].mean():.0f} ({V.dk[m].mean():+.0f}, median {V.dk[m].median():+.0f}); '
          f'next season title odds {V.y1[m].mean():.2f} against {V.y_at_price[m].mean():.2f} for players KTC priced alike')
cols = ['name', 'pos', 'age', 'ktc', 'fair', 'ktc1', 'y1']
print('      biggest buys:', '; '.join(f'{r.name} {r.ktc:.0f}->{r.ktc1:.0f} (fair {r.fair:.0f}, next season {r.y1:.1f})' for r in V.nlargest(8, 'under').itertuples()))
print('      biggest sells:', '; '.join(f'{r.name} {r.ktc:.0f}->{r.ktc1:.0f} (fair {r.fair:.0f}, next season {r.y1:.1f})' for r in V.nsmallest(8, 'under').itertuples()))

# (3) next season's title odds
y, p1, kk = V.y1.values, V.p1.values, V.ktc.values
pm, pk = pd.Series(p1).rank(pct=True).values, pd.Series(kk).rank(pct=True).values
bl = (pm + pk) / 2
lo, hi = boot(lambda i: rc(p1[i], y[i]) - rc(kk[i], y[i]))
lo2, hi2 = boot(lambda i: rc(bl[i], y[i]) - rc(kk[i], y[i]))
print(f'(3) next season\'s title odds ({"2025, whole season" if BASE == 2024 else "2026 through week " + str(T.nflweek.week_now()[0])}): rank correlation '
      f'page (season 1) {rc(p1, y):.3f}, page (five seasons) {rc(V.title5.values, y):.3f}, KTC {rc(kk, y):.3f}, blend {rc(bl, y):.3f}; '
      f'page - KTC {rc(p1, y) - rc(kk, y):+.3f} (90% {lo:+.3f} to {hi:+.3f}); blend - KTC {rc(bl, y) - rc(kk, y):+.3f} ({lo2:+.3f} to {hi2:+.3f})')
right = wrong = 0.0
for i in range(len(V)):
    d1 = np.sign(p1[i] - p1); d2 = np.sign(kk[i] - kk); dy = y[i] - y
    m = (d1 != d2) & (d1 != 0) & (d2 != 0) & (dy != 0)
    right += np.abs(dy[m & (np.sign(dy) == d1)]).sum(); wrong += np.abs(dy[m & (np.sign(dy) != d1)]).sum()
print(f'    pairs the page and KTC order differently, weighted by the next season\'s gap: page right {right / (right + wrong):.3f}')
os.makedirs('/tmp/nfl/ktc/history', exist_ok=True)
V.to_csv(f'/tmp/nfl/ktc/history/{LGA}_{BASE}_wk{WEEK}' + ('_starters' if STARTERS else '') + ('_startprob' if STARTPROB else '') + '.csv', index=False)
