"""One-season-ahead check: project next season's MaxPF and the draft after it from the end of a season, the way the
app's next-season tab does, and compare with what the same rosters actually scored.

For each season Y (2016-2023): draft a 12-team superflex league (as in backtest_league.py), play Y with real weekly
points, set the Y+1 rookie-draft order by the league rule (non-playoff teams by MaxPF, then playoff finish), and give
each team the real Y+1 NFL rookies (QB/RB/WR/TE) in NFL draft order, three linear rounds. Rosters stay fixed: no trades,
no pickups. Then:
  actual     Y+1 MaxPF (weeks 1-14) of those rosters from real weekly points; the Y+2 draft order from a random
             schedule and the real bracket
  projected  veterans' next-season levels (seasons Y, Y-1, Y-2; age), chance of no games, rookies by NFL pick, the
             whole Y+1 season simulated (random schedules and byes)
  baselines  persistence (next season's MaxPF = this season's) and "no aging": next-season level = this season's
             points per game, everyone plays, no rookies' value beyond their pick level

usage: python3 -I fit/backtest_next.py <nflverse_data_dir> [n_sims] [projection_params.json]

With projection_params.json, the projections use that parameter file (the leagues are still drafted with
maxpf/params.json), so two versions can be compared on the same leagues.
"""
import os, sys, types
import numpy as np
import pandas as pd

sys.argv = sys.argv[:1] + sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir)); sys.path.insert(0, HERE)
N_SIMS = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
_argv = sys.argv
sys.argv = [_argv[0], _argv[1], '1']                    # reuse backtest_league's setup (data, pool, draft, outcomes)
src = open(os.path.join(HERE, 'backtest_league.py')).read()
exec(compile(src[:src.index('rows, slot_rows = [], []')], 'backtest_league', 'exec'))
sys.argv = _argv
N_SIMS = int(sys.argv[2]) if len(sys.argv) > 2 else 2000     # (the setup above set its own)
from maxpf import model, nextseason as ns
from maxpf.sim import Player, Team
import json
DRAFT_PARAMS = model.params()
PROJ_PARAMS = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else DRAFT_PARAMS


def use(p):
    model.params = lambda p=p: p
    model.noise_table.cache_clear()
    model._scatter_at.cache_clear()

