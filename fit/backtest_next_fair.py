"""Whole-engine check of the trade check's ideas for next season (Dec 1, 2026): the same simulated leagues projected one
season ahead by two versions of the player inputs, both held out (fit/next_fair.py: neither saw the season projected nor the
player's own seasons), so the comparison is paired and fair.

  current  MaxPF's preseason level (refitted held out) and its availability: chance of no games by position, tier and age,
           the weekly chain by position and tier
  new      the level half MaxPF's, half a boosted model (next_fair.py's `mix`), the chance of no games from the player's own
           availability, and the weekly chain's miss rate scaled so his expected games match the games model (`g_mix`)
  final    what the app now uses (fit/fit_next.py): the level with touchdowns at usage, half and half with the boosted model
           (`mix_td`); the chance of no games from his own availability, draft slot and NFL years mixed with a boosted
           classifier (next_fair_avail.py's `p0_mix`), and games to match (`g_mix2`). Needs <stage2_full.parquet> with
           avail_full.parquet's columns merged in.

Each season Y (2016-2024) gets several leagues drafted as compare_models.py does (managers disagree a little), Y played
with real points, the Y+1 rookies added in draft order (three rounds), rosters frozen, then Y+1 projected from the end of Y
and scored against what those rosters really did (as backtest_next.py).

usage: python3 -I fit/backtest_next_fair.py <nflverse_dir> <stage2_full.parquet> [leagues_per_season] [n_sims]
       (BNF_VERS=final,current,... picks the versions; each run writes fit/backtest_next_fair.csv)
"""
import os, sys, types
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir)); sys.path.insert(0, HERE)
_argv = sys.argv
PRED = pd.read_parquet(_argv[2]).set_index(['player_id', 'season'])
REPS = int(_argv[3]) if len(_argv) > 3 else 4
N_SIMS = int(_argv[4]) if len(_argv) > 4 else 1000
sys.argv = [_argv[0], _argv[1], '1']
src = open(os.path.join(HERE, 'backtest_league.py')).read()
exec(compile(src[:src.index('rows, slot_rows = [], []')], 'backtest_league', 'exec'))
sys.argv = _argv
N_SIMS = int(_argv[4]) if len(_argv) > 4 else 1000      # (the setup above set its own)
REPS = int(_argv[3]) if len(_argv) > 3 else 4
from maxpf import model, nextseason as ns, sim
from maxpf.sim import Player, Team

# the weekly chain with a per-player miss rate (H: pid -> h for the version being projected), else the tier's
_orig = sim._availability
H = {}
def _availability(players, season, rng, n):
    saved = model.availability
    hs = {id(p): H.get(p.pid) for p in players}
    if not any(v is not None for v in hs.values()):
        return _orig(players, season, rng, n)
    nw, npl = len(season.weeks), len(players)
    act = np.zeros((n, nw, npl), bool)
    run = np.tile(np.array([p.run0 for p in players]), (n, 1))
    first = np.ones((n, npl), bool)
    h = np.array([hs[id(p)] if hs[id(p)] is not None else saved(p.pos, p.tier)['miss_after_play'] for p in players])
    stay = np.array([saved(p.pos, p.tier)['stay_out'] for p in players])
    pf = np.array([p.p_first for p in players])
    lost = rng.random((n, npl)) < np.array([p.p_lost for p in players])[None, :]
    for t, w in enumerate(season.weeks):
        game = np.array([bool(p.nfl_team) and w not in season.byes.get(p.nfl_team, ()) for p in players])
        if not game.any():
            continue
        p_miss_next = np.where(run == 0, h[None, :], stay[np.arange(npl)[None, :], np.clip(run - 1, 0, 4)])
        p_play = np.where(first, pf[None, :], 1 - p_miss_next)
        plays = (rng.random((n, npl)) < p_play) & game[None, :] & ~lost
        act[:, t, :] = plays
        run = np.where(game[None, :], np.where(plays, 0, run + 1), run)
        first = first & ~game[None, :]
    return act
sim._availability = _availability


def season_share(pos, tier, h, weeks=17):
    """Expected share of a season's games played under the weekly chain (starting healthy, as next season's projection does)
    with miss rate h after a game played: exact, by the distribution of the run of missed games."""
    st = np.array(model.availability(pos, tier)['stay_out'])
    pf = model.first_game(None, pos, tier)[0]
    dist = np.zeros(6); dist[0] = 1.0                     # run 0 (played last) ... 5+ missed
    games = 0.0
    for w in range(weeks):
        if w == 0:
            p_play = np.r_[pf, np.zeros(5)]
        else:
            p_play = np.r_[1 - h, 1 - st]                 # from run 0: miss with h; from run r: stay out with st[r-1]
        played = (dist * p_play).sum()
        games += played
        new = np.zeros(6); new[0] = played
        miss = dist * (1 - p_play)
        new[1] += miss[0]
        for r in range(1, 6):
            new[min(r + 1, 5)] += miss[r]
        dist = new
    return games / weeks


