"""Paired whole-engine check: backtest_league.py's ten simulated leagues (2016-2025), each drafted once, projected by
several parameter files on the same rosters, schedules and simulations, at the same checkpoints (preseason, after weeks
6, 9 and 11). Paired, because backtest_league.py drafts from the model's own preseason levels, so two models run there
separately score different leagues (Dec 13, 2026: the adding-up and deep-bench games fix, fit/replay/README.md).

usage: VERSIONS='{"old": ["before.json", false], "new": ["maxpf/params.json", true]}' \
       python3 -I fit/backtest_pair.py <nflverse_data_dir> [n_sims, 1000] [out.csv]

VERSIONS: {name: [params file, draw each player's own miss rate (false: one fixed rate, as before Dec 13)]}; the first
is the baseline the others are compared with, and the leagues are drafted with it (DRAFT_WITH=<name> for another).
REPS=<n> (default 1): leagues per season; the first is drafted on the preseason values as they are, each other one on
values with managers disagreeing (a lognormal 0.25 on each, as backtest_next_fair.py), for more paired leagues.
The code is today's either way: a params file without the Dec 13 tables runs on the tier tables. Prints, by checkpoint
and version: bias, typical miss, share inside the 80% range, slot log score, top-3 and playoff Brier; then each
version minus the first, per season (mean +- 2 se).
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir)); sys.path.insert(0, HERE)
_argv = sys.argv
VERS = json.loads(os.environ['VERSIONS'])
N_S = int(_argv[2]) if len(_argv) > 2 else 1000
REPS = int(os.environ.get('REPS', '1'))
OUT = _argv[3] if len(_argv) > 3 else None
sys.argv = [_argv[0], _argv[1], '1']
src = open(os.path.join(HERE, 'backtest_league.py')).read()
exec(compile(src[:src.index('rows, slot_rows = [], []')], 'backtest_league', 'exec'))
from maxpf import model
PAR = {k: json.load(open(v[0])) for k, v in VERS.items()}
DRAFT_WITH = os.environ.get('DRAFT_WITH', list(VERS)[0])


def use(p):
    model.params = lambda p=p: p
    model.noise_table.cache_clear(); model._scatter_at.cache_clear()


rows = []
rng = np.random.default_rng(7)
for S, rep in [(S, r_) for S in range(2016, 2026) for r_ in range(REPS)]:
    use(PAR[DRAFT_WITH])
    P = build_pool(S)
    if rep:
        P['value'] = P.value * np.exp(rng.normal(0, 0.25, len(P)))
        P = P.sort_values(['value', 'pid'], ascending=[False, True]).reset_index(drop=True)
    R = draft(P).reset_index(drop=True)
    ds = d[d.season == S]
    pts_w = {(a, b): c for a, b, c in zip(ds.player_id, ds.week, ds.pts)}
    played_w = {(a, b): True for a, b in zip(ds.player_id, ds.week)}
    team = ds.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    prev = d[d.season == S - 1].groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    R['nfl'] = [team.get(p, prev.get(p, '')) for p in R.pid]
    byes = {t: set(range(1, 18)) - set(tg.get((S, t), [])) for t in R.nfl.unique() if t}
    sched = round_robin(NT, range(1, REG + 1), rng)
    MAX, ACT = team_lineups(R, pts_w, played_w, list(range(1, 18)))
    maxpf_act, slot_act, wins_act, pf_act = actual_outcome(MAX, ACT, sched)
    hist_of = {}
    for r in R.itertuples():
        hist = [(float(S_IDX.loc[(r.pid, S - j)].ppg), float(S_IDX.loc[(r.pid, S - j)].g)) if (r.pid, S - j) in S_IDX.index else (0.0, 0.0)
                for j in (1, 2, 3)]
        m = meta.loc[r.pid]
        yexp = S - m.rookie_season if pd.notna(m.rookie_season) else 3
        hist_of[r.pid] = (hist, yexp, float(m.draft_pick) if pd.notna(m.draft_pick) and yexp == 0 else None)
    for vname, (path, draws) in VERS.items():
        use(PAR[vname])
        for k in CHECKS:
            players = []
            for r in R.itertuples():
                hist, yexp, pick = hist_of[r.pid]
                pre, rel = model.preseason_level(r.pos, hist, r.age, r.M, yexp, pick=pick)
                W = model.history_weight(r.pos, hist)
                lvl, sd = pre, rel
                tier = model.tier_of(r.pos, lvl, r.M)
                pf_, run0 = model.first_game(None, r.pos, tier, week1=k == 0)[0], 0
                lost = model.season_out(r.pos, tier, r.age) if k == 0 else 0.0
                miss, miss_n = None, None
                tag, on_team = status_then(r.pid, S, k + 1)
                if k > 0:
                    g = ds[(ds.player_id == r.pid) & (ds.week <= k)]
                    games = list(zip(g.week, g.pts, g.xpts))
                    lvl, sd = model.inseason_level(r.pos, pre, rel, games, W=W, rookie=W == 0 and yexp == 0, started=k >= 2,
                                                   tier=model.tier_of(r.pos, pre, r.M))
                    games = [w for w in tg.get((S, r.nfl), []) if w <= k]
                    run = 0
                    for w in reversed(games):
                        if played_w.get((r.pid, w)):
                            break
                        run += 1
                    tier = model.tier_of(r.pos, lvl, r.M)
                    pf_ = model.first_game(None, r.pos, tier)[0]
                    if run:                                      # no tag now: cleared, mostly (model.back_game)
                        pf_, run0 = model.back_game(r.pos, tier, run, ever=any(played_w.get((r.pid, w)) for w in games)), run
                    miss, miss_n = model.own_miss(r.pos, tier, [bool(played_w.get((r.pid, w))) for w in games], strength=True)
                    if miss is not None and not run:
                        pf_ = min(1.0, pf_ * (1 - miss) / (1 - model.availability(r.pos, tier)['miss_after_play']))
                if tag:
                    pf_, run0 = model.first_game(tag, r.pos, tier)
                    lost = ((model.season_out_reserve(r.pos, tier) if k == 0 else model.reserve_out_now(r.pos, tier))
                            if tag == 'IR' else 0.0)
                    miss, miss_n = None, None
                players.append(Player(r.pid, r.name, r.pos, r.nfl if on_team else '', int(r.owner), float(lvl), float(sd), tier,
                                      pf_, run0, lost, miss=miss, miss_n=(miss_n if draws else 0)))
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
            res = simulate(players, teams, SLOTS, season, n_sims=N_S, seed=S * 100 + k + 100000 * rep)
            lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
            sp = res.slot_probs()
            for t in range(NT):
                rows.append({'version': vname, 'season': S, 'rep': rep, 'k': k, 'team': t, 'act': maxpf_act[t], 'proj': res.maxpf[:, t].mean(),
                             'lo': lo[t], 'hi': hi[t], 'p_slot': sp[t, slot_act[t] - 1], 'p_top3': sp[t, :3].sum(),
                             'top3': slot_act[t] <= 3, 'p_playoff': res.playoffs[:, t].mean(), 'playoff': slot_act[t] > NT - NP})
    print('done', S, rep, flush=True)
B = pd.DataFrame(rows)
if OUT:
    B.to_csv(OUT, index=False)


def summ(g):
    e = g.proj - g.act
    return pd.Series({'bias': e.mean(), 'typical miss': np.sqrt((e ** 2).mean()), 'in 80% range': ((g.act >= g.lo) & (g.act <= g.hi)).mean(),
                      'slot log score': np.log(np.maximum(g.p_slot, 1e-3)).mean(), 'top-3 Brier': ((g.p_top3 - g.top3) ** 2).mean(),
                      'playoff Brier': ((g.p_playoff - g.playoff) ** 2).mean()})


pd.set_option('display.width', 250)
print(B.groupby(['k', 'version'], sort=False).apply(summ, include_groups=False).round(3).to_string())
names = list(VERS)
for v in names[1:]:
    print(f'\n{v} minus {names[0]}, per season (mean, 2 se):')
    for k in CHECKS:
        a = B[(B.k == k) & (B.version == v)].set_index(['season', 'rep', 'team'])
        b = B[(B.k == k) & (B.version == names[0])].set_index(['season', 'rep', 'team'])
        per = pd.DataFrame({'sq': (a.proj - a.act) ** 2 - (b.proj - b.act) ** 2,
                            'log': np.log(np.maximum(a.p_slot, 1e-3)) - np.log(np.maximum(b.p_slot, 1e-3)),
                            'top3': (a.p_top3 - a.top3) ** 2 - (b.p_top3 - b.top3) ** 2,
                            'po': (a.p_playoff - a.playoff) ** 2 - (b.p_playoff - b.playoff) ** 2}).groupby(level=0).mean()
        print(f'  k={k}: squared miss {per.sq.mean():+.0f} ± {2 * per.sq.std() / np.sqrt(len(per)):.0f}; slot log '
              f'{per.log.mean():+.3f} ± {2 * per.log.std() / np.sqrt(len(per)):.3f}; top-3 Brier {per.top3.mean():+.4f} ± '
              f'{2 * per.top3.std() / np.sqrt(len(per)):.4f}; playoff Brier {per.po.mean():+.4f} ± {2 * per.po.std() / np.sqrt(len(per)):.4f}')
