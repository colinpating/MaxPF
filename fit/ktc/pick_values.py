"""Draft picks in title odds over 2027-31, for the trade-check page (roster_titles.py adds them to each league).

A pick is worth the title odds its player adds over his first seasons inside 2027-31: five for a 2027 pick, four for a
2028 pick.

Every season is in the title odds the replays measured, like the players on the page: points above the league's
measured levels at the straight-line rate, scaled by position to what the replays measured for drafted rookies'
seasons (--curve: the replays' big-season curve instead, curve.py; tested and not adopted, see dynasty_title.py).

2027 picks: the prospect model's title odds for the 2027 class over five NFL seasons, each after the first counting 8%
less as here (data/prospect_model_2027.csv, from its own curve fitted to the same replays; its target since Dec 7, 2026,
three seasons before, when seasons 4 and 5 were added from past rookies), taken in the consensus rookie order
(data/rookies_2027.csv, the order the MaxPF 2027 projection uses). Each spot's value averages 4,000 simulated drafts in
which the order moves around the consensus by a spread that grows down the board (0.5 + 0.2 x average rank). The five
seasons are told apart by past rookies at the same position: what rookies taken in the first four rounds of a rookie
draft added in each of their first five seasons, against those five together, discounted the same way, so a pick's
seasons, discounted on the page, add back up to the model's number.

2028 picks (no class to project yet): past rookie drafts, rebuilt from the NFL classes of 2013-2021 (five seasons of
results each). Each class's QBs, RBs, WRs and TEs (at the position they were drafted at) go in the order real rookie
drafts put players of their position and NFL draft slot: a kernel in log pick, by position, fitted to FantasyPros'
post-draft consensus rookie rankings of 2021-2025 (rookie_ranks.py; 1QB rookie rankings for Die Nasty, rookies within
the superflex dynasty rankings for Super Dynasty). Values by spot are averaged over the nine classes and smoothed over
neighbouring spots (locally linear, so the first spots aren't pulled toward the middle).

Each pick's spot follows the MaxPF page's odds of each team's draft slot (both leagues draft in the same order every
round). Every round the league drafts is valued, as many as Sleeper's settings say (latest.json's draft_rounds: 5 in both
leagues; a fixed 4 before Dec 12, 2026); the season shares and measured ratios above still come from the first four rounds.

usage: python3 pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt]
"""
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '/home/claude/maxpf'); sys.path.insert(0, '/home/claude/maxpf/fit'); sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
from history import weekly
import curve
import recal

DATA = '/home/claude/maxpf/data'
LEAGUES = {'sf': dict(LV=dict(QB=15.47375, RB=9.5895, WR=10.164, TE=9.66075), K=0.0757, TE_BONUS=0.75, rank='sf'),
           '1qb': dict(LV=dict(QB=18.59025, RB=9.5895, WR=10.164, TE=8.42325), K=0.094, TE_BONUS=0.0, rank='1qb')}
CLASSES = list(range(2013, 2022))
H, TEAMS = 5, 12
CAL_N = 4 * TEAMS                # past rookies' season shares and measured ratios come from the first four rounds' spots
UDFA = 300.0                     # undrafted: valued like the latest picks, as MaxPF does
CURVE = '--curve' in sys.argv
YS = [f'y{h}' for h in range(1, H + 1)]
DISC = (1 + recal.DISCOUNT) ** -np.arange(H)    # each season after a player's first counting 8% less: the page's discount and the prospect model's


def kern(x, y, x0, bw):
    w = np.exp(-0.5 * ((np.asarray(x)[None, :] - np.asarray(x0)[:, None]) / bw) ** 2)
    return (w * np.asarray(y)[None, :]).sum(1) / w.sum(1)


def loclin(x, y, x0, bw):
    """Locally linear kernel smoother: no pull toward the middle at the ends."""
    x, y, out = np.asarray(x, float), np.asarray(y, float), []
    for a in np.asarray(x0, float):
        w = np.exp(-0.5 * ((x - a) / bw) ** 2)
        m, my = np.average(x, weights=w), np.average(y, weights=w)
        b = np.sum(w * (x - m) * (y - my)) / np.sum(w * (x - m) ** 2)
        out.append(my + b * (a - m))
    return np.array(out)


