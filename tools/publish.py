"""Run the projections for a set of Sleeper leagues and write JSON for the hub page: latest.json (this season's pick
odds, next season's, each team's MaxPF by week, the check against Sleeper's Max PF) and history.json (one snapshot per
run, so the page can show how the odds moved). A league that fails keeps its previous numbers, with the error recorded.

usage: python3 -I tools/publish.py <config.json> <out_dir> [--mock <dir>] [--games-csv <file>] [--usage-dir <dir>]

config.json: {"username": "sleeper name", "leagues": ["optional league ids"], "sims": 4000, "seed": 1,
              "fifth_place_winner_first": true}
Without "leagues", every dynasty league the user has this season is used (all of them if none is marked dynasty).
"fifth_place_winner_first" (default true): the 5th-place game's winner picks before its loser in the next rookie draft;
false: playoff teams pick strictly by finish. The leagues decide it each year; a {"league id or name": true/false}
object sets it per league.
"""
import argparse
import datetime as dt
import json
import os
import sys
import traceback

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf import league as lg
from maxpf import nextseason as ns
from maxpf.report import playoff_scenarios, standings, week_grid
from maxpf.sim import simulate
from maxpf.board import at_my_picks
from maxpf.tank import sell_list
from maxpf.sleeper import Sleeper, BASE

KEEP_HISTORY = 400


def mock_client(d):
    def fetch(url):
        p = os.path.join(d, url.replace(BASE, '').strip('/').replace('/', '_') + '.json')
        if not os.path.exists(p):
            return {} if ('stats' in url or url.endswith('players/nfl') or '/user/' in url and url.count('/') <= 5) else []
        with open(p) as f:
            return json.load(f)
    return Sleeper(fetch)


def r3(x):
    return round(float(x), 3)


def rows_now(L, res):
    sp = res.slot_probs()
    out = []
    for i, t in enumerate(L.teams):
        mp = res.maxpf[:, i]
        owner = L.picks.get((L.season + 1, 1, i))
        out.append({'i': i, 'team': t.name, 'exp_pick': r3(res.slot[:, i].mean()), 'p1': r3(sp[i, 0]), 'top3': r3(sp[i, :3].sum()),
                    'playoffs': r3(res.playoffs[:, i].mean()), 'title': r3((res.place[:, i] == 1).mean()), 'proj': round(float(mp.mean()), 1),
                    'lo': round(float(np.percentile(mp, 10)), 1), 'hi': round(float(np.percentile(mp, 90)), 1),
                    'banked': round(t.banked_maxpf, 1),
                    'record': f"{int(t.wins)}-{int(t.losses)}" + (f"-{int(t.ties)}" if t.ties else ''),
                    'owner_1st': L.teams[owner].name if owner is not None else None})
    return out, [[r3(v) for v in row] for row in sp]


def rows_next(L, rn, res, nr):
    sp = rn.slot_probs()
    change = float(rn.maxpf.mean() - res.maxpf.mean())
    out = []
    for i, t in enumerate(L.teams):
        mp = rn.maxpf[:, i]
        owner = L.picks.get((L.season + 2, 1, i))
        out.append({'i': i, 'team': t.name, 'exp_pick': r3(rn.slot[:, i].mean()), 'p1': r3(sp[i, 0]), 'top3': r3(sp[i, :3].sum()),
                    'playoffs': r3(rn.playoffs[:, i].mean()), 'title': r3((rn.place[:, i] == 1).mean()),
                    'lo': round(float(np.percentile(mp, 10)), 1), 'hi': round(float(np.percentile(mp, 90)), 1),
                    **ns.scoring_split(rn, nr, i),
                    'vs_league': round(float(mp.mean() - res.maxpf[:, i].mean() - change), 1),
                    'owner_1st': L.teams[owner].name if owner is not None else None})
    return out, [[r3(v) for v in row] for row in sp]


def local_files(d):
    """fetch(url) -> bytes from a folder holding copies of the downloads (tests)."""
    return None if not d else (lambda url: open(os.path.join(d, os.path.basename(url)), 'rb').read())


def fifth_rule(setting, lid, name):
    """The config's fifth_place_winner_first for one league: a bool for every league, or {league id or name: bool}."""
    if isinstance(setting, dict):
        v = setting.get(lid, setting.get(name, True))
        return bool(True if v is None else v)
    return True if setting is None else bool(setting)


