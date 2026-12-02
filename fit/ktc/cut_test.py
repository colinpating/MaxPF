"""The boosted model's share through the season (Dec 2, 2026). Colin, on the weekly refresh: "And it's calibrated
specifically on week 12? Is that logical for something we'll continue to update every week?" ... "Yes" (to running the
fair test at the full-season cut); then, on the first result: "I guess I could imagine a more dynamic blend between the
boosted and the marcel as Marcel gets more data" ... "Instead of fixed 50/50".

Each weekly refresh cuts every past base season at 2026's latest week and refits the boosted model, the held-out check
and the calibration chain there, so the fitted parts always match the week. Three things were chosen once, at week 12
(Nov 30): the boosted model's share (0.5), the quarterbacks' 70:30 with recent seasons held flat, and the tree settings.
From late December to next September the page sits at week 17, the whole fantasy season, when most dynasty trades happen.

dynasty_title.py --week=N --boost=0|1 writes the held-out check (base seasons 2014-2020, players in ten groups) for the
Marcel-style projection alone and the boosted model alone. Any share w is (1 - w) x the first + w x the second (the
quarterbacks' flat part is the same in both and comes back out exactly), and any quarterback mix m rebuilds from the flat
part (naive3). Each version goes through the page's whole calibration chain, refitted a base season at a time, and is
scored as weights_test.py scores: trade accuracy, squared error and rank correlation on the discounted five-season title
odds, with paired differences over resampled players (90% ranges). "Chosen" picks a setting for each base season on the
other six alone (each scored with its own leave-one-season-out chain), as a refresh choosing on its own check would.

Versions, at each week the base seasons are cut at:
  share      one boosted share for everyone (0-1 by 0.1)
  by data    one share for players with less data behind their level (weighted games below the week's median among
             the tested), another for the rest (0, 0.25, 0.5, 0.75, 1 each)
  QB mix     quarterbacks' share of the blend, the rest held flat (0.5-1)
  trees      the boosted model with smaller or bigger trees (boosted.ALT; --gbm runs, week 17)

Found (cut_test.txt; README "The boosted share through the season"): the boosted half adds most mid-season (+0.4 and
+0.6 points of trade accuracy over Marcel alone at weeks 9-12) and fades as the season completes (-0.13 and +0.07 at
week 17); through week 15 the best share is flat around 0.4-0.5 and choosing it only added noise; at week 17 0.2-0.3 did
best in both leagues (a line from 0.5 at week 12, its end chosen on the other seasons: +0.17 and +0.04 points at week
17). A share by the player's data leaned the expected way but gained nothing reliable; the QBs' 70:30 and the tree
settings held. In the page since Dec 2: boosted.share_at, 0.5 through week 12, then a line to 0.25 at week 17.

usage: python3 cut_test.py [weeks] [--qb] [--league=sf|1qb] [--fresh]   default 3,6,9,12,15,17 (after dynasty_title.py sf|1qb --week=N --boost=0|1
                                            --seeds=1; --gbm=small|big runs of --boost=1 add the tree settings)
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import weights_test as WT

H5 = range(1, 6)
QB_MIX = 0.7
SHARE = 0.5
W = '/tmp/nfl/ktc'
SHARES = tuple(round(x, 1) for x in np.arange(0, 1.01, 0.1))
SPLIT = (0.0, 0.25, 0.5, 0.75, 1.0)
QBM = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
WEEKS = [int(w) for w in (next((a for a in sys.argv[1:] if not a.startswith('--')), '3,6,9,12,15,17')).split(',')]
QB = '--qb' in sys.argv
KEY = ['player_id', 't']
COLS = ['player_id', 't', 'pos', 'exp', 'n', 'r5d', 'a5d']
LGS = {'sf': ('Super Dynasty', ''), '1qb': ('Die Nasty', '_1qb')}


def load(suf, wk, gbm=''):
    """The two checks, and the blends before the quarterbacks' flat part: Marcel-style M and boosted G (n x 5)."""
    A = pd.read_csv(f'{W}/dynasty_title_check{suf}_boost0_s1_wk{wk}.csv')
    B = pd.read_csv(f'{W}/dynasty_title_check{suf}_boost1_s1_wk{wk}{gbm}.csv')
    assert len(A) == len(B) and (A[KEY].values == B[KEY].values).all(), 'the two checks test different rows'
    assert np.allclose(A.naive3, B.naive3)
    q = (A.pos == 'QB').values
    fl = A.naive3.values / 3
    M = np.column_stack([A[f'p{h}'].values for h in H5])
    G = np.column_stack([B[f'p{h}'].values for h in H5])
    M[q] = (M[q] - (1 - QB_MIX) * fl[q, None]) / QB_MIX
    G[q] = (G[q] - (1 - QB_MIX) * fl[q, None]) / QB_MIX
    return A, M, G, fl, q


