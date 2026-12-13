"""League replay: run the app's own engine on past seasons of a real Sleeper league, as it would have run at set weeks,
and score its forecasts (regular-season MaxPF, playoff odds, title odds, draft-slot odds) against what happened.

PLAN.md "Next" item 2 (Dec 12, 2026). The season list comes from following previous_league_id from the user's current
leagues (the same chain tools/collect_league_history.py follows; its copy is on the data-league branch). Only completed
seasons are replayed.

How a past week is recreated. Checkpoint W is the app as it would have run on the eve of week W+1 (W = 0: before week
1), with weeks 1..W banked. `AsOf` is a Sleeper client that answers as Sleeper would have then:
- The league reports week W as the last scored week; matchups after W keep their pairings but lose their points.
- Rosters are the players on each team's Sleeper list for week W+1: the players Sleeper counts toward Max PF that week,
  IR and taxi included when Sleeper listed them. Later trades and pickups aren't known. (Sleeper's list is the week's
  final one, so a pickup made on the morning of the games is already on it.)
- Record and points for through W come from the matchups; banked MaxPF is rebuilt from the weekly player points
  (Sleeper keeps only its season total). The rebuild matches Sleeper to the point for nearly every team.
- NFL team and injury tag: Sleeper's player file only holds today's, so they come from nflverse's weekly rosters and
  injury reports for week W+1's games (`nfl_then`): reserve lists read as IR (PUP as PUP), else the week's final
  report (Out, Doubtful, Questionable). That report comes out late in the week, so the replay knows a few days more
  than a Tuesday run would. Game-day inactives are not used.
- Years in the NFL are today's minus the seasons since. Sleeper's projections for week W+1 are the ones Sleeper
  published for that week.

What happened: Sleeper's final regular-season Max PF, the playoff field and finish from the winners bracket, and the draft
slots the league rule gives (non-playoff teams by MaxPF, lowest first; playoff teams by finish, champion last), checked
against the next season's actual rookie draft order where Sleeper has it.

usage: python3 -I fit/replay.py <username> [n_sims] [weeks, e.g. 0,4,6,9,11,13,14]
       python3 -I fit/replay.py --score       (the scores again, from the saved files)
writes fit/replay/forecasts.csv.gz (one row per league-season, checkpoint and team), fit/replay/outcomes.csv.gz and
prints the scores (saved in fit/replay/scores.txt; fit/replay/README.md has the write-up).
"""
import copy
import io
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf import league as lg
from maxpf import model
from maxpf import schedule as nfl_schedule
from maxpf import scoring as sc
from maxpf import usage
from maxpf.lineup import best_and_started, count_vectors
from maxpf.sim import simulate
from maxpf.sleeper import Sleeper, http_fetch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'replay')
CURRENT_SEASON = 2026                     # the season Sleeper's player file describes, if Sleeper's state doesn't say
_memo = {}


def cached(url):
    """Past seasons don't change: every Sleeper answer is kept on disk for a month and in memory for the run."""
    if url not in _memo:
        _memo[url] = http_fetch(url, 24 * 30)
    return _memo[url]


def table_mean(pos, tier):
    """What the simulator's draws from a game-scatter table average: it draws by straight lines between the table's
    201 quantiles (smallest to largest game), so the trapezoid rule, not the plain mean of the 201 numbers. With params
    from before Dec 13 2026, 2-6% above 1 for deep-bench players (the top step reached the single biggest game on
    record); 1 since, for these by-tier tables and the by-level ones the simulator reads (fit_params.py)."""
    return model.drawn_mean(model.noise_table(pos, tier))


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


REL = 'https://github.com/nflverse/nflverse-data/releases/download'
OUT_CODES = {'R04': 'PUP'}           # reserve lists: PUP; every other reserve list (injured, NFI, suspended) reads as IR


