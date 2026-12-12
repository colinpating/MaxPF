"""2027 picks before and after the NFL draft (Dec 12, 2026; Colin: yes to a 2027-vs-2028 pick comparison that corrects for
2027 picks being valued in today's order, before the NFL draft, while 2028 picks come from past drafts held after it).

1. Where a prospect is drafted against his big-board rank: NFL Mock Draft Database's consensus boards (top 100, 2016-26,
   the prospect model's boards/mdd_consensus_boards.csv) against the real picks, QBs, RBs, WRs and TEs: pick_values.py's
   BOARD_SHIFT and BOARD_SD.
2. How much of the value gap between picks follows one player: the prospect model's held-out projections of 2015-21, the
   elasticity of value to the pick across players and holding the production-only projection fixed: OWN_SHARE.
3. How much the NFL draft sharpens a rookie draft: past classes' real five-season title odds (the 2028 picks' rebuilt
   drafts) by spot, with the draft ordered by the real NFL picks (as the 2028 picks are) or by the final pre-draft boards
   through the same kernel (ESPN's overall ranks for 2013-21, the prospect model's data/ext/nfl_draft_prospects.csv; MDD's
   top 100 for 2016-21, ESPN's rank below it), with and without managers' spread.
4. The model with real picks: the held-out projections of 2015-21 against what those players did, both by spot of the
   post-draft order with managers' spread (the 2028 picks since Dec 12), and the 2028 values with and without the spread.
5. 2027 by KTC tier: today's order, after the NFL draft (the page since Dec 12), and past classes; and the 2027 class in the
   model's own order against past classes' held-out projections.

usage: python3 pick_draft_test.py <latest.json> > pick_draft_test.txt   (needs /tmp/nfl/raw as pick_values.py does)
"""
import json
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf/fit'); sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import pick_values as pv
from history import weekly

PM = '/home/claude/nfl-prospect-model'
norm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b\.?', '', str(s).lower()))
D = pv.DISC
N = 48
TIERS = [f'{t}{r}' for r in range(1, 5) for t in ('E', 'M', 'L')]
tiers = lambda v: np.array([np.mean(v[i * 4:(i + 1) * 4]) for i in range(12)])
fmt = lambda v, d=1: ' '.join(f'{x:5.{d}f}' for x in v)
HEAD = ' ' * 19 + ' '.join(f'{t:>5s}' for t in TIERS)


def boards():
    M = pd.read_csv(f'{PM}/boards/mdd_consensus_boards.csv'); M['k'] = M.player.map(norm)
    E = pd.read_csv(f'{PM}/data/ext/nfl_draft_prospects.csv', low_memory=False).dropna(subset=['ovr_rk']); E['k'] = E.player_name.map(norm)
    return M, E


def part1(M):
    DP = pd.read_csv(f'{PM}/data/nfl/draft_picks.csv', low_memory=False); DP['k'] = DP.pfr_player_name.map(norm)
    pk = {(int(s), k): int(p) for s, k, p in zip(DP.season, DP.k, DP.pick)}
    B = M[(M.draft <= 2026) & M.pos.isin(['QB', 'RB', 'WR', 'TE'])].copy()
    B['pick'] = [pk.get((int(y), k), np.nan) for y, k in zip(B.draft, B.k)]
    S = B.dropna(subset=['pick']); r = np.log(S.pick) - np.log(S['rank'])
    print(f'1. MDD boards 2016-26, QBs RBs WRs TEs in the top 100: {len(B)}, drafted {len(S) / len(B):.1%}')
    print(f'   log pick - log rank: mean {r.mean():.2f}, median {r.median():.2f}, sd {r.std():.2f}')
    for pos, g in S.groupby('pos'):
        x = np.log(g.pick) - np.log(g['rank'])
        print(f'   {pos}: n {len(g):3d}  median pick / rank {np.exp(x.median()):.2f}  sd {x.std():.2f}')
    for lo, hi in ((1, 10), (11, 25), (26, 50), (51, 100)):
        g = S[S['rank'].between(lo, hi)]; x = np.log(g.pick) - np.log(g['rank'])
        print(f'   rank {lo:3d}-{hi:3d}: n {len(g):3d}  sd {x.std():.2f}')


def part2():
    print('\n2. Elasticity of the projected value to the pick, held-out projections of 2015-21 (log value on log pick)')
    for pos in ('wr', 'rb', 'qb', 'te'):
        P = pd.DataFrame(json.load(open(f'{PM}/outputs/{pos}_players.json'))['rows'])
        P = P[P.draft_class.between(2015, 2021) & P.pick.notna()]
        tgt = {'qb': 'value_superflex', 'te': 'value_tep'}.get(pos, 'capcar_value3')
        Q = P[P[tgt] > 0]; y = np.log(Q[tgt]); lp = np.log(Q.pick)
        cross = np.polyfit(lp, y, 1)[0]
        line = f'   {pos.upper()}: n {len(Q):3d}  across players {cross:5.2f}'
        if 'proj_value3' in Q:
            Z = Q[Q.proj_value3 > 0]
            b = np.linalg.lstsq(np.column_stack([np.ones(len(Z)), np.log(Z.pick), np.log(Z.proj_value3)]), np.log(Z[tgt]), rcond=None)[0][1]
            line += f'  holding the production-only projection fixed {b:5.2f}  share {b / cross:.2f}'
        print(line)


