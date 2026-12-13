"""Whole-engine check on simulated leagues drafted from past seasons (2016-2025).

For each season: draft 12 rosters of 26 from the players' preseason levels (superflex, 3 flex), give the league a random
schedule, and compute what really happened with real weekly points: each team's MaxPF over weeks 1-14, the lineup a
manager would have started, standings, a 6-team bracket (weeks 15-17) and the draft order (non-playoff teams by MaxPF,
lowest first; playoff teams by finish). Then project from preseason and after weeks 6, 9 and 11, and score the
projections against what happened. Also scores the old app's structure (same player levels, every week a fresh
bell-curve draw around a fixed average, everyone always plays, no points banked).

Model parameters come from maxpf/params.json (or the file MAXPF_PARAMS names), fitted on 2015-2025 targets, so this is
mildly in-sample for them. Since Dec 12, 2026 each checkpoint knows what the app would: reserve lists and the injury
report for the next game, and which players are on no NFL team (nflverse weekly rosters and injury reports).

usage: python3 -I fit/backtest_league.py <nflverse_data_dir> [n_sims]
"""
import os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from history import weekly, seasons, pool_means, team_games, injuries, roster_status, status_at, POS
from maxpf import model
from maxpf.lineup import parse_slots, count_vectors, best_and_started
from maxpf.sim import Player, Team, Season, simulate

DATA = sys.argv[1]
N_SIMS = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
SLOTS = parse_slots(['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX'])
ROSTER, CAPS = 26, {'QB': 4, 'RB': 9, 'WR': 10, 'TE': 4}
REPL_N = {'QB': 18, 'RB': 36, 'WR': 42, 'TE': 14}
REG, PO, NT, NP = 14, [[15], [16], [17]], 12, 6
CHECKS = [0, 6, 9, 11]
OLD_CV = {'QB': 0.35, 'RB': 0.55, 'WR': 0.55, 'TE': 0.60}

d = weekly(DATA, 2012, 2025)
s = seasons(d)
pm = pool_means(s)
tg = team_games(DATA, 2012, 2025)
meta = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'birth_date', 'rookie_season', 'last_season', 'draft_round', 'draft_pick', 'position', 'display_name']]
meta = meta.drop_duplicates('gsis_id').set_index('gsis_id')
meta['birth_date'] = pd.to_datetime(meta.birth_date, errors='coerce')
S_IDX = s.set_index(['player_id', 'season'])
# what the app knows at each checkpoint (since Dec 12, 2026): reserve lists and the injury report for the next game, and
# who is on no NFL team at all
RSTAT = roster_status(DATA, 2012, 2025)
INJ = injuries(DATA, 2012, 2025)
REPORT = {(a, b, c): x for a, b, c, x in zip(INJ.gsis_id, INJ.season, INJ.week, INJ.report_status)
          if x in ('Out', 'Doubtful', 'Questionable')}


def status_then(pid, S, week):
    """(Sleeper-style injury tag or None, on an NFL team) for the game in `week`, as the app would see it."""
    st = status_at(RSTAT, pid, S, week)
    if st == 'reserve':
        return 'IR', True
    if st == 'off':
        return None, False
    return REPORT.get((pid, S, week)), True