_cache = {}
def h_for(pos, tier, share):
    """The miss rate whose season share matches the target (bisection; clipped to what the chain can reach)."""
    key = (pos, tier, round(share, 3))
    if key not in _cache:
        lo, hi = 0.0005, 0.9
        if season_share(pos, tier, lo) <= share:
            _cache[key] = lo
        elif season_share(pos, tier, hi) >= share:
            _cache[key] = hi
        else:
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if season_share(pos, tier, mid) > share else (lo, mid)
            _cache[key] = (lo + hi) / 2
    return _cache[key]


allr = meta[(meta.position.isin(POS))].copy()
allr['draft_pick'] = pd.read_parquet(f'{DATA}/players.parquet').drop_duplicates('gsis_id').set_index('gsis_id').draft_pick
ROOKIE_ROUNDS = 3
rows = []
rng = np.random.default_rng(11)
cover = {'level': 0, 'all': 0}
YEARS = [int(y) for y in os.environ.get('BNF_YEARS', '').split(',') if y] or list(range(2016, 2025))
VERS = os.environ.get('BNF_VERS', 'current,new').split(',')     # also: level (new level, current availability), avail (the reverse),
# dur (current level, availability from the player's own history alone), new_dur (new level with that).
# Oracle versions (Dec 13, 2026), `final` with parts of next season's truth put in, to split its miss:
#   o_level   each veteran's level = his real points a game played next season (weeks 1-17), level uncertainty kept
#   o_level0  the same with no level uncertainty
#   o_games   each veteran's chance of no games and expected games = what he really played (share of his team's games)
#   o_both0   o_level0 and o_games;  o_all0  that for the rookies too (what's left is the adding-up)
#   o_qb0 / o_rest0 / o_top0   o_both0 for QBs only / everyone else / each position's top 24 by projection (level x games)
# Players with no games next season keep the model's level (they score nothing either way under o_games).
# (fit/next_pergame_check.txt, Dec 13: final -43, o_both0 -6, o_all0 -2; the -43 is mostly 2018.)
ORACLE = {'o_level': (True, False, False, True), 'o_level0': (True, False, False, False), 'o_games': (False, True, False, True),
          'o_both0': (True, True, False, False), 'o_all0': (True, True, True, False),
          'o_qb0': (True, True, False, False), 'o_rest0': (True, True, False, False), 'o_top0': (True, True, False, False)}
ORACLE_WHO = {'o_qb0': lambda pos, top: pos == 'QB', 'o_rest0': lambda pos, top: pos != 'QB', 'o_top0': lambda pos, top: top}
_pr = PRED[PRED.roster].assign(sp=lambda x: x.mix_td * x.g_mix2) if 'g_mix2' in PRED else None
TOP24 = set(_pr[_pr.groupby(['season', 'position']).sp.rank(ascending=False) <= 24].index) if _pr is not None else set()
_wk = d[(d.week <= 17)]
REAL = {k: (float(g.pts.sum()) / len(g), len(g)) for k, g in _wk.groupby(['player_id', 'season'])}   # (ppg, games), weeks 1-17
TEAM_G = {k: len([w for w in v if w <= 17]) for k, v in tg.items()}


def oracle_avail(pos, tier, pid, team, S):
    """(chance of no games, miss rate h) giving the games he really played next season in weeks 1-17, in expectation."""
    g = REAL.get((pid, S), (0.0, 0))[1]
    tgm = TEAM_G.get((S, team), 16) or 16
    if g == 0:
        return 1.0, None
    share = min(g / tgm, 1.0)
    if share < 0.2:                         # the chain can't go below a fifth of the games: the rest as no games at all
        return 1 - share / 0.5, float(h_for(pos, tier, 0.5))
    return 0.0, float(h_for(pos, tier, share))
