"""Next season's level fitted per game played (Dec 13, 2026): the held-out checks.

MaxPF's simulator multiplies a player's level by the games he plays, so the level should be his points per game played,
counted over the games (a season of 16 games counts 16 times, one of 2 games twice). next_fair.py fitted it before on the
player-season average (4+ games, each season once), and held out it came up 2-5% short per game played (players who play
more score more a game). NEXT_PER_GAME=0 runs the version before.

  players <old_dir> <new_dir>   next_fair's held-out predictions after the season (each dir: stage2_full.parquet with
                                avail_full.parquet's columns merged in, as backtest_next_fair.py reads), on the roster rows:
                                points a game played over the level, season points (level x expected games) over what
                                they scored, by position and by projected rank in the position
  leagues <old.csv> <new.csv>   two runs of backtest_next_fair.py (BNF_VERS=final; its backtest_next_fair.csv saved after
                                each), paired by league: new minus old, mean and two standard errors

usage: python3 -I fit/next_pergame_check.py players <old_dir> <new_dir>
       python3 -I fit/next_pergame_check.py leagues <old.csv> <new.csv>
"""
import sys

import numpy as np
import pandas as pd

K = ['player_id', 'season']


def players(old_dir, new_dir):
    cols = ['mix_td', 'g_mix2']
    D = None
    for nm, d in (('old', old_dir), ('new', new_dir)):
        X = pd.read_parquet(f'{d}/pred_full_merged.parquet')
        X = X[K + ['position', 'roster', 'pts_y', 'gy', 'y'] + cols].rename(columns={c: f'{c}_{nm}' for c in cols})
        D = X if D is None else D.merge(X[K + [f'{c}_{nm}' for c in cols]], on=K)
    D = D[D.roster & D.pts_y.notna()].copy()
    for nm in ('old', 'new'):
        D[f'sp_{nm}'] = D[f'mix_td_{nm}'] * D[f'g_mix2_{nm}']
    D['rk'] = D.groupby(['season', 'position']).sp_old.rank(ascending=False)
    print('Roster rows, after the season, held out. Points a game played over the level (weighted by games); season points '
          '(level x expected games) over what they scored, and their typical miss; old -> new')
    print(f"{'':12s} {'rows':>5s}  {'a game played':>15s}  {'season points':>15s}  {'typical miss':>15s}")
    def show(lab, G):
        pg = [(G.y * G.gy).sum() / (G[f'mix_td_{nm}'] * G.gy).sum() for nm in ('old', 'new')]
        sp = [G[f'sp_{nm}'].sum() / G.pts_y.sum() for nm in ('old', 'new')]
        rm = [np.sqrt(((G[f'sp_{nm}'] - G.pts_y) ** 2).mean()) for nm in ('old', 'new')]
        print(f'{lab:12s} {len(G):5d}  {pg[0]:.3f} -> {pg[1]:.3f}    {sp[0]:.3f} -> {sp[1]:.3f}    {rm[0]:5.1f} -> {rm[1]:5.1f}')
    show('all', D)
    for p, G in D.groupby('position'):
        show(p, G)
    for lab, m in (('rank 1-12', D.rk <= 12), ('rank 13-24', (D.rk > 12) & (D.rk <= 24)),
                   ('rank 25-48', (D.rk > 24) & (D.rk <= 48)), ('rank 49+', D.rk > 48)):
        show(lab, D[m])
    s = D.groupby('season').apply(lambda G: ((G.sp_new - G.pts_y) ** 2).mean() - ((G.sp_old - G.pts_y) ** 2).mean(),
                                  include_groups=False)
    print(f'season points squared miss, new minus old, by season: {s.mean():+.1f} +- {2 * s.std() / np.sqrt(len(s)):.1f} '
          f'(better in {(s < 0).sum()} of {len(s)})')


def leagues(old_csv, new_csv):
    D = pd.read_csv(old_csv).merge(pd.read_csv(new_csv), on=['Y', 'rep', 'team'], suffixes=('_a', '_b'))
    lg = D.groupby(['Y', 'rep'])
    same = np.allclose(D.act_a, D.act_b)
    def corr(x, s):
        return x[f'proj_final_{s}'].rank().corr(x[f'act_{s}'].rank())
    out = {
        'bias': lambda x: (x.proj_final_b - x.act_b).mean() - (x.proj_final_a - x.act_a).mean(),
        'squared miss': lambda x: ((x.proj_final_b - x.act_b) ** 2).mean() - ((x.proj_final_a - x.act_a) ** 2).mean(),
        'inside 80%': lambda x: x.in80_final_b.mean() - x.in80_final_a.mean(),
        'rank corr': lambda x: corr(x, 'b') - corr(x, 'a'),
        'slot log score': lambda x: (np.log(np.maximum(x.pslot_final_b, 1e-3)) - np.log(np.maximum(x.pslot_final_a, 1e-3))).mean(),
        'top-3 Brier': lambda x: ((x.ptop3_final_b - x.top3_b) ** 2).mean() - ((x.ptop3_final_a - x.top3_a) ** 2).mean()}
    print(f'{new_csv} minus {old_csv}, per league ({lg.ngroups} leagues; '
          f'{"the same rosters" if same else "rosters drafted by each engine, so paired by season and seed only"}): mean +- 2 se')
    for n, f in out.items():
        s = lg.apply(f, include_groups=False)
        print(f'  {n:15s} {s.mean():+10.4f} +- {2 * s.std() / np.sqrt(len(s)):.4f}')


if __name__ == '__main__':
    {'players': players, 'leagues': leagues}[sys.argv[1]](*sys.argv[2:4])