ROOKIE_ROUNDS = 3
allr = meta[(meta.position.isin(POS))].copy()
allr['draft_pick'] = pd.read_parquet(f'{DATA}/players.parquet').drop_duplicates('gsis_id').set_index('gsis_id').draft_pick
rows = []
rng = np.random.default_rng(11)
for Y in range(2016, 2024):
    use(DRAFT_PARAMS)
    P0 = build_pool(Y)
    R = draft(P0).reset_index(drop=True)
    dY, dN = d[d.season == Y], d[d.season == Y + 1]
    pts = {(a, s_, w): c for a, s_, w, c in zip(d.player_id, d.season, d.week, d.pts)}
    play = {(a, s_, w) for a, s_, w in zip(d.player_id, d.season, d.week)}
    # season Y: actual outcome -> next draft order
    tY = dY.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    R['nfl'] = [tY.get(p, '') for p in R.pid]
    schedY = round_robin(NT, range(1, REG + 1), rng)
    MAXy, ACTy = team_lineups(R, {(p, w): v for (p, s_, w), v in pts.items() if s_ == Y}, {(p, w): True for (p, s_, w) in play if s_ == Y}, list(range(1, 18)))
    maxY, slotY, _, _ = actual_outcome(MAXy, ACTy, schedY)
    # Y+1 rookies in NFL draft order, three linear rounds
    rk = allr[(allr.rookie_season == Y + 1) & allr.draft_pick.notna()].sort_values('draft_pick').head(NT * ROOKIE_ROUNDS)
    order_teams = np.argsort(slotY)                         # team picking 1st, 2nd, ...
    rook = []
    for k, (pid, x) in enumerate(rk.iterrows()):
        t = order_teams[k % NT]
        M = float(pm.get((Y, x.position), np.nan))
        lv, nog = ns.rookie_level(x.position, float(x.draft_pick), M)
        rook.append({'pid': pid, 'name': x.display_name, 'pos': x.position, 'owner': int(t), 'pre': lv, 'nog': nog, 'M': M,
                     'pick': float(x.draft_pick), 'k': k})
    RK = pd.DataFrame(rook)
    # actual Y+1
    tN = dN.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    vets = R[['pid', 'name', 'pos', 'owner', 'pre']].copy()
    allN = pd.concat([vets, RK[['pid', 'name', 'pos', 'owner', 'pre']]], ignore_index=True)
    allN['nfl'] = [tN.get(p, tY.get(p, '')) for p in allN.pid]
    MAXn, ACTn = team_lineups(allN, {(p, w): v for (p, s_, w), v in pts.items() if s_ == Y + 1},
                              {(p, w): True for (p, s_, w) in play if s_ == Y + 1}, list(range(1, 18)))
    schedN = round_robin(NT, range(1, REG + 1), rng)
    maxN, slotN, _, _ = actual_outcome(MAXn, ACTn, schedN)
    # projection from the end of season Y
    use(PROJ_PARAMS)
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
        players.append(Player(r.pid, r.name, r.pos, tY.get(r.pid, '') or 'FA', int(r.owner), float(lv), float(sd), tier,
                              model.first_game(None, r.pos, tier)[0], 0, model.next_season_out(r.pos, tier, age)))
    for r in RK.itertuples():
        tier = model.tier_of(r.pos, r.pre, r.M)
        players.append(Player(r.pid, r.name, r.pos, 'ROOKIE', int(r.owner), float(r.pre), float(model.params()['rookie'][r.pos]['rel_sd']),
                              tier, model.first_game(None, r.pos, tier)[0], 0, float(r.nog)))
    Mp = {q: float(pm[(Y, q)]) for q in model.CORE}             # the pool averages the levels are on (the scatter tables read level / M)
    L = types.SimpleNamespace(teams=[Team(t, f'T{t}') for t in range(NT)], slots=SLOTS, reg_end=REG, playoff_teams=NP,
                              sim=types.SimpleNamespace(playoff_rounds=PO), M=Mp, M_now=Mp)
    res = ns.simulate_next(L, players, N_SIMS, seed=Y, learn_starters=False)
    lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
    sp = res.slot_probs()
    # "no aging" baseline: this season's points per game as next season's level, everyone available
    naive = []
    for p_ in players:
        q = Player(**p_.__dict__)
        if p_.nfl_team != 'ROOKIE':
            key = (p_.pid, Y)
            q.level = float(S_IDX.loc[key].ppg) if key in S_IDX.index else 0.0
            q.p_lost = 0.0
        naive.append(q)
    res_nv = ns.simulate_next(L, naive, max(N_SIMS // 2, 500), seed=Y, learn_starters=False)
    for t in range(NT):
        rows.append({'Y': Y, 'team': t, 'act': maxN[t], 'proj': res.maxpf[:, t].mean(), 'lo': lo[t], 'hi': hi[t],
                     'naive': res_nv.maxpf[:, t].mean(), 'thisY': maxY[t], 'slot': slotN[t],
                     'p_slot': sp[t, slotN[t] - 1], 'p_top3': sp[t, :3].sum(), 'top3': slotN[t] <= 3})
    print('done', Y, flush=True)

B = pd.DataFrame(rows)
B.to_csv(os.path.join(HERE, 'backtest_next.csv'), index=False)
rk_ = lambda col: B.groupby('Y').apply(lambda x: x[col].rank().corr(x.act.rank()), include_groups=False).mean()
scale = B.groupby('Y').apply(lambda x: x.act.mean() / x.thisY.mean(), include_groups=False).mean()
out = pd.Series({
    'teams': len(B),
    'bias (projected - actual)': (B.proj - B.act).mean(),
    'typical miss': np.sqrt(((B.proj - B.act) ** 2).mean()),
    'actual inside 80% range': ((B.act >= B.lo) & (B.act <= B.hi)).mean(),
    'rank corr in league: model': rk_('proj'),
    'rank corr: this season\'s MaxPF': rk_('thisY'),
    'rank corr: no aging': rk_('naive'),
    'typical miss: this season\'s MaxPF, rescaled': np.sqrt(((B.thisY * scale - B.act) ** 2).mean()),
    'typical miss: no aging': np.sqrt(((B.naive - B.act) ** 2).mean()),
    'next draft: slot log score (blind -2.48)': np.log(np.maximum(B.p_slot, 1e-3)).mean(),
    'next draft: top-3 Brier (blind 0.19)': ((B.p_top3 - B.top3) ** 2).mean(),
})
print(out.round(3).to_string())