def order(R, F, col):
    F = F.assign(lr=np.log(F['rank'].where(F.ranked, F.n_ranked + 20)))
    o = pd.Series(0.0, index=R.index)
    for pos, g in R.groupby('position'):
        f = F[F.pos == pos]; o[g.index] = pv.kern(np.log(f.pick), f.lr, np.log(g[col]), 0.35)
    return o


def curve(R, col, noise, sims=400, seed=3):
    rng = np.random.default_rng(seed); per = []
    for _, g in R.groupby('rookie_season'):
        g = g.sort_values([col, 'pick']); v = g[pv.YS].values @ D; base = np.arange(1, len(g) + 1); acc = np.zeros(N)
        for _ in range(sims if noise else 1):
            acc += v[np.argsort(base + (rng.normal(0, 1, len(g)) * (0.5 + 0.2 * base) if noise else 0))[:N]]
        per.append(acc / (sims if noise else 1))
    return np.mean(per, 0)


def part3(Rs, FR, M, E):
    print('\n3. Past classes\' real title odds by spot (five seasons, discounted), drafts ordered by the real NFL picks or by the '
          'final pre-draft board')
    mm = {(int(y), k): r for y, k, r in zip(M.draft, M.k, M['rank'])}
    by_pick = {(int(y), int(o)): r for y, o, r in zip(E.draft_year, E.overall, E.ovr_rk) if pd.notna(o)}
    by_name = {(int(y), k): r for y, k, r in zip(E.draft_year, E.k, E.ovr_rk)}
    cut = E.groupby('draft_year').ovr_rk.max()
    for key in ('sf', '1qb'):
        R = Rs[key].copy(); R['k'] = R.display_name.map(norm)
        esp = []
        for y, p, k in zip(R.rookie_season.astype(int), R.draft_pick, R.k):
            r = by_pick.get((y, int(p))) if pd.notna(p) else None
            esp.append(r if r is not None else by_name.get((y, k), 1.25 * cut.get(y, 300)))
        R['espn'] = np.minimum(np.array(esp, float), pv.UDFA)
        m = np.array([mm.get((y, k), np.nan) for y, k in zip(R.rookie_season.astype(int), R.k)])
        R['mdd'] = np.where(np.isnan(m), np.maximum(101, R.espn), m)
        F = FR[FR.league == key]
        R['o_pick'] = order(R, F, 'pick'); R['o_espn'] = order(R, F, 'espn'); R['o_mdd'] = order(R, F, 'mdd')
        print(f'   {key}{HEAD}')
        for lab, sub, col in (('real picks, 2013-21', R, 'o_pick'), ('ESPN board, 2013-21', R, 'o_espn'),
                              ('real picks, 2016-21', R[R.rookie_season >= 2016], 'o_pick'), ('MDD board, 2016-21', R[R.rookie_season >= 2016], 'o_mdd')):
            for nz in (False, True):
                print(f'   {lab:20s} {"spread" if nz else "      "} {fmt(tiers(curve(sub, col, nz)))}')
        for a, b, lab in (('o_pick', 'o_espn', 'ESPN 2013-21'), ('o_pick', 'o_mdd', 'MDD 2016-21')):
            sub = R if lab.startswith('ESPN') else R[R.rookie_season >= 2016]
            print(f'   real picks / {lab}, with spread {fmt(tiers(curve(sub, a, True)) / tiers(curve(sub, b, True)), 2)}')


def spread_curve(R, cols, sims=1000, seed=3):
    rng = np.random.default_rng(seed); per = []
    for _, g in R.groupby('rookie_season'):
        g = g.sort_values('spot'); v = g[cols].values; base = np.arange(1, len(g) + 1); acc = np.zeros((N, len(cols)))
        for _ in range(sims):
            acc += v[np.argsort(base + rng.normal(0, 1, len(g)) * (0.5 + 0.2 * base))[:N]]
        per.append(acc / sims)
    return np.mean(per, 0)