def rebuilt_drafts(d, P, lg, F, lgkey):
    """Every QB, RB, WR and TE of the 2013-21 classes with his title odds in each of his first five seasons and his
    spot in his class's rebuilt rookie draft (F: rookie_ranks.csv rows for this league)."""
    tep = np.where(P.set_index('gsis_id').position.reindex(d.player_id).values == 'TE', lg['TE_BONUS'], 0.0)
    pts = d.pts + tep * d.receptions.fillna(0).values
    S = d.assign(pl=pts).groupby(['player_id', 'season']).agg(g=('pts', 'size'), pts=('pl', 'sum'))
    R = P[P.rookie_season.isin(CLASSES) & P.position.isin(list(lg['LV']))].copy()
    R['pick'] = R.draft_pick.fillna(UDFA).clip(upper=UDFA)
    for h in range(1, H + 1):
        kk = list(zip(R.gsis_id, R.rookie_season.astype(int) + h - 1))
        g = np.array([S.g.get(k, 0) for k in kk], float)
        p = np.array([S.pts.get(k, 0.0) for k in kk])
        R[f'y{h}'] = (curve.title_odds(p, g, R.position.values, lgkey) if CURVE
                      else lg['K'] * np.maximum(0.0, p - R.position.map(lg['LV']).values * g))
    R['y'] = R[YS].sum(axis=1)
    # the order real rookie drafts give a position and NFL slot: expected log rank among the class, from FantasyPros
    F = F.assign(lr=np.log(F['rank'].where(F.ranked, F.n_ranked + 20)))
    R['order'] = 0.0
    for pos, g in R.groupby('position'):
        f = F[F.pos == pos]
        R.loc[g.index, 'order'] = kern(np.log(f.pick), f.lr, np.log(g.pick), 0.35)
    R = R.sort_values(['rookie_season', 'order', 'pick'])
    R['spot'] = R.groupby('rookie_season').cumcount() + 1
    # in the title odds the replays measured, like the players: each position's measured over straight-line title odds,
    # over the drafted rookies' seasons the replays cover (2015-2025)
    if not CURVE:
        m = pd.read_csv(f'/home/claude/maxpf/fit/ktc/replay_title_odds_{lgkey}.csv').set_index(['pid', 'season']).d_title * 100
        top = R[R.spot <= CAL_N]
        num, den = {}, {}
        for _, x in top.iterrows():
            for h in range(1, H + 1):
                yr = int(x.rookie_season) + h - 1
                if 2015 <= yr <= 2025:
                    num[x.position] = num.get(x.position, 0.0) + m.get((x.gsis_id, yr), 0.0)
                    den[x.position] = den.get(x.position, 0.0) + x[f'y{h}']
        ratio = {p: num[p] / den[p] for p in num}
        print(f'  past rookies, measured over straight-line title odds: ' + ', '.join(f'{p} {r:.2f}' for p, r in sorted(ratio.items())))
        for c in YS:
            R[c] = R[c] * R.position.map(ratio).values
        R['y'] = R[YS].sum(axis=1)
    return R


def history_spots(R, N):
    """(N, H) title odds a season for each of the first N spots of a rookie draft, from the rebuilt past drafts."""
    raw = R[R.spot <= N].groupby('spot')[YS].mean().reindex(range(1, N + 1)).fillna(0.0)
    spots = np.arange(1, N + 1)
    V = np.column_stack([np.minimum.accumulate(np.maximum(0.0, loclin(spots, raw[c].values, spots, 2.5))) for c in YS])
    return V, raw


def model_spots(R, key, lg, N, sims=4000, seed=1):
    """(N, H) title odds a season for each spot of the 2027 rookie draft, from the prospect model and the consensus order;
    also who goes at each spot most often."""
    rk = pd.read_csv(f'{DATA}/rookies_2027.csv')
    m = pd.read_csv(f'{DATA}/prospect_model_2027.csv')
    x = rk.merge(m[['player', 'pos', 'title_sf', 'title_1qb', 'title_tep_sf', 'title_tep_1qb']], on=['player', 'pos'], how='left')
    # the model's five-season title odds in this league (TE premium in Super Dynasty), percentage points: seasons 1-5, each
    # after the first counting 8% less, as the page discounts (since Dec 7, 2026; three seasons before)
    x['v5'] = 100 * (np.where(x.pos == 'TE', x.title_tep_sf, x.title_sf) if key == 'sf' else x.title_1qb)
    # no model projection: what past rookies at his position and projected NFL slot added over five seasons, discounted alike
    R5 = R.assign(y5=R[YS].values @ DISC)
    miss = x.v5.isna()
    for i in x.index[miss]:
        g = R5[R5.position == x.pos[i]]
        x.loc[i, 'v5'] = float(kern(np.log(g.pick), g.y5, [np.log(min(UDFA, x.proj_pick[i] if pd.notna(x.proj_pick[i]) else UDFA))], 0.35)[0])
    x['fallback'] = miss
    # each of seasons 1-5 against the five together, discounted, by position, from rookies taken in the first four rounds of
    # rebuilt drafts: a player's seasons (undiscounted, as the page wants them) add back up to his five-season number
    top = R[R.spot <= CAL_N]
    sh = top.groupby('position')[YS].sum()
    share = sh.div(sh[YS].values @ DISC, axis=0)
    T = np.array([x.v5.values * share.loc[x.pos, c].values for c in YS]).T          # (players, H), percentage points
    avg = x[f'avg_{lg["rank"]}'].values
    sd = 0.5 + 0.2 * avg            # how far a player's draft spot strays from his average rank: more further down the board
    rng = np.random.default_rng(seed)
    V = np.zeros((N, H)); who = np.zeros((N, len(x)))
    for _ in range(sims):
        order = np.argsort(avg + rng.normal(0, 1, len(x)) * sd)[:N]
        V += T[order]; who[np.arange(N), order] += 1
    V /= sims; who /= sims
    V = np.column_stack([np.minimum.accumulate(V[:, h]) for h in range(H)])
    names = [[(x.player[j], x.pos[j], round(float(who[s, j]), 2), round(float(T[j].sum()), 1), bool(x.fallback[j]))
              for j in np.argsort(-who[s])[:3] if who[s, j] > 0.04] for s in range(N)]
    return V, names, share