def nfl_then(season, week, gsis):
    """{Sleeper player id: (NFL team, injury tag, years in the NFL)} on the eve of `week` of `season`, from nflverse's
    weekly rosters and injury reports for that week's games: the team the player was on ('' if cut, retired or unsigned), IR/PUP
    for players on a reserve list, else the final injury report's Out/Doubtful/Questionable. A team on its bye has no roster that week, so
    the latest roster before it stands. Players not on any of the season's weekly rosters are left out (the caller keeps
    Sleeper's entry for them)."""
    raw = usage._cached(f'{REL}/weekly_rosters/roster_weekly_{season}.csv', f'roster_weekly_{season}.csv', 1e9, None)
    ro = pd.read_csv(io.BytesIO(raw), low_memory=False,
                     usecols=['week', 'game_type', 'team', 'status', 'status_description_abbr', 'gsis_id', 'sleeper_id',
                              'years_exp'])
    ro = ro[ro.game_type == 'REG']
    raw = usage._cached(f'{REL}/injuries/injuries_{season}.csv', f'injuries_{season}.csv', 1e9, None)
    inj = pd.read_csv(io.BytesIO(raw), low_memory=False, usecols=['week', 'game_type', 'gsis_id', 'report_status'])
    inj = inj[(inj.game_type == 'REG') & (inj.week == week)].dropna()
    report = dict(zip(inj.gsis_id, inj.report_status))
    by_gsis = {g: pid for pid, g in gsis.items()}

    def pid_of(sid, g):
        if pd.notna(sid):
            return str(int(sid))
        return by_gsis.get(g)
    ro = ro.assign(pid=[pid_of(a, b) for a, b in zip(ro.sleeper_id, ro.gsis_id)]).dropna(subset=['pid'])
    yexp = ro.groupby('pid').years_exp.first().to_dict()
    out = {pid: ('', None, yexp.get(pid)) for pid in ro.pid}
    # each player's latest weekly roster up to this week: a team on its bye has no roster that week, so its players
    # keep the one before; a player first signed later has none yet (no team), one cut keeps the CUT row (no team)
    last = ro[ro.week <= week].sort_values('week').groupby('pid').tail(1)
    for pid, g, team, st, abbr, wk in zip(last.pid, last.gsis_id, last.team, last.status, last.status_description_abbr, last.week):
        if st in ('CUT', 'RET'):
            continue
        tag = (OUT_CODES.get(abbr, 'IR') if st == 'RES' else
               report.get(g) if wk == week and report.get(g) in ('Out', 'Doubtful', 'Questionable') else None)
        out[pid] = (nfl_schedule.TO_SLEEPER.get(team, team), tag, yexp.get(pid))
    return out


class AsOf(Sleeper):
    """Sleeper as it stood after week W of a past season (W = 0: before week 1)."""

    def __init__(self, league_id, week, db, fetch=cached):
        super().__init__(fetch=fetch)
        self.lid, self.W = league_id, week
        L = super().league(league_id)
        self.S = int(L['season'])
        self.reg_end = int((L.get('settings') or {}).get('playoff_week_start') or 15) - 1
        self._db = db

    def state(self):
        return {'season': str(self.S), 'season_type': 'regular' if self.W else 'pre', 'week': self.W + 1}

    def league(self, lid):
        L = copy.deepcopy(super().league(lid))
        L['status'] = 'in_season'
        L['settings']['last_scored_leg'] = self.W
        return L

    def matchups(self, lid, week, final=False):
        mu = copy.deepcopy(super().matchups(lid, week))
        if week > self.W:
            for m in mu:
                m['points'], m['players_points'], m['starters_points'], m['custom_points'] = 0, {}, [], None
        return mu

    def rosters(self, lid):
        rs = copy.deepcopy(super().rosters(lid))
        lists = {m['roster_id']: m.get('players') or [] for m in super().matchups(lid, min(self.W + 1, 18))}
        rec = {r['roster_id']: [0, 0, 0, 0.0] for r in rs}
        for w in range(1, min(self.W, self.reg_end) + 1):
            by = {}
            for m in super().matchups(lid, w):
                if m.get('matchup_id') is not None:
                    by.setdefault(m['matchup_id'], []).append((m['roster_id'], _f(m.get('points'))))
                rec[m['roster_id']][3] += _f(m.get('points'))
            for pair in by.values():
                if len(pair) != 2:
                    continue
                (a, pa), (b, pb) = pair
                if pa == pb:
                    rec[a][2] += 1; rec[b][2] += 1
                else:
                    rec[a if pa > pb else b][0] += 1; rec[b if pa > pb else a][1] += 1
        for r in rs:
            r['players'], r['reserve'], r['taxi'] = list(lists.get(r['roster_id'], [])), [], []
            w, l, t, pf = rec[r['roster_id']]
            s = r.setdefault('settings', {})
            s.update({'wins': w, 'losses': l, 'ties': t, 'fpts': int(pf), 'fpts_decimal': round((pf % 1) * 100)})
            s.pop('ppts', None); s.pop('ppts_decimal', None)          # banked MaxPF: rebuilt from the weekly points
        return rs

    def players(self):
        return self._db

    def traded_picks(self, lid):
        return []