def run_league(c, lid, user_id, sims, seed, games_csv, usage_dir=None, fifth=None, public=False, season_values=None):
    if public and not user_id:
        raise ValueError('Missing Desk owner')
    fetch_csv = (lambda: open(games_csv).read()) if games_csv else None
    L = lg.load(c, lid, fetch_csv=fetch_csv, fetch_bytes=local_files(usage_dir),
                public_owner=user_id if public else None)
    L.sim.fifth_winner_first = fifth_rule(fifth, lid, L.name)
    if L.playoff_teams >= 6:
        L.notes.insert(0, 'Draft order: the 5th-place game’s winner picks before its loser.' if L.sim.fifth_winner_first
                       else 'Draft order: playoff teams strictly by finish, so the 5th-place game’s loser picks before '
                            'its winner.')
    capture = [] if public and season_values is not None and L.season == 2026 else None
    participation = [] if capture is not None else None
    res = simulate(L.players, L.teams, L.slots, L.sim, n_sims=sims, seed=seed, capture=capture,
                   participation=participation)
    me = None
    for i, r in enumerate(sorted(c.rosters(lid), key=lambda r: r.get('roster_id', 0))):
        if user_id and (r.get('owner_id') == user_id or user_id in (r.get('co_owners') or [])):
            me = i
    if capture is not None:
        # Never feed current-season display values back to any fit or simulation.
        try:
            from tools import typical, season_value
            chart = typical.build(L, c, capture, participation)
            season_values[lid] = chart
            # Owner context is optional. It depends on weekly projections and
            # the real schedule. Neither may block or alter the production chart.
            if me is not None:
                chart["ownerSwing"] = season_value.build(
                    L, c, capture, statuses=season_value.game_status(L), viewer=me)
        except Exception:
            traceback.print_exc()
        finally:
            capture.clear()
            participation.clear()
    now_rows, now_probs = rows_now(L, res)
    out = {'id': lid, 'name': L.name, 'season': L.season, 'last_scored': L.last_scored, 'reg_end': L.reg_end,
           'reg_left': list(L.sim.reg_weeks), 'playoff_teams': L.playoff_teams, 'slots': L.slots.label(), 'notes': L.notes,
           'me': me, 'teams': [t.name for t in L.teams], 'sims': sims,
           'now': {'rows': now_rows, 'probs': now_probs, 'mine': my_picks(L, res.slot, L.season + 1, me)},
           'draft_rounds': L.draft_rounds, 'fifth_winner_first': L.sim.fifth_winner_first}
    # the tank sell list for this season's draft, while trades are still open (Sleeper's trade deadline is the last week
    # a trade can go through); a failure leaves the rest alone
    try:
        deadline = int(((c.league(lid) or {}).get('settings') or {}).get('trade_deadline') or 0)
    except Exception:
        deadline = 0
    out['trade_deadline'] = deadline or None
    if me is not None and L.sim.reg_weeks and L.last_scored < deadline:
        try:
            tk = sell_list(L, L.players, me, lambda q: simulate(q, L.teams, L.slots, L.sim, n_sims=sims, seed=seed), L.season + 1)
            out['now']['tank'] = with_ktc(tk, L.name, me)
        except Exception as e:
            out['now']['tank_error'] = f'{type(e).__name__}: {e}'
            traceback.print_exc()
    # how many QBs, RBs, WRs and TEs each team holds (taxi and IR as the model counts them), for fit/calibrate_levels.py
    cnt = [{p: 0 for p in ('QB', 'RB', 'WR', 'TE')} for _ in L.teams]
    for r in L.raw:
        if r['pos'] in cnt[r['owner']]:
            cnt[r['owner']][r['pos']] += 1
    out['roster_counts'] = cnt
    # every rostered QB, RB, WR and TE with its owner (an index into teams), and who owns the next three drafts' picks,
    # for pages that value whole rosters (fit/ktc/roster_titles.py)
    fin = lambda x: round(float(x), 1) if x is not None and np.isfinite(x) else None
    out['rosters'] = [{'pid': r['pid'], 'gsis': r.get('gsis'), 'name': r['name'], 'pos': r['pos'], 'nfl': r['team'] or 'FA',
                       'owner': r['owner'], 'age': fin(r['age']), 'yexp': r['yexp'], 'status': r['status'] or '',
                       'ir': bool(r.get('ir')), 'taxi': bool(r.get('taxi'))} for r in L.raw]
    out['pick_owners'] = lg.pick_inventory(L.season, L.draft_rounds, len(L.teams), L.picks)
    # the season's trades, newest first, for the trade-check page's examples (fit/ktc/roster_titles.py); a failure here
    # leaves the rest of the league's numbers alone
    try:
        out['trades'] = season_trades(c, lid)
    except Exception as e:
        out['trades_error'] = f'{type(e).__name__}: {e}'
        traceback.print_exc()
    # MaxPF by week, by team: weeks played rebuilt from Sleeper's player points (Sleeper reports only the season total),
    # weeks left the simulations' average (`live`: the week under way, its final games as scored); maxpf[i][k] is team
    # i's MaxPF in weeks[k]
    weeks, played, grid = week_grid(L, res)
    out['weekly'] = {'weeks': weeks, 'played': played, 'live': L.live_week,
                     'maxpf': [[round(float(v), 1) for v in row] for row in grid]}
    # playoff scenarios while regular-season weeks are left: the standings (record and points for, the week under way's
    # points so far, who each team still plays), and for each team in the hunt, each way its own games can go and the
    # other games that move its chances most (maxpf.report.playoff_scenarios)
    if L.sim.reg_weeks:
        try:
            sc = playoff_scenarios(L, res)
            out['scenarios'] = {'standings': standings(L, res), 'live': L.live_week, 'median': bool(L.sim.median_win),
                                'divisions': L.sim.division is not None, **sc}
        except Exception as e:
            out['scenarios_error'] = f'{type(e).__name__}: {e}'
            traceback.print_exc()
    ck = L.check
    out['check'] = {'weeks': int(ck.attrs.get('weeks', 0)), 'max_gap': round(float(ck['Gap'].abs().max()), 2) if len(ck) else None,
                    'rows': [{'team': a, 'sleeper': float(b), 'rebuilt': float(cc), 'gap': float(g)}
                             for a, b, cc, g in zip(ck['Team'], ck['Sleeper Max PF'], ck['Rebuilt'], ck['Gap'])]}
    return project_next(L, res, out, me, sims, seed, require_payout=public)