def part4(Rs, cur):
    print('\n4. The prospect model with real picks: held-out projections of 2015-21 against what the same players did (title '
          'odds, five seasons discounted), both in the rebuilt post-draft order with managers\' spread (players without a '
          'projection count 0)')
    rows = []
    for pos in ('wr', 'rb', 'te', 'qb'):
        P = pd.DataFrame(json.load(open(f'{PM}/outputs/{pos}_players.json'))['rows']); P = P[P.draft_class.between(2015, 2021)].copy()
        P['p_sf'] = 100 * (P['title_tep_superflex'] if pos == 'te' else P['title_superflex']); P['p_1qb'] = 100 * P['title_1qb']
        P['k'] = P.player.map(norm); rows.append(P[['k', 'draft_class', 'p_sf', 'p_1qb']])
    HP = pd.concat(rows).drop_duplicates(['k', 'draft_class']).set_index(['k', 'draft_class'])
    for key in ('sf', '1qb'):
        R = Rs[key][Rs[key].rookie_season >= 2015].copy(); R['k'] = R.display_name.map(norm)
        R['v5'] = R[pv.YS].values @ D
        R['proj'] = [HP[f'p_{key}'].get((k, c), np.nan) for k, c in zip(R.k, R.rookie_season)]
        miss = int(R[R.spot <= N].proj.isna().sum()); R['proj'] = R.proj.fillna(0.0)
        A = spread_curve(R, ['v5', 'proj'])
        s = np.arange(1, N + 1); sm = lambda v: np.minimum.accumulate(np.maximum(0.0, pv.loclin(s, v, s, 2.5)))
        h, p = sm(A[:, 0]), sm(A[:, 1])
        print(f'   {key}{HEAD}   ({miss} of the top-48 places have no projection)')
        print(f'   real title odds       {fmt(tiers(h))}')
        print(f'   projected             {fmt(tiers(p))}')
        print(f'   projected / real      {fmt(tiers(p) / tiers(h), 2)}')
        print(f'   page 2028, 2013-21    {fmt(tiers(np.array(cur[key]["spots_2028"])[:N] @ D))}')
        print(f'   page 2028, no spread  {fmt(tiers(np.array(cur[key]["spots_2028_nospread"])[:N] @ D))}')


def part5(new, FR):
    print('\n5. The 2027 class by KTC tier (five seasons of a career, discounted)')
    M27 = pd.read_csv(f'{pv.DATA}/prospect_model_2027.csv')
    H = []
    for pos in ('wr', 'rb', 'te', 'qb'):
        P = pd.DataFrame(json.load(open(f'{PM}/outputs/{pos}_players.json'))['rows']); P = P[P.draft_class.between(2015, 2021)].copy()
        P['p_sf'] = 100 * (P['title_tep_superflex'] if pos == 'te' else P['title_superflex']); P['p_1qb'] = 100 * P['title_1qb']
        H.append(P[['draft_class', 'p_sf', 'p_1qb']])
    H = pd.concat(H)
    for key in ('sf', '1qb'):
        print(f'   {key}{HEAD}')
        print(f'   today\'s order         {fmt(tiers(np.array(new[key]["spots_2027_now"])[:N] @ D))}')
        print(f'   after the NFL draft   {fmt(tiers(np.array(new[key]["spots_2027"])[:N] @ D))}')
        print(f'   after / today         {fmt(tiers(np.array(new[key]["spots_2027"])[:N] @ D) / tiers(np.array(new[key]["spots_2027_now"])[:N] @ D), 2)}')
        print(f'   past classes          {fmt(tiers(np.array(new[key]["spots_2028"])[:N] @ D))}')
        v = 100 * (np.where(M27.pos == 'TE', M27.title_tep_sf, M27.title_sf) if key == 'sf' else M27.title_1qb)
        v = np.sort(v[~np.isnan(v)])[::-1]
        h = np.mean([np.sort(g[f'p_{key}'].dropna().values)[::-1][:N] for _, g in H.groupby('draft_class')], 0)
        print('   in the model\'s own order, 2027 / held-out 2015-21: ' + ', '.join(
            f'ranks {a + 1}-{b} {v[a:b].mean() / h[a:b].mean():.2f}' for a, b in ((0, 1), (1, 4), (4, 12), (12, 24), (24, 48))))


def main():
    latest = sys.argv[1]
    M, E = boards()
    part1(M); part2()
    d = weekly('/tmp/nfl/raw', 2012, 2026); d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])]
    P = pd.read_parquet('/tmp/nfl/raw/players.parquet').drop_duplicates('gsis_id')
    DP = pd.read_csv(f'{PM}/data/nfl/draft_picks.csv', low_memory=False).dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id').position
    P['position'] = P.gsis_id.map(DP).fillna(P.position).replace({'FB': 'RB'})
    FR = pd.read_csv('/home/claude/maxpf/fit/ktc/rookie_ranks_2021-2025.csv')
    Rs = {k: pv.rebuilt_drafts(d, P, pv.LEAGUES[k], FR[FR.league == k], k) for k in ('sf', '1qb')}
    part3(Rs, FR, M, E)
    # the page's values as pick_values.py now builds them
    L = json.load(open(latest))['leagues'][0]
    new = {}
    for k in ('sf', '1qb'):
        Vh, _ = pv.history_spots(Rs[k], N)
        raw = Rs[k][Rs[k].spot <= N].groupby('spot')[pv.YS].mean().reindex(range(1, N + 1)).fillna(0.0)
        s_ = np.arange(1, N + 1)
        V0 = np.column_stack([np.minimum.accumulate(np.maximum(0.0, pv.loclin(s_, raw[c].values, s_, 2.5))) for c in pv.YS])
        Vm, _, _, Vnow = pv.model_spots(Rs[k], k, pv.LEAGUES[k], N, FR[FR.league == k])
        new[k] = {'spots_2027': Vm, 'spots_2027_now': Vnow, 'spots_2028': Vh, 'spots_2028_nospread': V0}
    part4(Rs, new)
    part5(new, FR)


if __name__ == '__main__':
    main()