def then_db(db, season, week, gsis, now=CURRENT_SEASON):
    """Sleeper's player file (describing season `now`) on the eve of `week` of a past season: NFL team, injury tag and
    years in the NFL then (nfl_then). Players nflverse doesn't list that season keep Sleeper's team, lose today's injury
    tag and get today's years in the NFL (and age, where Sleeper has no birth date) less the seasons since."""
    then = nfl_then(season, week, gsis)
    back = now - season
    out = {}
    for pid, p in db.items():
        q = dict(p)
        q['injury_status'] = None
        if q.get('years_exp') is not None:
            q['years_exp'] = max(int(q['years_exp']) - back, 0)
        if not q.get('birth_date') and q.get('age') is not None:
            q['age'] = float(q['age']) - back
        if pid in then:
            q['team'], q['injury_status'], y = then[pid]
            if pd.notna(y):
                q['years_exp'] = int(y)
        out[pid] = q
    return out


def roster_maxpf(client, Li, weeks):
    """Each team's MaxPF over `weeks` had it kept the roster the engine projected (no trades or pickups after W), from
    Sleeper's weekly stat lines in the league's scoring. Separates the engine's own miss from roster moves it can't see."""
    tot = np.zeros(len(Li.teams))
    for w in weeks:
        st = client.week_stats(Li.season, w)
        for t in range(len(Li.teams)):
            mine = [p for p in Li.players if p.owner == t]
            pts = np.array([sc.league_points(st.get(p.pid) or {}, Li.scoring) for p in mine])
            pos_idx = {}
            for j, p in enumerate(mine):
                pos_idx.setdefault(p.pos, []).append(j)
            pos_idx = {k: np.array(v, int) for k, v in pos_idx.items()}
            combos = count_vectors(Li.slots, {k: len(v) for k, v in pos_idx.items()})
            best, _ = best_and_started(pts[None, :], pts[None, :], pos_idx, Li.slots, combos)
            tot[t] += best[0]
    return tot


def outcome(client, L, fifth_winner_first=True):
    """What happened in a completed league-season: per roster index, MaxPF, playoffs, finish and the draft slot the
    league rule gives (fifth_winner_first: the 5th-place game's winner picks before its loser, as Season has it)."""
    lid = L['league_id']
    rs = sorted(client.rosters(lid), key=lambda r: r['roster_id'])
    idx = {r['roster_id']: i for i, r in enumerate(rs)}
    T = len(rs)
    maxpf = np.array([_f(r['settings'].get('ppts')) + _f(r['settings'].get('ppts_decimal')) / 100 for r in rs])
    br = client.winners_bracket(lid)
    field_ = {m[k] for m in br if m.get('r') == 1 for k in ('t1', 't2') if m.get(k)}
    field_ |= {m[k] for m in br if m.get('r') == 2 for k in ('t1', 't2') if m.get(k) and not m.get(f'{k}_from')}
    place = np.zeros(T, int)
    for m in br:
        if m.get('p') and m.get('w'):
            place[idx[m['w']]], place[idx[m['l']]] = m['p'], m['p'] + 1
    P = len(field_)
    po = np.array([r['roster_id'] in field_ for r in rs])
    slot = np.zeros(T, int)
    slot[po] = T + 1 - place[po]
    if fifth_winner_first and (place == 5).any() and (place == 6).any():
        i5, i6 = np.where(place == 5)[0][0], np.where(place == 6)[0][0]
        slot[i5], slot[i6] = slot[i6], slot[i5]
    outside = np.where(~po)[0]
    slot[outside[np.argsort(maxpf[outside])]] = np.arange(1, T - P + 1)
    return {'maxpf': maxpf, 'playoffs': po, 'place': place, 'slot': slot,
            'names': lg.team_names(rs, client.users(lid)), 'roster_ids': [r['roster_id'] for r in rs]}