for Y in YEARS:
    P0 = build_pool(Y)
    for rep in range(REPS):
        Pn = P0.copy()
        Pn['value'] = Pn.value * np.exp(rng.normal(0, 0.25, len(Pn)))          # managers disagree (compare_models.py)
        Pn = Pn.sort_values(['value', 'pid'], ascending=[False, True]).reset_index(drop=True)
        R = draft(Pn).reset_index(drop=True)
        dY, dN = d[d.season == Y], d[d.season == Y + 1]
        pts = {(a, s_, w): c for a, s_, w, c in zip(d.player_id, d.season, d.week, d.pts) if s_ in (Y, Y + 1)}
        play = {(a, s_, w) for a, s_, w in zip(d.player_id, d.season, d.week) if s_ in (Y, Y + 1)}
        schedY = round_robin(NT, range(1, REG + 1), rng)
        MAXy, ACTy = team_lineups(R, {(p, w): v for (p, s_, w), v in pts.items() if s_ == Y}, {(p, w): True for (p, s_, w) in play if s_ == Y}, list(range(1, 18)))
        maxY, slotY, _, _ = actual_outcome(MAXy, ACTy, schedY)
        rk = allr[(allr.rookie_season == Y + 1) & allr.draft_pick.notna()].sort_values('draft_pick').head(NT * ROOKIE_ROUNDS)
        order_teams = np.argsort(slotY)
        rook = []
        for k, (pid, x) in enumerate(rk.iterrows()):
            M = float(pm.get((Y, x.position), np.nan))
            lv, nog = ns.rookie_level(x.position, float(x.draft_pick), M)
            rook.append({'pid': pid, 'name': x.display_name, 'pos': x.position, 'owner': int(order_teams[k % NT]), 'pre': lv, 'nog': nog, 'M': M})
        RK = pd.DataFrame(rook)
        tY = dY.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
        tN = dN.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
        allN = pd.concat([R[['pid', 'name', 'pos', 'owner', 'pre']], RK[['pid', 'name', 'pos', 'owner', 'pre']]], ignore_index=True)
        allN['nfl'] = [tN.get(p, tY.get(p, '')) for p in allN.pid]
        MAXn, ACTn = team_lineups(allN, {(p, w): v for (p, s_, w), v in pts.items() if s_ == Y + 1},
                                  {(p, w): True for (p, s_, w) in play if s_ == Y + 1}, list(range(1, 18)))
        schedN = round_robin(NT, range(1, REG + 1), rng)
        maxN, slotN, _, _ = actual_outcome(MAXn, ACTn, schedN)
        res = {}
        for ver in VERS:
            H.clear()
            players = []
            for r in R.itertuples():
                hist = []
                for j in (0, 1, 2):
                    key = (r.pid, Y - j)
                    hist.append((float(S_IDX.loc[key].ppg), float(S_IDX.loc[key].g)) if key in S_IDX.index else (0.0, 0.0))
                m = meta.loc[r.pid]
                age = (pd.Timestamp(f'{Y + 1}-09-01') - m.birth_date).days / 365.25 if pd.notna(m.birth_date) else np.nan
                yexp = Y + 1 - m.rookie_season if pd.notna(m.rookie_season) else 3
                M = float(pm.get((Y, r.pos), np.nan))
                lv, sd = model.preseason_level(r.pos, hist, age, M, yexp)
                tier = model.tier_of(r.pos, lv, M)
                lost = model.next_season_out(r.pos, tier, age)
                h = None
                key = (r.pid, Y + 1)
                bv = 'final' if ver in ORACLE else ver
                if key in PRED.index:
                    q = PRED.loc[key]
                    cover['level'] += ver == VERS[-1]
                    lv = float(q.mix_td) if bv == 'final' else float(q.mix) if bv in ('new', 'level', 'new_dur') else float(q.inc)
                    tier = model.tier_of(r.pos, lv, M)
                    if bv in ('new', 'avail', 'dur', 'new_dur', 'final'):
                        g = q.g_mix2 if bv == 'final' else q.g_dur if bv in ('dur', 'new_dur') else q.g_mix   # dur: own availability alone
                        lost = float(np.clip(q.p0_mix if bv == 'final' else q.p0_dur, 0.0, 0.98))
                        share = float(np.clip(g / max((1 - lost) * q.tg_y, 1e-6), 0.2, 0.995))
                        h = float(h_for(r.pos, tier, share))
                    else:
                        lost = float(q.p0_inc)
                if ver in ORACLE and ORACLE_WHO.get(ver, lambda pos, top: True)(r.pos, key in TOP24):
                    o_lv, o_g, _, keep_sd = ORACLE[ver]      # the model's tier kept, so only the level or the games change
                    real = REAL.get(key)
                    if o_lv and real:
                        lv, sd = real[0], (sd if keep_sd else 0.0)
                    if o_g:
                        lost, h = oracle_avail(r.pos, tier, r.pid, tN.get(r.pid, tY.get(r.pid, '')), Y + 1)
                cover['all'] += ver == VERS[-1]
                p = Player(r.pid, r.name, r.pos, tY.get(r.pid, '') or 'FA', int(r.owner), float(lv), float(sd), tier,
                           model.first_game(None, r.pos, tier)[0], 0, float(lost))
                if h is not None:
                    H[r.pid] = h
                players.append(p)
            for r in RK.itertuples():
                tier = model.tier_of(r.pos, r.pre, r.M)
                lv, sd, nog = float(r.pre), float(model.params()['rookie'][r.pos]['rel_sd']), float(r.nog)
                if ver in ORACLE and ORACLE[ver][2]:
                    real = REAL.get((r.pid, Y + 1))
                    if real:
                        lv, sd = real[0], 0.0
                    nog, h = oracle_avail(r.pos, tier, r.pid, tN.get(r.pid, ''), Y + 1)
                    if h is not None:
                        H[r.pid] = h
                p = Player(r.pid, r.name, r.pos, 'ROOKIE', int(r.owner), lv, sd, tier, model.first_game(None, r.pos, tier)[0], 0, nog)
                players.append(p)
            Mp = {q: float(pm[(Y, q)]) for q in model.CORE}       # the pool averages the levels are on (the scatter tables read level / M)
            Lg = types.SimpleNamespace(teams=[Team(t, f'T{t}') for t in range(NT)], slots=SLOTS, reg_end=REG, playoff_teams=NP,
                                       sim=types.SimpleNamespace(playoff_rounds=PO), M=Mp, M_now=Mp)
            res[ver] = ns.simulate_next(Lg, players, N_SIMS, seed=1000 * Y + rep, learn_starters=False)
        if os.environ.get('BNF_DEBUG'):
            for v, rr in res.items():
                print(v, rr.maxpf.shape, int(np.isnan(rr.maxpf).sum()), np.round(rr.maxpf[:2, :4], 1), 'act', np.round(maxN[:4], 1))
        for t in range(NT):
            row = {'Y': Y, 'rep': rep, 'team': t, 'act': maxN[t], 'slot': slotN[t], 'top3': slotN[t] <= 3}
            for ver, rr in res.items():
                lo, hi = np.percentile(rr.maxpf[:, t], [10, 90])
                sp = rr.slot_probs()
                row.update({f'proj_{ver}': rr.maxpf[:, t].mean(), f'in80_{ver}': lo <= maxN[t] <= hi,
                            f'pslot_{ver}': sp[t, slotN[t] - 1], f'ptop3_{ver}': sp[t, :3].sum()})
            rows.append(row)
        print('done', Y, rep, flush=True)