def round_robin(n, weeks, rng):
    teams = list(rng.permutation(n))
    rounds = []
    for r in range(n - 1):
        rounds.append([(teams[i], teams[n - 1 - i]) for i in range(n // 2)])
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]
    return {w: rounds[(w - 1) % (n - 1)] for w in weeks}


def build_pool(S):
    rows = []
    cand = set(s[s.season.between(S - 3, S - 1)].player_id)
    rook = meta[(meta.rookie_season == S) & (meta.draft_round <= 3) & meta.position.isin(POS)].index
    for pid in sorted(cand | set(rook)):                            # sorted: the same leagues on every run
        if pid not in meta.index:
            continue
        m = meta.loc[pid]
        if pd.notna(m.last_season) and m.last_season < S:          # retired before this season
            continue
        hist, pos = [], None
        for j in (1, 2, 3):
            if (pid, S - j) in S_IDX.index:
                x = S_IDX.loc[(pid, S - j)]
                hist.append((float(x.ppg), float(x.g))); pos = pos or x.position
            else:
                hist.append((0.0, 0.0))
        pos = pos or m.position
        if pos not in POS:
            continue
        age = (pd.Timestamp(f'{S}-09-01') - m.birth_date).days / 365.25 if pd.notna(m.birth_date) else np.nan
        yexp = S - m.rookie_season if pd.notna(m.rookie_season) else 3
        M = float(pm.get((S - 1, pos), np.nan))
        pick = float(m.draft_pick) if pd.notna(m.draft_pick) and yexp == 0 else None
        lvl, rel = model.preseason_level(pos, hist, age, M, yexp, pick=pick)
        W = model.history_weight(pos, hist)
        rows.append({'pid': pid, 'name': m.display_name, 'pos': pos, 'pre': lvl, 'rel': rel, 'M': M, 'age': age,
                     'W': W, 'rookie': W == 0 and yexp == 0})
    P = pd.DataFrame(rows)
    repl = {p: P[P.pos == p].pre.nlargest(REPL_N[p]).min() for p in POS}
    P['value'] = P.pre - P.pos.map(repl)
    return P.sort_values(['value', 'pid'], ascending=[False, True]).reset_index(drop=True)   # ties: rookies in one pick band


def draft(P):
    owner = {}
    counts = [{p: 0 for p in POS} for _ in range(NT)]
    avail = list(P.index)
    for r in range(ROSTER):
        order = range(NT) if r % 2 == 0 else range(NT - 1, -1, -1)
        for t in order:
            for i in avail:
                if counts[t][P.at[i, 'pos']] < CAPS[P.at[i, 'pos']]:
                    owner[i] = t; counts[t][P.at[i, 'pos']] += 1; avail.remove(i)
                    break
    return P.loc[list(owner)].assign(owner=[owner[i] for i in owner])


def team_lineups(R, pts_w, played_w, weeks):
    """Actual MaxPF and started points per team and week (managers start the best lineup on preseason levels among
    the players who play)."""
    MAX, ACT = np.zeros((len(weeks), NT)), np.zeros((len(weeks), NT))
    for t in range(NT):
        x = R[R.owner == t]
        sc = np.array([[pts_w.get((p, w), 0.0) for p in x.pid] for w in weeks])
        pl = np.array([[played_w.get((p, w), False) for p in x.pid] for w in weeks])
        ex = pl * x.pre.values[None, :]
        pos_idx = {p: np.where(x.pos.values == p)[0] for p in POS}
        combos = count_vectors(SLOTS, {p: len(v) for p, v in pos_idx.items()})
        mx, st = best_and_started(sc, ex, pos_idx, SLOTS, combos)
        MAX[:, t], ACT[:, t] = mx, st
    return MAX, ACT


def actual_outcome(MAX, ACT, sched, fifth_winner_first=True):
    wins, pf = np.zeros(NT), np.zeros(NT)
    for w in range(1, REG + 1):
        a = ACT[w - 1]; pf += a
        for x, y in sched[w]:
            wins[x] += a[x] > a[y]; wins[y] += a[y] > a[x]
    maxpf = MAX[:REG].sum(0)
    seeds = np.lexsort((-pf, -wins))
    top = list(seeds[:NP])
    from maxpf.sim import bracket_order, _play_bracket
    entries = np.array([[top[s - 1] if s <= NP else -1 for s in bracket_order(8)]])
    fin = _play_bracket(entries, PO, ACT[None, :, :], {w: w - 1 for w in range(1, 18)})[0]
    slot = np.zeros(NT, int)
    slot[fin] = NT - np.arange(len(fin))
    if fifth_winner_first and len(fin) >= 6:          # as Season.fifth_winner_first: the 5th-place game's winner first
        slot[fin[4]], slot[fin[5]] = slot[fin[5]], slot[fin[4]]
    rest = [t for t in np.argsort(maxpf) if t not in top]
    slot[rest] = np.arange(1, NT - NP + 1)
    return maxpf, slot, wins, pf


def old_structure(R, byes, rng, n):
    """Old app: fixed average, a fresh normal draw each week (cut at 0), always plays, all 14 weeks projected."""
    tot = np.zeros((n, NT))
    for t in range(NT):
        x = R[R.owner == t]
        mu = x.pre.values; sd = mu * x.pos.map(OLD_CV).values
        sc = np.maximum(rng.normal(mu, sd, size=(n, REG, len(x))), 0)
        pos_idx = {p: np.where(x.pos.values == p)[0] for p in POS}
        combos = count_vectors(SLOTS, {p: len(v) for p, v in pos_idx.items()})
        mx, _ = best_and_started(sc, sc, pos_idx, SLOTS, combos)
        tot[:, t] = mx.sum(1)
    return tot


rows, slot_rows = [], []
rng = np.random.default_rng(7)
for S in range(2016, 2026):
    P = build_pool(S)
    R = draft(P).reset_index(drop=True)
    ds = d[d.season == S]
    pts_w = {(a, b): c for a, b, c in zip(ds.player_id, ds.week, ds.pts)}
    played_w = {(a, b): True for a, b in zip(ds.player_id, ds.week)}
    team = ds.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    prev = d[d.season == S - 1].groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    R['nfl'] = [team.get(p, prev.get(p, '')) for p in R.pid]
    byes = {t: set(range(1, 18)) - set(tg.get((S, t), [])) for t in R.nfl.unique() if t}
    sched = round_robin(NT, range(1, REG + 1), rng)
    weeks_all = list(range(1, 18))
    MAX, ACT = team_lineups(R, pts_w, played_w, weeks_all)
    maxpf_act, slot_act, wins_act, pf_act = actual_outcome(MAX, ACT, sched)
    old = old_structure(R, byes, rng, N_SIMS)
    for k in CHECKS:
        players = []
        for i, r in R.iterrows():
            lvl, sd = r.pre, r.rel
            tier = model.tier_of(r.pos, lvl, r.M)
            pf_, run0 = model.first_game(None, r.pos, tier, week1=k == 0)[0], 0
            lost = model.season_out(r.pos, tier, r.age) if k == 0 else 0.0
            miss, miss_n = None, None
            tag, on_team = status_then(r.pid, S, k + 1)
            if k > 0:
                g = ds[(ds.player_id == r.pid) & (ds.week <= k)]
                games = list(zip(g.week, g.pts, g.xpts))
                lvl, sd = model.inseason_level(r.pos, r.pre, r.rel, games, W=r.W, rookie=r.rookie, started=k >= 2,
                                               tier=model.tier_of(r.pos, r.pre, r.M))
                games = [w for w in tg.get((S, r.nfl), []) if w <= k]
                run = 0
                for w in reversed(games):
                    if played_w.get((r.pid, w)):
                        break
                    run += 1
                tier = model.tier_of(r.pos, lvl, r.M)
                pf_ = model.first_game(None, r.pos, tier)[0]
                if run:                                          # no tag now: cleared, mostly (model.back_game)
                    pf_, run0 = model.back_game(r.pos, tier, run, ever=any(played_w.get((r.pid, w)) for w in games)), run
                miss, miss_n = model.own_miss(r.pos, tier, [bool(played_w.get((r.pid, w))) for w in games], strength=True)
                if miss is not None and not run:
                    pf_ = min(1.0, pf_ * (1 - miss) / (1 - model.availability(r.pos, tier)['miss_after_play']))
            if tag:                                              # the app's injury tag for the next game
                pf_, run0 = model.first_game(tag, r.pos, tier)
                lost = ((model.season_out_reserve(r.pos, tier) if k == 0 else model.reserve_out_now(r.pos, tier))
                        if tag == 'IR' else 0.0)
                miss, miss_n = None, None
            players.append(Player(r.pid, r['name'], r.pos, r.nfl if on_team else '', int(r.owner), float(lvl), float(sd), tier,
                                  pf_, run0, lost, miss=miss, miss_n=miss_n))
        teams = []
        for t in range(NT):
            wn = sum((ACT[w - 1, t] > ACT[w - 1, y]) for w in range(1, k + 1) for x, y in sched[w] if x == t) + \
                 sum((ACT[w - 1, t] > ACT[w - 1, x]) for w in range(1, k + 1) for x, y in sched[w] if y == t)
            teams.append(Team(t, f'T{t}', banked_maxpf=float(MAX[:k, t].sum()), wins=float(wn), losses=float(k - wn),
                              pf=float(ACT[:k, t].sum())))
        season = Season(weeks=list(range(k + 1, 18)), reg_weeks=list(range(k + 1, REG + 1)),
                        schedule={w: sched[w] for w in range(k + 1, REG + 1)}, byes=byes, playoff_teams=NP, playoff_rounds=PO,
                        final_week=max(max(w) for (y, _), w in tg.items() if y == S),
                        pool={q: float(v) for q, v in R.groupby('pos').M.first().items()},
                        swing_sd=model.season_swing(k))
        res = simulate(players, teams, SLOTS, season, n_sims=N_SIMS, seed=S * 100 + k)
        lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
        sp = res.slot_probs()
        for t in range(NT):
            rows.append({'season': S, 'k': k, 'team': t, 'act': maxpf_act[t], 'proj': res.maxpf[:, t].mean(), 'lo': lo[t], 'hi': hi[t],
                         'old': old[:, t].mean(), 'old_lo': np.percentile(old[:, t], 10), 'old_hi': np.percentile(old[:, t], 90),
                         'p_slot': sp[t, slot_act[t] - 1], 'p_top3': sp[t, :3].sum(), 'top3': slot_act[t] <= 3,
                         'p_playoff': res.playoffs[:, t].mean(), 'playoff': slot_act[t] > NT - NP})
    print('done', S, flush=True)

B = pd.DataFrame(rows)
B.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get('BACKTEST_OUT', 'backtest_league.csv')), index=False)