def project_next(L, res, out, me, sims, seed, require_payout=False):
    """Run the draft, season and paired sale scenarios from one frozen input."""
    try:
        path = os.path.join(ROOT, 'data', f'rookies_{L.season + 1}.csv')
        board = pd.read_csv(path) if os.path.exists(path) else None
        op = os.path.join(ROOT, 'data', f'prospect_model_{L.season + 1}.csv')
        own = pd.read_csv(op) if os.path.exists(op) else None           # your picks go down your own board
        if ns.payout_board(own, L.format):
            if require_payout and (not ns.is_consensus(board)
                                   or not np.isfinite(ns.own_titles(board, own, L.format)).any()):
                raise ValueError("No consensus players with matching payout values")
            out['board_unit'] = 'payout37'
        elif require_payout:
            raise ValueError("Desk requires the payout board for this format")
        # who is likely there at each of your picks in the coming draft (maxpf/board.py)
        try:
            out['now']['board'] = at_my_picks(L, res.slot, board, own, me, seed=seed)
        except Exception as e:
            out['now']['board_error'] = f'{type(e).__name__}: {e}'
            traceback.print_exc()
        players, info, note = ns.build(L, res.slot, board, seed=seed, me=me, own=own)
        rn = ns.simulate_next(L, players, sims, seed=seed)
        nr = ns.simulate_next(L, players, sims, seed=seed, without_rookies=True) if board is not None and len(board) else None
        rows, probs = rows_next(L, rn, res, nr)
        limits = getattr(L, 'roster_limits', None)
        out['next'] = {'rows': rows, 'probs': probs, 'mine': my_picks(L, rn.slot, L.season + 2, me),
                       'roster_limits': {k: getattr(limits, k) for k in ('active', 'taxi', 'reserve')} if limits else None,
                       'learn_starters': True,
                       'note': note or f'No {L.season + 1} rookie board, so rookies are left out.',
                       'board': ns.board_label(board) or None,
                       'for_me': ns.rookie_adds(L, players, me, n_sims=min(sims, 2000), seed=seed, own=own) if me is not None else {}}
    except Exception as e:
        out['next'] = {'error': f'{type(e).__name__}: {e}'}
        traceback.print_exc()
        return out
    # whether and how to tank next season: each player's sale on its own, then sold together (maxpf/tank.py)
    if me is not None:
        try:
            tk = sell_list(L, players, me, lambda q: ns.simulate_next(L, q, sims, seed=seed), L.season + 2,
                           waiver_ids={p.pid for p in players if p.owner == me and p.nfl_team == 'WAIVER'})
            out['next']['tank'] = with_ktc(tk, L.name, me)
        except Exception as e:
            out['next']['tank_error'] = f'{type(e).__name__}: {e}'
            traceback.print_exc()
    return out


