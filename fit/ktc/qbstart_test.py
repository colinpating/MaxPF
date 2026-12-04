"""The starter chance in the trade check (Dec 4, 2026; Colin: "Would be better to have something that sorta predicts
next year starter like combo of age contract performance of season").

qbstart.py gives each QB a chance of starting week 1 next season from what the page knows at the week cut. Each QB's
seasons ahead are scaled by p + (1 - p) x f_h, where f_h is what qbjob_test.py measured for QBs who didn't start (their
actual over projected title odds against the starters', season h ahead, pulled toward 1 by 20 QB-seasons). Held out as
every test: for each base season 2014-2020, the starter model and f_h both come from the other base seasons; then the
page's whole chain, refitted a base season at a time (weights_test.py's measures). At week 12 (the page in season, where
a list of next season's starters can't exist) and week 17; logistic and boosted starter models; against the page and
against knowing the starters (the upper bound, qbjob_test.py's "start").

usage: python3 qbstart_test.py   (after dynasty_title.py sf|1qb --week=12|17 --boost=0|1 --seeds=1)
"""
import importlib
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted
import cut_test as CT
import qbstart as QS
import weights_test as WT

K = 20.0
BANDS = [0.2, 0.5, 0.8]          # 'band' mode: chance under 0.2, 0.2-0.5, 0.5-0.8, 0.8 and up


def starter_frame(lg, wk):
    sys.argv = ['dynasty_title.py', lg, f'--week={wk}', '--seeds=1']
    import dynasty_title as T
    T = importlib.reload(T)
    return QS.features(T.B[(T.B.t >= 2013) & (T.B.t <= 2025)], T.d, T.WEEK_NOW, T.LV)


def scaled(base, F, prob, mode):
    """base with QBs' p1-p5 scaled; prob: Series of held-out chances on F's index; mode 'p' or 'known'."""
    key = list(zip(base.player_id, base.t))
    Fi = F.set_index(['player_id', 't'])
    lab = np.array([Fi.start_next.get(k, np.nan) for k in key])
    pr = pd.Series(prob.values, index=pd.MultiIndex.from_frame(F[['player_id', 't']]))
    p = np.array([pr.get(k, np.nan) for k in key])
    qb = (base.pos == 'QB').values
    alt = base.copy(); facs = {}
    for t in sorted(base.t.unique()):
        o = (base.t != t).values
        fl, st = o & qb & (lab == 0), o & qb & (lab == 1)
        m = (base.t == t).values & qb
        if mode == 'band':       # each band of the chance gets its own factor, measured on the other seasons
            bins = np.digitize(np.where(np.isnan(p), 1.0, p), BANDS)
            al = o & qb
            for h in range(1, 6):
                ra = base[f'a{h}'].values[al].sum() / max(base[f'p{h}'].values[al].sum(), 1e-9)
                for b in np.unique(bins[m]):
                    ob = al & (bins == b)
                    rb = base[f'a{h}'].values[ob].sum() / max(base[f'p{h}'].values[ob].sum(), 1e-9)
                    f = 1 + (rb / ra - 1) * ob.sum() / (ob.sum() + K)
                    mb = m & (bins == b)
                    alt.loc[mb, f'p{h}'] = base.loc[mb, f'p{h}'].values * f
                    facs.setdefault((h, b), []).append(f)
            continue
        for h in range(1, 6):
            rf = base[f'a{h}'].values[fl].sum() / max(base[f'p{h}'].values[fl].sum(), 1e-9)
            rr = base[f'a{h}'].values[st].sum() / max(base[f'p{h}'].values[st].sum(), 1e-9)
            f = 1 + (rf / rr - 1) * fl.sum() / (fl.sum() + K)
            facs.setdefault(h, []).append(f)
            q = lab[m] if mode == 'known' else p[m]
            q = np.where(np.isnan(q), 1.0, q)
            alt.loc[m, f'p{h}'] = base.loc[m, f'p{h}'].values * (q + (1 - q) * f)
    return alt, facs


def qbm(O):
    m = WT.measures(O[O.pos == 'QB'])
    return f'QBs alone {m["acc"] * 100:.2f}%, sq err {m["mse"]:.1f}, rank {m["rank"]:.3f}'


def run(lg, suf, wk):
    from sklearn.metrics import roc_auc_score
    w = boosted.share_at(wk)
    base = CT.version(CT.load(suf, wk), w=w)
    F = starter_frame('sf' if suf == '' else '1qb', wk)
    L = F[F.start_next.notna()].reset_index(drop=True)
    page = WT.evaluate(base)
    pg = page.reset_index(drop=True)
    print(f'{lg}, week {wk} (boosted share {w:g}): {len(base)} player-seasons, {(base.pos == "QB").sum()} QB')
    print(CT.line('page', WT.measures(page)) + '   ' + qbm(page))
    for name, kind in (('logistic', QS.Logit), ('boosted', QS.Boost)):
        prob = QS.heldout(L, kind, seasons=range(2014, 2021))
        m = L.t.between(2014, 2020)
        A, facs = scaled(base, L, prob, 'p')
        A = WT.evaluate(A)
        print(CT.line(f'starter chance, {name}', WT.measures(A), WT.boot(A.reset_index(drop=True), pg, n=400))
              + f'   {qbm(A)}   (AUC {roc_auc_score(L.start_next[m], prob[m]):.3f})')
        A2, fb = scaled(base, L, prob, 'band')
        A2 = WT.evaluate(A2)
        print(CT.line(f'  by band, {name}', WT.measures(A2), WT.boot(A2.reset_index(drop=True), pg, n=400)) + f'   {qbm(A2)}')
        if name == 'logistic':
            print('      season-1 factor by band (<0.2, 0.2-0.5, 0.5-0.8, 0.8+): ' + ', '.join(
                f'{np.mean(fb[(1, b)]):.2f}' for b in range(4) if (1, b) in fb))
    A, facs = scaled(base, L, pd.Series(np.nan, index=L.index), 'known')
    A = WT.evaluate(A)
    print(CT.line('knowing the starters', WT.measures(A), WT.boot(A.reset_index(drop=True), pg, n=400)) + '   ' + qbm(A))
    print('    factors for a QB who won\'t start, by held-out season: ' + '; '.join(f'season {h} {min(v):.2f}-{max(v):.2f}' for h, v in facs.items() if not isinstance(h, tuple)))
    print(flush=True)


if __name__ == '__main__':
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk in (12, 17):
            run(lg, suf, wk)
