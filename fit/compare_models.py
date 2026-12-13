"""Compare two versions of the player model on identical simulated leagues (paired, so small differences show).

Each season 2016-2025 gets several leagues: 12 teams drafted from preseason levels with some disagreement between
managers, a random schedule, and what really happened from real weekly points (as backtest_league.py). Every version
projects the same leagues from preseason and after weeks 6, 9 and 11.

Versions: "before" is the model as of Nov 27 2026 (one level uncertainty per position, preseason level counts as K1
games against this season's points per game, rookies at the rounds 1-3 average); "after" is maxpf/params.json;
"after, no usage data" is the fallback used when the expected-points file can't be had.

With a folder holding Sleeper's past projections (see fit_sleeper.py), the check runs on 2020-2025 and compares
"after" without and with Sleeper's projection for the next game blended in, as the app does (rescaled to average the
same as our levels by position over the league's players; players with an injury tag that week left alone).

usage: python3 -I fit/compare_models.py <nflverse_data_dir> <before_params.json> [leagues_per_season] [n_sims] [sleeper_dir]
"""
import os, sys, json, copy
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir)); sys.path.insert(0, HERE)
_argv = sys.argv
BEFORE = json.load(open(_argv[2]))
REPS = int(_argv[3]) if len(_argv) > 3 else 5
N = int(_argv[4]) if len(_argv) > 4 else 1500
SDIR = _argv[5] if len(_argv) > 5 else None
sys.argv = [_argv[0], _argv[1], '1']
src = open(os.path.join(HERE, 'backtest_league.py')).read()
exec(compile(src[:src.index('rows, slot_rows = [], []')], 'backtest_league', 'exec'))
sys.argv = _argv
from maxpf import model

AFTER = model.params()


def as_before(p):
    """The Nov 27 2026 model expressed in the new code: K fixed at K1 for everyone, equal game weights, no expected
    points, no mark-down for players who haven't played, uncertainty narrowing at K1, one sd per position."""
    q = copy.deepcopy(p)
    q['inseason'] = {pos: {'K1': v['K1'], 'Kr': v['K1'], 'W0': 1e9, 'alpha': 1.0, 'half_life': 1e9, 'Ku': v['K1']}
                     for pos, v in p['inseason'].items()}
    q['inseason_no_x'] = q['inseason']
    q['not_yet_played'] = [1.0, 1.0, 1.0]
    return q


VERSIONS = {'before': (as_before(BEFORE), False, True), 'after': (AFTER, True, True), 'after, no usage data': (AFTER, True, False)}
SEASONS = range(2016, 2026)
PROJ = {}
if SDIR:
    from maxpf import usage
    HALF = {'pass_yd': 0.04, 'pass_td': 4, 'pass_int': -2, 'pass_2pt': 2, 'rush_yd': 0.1, 'rush_td': 6, 'rush_2pt': 2,
            'rec': 0.5, 'rec_yd': 0.1, 'rec_td': 6, 'rec_2pt': 2, 'fum_lost': -2}
    nf = pd.read_parquet(f'{DATA}/players.parquet')[['gsis_id', 'display_name', 'last_name', 'birth_date', 'position', 'espn_id', 'draft_pick']]
    nf['espn_id'] = [str(int(v)) if pd.notna(v) else '' for v in pd.to_numeric(nf.espn_id, errors='coerce')]
    nf = nf.astype(str).replace({'None': '', 'nan': '', 'NaT': ''})
    match = usage.Matcher(nf)
    sp = pd.read_csv(f'{SDIR}/sleeper_players.csv.gz', dtype=str).fillna('')
    gs = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
    pr = pd.read_csv(f'{SDIR}/sleeper_projections.csv.gz', dtype={'player_id': str}, low_memory=False)
    pr = pr[pr.position.isin(['QB', 'RB', 'WR', 'TE']) & pr.season.between(2020, 2025)].copy()
    pr['gsis'] = pr.player_id.map(gs)
    pr['sproj'] = sum(pd.to_numeric(pr[k], errors='coerce').fillna(0) * v for k, v in HALF.items())
    PROJ = pr.dropna(subset=['gsis']).groupby(['gsis', 'season', 'week']).sproj.max().to_dict()
    VERSIONS = {'after, no Sleeper': (AFTER, True, True), 'after': (AFTER, True, True)}
    from history import injuries
    _i = injuries(DATA, 2020, 2025)
    TAGGED = set(zip(*_i[_i.report_status.isin(['Questionable', 'Doubtful', 'Out'])][['gsis_id', 'season', 'week']].values.T))
    SEASONS = range(2020, 2026)