KTC_REDUX = os.path.join(ROOT, 'fit', 'ktc', 'current', 'roster_titles.json')


def with_ktc(tk, league_name, me, path=KTC_REDUX):
    """The sell list with each player's KTC Redux values (fit/ktc/current/roster_titles.json, rebuilt every Wednesday):
    his value points over 2027-31 (t5) and the part after next season (later: the seasons a fair return has to cover), and
    on the ladder the later seasons sold so far. Players it doesn't list, or a missing file, get none."""
    try:
        lg = next(x for x in json.load(open(path))['leagues'] if x['name'] == league_name)
    except Exception:
        return tk
    first = tk['season'] - 1                                   # the season the sale makes him miss
    yrs = lg['years']
    vals = {}
    for p in lg['players']:
        if p['o'] == me and p['p'] != 'PICK' and p.get('t'):
            vals[(p['n'], p['p'])] = {'t5': p.get('t5'), 'later': round(sum(v for y, v in zip(yrs, p['t']) if y > first), 2),
                                      'k': p.get('k')}
    sold = 0.0
    by_name = {}
    for z in tk.get('rows', []):
        v = vals.get((z['player'], z['pos']))
        if v:
            z.update(v)
        by_name[z['player']] = z
    for s in tk.get('ladder', []):
        sold += (by_name.get(s['add']) or {}).get('later') or 0.0
        s['later_sold'] = round(sold, 1)
    tk['ktc_asof'] = json.load(open(path)).get('built')
    return tk


def season_trades(c, lid, rounds=range(0, 19), keep=40):
    """Completed trades in the league's season, newest first: when, the teams (indexes into teams, by roster id as
    everywhere here), each player who moved (Sleeper id, name, position, to and from) and each draft pick (season,
    round, its original team, to and from)."""
    rid = {r['roster_id']: i for i, r in enumerate(sorted(c.rosters(lid), key=lambda r: r.get('roster_id', 0)))}
    db = c.players()
    out, seen = [], set()
    for rnd in rounds:
        for t in c.transactions(lid, rnd):
            if t.get('type') != 'trade' or t.get('status') != 'complete' or t.get('transaction_id') in seen:
                continue
            seen.add(t.get('transaction_id'))
            adds, drops = t.get('adds') or {}, t.get('drops') or {}
            moves = []
            for pid, to in adds.items():
                p = db.get(str(pid)) or {}
                name = p.get('full_name') or ' '.join(x for x in (p.get('first_name'), p.get('last_name')) if x) or str(pid)
                moves.append({'pid': str(pid), 'name': name, 'pos': p.get('position') or '', 'to': rid.get(to), 'from': rid.get(drops.get(pid))})
            picks = [{'season': int(d['season']), 'round': int(d['round']), 'orig': rid.get(d.get('roster_id')),
                      'to': rid.get(d.get('owner_id')), 'from': rid.get(d.get('previous_owner_id'))} for d in (t.get('draft_picks') or [])]
            when = dt.datetime.fromtimestamp((t.get("status_updated") or t.get("created") or 0) / 1000, dt.timezone.utc)
            out.append({'when': when.strftime('%Y-%m-%d'), 'ts': int(when.timestamp()), 'week': t.get('leg'),
                        'teams': sorted({rid[r] for r in (t.get('roster_ids') or []) if r in rid}), 'moves': moves, 'picks': picks})
    out.sort(key=lambda z: -z['ts'])
    return out[:keep]


def my_picks(L, slot, season, me):
    """The picks `me` owns in `season`'s rookie draft, with where each lands (slot: (n_sims, T) draft slots of the
    original teams), and who owns me's own 1st."""
    if me is None:
        return None
    T = len(L.teams)
    snake = getattr(L, 'draft_type', 'linear') == 'snake'
    picks = []
    for rd in range(1, L.draft_rounds + 1):
        for o in range(T):
            if L.picks.get((season, rd, o), o) == me:
                x = T + 1 - slot[:, o] if snake and rd % 2 == 0 else slot[:, o]     # a snake runs even rounds backward
                picks.append({'round': rd, 'from': L.teams[o].name, 'own': o == me, 'exp': r3(x.mean()),
                              'p1': r3((x == 1).mean()), 'top3': r3((x <= 3).mean())})
    owner = L.picks.get((season, 1, me), me)
    return {'picks': picks, 'own_1st_owner': None if owner == me else L.teams[owner].name}