def version(D, w=SHARE, m=QB_MIX, w_low=None):
    """The check's rows projected with boosted share w (w_low for players with less data: weighted games below the
    median of the tested) and quarterbacks m of the blend, the rest held flat."""
    A, M, G, fl, q = D
    wv = np.full(len(A), w, float)
    if w_low is not None:
        wv[A.n.values < np.median(A.n.values)] = w_low
    P = (1 - wv[:, None]) * M + wv[:, None] * G
    P[q] = m * P[q] + (1 - m) * fl[q, None]
    return A.assign(**{f'p{h}': P[:, h - 1] for h in H5})


def nested(D, grid, make, full):
    """For each base season, the grid point with the best trade accuracy on the other six (each scored with its own
    leave-one-season-out chain), applied to that season. full: {grid point: evaluated rows}."""
    parts, pick, inner = [], {}, {}
    for t in sorted(D[0].t.unique()):
        sc = {g: WT.measures(WT.evaluate(make(D, g).loc[lambda x: x.t != t]))['acc'] for g in grid}
        inner[int(t)] = sc
        pick[int(t)] = max(sc, key=sc.get)
        O = full[pick[int(t)]]
        parts.append(O[O.t == t])
    return pd.concat(parts).loc[full[grid[0]].index], pick, inner


def line(name, m, d=None):
    s = f'  {name:30s} trade acc {m["acc"] * 100:6.2f}%  sq err {m["mse"]:6.2f}  rank {m["rank"]:.3f}'
    if d is not None:
        lo, hi = np.percentile(d, [5, 95], axis=0)
        s += (f' | vs 50/50 {d[:, 0].mean() * 100:+.2f}pp [{lo[0] * 100:+.2f}, {hi[0] * 100:+.2f}] better in {(d[:, 0] > 0).mean():.0%},'
              f' sq err {d[:, 1].mean() * 100:+.1f}% [{lo[1] * 100:+.1f}, {hi[1] * 100:+.1f}]')
    return s


def picks(p):
    v = list(p.values())
    return ', '.join(f'{g} x{v.count(g)}' for g in sorted(set(v), key=v.index))