def use(p):
    model.params.cache_clear() if hasattr(model.params, 'cache_clear') else None
    model.params = lambda p=p: p
    model.noise_table.cache_clear()
    model._scatter_at.cache_clear()


rows = []
rng = np.random.default_rng(2026)
for S in SEASONS:
    use(AFTER)
    P0 = build_pool(S)
    ds = d[d.season == S]
    pts_w = {(a, b): c for a, b, c in zip(ds.player_id, ds.week, ds.pts)}
    played_w = {(a, b): True for a, b in zip(ds.player_id, ds.week)}
    gw = {pid: list(zip(g.week, g.pts, g.xpts)) for pid, g in ds.groupby('player_id')}
    team = ds.groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    prev = d[d.season == S - 1].groupby('player_id').team.agg(lambda x: x.mode().iat[0]).to_dict()
    for rep in range(REPS):
        Pn = P0.copy()
        Pn['value'] = Pn.value * np.exp(rng.normal(0, 0.25, len(Pn)))       # managers disagree
        Pn = Pn.sort_values('value', ascending=False).reset_index(drop=True)
        R = draft(Pn).reset_index(drop=True)
        R['nfl'] = [team.get(p, prev.get(p, '')) for p in R.pid]
        byes = {t: set(range(1, 18)) - set(tg.get((S, t), [])) for t in R.nfl.unique() if t}
        sched = round_robin(NT, range(1, REG + 1), rng)
        MAX, ACT = team_lineups(R, pts_w, played_w, list(range(1, 18)))
        maxpf_act, slot_act, _, _ = actual_outcome(MAX, ACT, sched)
        hist_of = {}
        for r in R.itertuples():
            hist = []
            for j in (1, 2, 3):
                hist.append((float(S_IDX.loc[(r.pid, S - j)].ppg), float(S_IDX.loc[(r.pid, S - j)].g)) if (r.pid, S - j) in S_IDX.index else (0.0, 0.0))
            m = meta.loc[r.pid]
            yexp = S - m.rookie_season if pd.notna(m.rookie_season) else 3
            hist_of[r.pid] = (hist, yexp, float(m.draft_pick) if pd.notna(m.draft_pick) and yexp == 0 else None)
        for vname, (par, by_pick, use_x) in VERSIONS.items():
            use(par)
            for k in CHECKS:
                players = []
                for r in R.itertuples():
                    hist, yexp, pick = hist_of[r.pid]
                    pre, rel = model.preseason_level(r.pos, hist, r.age, r.M, yexp, pick=pick if by_pick else None)
                    W = model.history_weight(r.pos, hist)
                    ptier = model.tier_of(r.pos, pre, r.M)
                    lvl, sd, tier = pre, rel, ptier
                    pf_, run0 = model.first_game(None, r.pos, tier)[0], 0
                    lost = model.season_out(r.pos, tier, r.age) if k == 0 else 0.0
                    if k > 0:
                        games = [g for g in gw.get(r.pid, []) if g[0] <= k]
                        lvl, sd = model.inseason_level(r.pos, pre, rel, games, W=W, rookie=(W == 0 and yexp == 0), started=k >= 2,
                                                       tier=ptier, use_x=use_x)
                        tier = model.tier_of(r.pos, lvl, r.M)
                        pf_ = model.first_game(None, r.pos, tier)[0]
                        run = 0
                        for w in reversed([w for w in tg.get((S, r.nfl), []) if w <= k]):
                            if played_w.get((r.pid, w)):
                                break
                            run += 1
                        if run:
                            pf_, run0 = 1 - model.availability(r.pos, tier)['stay_out'][min(run, 5) - 1], run
                    players.append(Player(r.pid, r.name, r.pos, r.nfl, int(r.owner), float(lvl), float(sd), tier, pf_, run0, lost))
                if SDIR and vname == 'after' and k > 0:
                    SP = AFTER['sleeper_next']
                    sv = {pl.pid: PROJ.get((pl.pid, S, k + 1)) for pl in players}
                    ok = [pl for pl in players if pl.pos in SP and pl.level > 0.1 and (sv[pl.pid] or 0) > 0.5
                          and (pl.pid, S, k + 1) not in TAGGED]
                    fac = {q_: sum(pl.level for pl in ok if pl.pos == q_) / sum(sv[pl.pid] for pl in ok if pl.pos == q_)
                           for q_ in {pl.pos for pl in ok}}
                    for pl in ok:
                        q = SP[pl.pos]
                        spv = sv[pl.pid] * fac[pl.pos]
                        mn = float(np.clip(((1 - q['w_next']) * pl.level + q['w_next'] * spv) / pl.level, 0.2, 5))
                        ml = float(np.clip(((1 - q['w_later']) * pl.level + q['w_later'] * spv) / pl.level, 0.2, 5))
                        pl.week_mult = {w: (mn if w == k + 1 else ml) for w in range(k + 1, 18)}
                        pl.rel_sd = pl.rel_sd * q['sd_scale']
                teams = []
                for t in range(NT):
                    wn = sum((ACT[w - 1, t] > ACT[w - 1, y]) for w in range(1, k + 1) for x, y in sched[w] if x == t) + \
                         sum((ACT[w - 1, t] > ACT[w - 1, x]) for w in range(1, k + 1) for x, y in sched[w] if y == t)
                    teams.append(Team(t, f'T{t}', banked_maxpf=float(MAX[:k, t].sum()), wins=float(wn), losses=float(k - wn),
                                      pf=float(ACT[:k, t].sum())))
                season = Season(weeks=list(range(k + 1, 18)), reg_weeks=list(range(k + 1, REG + 1)),
                                schedule={w: sched[w] for w in range(k + 1, REG + 1)}, byes=byes, playoff_teams=NP, playoff_rounds=PO,
                                pool={q: float(v) for q, v in R.groupby('pos').M.first().items()},
                                swing_sd=model.season_swing(k))
                res = simulate(players, teams, SLOTS, season, n_sims=N, seed=S * 100 + rep * 10 + k)
                lo, hi = np.percentile(res.maxpf, [10, 90], axis=0)
                sp = res.slot_probs()
                for t in range(NT):
                    rows.append({'version': vname, 'season': S, 'rep': rep, 'k': k, 'team': t, 'act': maxpf_act[t],
                                 'proj': res.maxpf[:, t].mean(), 'lo': lo[t], 'hi': hi[t],
                                 'p_slot': sp[t, slot_act[t] - 1], 'p_top3': sp[t, :3].sum(), 'top3': slot_act[t] <= 3,
                                 'p_playoff': res.playoffs[:, t].mean(), 'playoff': slot_act[t] > NT - NP})
    print('done', S, flush=True)

