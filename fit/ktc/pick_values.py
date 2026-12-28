"""Draft picks in value points for the trade-check page (roster_titles.py).

Count five seasons per pick. Annual rows start in 2027, with leading zeros until entry.
The lineup stops in 2031. Prices include 2032 for 2028 and 2032–33 for 2029.

Every season is in the value points the replays measured, like the players on the page: points above the league's
measured levels at the straight-line rate, scaled by position to what the replays measured for drafted rookies'
seasons (--curve: the replays' big-season curve instead, curve.py; tested and not adopted, see dynasty_title.py).

2027 picks: the prospect model's value points for the 2027 class over five NFL seasons, each after the first counting 8%
less as here (data/prospect_model_2027.csv, from annual PAR calibrated on the same replays; its target since Dec 7, 2026,
three seasons before, when seasons 4 and 5 were added from past rookies), taken in the consensus rookie order
(data/rookies_2027.csv, the order the MaxPF 2027 projection uses). Each spot's value averages 4,000 simulated drafts in
which the order moves around the consensus by a spread that grows down the board (0.5 + 0.2 x average rank).

Since Dec 12, 2026 (Colin: yes to a 2027-vs-2028 comparison that corrects for the 2027 order being set before the NFL
draft) the page's 2027 values are the draft as it will go after April's NFL draft rather than in today's order: in each
simulated draft every prospect's NFL pick is drawn around his big-board rank (the rank the prospect model projects him
at; log pick - log rank ~ N(0.04, sd by position), as on NFL Mock Draft Database's boards of 2016-26: QB 0.78, RB 0.40,
WR 0.42, TE 0.35); his value points move with the pick (two thirds of the difference the model's held-out projections of
2015-21 show between players of his position drafted there and at his rank, the share that follows one player; scaled so
his average over the draws stays his value now); and he keeps his place in today's consensus, moved by what the pick does
to a player's place in post-draft rookie drafts (the kernel the 2028 picks use, at the drawn pick against his rank), with
the same managers' spread. Checks in pick_draft_test.py / .txt. Today's order is kept as spots_2027_now. Each modeled prospect has five annual forecasts. Historical position shares cover
missing players and older boards that provided only a discounted total.

2028 and 2029 picks (generic classes): past rookie drafts, rebuilt from the NFL classes of 2013-2021 (five seasons of
results each). Each class's QBs, RBs, WRs and TEs (at the position they were drafted at) go in the order real rookie
drafts put players of their position and NFL draft slot: a kernel in log pick, by position, fitted to FantasyPros'
post-draft consensus rookie rankings of 2021-2025 (rookie_ranks.py; 1QB rookie rankings for Die Nasty, rookies within
the superflex dynasty rankings for Super Dynasty). Since Dec 12, 2026 each class's draft is simulated with the same
managers' spread around that order as the 2027 picks (it had been taken as it stood, which ran the late rounds low against
the 2027 picks: with the same spread, the prospect model's held-out projections of 2015-21 match those classes' value points
by tier within about 10%, pick_draft_test.py). Values by spot are averaged over the nine classes and smoothed over
neighbouring spots (locally linear, so the first spots aren't pulled toward the middle).

The first two drafts follow MaxPF's slot odds. In the third each original team
has equal odds at every slot (both leagues draft in the same order every
round). Every round the league drafts is valued, as many as Sleeper's settings say (latest.json's draft_rounds: 5 in both
leagues; a fixed 4 before Dec 12, 2026); the season shares and measured ratios above still come from the first four rounds.

usage: python3 pick_values.py <latest.json> <rookie_ranks.csv> <out.json> [examples.txt]
"""
import json
import os
import sys

import numpy as np
import pandas as pd

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'fit/ktc'), str(ROOT / 'fit'), str(ROOT)]
from maxpf.league import FUTURE_DRAFTS
from tools import rookie_sync
from history import weekly
import curve
import one_method
import recal
from prospect_years import annual_prices

DATA = str(ROOT / 'data')
LEAGUES = {'sf': dict(LV=one_method.LV["100"], K=0.07638186891264558, TE_BONUS=0.50, rank='sf'),
           '1qb': dict(LV=one_method.LV["50"], K=0.0865153275713025, TE_BONUS=0.0, rank='1qb')}
