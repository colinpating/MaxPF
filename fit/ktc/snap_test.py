"""Snap shares in the boosted half (Dec 2, 2026). Colin: "What data are we using for playing time" (games with a stat
line, from nflverse's weekly player stats; no snaps) ... "Ok" to adding snap share and running it through the fair test.

boosted.SNAP_FEATS (dynasty_title.py --snaps): Pro Football Reference's offensive snaps (nflverse snap counts, 2013 on,
mapped by pfr_id): his share of his team's offensive snaps in the games he played, this season and 3:2:1 over three
seasons like the usage, and his games with a snap this season. Held out as everything else (base seasons 2014-2020,
players in ten groups, the page's whole chain refitted a base season at a time; weights_test.py's measures), at weeks 12
and 17 in both leagues: at the page's boosted share for the week, at a share chosen on the other seasons, and the
boosted half alone against the page's boosted half alone. --now: this year's rookie WRs with and without the snap
inputs (ten seeds, every base season to 2024).

Found (snap_test.txt): no better. Trade accuracy against the page: Super Dynasty -0.12 and -0.07 points at weeks 12
and 17, Die Nasty -0.02 and -0.02; squared error +0.3% to +0.4%. Antonio Williams 14.2 -> 13.7 in the boosted half (67%
of Washington's snaps), Malachi Fields 3.7 -> 3.4 (79% of the Giants'). The page stays.

usage: python3 snap_test.py [weeks] [--now]    default 12,17 (after dynasty_title.py sf|1qb --week=N --boost=1 --seeds=1
                                               --snaps, and the --boost=0|1 checks cut_test.py uses)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boosted
import calib_test as CB
import cut_test as CT
import weights_test as WT

WEEKS = [int(w) for w in (next((a for a in sys.argv[1:] if not a.startswith('--')), '12,17')).split(',')]


def run(lg, suf, wk):
    w = boosted.share_at(wk)
    Dp, Ds = CT.load(suf, wk), CT.load(suf, wk, '_snaps')
    page = WT.evaluate(CT.version(Dp, w=w))
    pg = page.reset_index(drop=True)

    def show(name, O, base=pg):
        print(CT.line(name, WT.measures(O), WT.boot(O.reset_index(drop=True), base, n=400)))

    print(f'{lg}, week {wk} (the page\'s boosted share {w:g}): {len(Dp[0])} player-seasons held out')
    print(CT.line('page', WT.measures(page)))
    sn = WT.evaluate(CT.version(Ds, w=w))
    show(f'with snaps, share {w:g}', sn)
    full = {s: WT.evaluate(CT.version(Ds, w=s)) for s in CT.SHARES}
    print('  with snaps, share: trade acc ' + ' '.join(f'{s:g}:{WT.measures(O)["acc"] * 100:.2f}' for s, O in full.items()))
    N, pk, _ = CT.nested(Ds, list(CT.SHARES), lambda D_, s: CT.version(D_, w=s), full)
    show('with snaps, share chosen', N)
    print(f'    picks: {CT.picks(pk)}')
    show('boosted alone: snaps vs page', full[1.0], WT.evaluate(CT.version(Dp, w=1.0)).reset_index(drop=True))
    print(CB.young_bands(page, 'young, page:'))
    print(CB.young_bands(sn, 'young, with snaps:'))
    se = lambda O: float(np.mean((O.r5d - O.a5d) ** 2))
    print('  squared error page -> with snaps by position: ' + '  '.join(
        f'{p} {se(page[page.pos == p]):.1f}->{se(sn[sn.pos == p]):.1f}' for p in ('QB', 'RB', 'WR', 'TE')))
    y = page.exp.fillna(99).values <= 1
    print(f'  first two NFL seasons {se(page[y]):.1f}->{se(sn[y]):.1f}; veterans {se(page[~y]):.1f}->{se(sn[~y]):.1f}')
    print(flush=True)


def now(lg):
    """This year's rookie WRs (6+ games): the boosted half's five seasons with the page's inputs and with snaps."""
    sys.argv = ['dynasty_title.py', lg]
    import dynasty_title as T
    B = T.B[((T.B.t >= 2013) & (T.B.t <= 2024)) | (T.B.t == 2026)]
    out = {}
    for tag in ('page', 'snaps'):
        if tag == 'snaps':
            boosted.use_snaps()
        F = boosted.add_features(B, T.d, T.LV, T.TE_BONUS, T.WEEK_NOW)
        P, X = F[F.t <= 2024], F[F.t == 2026]
        X = X[(X.exp == 0) & (X.pos == 'WR') & (X.g >= 6)]
        out[tag] = (X, np.mean([boosted.predict(boosted.fit(P, seed=7 + s), X).sum(axis=1) for s in range(10)], axis=0))
    X = out['snaps'][0].assign(page=out['page'][1], with_snaps=out['snaps'][1])
    print(f'{lg}: this year\'s rookie WRs, boosted half over five seasons')
    print(X.sort_values('with_snaps', ascending=False)[['name', 'pick', 'age', 'g', 'level_raw', 'snap_t', 'tshare_t', 'page', 'with_snaps']]
          .round(2).head(12).to_string(index=False))


if __name__ == '__main__':
    if '--now' in sys.argv:
        now(next((a.split('=')[1] for a in sys.argv if a.startswith('--league=')), 'sf'))
        sys.exit()
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk in WEEKS:
            if os.path.exists(f'{CT.W}/dynasty_title_check{suf}_boost1_s1_wk{wk}_snaps.csv'):
                run(lg, suf, wk)
            else:
                print(f'{lg}, week {wk}: no snaps check yet\n')