B = pd.DataFrame(rows)
B.to_csv(os.path.join(HERE, 'compare_models_sleeper.csv' if SDIR else 'compare_models.csv'), index=False)


def summ(g):
    e = g.proj - g.act
    return pd.Series({'bias': e.mean(), 'typical miss': np.sqrt((e ** 2).mean()),
                      'in 80% range': ((g.act >= g.lo) & (g.act <= g.hi)).mean(),
                      'slot log score': np.log(np.maximum(g.p_slot, 1e-3)).mean(),
                      'top-3 Brier': ((g.p_top3 - g.top3) ** 2).mean(), 'playoff Brier': ((g.p_playoff - g.playoff) ** 2).mean()})


pd.set_option('display.width', 250)
T = B.groupby(['k', 'version'], sort=False).apply(summ, include_groups=False).round(3)
print(f'\n{B.groupby(["season", "rep"]).ngroups} leagues x {NT} teams, the same leagues for every version. '
      f'Blind guess: slot log score {np.log(1 / NT):.2f}, top-3 Brier 0.188')
print(T.to_string())
# paired differences, with a rough standard error from league-to-league variation
NEW, OLD = ('after', 'after, no Sleeper') if SDIR else ('after', 'before')
print(f'\n{NEW} minus {OLD}, per league (mean, and 2 standard errors):')
for k in CHECKS:
    a = B[(B.k == k) & (B.version == NEW)].set_index(['season', 'rep', 'team'])
    b = B[(B.k == k) & (B.version == OLD)].set_index(['season', 'rep', 'team'])
    per = pd.DataFrame({'sq': (a.proj - a.act) ** 2 - (b.proj - b.act) ** 2,
                        'log': np.log(np.maximum(a.p_slot, 1e-3)) - np.log(np.maximum(b.p_slot, 1e-3)),
                        'brier': (a.p_top3 - a.top3) ** 2 - (b.p_top3 - b.top3) ** 2}).groupby(level=[0, 1]).mean()
    print(f'  k={k}: squared miss {per.sq.mean():+.0f} ± {2 * per.sq.std() / np.sqrt(len(per)):.0f}; '
          f'slot log score {per.log.mean():+.3f} ± {2 * per.log.std() / np.sqrt(len(per)):.3f}; '
          f'top-3 Brier {per.brier.mean():+.4f} ± {2 * per.brier.std() / np.sqrt(len(per)):.4f}')