def actual_draft(client, chain, L, rids):
    """The next season's rookie draft order by roster index (None where Sleeper has no order)."""
    nxt = [x for x in chain if x.get('previous_league_id') == L['league_id']]
    if not nxt or not nxt[0].get('draft_id'):
        return None
    d = client.get(f"draft/{nxt[0]['draft_id']}") or {}
    s2r = d.get('slot_to_roster_id') or {}
    if not s2r:
        return None
    by = {int(r): int(s) for s, r in s2r.items()}
    return np.array([by.get(r, 0) for r in rids])


def chain_for(client, username):
    uid = client.user(username)['user_id']
    season = int(client.state().get('league_season') or CURRENT_SEASON)
    todo = [x['league_id'] for x in client.user_leagues(uid, season)]
    out, seen = [], set()
    while todo:
        lid = todo.pop()
        if not lid or lid == '0' or lid in seen:
            continue
        seen.add(lid)
        L = client.league(lid)
        if L:
            out.append(L)
            todo.append(L.get('previous_league_id'))
    return out


def calibration(F, O, weeks=(0, 4, 6, 9, 11, 13)):
    """Forecast against how often it happened, pooled over the checkpoints (the same team counts once per checkpoint)."""
    D = F.merge(O, on=['league', 'season', 'team'])
    D = D[D.week.isin(weeks)].copy()
    D['p_top3'] = D[['p_slot1', 'p_slot2', 'p_slot3']].sum(axis=1)
    D['top3'], D['first'] = D.slot_rule <= 3, D.slot_rule == 1
    bins = [-0.001, 0.1, 0.3, 0.5, 0.7, 0.9, 1.001]
    out = []
    for p, y, name in (('p_playoffs', 'playoffs', 'playoffs'), ('p_top3', 'top3', 'top-3 pick'), ('p_slot1', 'first', 'No. 1 pick')):
        for b, x in D.groupby(pd.cut(D[p], bins), observed=True):
            out.append({'forecast of': name, 'bin': str(b), 'n': len(x), 'forecast': x[p].mean(), 'happened': x[y].mean()})
    return pd.DataFrame(out).round(3)


def main():
    if sys.argv[1] == '--score':
        F, O = (pd.read_csv(os.path.join(OUT, f)) for f in ('forecasts.csv.gz', 'outcomes.csv.gz'))
        pd.set_option('display.width', 250)
        print(score(F, O, int(sys.argv[2]) if len(sys.argv) > 2 else 2000).to_string())
        print(calibration(F, O).to_string(index=False))
        return
    user = sys.argv[1]
    n_sims = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    checks = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0, 4, 6, 9, 11, 13, 14]
    base = Sleeper(fetch=cached)
    now = int(base.state().get('season') or CURRENT_SEASON)
    chain = chain_for(base, user)
    done = sorted([L for L in chain if L.get('status') == 'complete'], key=lambda L: (L['name'], L['season']))
    db_now = base.players()
    matcher = usage.Matcher(usage.nfl_players())
    gsis = {pid: g for pid, p in db_now.items() if p.get('position') in ('QB', 'RB', 'WR', 'TE') and (g := matcher(pid, p))}
    rows, outs = [], []
    for L in done:
        lid, S = L['league_id'], int(L['season'])
        o = outcome(base, L)
        drafted = actual_draft(base, chain, L, o['roster_ids'])
        for i, nm in enumerate(o['names']):
            outs.append({'league': L['name'], 'season': S, 'team': nm, 'roster_id': o['roster_ids'][i],
                         'maxpf': round(float(o['maxpf'][i]), 2), 'playoffs': bool(o['playoffs'][i]),
                         'place': int(o['place'][i]), 'slot_rule': int(o['slot'][i]),
                         'slot_drafted': int(drafted[i]) if drafted is not None else None})
        for W in checks:
            t0 = time.time()
            db = then_db(db_now, S, W + 1, gsis, now)
            c = AsOf(lid, W, db)
            Li = lg.load(c, lid)
            res = simulate(Li.players, Li.teams, Li.slots, Li.sim, n_sims=n_sims, seed=1)
            sp = res.slot_probs()
            left = [w for w in range(W + 1, Li.reg_end + 1)]
            kept = roster_maxpf(c, Li, left)
            chk = None
            if W + 1 <= Li.reg_end:          # the rosters are week W+1's lists: rebuilt from stat lines vs Sleeper's points
                rs = sorted(base.rosters(lid), key=lambda r: r['roster_id'])
                _, wk = lg.rebuild_check(rs, o['names'], {W + 1: base.matchups(lid, W + 1)}, db, Li.slots, Li.reg_end,
                                         {r['roster_id']: i for i, r in enumerate(rs)})
                chk = roster_maxpf(c, Li, [W + 1]) - np.array(wk[W + 1])
            for i, t in enumerate(Li.teams):
                mp = res.maxpf[:, i]
                rows.append({'league': L['name'], 'season': S, 'week': W, 'team': o['names'][i],
                             'maxpf_mean': float(mp.mean()), 'maxpf_p10': float(np.percentile(mp, 10)),
                             'maxpf_p90': float(np.percentile(mp, 90)), 'maxpf_pit': float((mp < o['maxpf'][i]).mean()),
                             'banked': t.banked_maxpf, 'kept_roster_maxpf': float(t.banked_maxpf + kept[i]),
                             'check_week_after': float(chk[i]) if chk is not None else None,
                             'p_playoffs': float(res.playoffs[:, i].mean()),
                             'p_title': float((res.place[:, i] == 1).mean()), 'exp_slot': float(res.slot[:, i].mean()),
                             **{f'p_slot{k + 1}': float(sp[i, k]) for k in range(sp.shape[1])}})
            print(f"{L['name']} {S} week {W}: {len(Li.players)} players, {time.time() - t0:.0f}s", flush=True)
    os.makedirs(OUT, exist_ok=True)
    F, O = pd.DataFrame(rows), pd.DataFrame(outs)
    F.to_csv(os.path.join(OUT, 'forecasts.csv.gz'), index=False)
    O.to_csv(os.path.join(OUT, 'outcomes.csv.gz'), index=False)
    pd.set_option('display.width', 250)
    print(score(F, O, n_sims).to_string())
    print(calibration(F, O).to_string(index=False))


