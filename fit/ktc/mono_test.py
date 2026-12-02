"""Monotone constraints in the boosted half (Dec 2, 2026). Colin, on Antonio Williams (14.2 in the boosted half) and
Malachi Fields (3.7), near twins (3rd round, every game, 7.5 and 7.3 points a game, the same rookie contract): "But like
so has Malachi fields right". The gap came from small differences multiplied by the trees, some of them backwards
(Fields' extra air yards counted against him; half a point of guaranteed money and one pass attempt for Williams), and
Williams' boosted half was more than double every other rookie WR's, Carnell Tate's (4th overall, 10.2 a game) included.

boosted.ALT['mono']: the same trees, but more production, usage, availability, guaranteed money, cap share or team
scoring never lowers a projection, and an older age or a later pick never raises it (LightGBM's monotone constraints,
'intermediate'). Held out as everything else (base seasons 2014-2020, players in ten groups, the page's whole chain
refitted a base season at a time; weights_test.py's measures), at week 12 and 17 in both leagues: the monotone model at
the page's share for the week, at a share chosen on the other seasons, and alone against the page's boosted model alone.
boosted.ALT['mono_core'] constrains only production and receiving usage (up) and age and pick (down), 'advanced';
boosted.ALT['mono_usage'] only receiving usage (targets, target and air-yard shares, air yards), 'advanced'. --disagree:
how young players did when the boosted half ran far above Marcel's.

Found (mono_test.txt, week 12): every version worse held out. All constraints -0.44 and -0.33 points of trade accuracy
(Super Dynasty, Die Nasty), squared error +2.3% and +2.9%; core -0.36 and -0.34; receiving usage only -0.07 and -0.16
(+0.5%, +1.4%). With its own share no better. Young players whose boosted half ran 2-3x Marcel's came in above it (Super
Dynasty: boosted 8.1, page 9.6, actual 12.7; Die Nasty 7.4, 6.8, 10.1; 24 each). The page stays.

usage: python3 mono_test.py [weeks] [--gbm=mono|mono_core|mono_usage] [--disagree]    default 12,17 (after dynasty_title.py sf|1qb --week=N --boost=1 --seeds=1
                                       --gbm=mono, and the --boost=0|1 checks cut_test.py uses)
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
GBM = next((a.split('=')[1] for a in sys.argv if a.startswith('--gbm=')), 'mono')


def run(lg, suf, wk):
    w = boosted.share_at(wk)
    Dp, Dm = CT.load(suf, wk), CT.load(suf, wk, f'_g{GBM}')
    page = WT.evaluate(CT.version(Dp, w=w))
    pg = page.reset_index(drop=True)

    def show(name, O, base=pg):
        print(CT.line(name, WT.measures(O), WT.boot(O.reset_index(drop=True), base, n=400)))

    print(f'{lg}, week {wk}, {GBM} (the page\'s boosted share {w:g}): {len(Dp[0])} player-seasons held out')
    print(CT.line('page', WT.measures(page)))
    mono = WT.evaluate(CT.version(Dm, w=w))
    show(f'monotone, share {w:g}', mono)
    full = {s: WT.evaluate(CT.version(Dm, w=s)) for s in CT.SHARES}
    print('  monotone, share: trade acc ' + ' '.join(f'{s:g}:{WT.measures(O)["acc"] * 100:.2f}' for s, O in full.items()))
    N, pk, _ = CT.nested(Dm, list(CT.SHARES), lambda D_, s: CT.version(D_, w=s), full)
    show('monotone, share chosen', N)
    print(f'    picks: {CT.picks(pk)}')
    pa = WT.evaluate(CT.version(Dp, w=1.0))
    show('monotone alone vs page boosted alone', full[1.0], pa.reset_index(drop=True))
    print(CB.young_bands(page, 'young, page:'))
    print(CB.young_bands(mono, 'young, monotone:'))
    se = lambda O: float(np.mean((O.r5d - O.a5d) ** 2))
    print('  squared error page -> monotone by position: ' + '  '.join(
        f'{p} {se(page[page.pos == p]):.1f}->{se(mono[mono.pos == p]):.1f}' for p in ('QB', 'RB', 'WR', 'TE')))
    y = page.exp.fillna(99).values <= 1
    print(f'  first two NFL seasons {se(page[y]):.1f}->{se(mono[y]):.1f}; veterans {se(page[~y]):.1f}->{se(mono[~y]):.1f}')
    print(flush=True)


def disagree(lg, suf, wk=12):
    """Young players (first two NFL seasons) by how far the boosted half's five seasons ran above Marcel's, held out:
    each half, the 50/50, the page after calibration, and what they went on to produce (the replays' title odds)."""
    D = CT.load(suf, wk)
    A, M, G = D[0], D[1].sum(axis=1), D[2].sum(axis=1)
    cal = WT.evaluate(CT.version(D, w=boosted.share_at(wk)))[[f'r{h}' for h in range(1, 6)]].sum(axis=1).values
    act = A[[f'a{h}' for h in range(1, 6)]].sum(axis=1).values
    yng = (A.exp.fillna(99) <= 1).values
    ratio = (G + 0.5) / (M + 0.5)
    print(f'{lg}, week {wk}: young players by the boosted half over Marcel\'s (held out)')
    for nm, s_ in [('3x or more', yng & (ratio >= 3)), ('2-3x', yng & (ratio >= 2) & (ratio < 3)), ('within 2x either way', yng & (ratio < 2) & (ratio > 0.5))]:
        print(f'  {nm:22s} n {s_.sum():3d}  Marcel {M[s_].mean():5.2f}  boosted {G[s_].mean():5.2f}  50/50 {(0.5 * M + 0.5 * G)[s_].mean():5.2f}  '
              f'page {cal[s_].mean():5.2f}  actual {act[s_].mean():5.2f}')
    print(flush=True)


if __name__ == '__main__':
    if '--disagree' in sys.argv:
        for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
            disagree(lg, suf)
        sys.exit()
    for lg, suf in (('Super Dynasty', ''), ('Die Nasty', '_1qb')):
        for wk in WEEKS:
            if os.path.exists(f'{CT.W}/dynasty_title_check{suf}_boost1_s1_wk{wk}_g{GBM}.csv'):
                run(lg, suf, wk)
            else:
                print(f'{lg}, week {wk}: no monotone check yet\n')