def run(lg, suf, wk):
    D = load(suf, wk)
    A = D[0]
    full = {w: WT.evaluate(version(D, w=w)) for w in SHARES}
    page = full[SHARE]
    pg = page.reset_index(drop=True)
    res = {'week': wk, 'rows': len(A)}

    def show(name, O):
        m = WT.measures(O)
        d = WT.boot(O.reset_index(drop=True), pg, n=400)
        print(line(name, m, d))
        return m, d

    print(f'{lg}, base seasons cut at week {wk}: {len(A)} player-seasons held out, median weighted games {np.median(A.n):.1f}')
    mp = WT.measures(page)
    print(line('50/50 (the page)', mp))
    res['page'] = mp['acc']
    res['marcel'], _ = show('Marcel-style alone', full[0.0])
    res['boosted'], _ = show('boosted alone', full[1.0])
    acc = {w: WT.measures(O) for w, O in full.items()}
    print('  share: trade acc ' + ' '.join(f'{w:g}:{a["acc"] * 100:.2f}' for w, a in acc.items()))
    print('         sq err    ' + ' '.join(f'{w:g}:{a["mse"]:.1f}' for w, a in acc.items()))
    res['best'] = max(acc, key=lambda w: acc[w]['acc'])
    N, pk, inner = nested(D, list(SHARES), lambda D_, w: version(D_, w=w), full)
    res['chosen'], res['chosen_d'] = show('share chosen', N)
    res['picks'] = pk
    res['inner'] = inner
    res['full'] = {w: O[COLS] for w, O in full.items()}
    print(f'    picks: {picks(pk)}')
    grid = list(itertools.product(SPLIT, SPLIT))
    fs = {g: WT.evaluate(version(D, w=g[1], w_low=g[0])) for g in grid}
    sa = {g: WT.measures(O)['acc'] for g, O in fs.items()}
    b = max(sa, key=sa.get)
    print(f'  by data: best (less data, more data) {b} at {sa[b] * 100:.2f}%')
    N, pk, _ = nested(D, grid, lambda D_, g: version(D_, w=g[1], w_low=g[0]), fs)
    res['split'], res['split_d'] = show('share by data, chosen', N)
    res['split_picks'] = pk
    print(f'    picks (less data, more data): {picks(pk)}')
    if QB:
        fq = {m: WT.evaluate(version(D, m=m)) for m in QBM}
        print('  QB mix, trade acc among QBs: ' + ' '.join(f'{m:g}:{WT.measures(O[O.pos == "QB"])["acc"] * 100:.2f}' for m, O in fq.items()))
        N, pk, _ = nested(D, list(QBM), lambda D_, m: version(D_, m=m), fq)
        show('QB mix chosen', N)
        print(f'    picks: {picks(pk)}')
    se = lambda O: float(np.mean((O.r5d - O.a5d) ** 2))
    print('  squared error Marcel alone -> 50/50 by position: ' + '  '.join(
        f'{p} {se(full[0.0][full[0.0].pos == p]):.1f}->{se(page[page.pos == p]):.1f}' for p in ('QB', 'RB', 'WR', 'TE')))
    y = page.exp.fillna(99).values <= 1
    lo = page.n.values < np.median(page.n.values)
    print(f'  first two NFL seasons {se(full[0.0][y]):.1f}->{se(page[y]):.1f} ({y.sum()}); veterans {se(full[0.0][~y]):.1f}->{se(page[~y]):.1f}; '
          f'less data {se(full[0.0][lo]):.1f}->{se(page[lo]):.1f}; more {se(full[0.0][~lo]):.1f}->{se(page[~lo]):.1f}')
    print(flush=True)
    return res


def trees(lg, suf, wk=17):
    """The boosted model with smaller or bigger trees (dynasty_title.py --gbm=small|big --boost=1), against the page's."""
    D = load(suf, wk)
    page = WT.evaluate(version(D)).reset_index(drop=True)
    for g in ('small', 'big'):
        f = f'{W}/dynasty_title_check{suf}_boost1_s1_wk{wk}_g{g}.csv'
        if not os.path.exists(f):
            continue
        Dg = load(suf, wk, f'_g{g}')
        acc = {}
        for w in (0.2, 0.3, 0.5, 1.0):
            O = WT.evaluate(version(Dg, w=w))
            acc[w] = WT.measures(O)['acc']
            if w in (0.5, 1.0):
                m, d = WT.measures(O), WT.boot(O.reset_index(drop=True), page, n=300)
                print(line(f'{lg[:5]} wk{wk} {g} trees, {"alone" if w == 1 else "50/50"}', m, d))
        print(f'    {g} trees, trade acc by share: ' + ' '.join(f'{w:g}:{a * 100:.2f}' for w, a in acc.items()))
    print(flush=True)


def by_week(lg, R):
    print(f'{lg}, by week: trade accuracy (50/50, Marcel alone, best share, chosen share vs 50/50, by data vs 50/50)')
    for r in R:
        print(f'  week {r["week"]:2d}: 50/50 {r["page"] * 100:.2f}%  Marcel {r["marcel"]["acc"] * 100:.2f}%  best share {r["best"]:g}  '
              f'chosen {r["chosen_d"][:, 0].mean() * 100:+.2f}pp ({picks(r["picks"])})  '
              f'by data {r["split_d"][:, 0].mean() * 100:+.2f}pp ({picks(r["split_picks"])})')
    print(flush=True)