def snapshot(at, d):
    """Keep pick chart columns 0–3 stable. Older runs can lack either odds column."""
    s = {'at': at, 'week': d['last_scored'], 'season': d['season']}
    for period in ('now', 'next'):
        if 'rows' in d.get(period, {}):
            s[period] = {
                r['team']: [r['exp_pick'], r['top3'], r['p1'], r['proj'], r.get('playoffs'), r.get('title')]
                for r in d[period]['rows']
            }
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('config'); ap.add_argument('out')
    ap.add_argument('--mock'); ap.add_argument('--games-csv'); ap.add_argument('--usage-dir')
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    # Companion file keeps the existing hub workflow and its trigger path intact.
    companion = os.path.join(os.path.dirname(a.config), "desk.json")
    if os.path.isfile(companion):
        with open(companion) as f:
            cfg.update(dynasty_desk=True, leagues=json.load(f)["leagues"])
    if cfg.get("dynasty_desk"):
        from tools import desk
        desk.validate_config(cfg)
    c = mock_client(a.mock) if a.mock else Sleeper()
    sims, seed = int(cfg.get('sims', 4000)), int(cfg.get('seed', 1))
    user_id = None
    leagues = list(cfg.get('leagues') or [])
    if cfg.get('username'):
        u = c.user(cfg['username'])
        user_id = (u or {}).get('user_id')
        if not leagues and user_id:
            season = int(cfg.get('season') or c.state().get('season') or dt.date.today().year)
            mine = c.user_leagues(user_id, season)
            dyn = [x for x in mine if int((x.get('settings') or {}).get('type') or 0) == 2]
            leagues = [x['league_id'] for x in (dyn or mine)]
    if not leagues:
        sys.exit('No leagues to run: set "leagues" or a "username" with leagues this season.')
    os.makedirs(a.out, exist_ok=True)
    p_latest, p_hist = os.path.join(a.out, 'latest.json'), os.path.join(a.out, 'history.json')
    prev = json.load(open(p_latest)) if os.path.exists(p_latest) else {'leagues': []}
    prev_by_id = {d['id']: d for d in prev.get('leagues', [])}
    hist = json.load(open(p_hist)) if os.path.exists(p_hist) else {}
    if cfg.get("dynasty_desk"):
        hist = {k: v for k, v in hist.items() if k in desk.LEAGUES}
    at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    out, failures = [], 0
    season_values = {}
    for lid in leagues:
        print('league', lid, flush=True)
        try:
            d = run_league(c, lid, user_id, sims, seed, a.games_csv, a.usage_dir, cfg.get('fifth_place_winner_first'), public=cfg.get('dynasty_desk'),
                           season_values=season_values)
            d['updated'] = at
            d['error'] = None
            h = hist.setdefault(lid, [])
            snap = snapshot(at, d)
            if cfg.get("dynasty_desk"):
                from copy import deepcopy
                h = deepcopy(h)
                desk.rename_history(h, prev_by_id.get(lid, {}).get("teams", []), d["teams"])
            if h and h[-1]['week'] == snap['week'] and h[-1]['at'][:10] == at[:10]:
                h[-1] = snap                                   # same week, same day: replace
            else:
                h.append(snap)
            hist[lid] = h[-KEEP_HISTORY:]
        except Exception as e:
            failures += 1
            traceback.print_exc()
            d = dict(prev_by_id.get(lid, {'id': lid, 'name': lid}))
            d['error'] = f'{type(e).__name__}: {e}'
            d['error_at'] = at
        out.append(d)
    data = {"generated": at, "username": cfg.get("username"), "leagues": out}
    if cfg.get("dynasty_desk"):
        desk.public_run(data, hist, a.out, season_values=season_values)
    else:
        json.dump(data, open(p_latest, 'w'), separators=(',', ':'))
        json.dump(hist, open(p_hist, 'w'), separators=(',', ':'))
    print(f'wrote {p_latest} and {p_hist}; {len(out) - failures} of {len(out)} leagues updated')
    if cfg.get("dynasty_desk") and any(
            d.get("season") == 2026 and not d.get("error") and d["id"] not in season_values for d in out):
        sys.exit("Season display unavailable. Core MaxPF reports still saved.")
    if failures == len(out):
        sys.exit(1)


if __name__ == '__main__':
    main()