B = pd.DataFrame(rows)
B.to_csv(os.path.join(HERE, 'backtest_next_fair.csv'), index=False)
print(f"players with held-out inputs: {cover['level']} of {cover['all']} veteran roster spots")
lg = B.groupby(['Y', 'rep'])
def per_league(col):
    return lg.apply(lambda x: x[col].rank().corr(x.act.rank()), include_groups=False)
out = {}
for ver in VERS:
    e = B[f'proj_{ver}'] - B.act
    out[ver] = {'bias': e.mean(), 'typical miss': np.sqrt((e ** 2).mean()), 'inside 80% range': B[f'in80_{ver}'].mean(),
                'rank corr in league': per_league(f'proj_{ver}').mean(),
                'slot log score': np.log(np.maximum(B[f'pslot_{ver}'], 1e-3)).mean(), 'top-3 Brier': ((B[f'ptop3_{ver}'] - B.top3) ** 2).mean()}
print(pd.DataFrame(out).round(4).to_string())
# paired differences by league (each version minus current), mean and two standard errors
for ver in [v for v in VERS if v != 'current' and 'current' in VERS]:      # (two separate runs: next_pergame_check.py leagues)
    dif = pd.DataFrame({
        'squared miss': lg.apply(lambda x: ((x[f'proj_{ver}'] - x.act) ** 2).mean() - ((x.proj_current - x.act) ** 2).mean(), include_groups=False),
        'rank corr': per_league(f'proj_{ver}') - per_league('proj_current'),
        'slot log score': lg.apply(lambda x: (np.log(np.maximum(x[f'pslot_{ver}'], 1e-3)) - np.log(np.maximum(x.pslot_current, 1e-3))).mean(), include_groups=False),
        'top-3 Brier': lg.apply(lambda x: ((x[f'ptop3_{ver}'] - x.top3) ** 2).mean() - ((x.ptop3_current - x.top3) ** 2).mean(), include_groups=False)})
    print(f'\npaired, {ver} minus current, per league: mean +- 2 se ({len(dif)} leagues)')
    for c in dif:
        print(f'  {c:15s} {dif[c].mean():+.4f} +- {2 * dif[c].std() / np.sqrt(len(dif)):.4f}')