def curve(R):
    """Shares by week fitted on both leagues at once, nested by base season: for each held-out season, the settings with
    the best trade accuracy summed over both leagues and every week on the other six (as cut_test's nested), applied to
    it. R: {league: {week: run()'s result}}."""
    weeks = sorted(set.intersection(*[set(v) for v in R.values()]))
    seasons = sorted(R[next(iter(R))][weeks[0]]['inner'])
    w0, w1 = weeks[0], weeks[-1]

    def acc(t, wmap):
        return sum(R[lg][wk]['inner'][t][wmap[wk]] for lg in R for wk in weeks)

    def line(a, b, lo=w0):
        return {wk: round(float(np.clip(a + (b - a) * max(0, wk - lo) / (w1 - lo), 0, 1)), 1) for wk in weeks}

    fam = {'one share, every week': [{wk: w for wk in weeks} for w in SHARES], 'its own share each week': None,
           f'a line from week {w0} to {w1}': [line(a, b) for a in SHARES for b in SHARES]}
    for lo in weeks[1:-1]:
        fam[f'flat to week {lo}, then a line to {w1}'] = [line(a, b, lo) for a in SHARES for b in SHARES]
    for lo in (12, 15):
        if lo in weeks:
            fam[f'0.5 to week {lo} (as now), then a line to a share chosen for {w1}'] = [line(SHARE, b, lo) for b in SHARES]
    print(f'Shares by week, chosen on both leagues and weeks {weeks} together (nested by base season); trade accuracy against 50/50:')
    for name, cands in fam.items():
        choice = {}
        for t in seasons:
            if cands is None:
                choice[t] = {wk: max(SHARES, key=lambda w: sum(R[lg][wk]['inner'][t][w] for lg in R)) for wk in weeks}
            else:
                choice[t] = max(cands, key=lambda c: acc(t, c))
        diffs, rows = [], []
        for lg in R:
            for wk in weeks:
                full = R[lg][wk]['full']
                N = pd.concat([full[choice[t][wk]][full[choice[t][wk]].t == t] for t in seasons]).loc[full[SHARE].index]
                d = WT.measures(N)['acc'] - WT.measures(full[SHARE])['acc']
                diffs.append(d)
                rows.append(f'{lg[:5]} wk{wk} {d * 100:+.2f}')
        ch = pd.DataFrame(choice).T
        print(f'  {name}: mean {np.mean(diffs) * 100:+.3f}pp, better in {sum(d > 0 for d in diffs)} of {len(diffs)}')
        print('    ' + '  '.join(rows))
        print('    shares chosen by week (held-out season x week):')
        for t, r in ch.iterrows():
            print(f'      {t}: ' + ' '.join(f'wk{wk} {r[wk]:g}' for wk in weeks))
    print(flush=True)


if __name__ == '__main__':
    import contextlib
    import io
    import pickle
    only = next((a.split('=')[1] for a in sys.argv if a.startswith('--league=')), None)
    R = {}
    for key, (lg, suf) in LGS.items():
        if only and key != only:
            continue
        R[lg] = {}
        for wk in WEEKS:
            cache = f'{W}/cut/res_{key}_wk{wk}.pkl'
            if os.path.exists(cache) and '--fresh' not in sys.argv:
                R[lg][wk] = pickle.load(open(cache, 'rb'))
            elif all(os.path.exists(f'{W}/dynasty_title_check{suf}_boost{b}_s1_wk{wk}.csv') for b in (0, 1)):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    r = run(lg, suf, wk)
                r['text'] = buf.getvalue()
                pickle.dump(r, open(cache, 'wb'))
                R[lg][wk] = r
            else:
                print(f'{lg}, week {wk}: checks missing, skipped\n')
                continue
            print(R[lg][wk]['text'], end='', flush=True)
        by_week(lg, list(R[lg].values()))
    if len(R) == 2:
        curve(R)
    for key, (lg, suf) in LGS.items():
        if (not only or key == only) and os.path.exists(f'{W}/dynasty_title_check{suf}_boost1_s1_wk17_gsmall.csv'):
            trees(lg, suf)
    import boosted
    print('The page since Dec 2 (boosted.share_at: 0.5 through week 12, then a line to 0.25 at week 17), against 50/50; '
          'its end point was chosen on these seasons, so the nested lines above are the fair estimate:')
    for key, (lg, suf) in LGS.items():
        for wk in WEEKS:
            w = boosted.share_at(wk)
            if (only and key != only) or w == SHARE or wk not in R.get(lg, {}):
                continue
            D = load(suf, wk)
            O, page = WT.evaluate(version(D, w=w)), WT.evaluate(version(D))
            print(line(f'{lg[:5]} wk{wk} share {w:g}', WT.measures(O), WT.boot(O.reset_index(drop=True), page.reset_index(drop=True), n=400)))
    print(flush=True)