def pick_rows(L, V27, V28):
    """Every pick of the next two drafts with its owner, where it should land and its title odds by season."""
    yrs = list(range(L['season'] + 1, L['season'] + 1 + H))
    probs = {L['season'] + 1: np.array(L['now']['probs']), L['season'] + 2: np.array(L['next']['probs'])}
    V = {L['season'] + 1: V27, L['season'] + 2: V28}
    out = []
    for po in L['pick_owners']:
        s, r, o = po['season'], po['round'], po['from']
        pr = probs[s][o] / probs[s][o].sum()
        spot = TEAMS * (r - 1) + np.arange(TEAMS)           # 0-based overall spot for each slot this round
        lag = s - yrs[0]                                   # a 2028 pick's player starts a season into 2027-31
        t = [0.0] * H
        for h in range(H - lag):
            t[h + lag] = float(pr @ V[s][spot, h])
        cum = np.cumsum(pr)
        lo, hi = int(np.searchsorted(cum, 0.1)) + 1, int(np.searchsorted(cum, 0.9)) + 1
        out.append(dict(season=s, round=r, frm=o, owner=po['owner'], exp=round(float(pr @ np.arange(1, TEAMS + 1)), 2),
                        lo=lo, hi=hi, t=[round(x, 2) for x in t], t5=round(sum(t), 1)))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    latest, ranks, out = args[:3]
    ex = open(args[3], 'w') if len(args) > 3 else None
    FR = pd.read_csv(ranks)
    D = json.load(open(latest))
    d = weekly('/tmp/nfl/raw', 2012, 2026)
    d = d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])]
    P = pd.read_parquet('/tmp/nfl/raw/players.parquet').drop_duplicates('gsis_id')
    # the position each player was drafted at (players lists today's: Cordarrelle Patterson is an RB there)
    DP = pd.read_csv('/home/claude/nfl-prospect-model/data/nfl/draft_picks.csv', low_memory=False)
    DP = DP.dropna(subset=['gsis_id']).drop_duplicates('gsis_id').set_index('gsis_id').position
    P['position'] = P.gsis_id.map(DP).fillna(P.position).replace({'FB': 'RB'})
    res = {}
    for L in D['leagues']:
        key = 'sf' if 'superflex' in L['slots'] else '1qb'
        lg = LEAGUES[key]
        # every round the league drafts (5 in both since 2026), from Sleeper's settings as the MaxPF page read them
        rounds = int(L.get('draft_rounds') or max(po['round'] for po in L['pick_owners']))
        N = rounds * TEAMS
        R = rebuilt_drafts(d, P, lg, FR[FR.league == key], key)
        Vh, raw = history_spots(R, N)
        Vm, who, share = model_spots(R, key, lg, N)
        print(f"{L['name']}: seasons 1-5 against the five together (discounted), past rookies by position:",
              {p: [round(v, 2) for v in share.loc[p].values] for p in share.index})
        print('  five-season title odds by spot      past classes | 2027 class by the prospect model')
        for r in range(rounds):
            sl = slice(r * TEAMS, (r + 1) * TEAMS)
            print(f'  round {r + 1}', ' '.join(f'{v:4.1f}' for v in Vh[sl].sum(axis=1)), '|', ' '.join(f'{v:4.1f}' for v in Vm[sl].sum(axis=1)))
        if ex:
            ex.write(f"== {L['name']}: who goes at each 2027 spot most often (share of simulated drafts, five-season title odds)\n")
            for s in range(TEAMS * 2):
                ex.write(f"  {s // TEAMS + 1}.{s % TEAMS + 1:02d} {Vm[s].sum():5.1f}: " + '; '.join(
                    f"{n} {p} {int(100 * w)}% {v}{' (no model value)' if fb else ''}" for n, p, w, v, fb in who[s]) + '\n')
            ex.write(f"== {L['name']}: past rookies by spot of the rebuilt drafts (five-season title odds)\n")
            for s in range(N):
                t = R[R.spot == s + 1].sort_values('y', ascending=False)
                ex.write(f"  {s // TEAMS + 1}.{s % TEAMS + 1:02d} raw {raw.iloc[s].sum():5.1f} smoothed {Vh[s].sum():5.1f}: " + '; '.join(
                    f"{n} {int(c)} {p} {y:.1f}" for n, c, p, y in zip(t.display_name, t.rookie_season, t.position, t.y)) + '\n')
        res[key] = dict(spots_2027=[[round(float(v), 3) for v in row] for row in Vm],
                        spots_2028=[[round(float(v), 3) for v in row] for row in Vh],
                        picks=pick_rows(L, Vm, Vh))
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    print('wrote', out)


if __name__ == '__main__':
    main()