CLASSES = list(range(2013, 2022))
H, TEAMS = 5, 12
CAL_N = 4 * TEAMS                # past rookies' season shares and measured ratios come from the first four rounds' spots
UDFA = 300.0                     # undrafted: valued like the latest picks, as MaxPF does
CURVE = '--curve' in sys.argv
YS = [f'y{h}' for h in range(1, H + 1)]
DISC = (1 + recal.DISCOUNT) ** -np.arange(H)
PROSPECT_ROOT = rookie_sync.source_dir()
PROSPECTS = PROSPECT_ROOT / 'outputs'
# a prospect's NFL pick around his big-board rank: log pick - log rank, NFL Mock Draft Database's boards of 2016-26 against
# the real picks of the QBs, RBs, WRs and TEs on them (pick_draft_test.py)
BOARD_SHIFT, BOARD_SD = 0.04, dict(QB=0.78, RB=0.40, WR=0.42, TE=0.35)
# how much of the spread in value between players drafted at different picks follows one player who moves: on the prospect
# model's 2015-21 held-out projections, the elasticity to the pick holding the production-only projection fixed is about
# two thirds of the elasticity across players (WR -1.13 v -1.68, RB -0.92 v -1.28, QB -0.66 v -1.03; pick_draft_test.py)
OWN_SHARE = 0.67
GRID = np.arange(1, int(UDFA) + 1)    # each season after a player's first counting 8% less: the page's discount and the prospect model's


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
    """Every QB, RB, WR and TE of the 2013-21 classes with his value points in each of his first five seasons and his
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
    # in the value points the replays measured, like the players: each position's measured over straight-line value points,
    # over the drafted rookies' seasons the replays cover (2015-2025)
    if not CURVE:
        m = one_method.replay_points(lgkey)
        top = R[R.spot <= CAL_N]
        num, den = {}, {}
        for _, x in top.iterrows():
            for h in range(1, H + 1):
                yr = int(x.rookie_season) + h - 1
                if 2015 <= yr <= 2025:
                    num[x.position] = num.get(x.position, 0.0) + m.get((x.gsis_id, yr), 0.0)
                    den[x.position] = den.get(x.position, 0.0) + x[f'y{h}']
        ratio = {p: num[p] / den[p] for p in num}
        print(f'  past rookies, measured over straight-line value points: ' + ', '.join(f'{p} {r:.2f}' for p, r in sorted(ratio.items())))
        for c in YS:
            R[c] = R[c] * R.position.map(ratio).values
        # For later draft classes and unpriced prospects, scale each historical
        # player before averaging slots. The exported board already has its factor.
        entry = pd.to_datetime(R.rookie_season.astype(int).astype(str) + '-09-01')
        age = ((entry - pd.to_datetime(R.birth_date)).dt.days / 365.25).fillna(23)
        # Historical fallback cash already includes its fitted positional rate.
        # Recover the year-five PAR without applying that conversion a second time.
        rate = lg['K'] * R.position.map(ratio)
        frame = pd.DataFrame(dict(player_id=R.gsis_id, pos=R.position, age=age,
                                  k=rate, beta=0., par=R[YS[-1]] / rate,
                                  live=R[YS].values @ DISC))
        factors, _ = one_method.extend_prices(lgkey, frame)
        R[YS] = R[YS].values * factors[:, None]
        R['y'] = R[YS].sum(axis=1)
    return R


def history_spots(R, N, sims=2000, seed=2):
    """(N, H) value points a season for each of the first N spots of a rookie draft, from the rebuilt past drafts, with the
    same managers' spread around each player's place as the 2027 picks (0.5 + 0.2 x place; since Dec 12, 2026, before
    which the rebuilt order was taken as it stood, which ran the late rounds low against the 2027 picks: pick_draft_test.py)."""
    rng = np.random.default_rng(seed)
    per = []
    for _, g in R.groupby('rookie_season'):
        v = g.sort_values('spot')[YS].values; base = np.arange(1, len(v) + 1); acc = np.zeros((N, H))
        for _ in range(sims):
            acc += v[np.argsort(base + rng.normal(0, 1, len(v)) * (0.5 + 0.2 * base))[:N]]
        per.append(acc / sims)
    raw = pd.DataFrame(np.mean(per, 0), index=range(1, N + 1), columns=YS)
    spots = np.arange(1, N + 1)
    V = np.column_stack([np.minimum.accumulate(np.maximum(0.0, loclin(spots, raw[c].values, spots, 2.5))) for c in YS])
    return V, raw


def value_by_pick(key):
    """(position -> (300,)) the prospect model's average held-out value points (five seasons discounted) at
    each NFL pick, 2015-21 classes: how a prospect's value moves with where he's drafted."""
    out = {}
    for pos in ('QB', 'RB', 'WR', 'TE'):
        P = pd.DataFrame(json.load(open(f'{PROSPECTS}/{pos.lower()}_players.json'))['rows'])
        P = P[P.draft_class.between(2015, 2021)]
        col = ('title_tep_superflex' if pos == 'TE' else 'title_superflex') if key == 'sf' else 'title_1qb'
        P = P.dropna(subset=[col])
        pick = P['pick'].fillna(UDFA).clip(upper=UDFA)
        out[pos] = np.maximum(1e-3, 100 * kern(np.log(pick), P[col], np.log(GRID), 0.30))
    return out


def order_by_pick(F):
    """(position -> (300,)) expected log rank in a post-draft rookie draft at each NFL pick (rebuilt_drafts' kernel)."""
    F = F.assign(lr=np.log(F['rank'].where(F.ranked, F.n_ranked + 20)))
    return {pos: kern(np.log(F[F.pos == pos].pick), F[F.pos == pos].lr, np.log(GRID), 0.35) for pos in ('QB', 'RB', 'WR', 'TE')}


def after_draft(x, T, avg, key, F, N, sims, rng):
    """(N, H) mean value points by spot and (N, players) how often each player goes there, in rookie drafts held after the NFL
    draft: picks drawn around the board rank and values moved with the pick; each player keeps his place in today's
    consensus (avg), moved by what his NFL pick does to a player's place in post-draft rookie drafts against his board
    rank (order_by_pick), plus managers' spread."""
    pos, n = x.pos.values, len(x)
    rank = np.log(x.proj_pick.fillna(UDFA).clip(1, UDFA).values)
    at_rank = np.clip(np.rint(np.exp(rank)), 1, UDFA).astype(int) - 1
    sd = np.array([BOARD_SD[p] for p in pos])
    picks = np.exp(rank[None, :] + BOARD_SHIFT + rng.normal(0, 1, (sims, n)) * sd[None, :])
    idx = np.where(picks > 262, int(UDFA), np.clip(np.rint(picks), 1, UDFA)).astype(int) - 1     # past the 7th round: undrafted
    fv, ob = value_by_pick(key), order_by_pick(F)
    scale = np.column_stack([fv[pos[j]][idx[:, j]] for j in range(n)]) ** OWN_SHARE
    scale /= scale.mean(0, keepdims=True)                   # each player's average over the draws stays his value now
    lr = np.log(avg)[None, :] + np.column_stack([ob[pos[j]][idx[:, j]] - ob[pos[j]][at_rank[j]] for j in range(n)])
    V = np.zeros((N, H)); who = np.zeros((N, n))
    for s in range(sims):
        o = np.lexsort((avg, lr[s])); spot = np.empty(n); spot[o] = np.arange(1, n + 1)
        order = np.argsort(spot + rng.normal(0, 1, n) * (0.5 + 0.2 * spot))[:N]
        V += T[order] * scale[s, order][:, None]; who[np.arange(N), order] += 1
    return V / sims, who / sims


def model_spots(R, key, lg, N, F, sims=4000, seed=1):
    """(N, H) value points a season for each spot of the 2027 rookie draft, from the prospect model, as the draft will go after
    the NFL draft (after_draft) and in today's consensus order; also who goes at each spot most often after the draft."""
    rk = pd.read_csv(f'{DATA}/rookies_2027.csv')
    m = pd.read_csv(f'{DATA}/prospect_model_2027.csv')
    # Both the simulation manager and the trade inputs use the same five-season price.
    price = 100 * (m.title_tep_sf if key == 'sf' else m.title_1qb)
    yearly = annual_prices(m, key, price)
    x = rk.merge(m[['player', 'pos']].assign(v5=price), on=['player', 'pos'], how='left', validate='1:1')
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
    T = np.array([x.v5.values * share.loc[x.pos, c].values for c in YS]).T          # (players, H), annual value points
    if yearly is not None:
        # Match by player and position even when consensus has a different order and extra prospects.
        aligned = pd.DataFrame(yearly, index=pd.MultiIndex.from_frame(m[['player', 'pos']]))
        T[~miss] = aligned.loc[pd.MultiIndex.from_frame(x.loc[~miss, ['player', 'pos']])].to_numpy()
    np.testing.assert_allclose(T @ DISC, x.v5.values, rtol=0, atol=.000051)
    avg = x[f'avg_{lg["rank"]}'].values
    sd = 0.5 + 0.2 * avg            # how far a player's draft spot strays from his average rank: more further down the board
    rng = np.random.default_rng(seed)
    Vnow = np.zeros((N, H))
    for _ in range(sims):
        Vnow += T[np.argsort(avg + rng.normal(0, 1, len(x)) * sd)[:N]]
    Vnow /= sims
    V, who = after_draft(x, T, avg, key, F, N, sims, rng)
    mono = lambda A: np.column_stack([np.minimum.accumulate(A[:, h]) for h in range(H)])
    names = [[(x.player[j], x.pos[j], round(float(who[s, j]), 2), round(float(T[j] @ DISC), 1), bool(x.fallback[j]))
              for j in np.argsort(-who[s])[:3] if who[s, j] > 0.04] for s in range(N)]
    return mono(V), names, share, mono(Vnow)


def pick_rows(L, V27, V28):
    """Price every right once. A draft without an order forecast uses the round mean."""
    first = L['season'] + 1
    rounds = len(V28) // TEAMS
    expected = {(s, r, o) for s in range(first, first + FUTURE_DRAFTS)
                for r in range(1, rounds + 1) for o in range(TEAMS)}
    rights = L['pick_owners']
    if (len(rights) != len(expected) or {(p['season'], p['round'], p['from']) for p in rights} != expected
            or any(p['owner'] not in range(TEAMS) for p in rights)):
        raise ValueError('Refresh MaxPF first. Need one valid owner per slot for all three drafts.')
    probs = {first: np.array(L['now']['probs']), first + 1: np.array(L['next']['probs'])}
    out = []
    for po in L['pick_owners']:
        s, r, o = po['season'], po['round'], po['from']
        pr = probs[s][o] / probs[s][o].sum() if s in probs else np.full(TEAMS, 1 / TEAMS)
        curve = V27 if s == first else V28
        spot = TEAMS * (r - 1) + np.arange(TEAMS)           # 0-based overall spot for each slot this round
        lag = s - first
        # Preserve legacy board rounding for priced slots. The third draft
        # averages all 12 entries. Keep the mean precise to the Desk cent.
        digits = 2 if s in probs else 6
        t = [0.0] * (H + lag)
        for h in range(H):
            t[h + lag] = float(pr @ curve[spot, h])
        cum = np.cumsum(pr)
        lo, hi = int(np.searchsorted(cum, 0.1)) + 1, int(np.searchsorted(cum, 0.9)) + 1
        out.append(dict(season=s, round=r, frm=o, owner=po['owner'], exp=round(float(pr @ np.arange(1, TEAMS + 1)), 2),
                        lo=lo, hi=hi, t=[round(x, digits) for x in t], t5=round(sum(t), 1)))
    return out


def history_inputs(frozen):
    """A between-week update uses the same completed seasons from the offline prospect checkout."""
    if frozen:
        weeks = pd.concat([pd.read_csv(PROSPECT_ROOT / f'data/nflw/stats_player_week_{y}.csv')
                           for y in range(2012, max(CLASSES) + H)], ignore_index=True)
        d = weeks[weeks.season_type == 'REG'].copy()
        d['pts'] = d.fantasy_points_ppr.fillna(0) - .5 * d.receptions.fillna(0)
        players = pd.read_csv(PROSPECT_ROOT / 'data/nfl/players.csv', low_memory=False)
    else:
        d = weekly(one_method.RAW, 2012, max(CLASSES) + H - 1, include_expected=False)
        players = pd.read_parquet(Path(one_method.RAW) / 'players.parquet')
    return d[(d.week <= 17) & d.position.isin(['QB', 'RB', 'WR', 'TE'])], players.drop_duplicates('gsis_id')


def weekly_output(out, recent):
    # refresh.sh sets PROSPECTS_FILE only after exporting the veteran blend inputs.
    # Keep ad hoc --curve runs and frozen replays read-only.
    target = Path(out).resolve()
    return bool(recent and target.name == 'pick_values.json'
                and Path(recent).resolve() == target.with_name('prospect_recent.csv')
                and Path(recent).is_file())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    latest, ranks, out = args[:3]
    regular = not CURVE and '--frozen' not in sys.argv and weekly_output(out, os.environ.get('PROSPECTS_FILE'))
    rookie_sync.sync(PROSPECT_ROOT, data=Path(DATA), write=regular)
    ex = open(args[3], 'w') if len(args) > 3 else None
    FR = pd.read_csv(ranks)
    D = json.load(open(latest))
    d, P = history_inputs('--frozen' in sys.argv)
    # the position each player was drafted at (players lists today's: Cordarrelle Patterson is an RB there)
    DP = pd.read_csv(PROSPECT_ROOT / 'data/nfl/draft_picks.csv', low_memory=False)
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
        # Match the generic curve stored and used for the published 2028
        # rights. Slot odds should reproduce the same price on a re-read.
        Vh = Vh.round(3)
        Vm, who, share, Vnow = model_spots(R, key, lg, N, FR[FR.league == key])
        print(f"{L['name']}: seasons 1-5 against the five together (discounted), past rookies by position:",
              {p: [round(v, 2) for v in share.loc[p].values] for p in share.index})
        print('  discounted five-season value points by spot      past classes | 2027 class by the prospect model, after the NFL draft | in today\'s order')
        for r in range(rounds):
            sl = slice(r * TEAMS, (r + 1) * TEAMS)
            print(f'  round {r + 1}', ' '.join(f'{v:4.1f}' for v in Vh[sl] @ DISC), '|', ' '.join(f'{v:4.1f}' for v in Vm[sl] @ DISC),
                  '|', ' '.join(f'{v:4.1f}' for v in Vnow[sl] @ DISC))
        if ex:
            ex.write(f"== {L['name']}: who goes at each 2027 spot most often after the NFL draft (share of simulated drafts, five-season value points)\n")
            for s in range(TEAMS * 2):
                ex.write(f"  {s // TEAMS + 1}.{s % TEAMS + 1:02d} {Vm[s] @ DISC:5.1f}: " + '; '.join(
                    f"{n} {p} {int(100 * w)}% {v}{' (no model value)' if fb else ''}" for n, p, w, v, fb in who[s]) + '\n')
            ex.write(f"== {L['name']}: past rookies by spot of the rebuilt drafts (five-season value points)\n")
            for s in range(N):
                t = R[R.spot == s + 1].copy()
                t['y'] = t[YS].values @ DISC
                t = t.sort_values('y', ascending=False)
                ex.write(f"  {s // TEAMS + 1}.{s % TEAMS + 1:02d} raw {raw.iloc[s] @ DISC:5.1f} smoothed {Vh[s] @ DISC:5.1f}: " + '; '.join(
                    f"{n} {int(c)} {p} {y:.1f}" for n, c, p, y in zip(t.display_name, t.rookie_season, t.position, t.y)) + '\n')
        first = L['season'] + 1
        res[key] = {
            f'spots_{first}': [[round(float(v), 3) for v in row] for row in Vm],
            f'spots_{first}_now': [[round(float(v), 3) for v in row] for row in Vnow],
            **{f'spots_{first + lag}': Vh.tolist() for lag in range(1, FUTURE_DRAFTS)},
            'picks': pick_rows(L, Vm, Vh),
        }
        res[key]['rookie_curve'] = rookie_sync.curve_id(DATA, key, res[key])
    json.dump(res, open(out, 'w'), separators=(',', ':'), allow_nan=False)
    print('wrote', out)


if __name__ == '__main__':
    main()