def summ(g):
    e = g.proj - g.act; eo = g.old - g.act
    rk = g.groupby('season').apply(lambda x: x.proj.rank().corr(x.act.rank()), include_groups=False).mean()
    return pd.Series({
        'bias': e.mean(), 'typical miss': np.sqrt((e ** 2).mean()), 'in 80% range': ((g.act >= g.lo) & (g.act <= g.hi)).mean(),
        'rank corr in league': rk,
        'old: bias': eo.mean(), 'old: typical miss': np.sqrt((eo ** 2).mean()), 'old: in 80% range': ((g.act >= g.old_lo) & (g.act <= g.old_hi)).mean(),
        'slot log score': np.log(np.maximum(g.p_slot, 1e-3)).mean(), 'top-3 Brier': ((g.p_top3 - g.top3) ** 2).mean(),
        'playoff Brier': ((g.p_playoff - g.playoff) ** 2).mean()})
pd.set_option('display.width', 250)
print(f'\nRegular-season MaxPF (weeks 1-14), 10 seasons x 12 teams; projections from preseason (k=0) and after week k. '
      f'Uniform guess: slot log score {np.log(1 / NT):.2f}, top-3 Brier {0.25 * 0.75:.3f}')
print(B.groupby('k').apply(summ, include_groups=False).round(3).T.to_string())
for k in CHECKS:
    g = B[B.k == k]
    b = pd.cut(g.p_top3, [-.01, .05, .2, .4, .6, .8, 1.01])
    print(f'k={k} top-3 pick calibration (predicted -> actual, n):', ' '.join(f'{x.p_top3.mean():.2f}->{x.top3.mean():.2f} ({len(x)})' for _, x in g.groupby(b, observed=True)))