def score(F, O, n_sims):
    """Scores by checkpoint, pooled over league-seasons, each against a no-information baseline. Draft slots are scored
    against the league rule (what the engine forecasts) and, where Sleeper has it, the order the league really drafted
    in."""
    D = F.merge(O.assign(slot_drafted=O.slot_drafted.fillna(0)), on=['league', 'season', 'team'])
    out = []
    for W, g in D.groupby('week'):
        Tg = g.groupby(['league', 'season']).team.transform('count')
        y = g.playoffs.astype(float)
        base_po = g.groupby(['league', 'season']).playoffs.transform('mean')    # the share of teams that make it
        title = (g.place == 1).astype(float)
        eps = 0.5 / n_sims
        p_act = np.array([r[f'p_slot{int(r.slot_rule)}'] for _, r in g.iterrows()])
        p_real = np.array([r[f'p_slot{int(r.slot_drafted)}'] for _, r in g.iterrows() if r.slot_drafted > 0])
        out.append({
            'week': W, 'teams': len(g),
            'MaxPF miss (mean abs)': (g.maxpf_mean - g.maxpf).abs().mean(),
            'MaxPF bias': (g.maxpf_mean - g.maxpf).mean(),
            'kept-roster miss': (g.maxpf_mean - g.kept_roster_maxpf).abs().mean(),
            'kept-roster bias': (g.maxpf_mean - g.kept_roster_maxpf).mean(),
            'kept in 10-90%': ((g.kept_roster_maxpf >= g.maxpf_p10) & (g.kept_roster_maxpf <= g.maxpf_p90)).mean(),
            'in 10-90% range': ((g.maxpf >= g.maxpf_p10) & (g.maxpf <= g.maxpf_p90)).mean(),
            'playoffs Brier': ((g.p_playoffs - y) ** 2).mean(),
            'playoffs Brier, coin': ((base_po - y) ** 2).mean(),
            'title Brier': ((g.p_title - title) ** 2).mean(),
            'title Brier, 1/12': ((1 / Tg - title) ** 2).mean(),
            'slot log score': np.log(np.clip(p_act, eps, 1)).mean(),
            'slot log score, uniform': np.log(1 / Tg).mean(),
            'slot log score, real drafts': np.log(np.clip(p_real, eps, 1)).mean() if len(p_real) else np.nan,
            'slot miss (mean abs)': (g.exp_slot - g.slot_rule).abs().mean(),
            'slot miss, middle': (((Tg + 1) / 2) - g.slot_rule).abs().mean(),
        })
    return pd.DataFrame(out).set_index('week').round(3)


if __name__ == '__main__':
    main()
