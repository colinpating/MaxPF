"""Turn a Sleeper league into simulator inputs: banked MaxPF and standings, each rostered player's level and
availability, the remaining schedule, byes and the playoff format. Also rebuilds past weeks' MaxPF from Sleeper's own
weekly points, to check the lineup rules and which players count against Sleeper's Max PF."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .roster import Limits
from . import model
from . import schedule as nfl_schedule
from . import scoring as sc
from . import usage
from .lineup import parse_slots, count_vectors, best_and_started, CORE, SOLO
from .sim import Player, Team, Season

LISTED = ('Questionable', 'Doubtful', 'Out', 'IR', 'PUP', 'Sus', 'NA', 'DNR', 'COV')


@dataclass
class LeagueInputs:
    league_id: str
    name: str
    season: int
    players: list
    teams: list
    slots: object
    sim: Season
    last_scored: int
    reg_end: int
    playoff_teams: int
    table: pd.DataFrame                         # one row per rostered player
    check: pd.DataFrame                         # rebuilt MaxPF vs Sleeper's, per team
    picks: dict = field(default_factory=dict)   # (season, round, original roster index) -> current owner index
    notes: list = field(default_factory=list)
    raw: list = field(default_factory=list)     # per rostered player: history, this season, age, ... (next-season step)
    M: dict = field(default_factory=dict)       # position averages used this season (last season's pool)
    M_now: dict = field(default_factory=dict)   # this season's pool averages so far (next season's M)
    waiver_next: dict = field(default_factory=dict)  # next-season level of the best unrostered players, by position
    draft_rounds: int = 4
    draft_type: str = 'linear'                  # the league's last rookie draft: 'linear' or 'snake'
    scoring: dict = field(default_factory=dict)
    format: dict = field(default_factory=dict)  # superflex, TE premium
    fa_raw: list = field(default_factory=list)  # the unrostered players behind waiver_next, shaped like raw
    fetch: object = None                        # fetch(url) -> bytes and fetch_csv() -> NFL games CSV, as load got them
    fetch_csv: object = None
    week_maxpf: dict = field(default_factory=dict)  # completed regular-season week -> each team's MaxPF that week,
                                                    # rebuilt from Sleeper's player points (Sleeper reports only totals)
    roster_limits: Limits = None
    live_week: int = None                       # the week under way, if some of its games are final (they count as scored)
    # Only next season applies cutdown. This year's actual roster and bank stay intact.
    # Opponents use the same public consensus order as the pick report.
    adjust_opponents: bool = False


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def team_names(rosters, users):
    by_id = {u.get('user_id'): u for u in users}
    out = []
    for r in rosters:
        u = by_id.get(r.get('owner_id')) or {}
        name = ((r.get('metadata') or {}).get('team_name') or (u.get('metadata') or {}).get('team_name')
                or u.get('display_name') or f"Team {r.get('roster_id')}")
        out.append(str(name).strip())
    return out


def playoff_rounds(start, n_teams, round_type):
    """Weeks of each playoff round. Sleeper: 0 = one week per round, 1 = two-week final, 2 = two weeks per round."""
    n_rounds = max(1, int(np.ceil(np.log2(max(n_teams, 2)))))
    rounds, w = [], start
    for r in range(n_rounds):
        two = round_type == 2 or (round_type == 1 and r == n_rounds - 1)
        rounds.append([w, w + 1] if two else [w])
        w += 2 if two else 1
    return rounds


def fantasy_position(p):
    """Use a single scoring position. Sleeper may list a WR as DB or an RB as FB."""
    primary = p.get('position')
    if primary in model.SUPPORTED:
        return primary
    eligible = p.get('fantasy_positions') or []
    return next((pos for pos in eligible if pos in model.SUPPORTED),
                primary or (eligible[0] if eligible else None))


def player_info(pid, db):
    p = db.get(pid) or {}
    pos = fantasy_position(p)
    if not p and pid.isalpha() and len(pid) <= 4:
        pos = 'DEF'
    team = (p.get('team') or (pid if pos == 'DEF' else '')) or ''
    name = p.get('full_name') or ' '.join(x for x in (p.get('first_name'), p.get('last_name')) if x) or pid
    if pos == 'DEF':
        name = f'{team} DEF'
    return pos, team, name, p


def age_at(p, season):
    bd = p.get('birth_date')
    if bd:
        try:
            y, m, d = (int(x) for x in str(bd)[:10].split('-'))
            return (date(season, 9, 1) - date(y, m, d)).days / 365.25
        except ValueError:
            pass
    a = p.get('age')
    return _f(a, np.nan) if a is not None else np.nan


def last_scored_week(league, state):
    S = int(league.get('season') or 0)
    st = league.get('settings') or {}
    if st.get('last_scored_leg') is not None:
        return int(st['last_scored_leg'])
    if league.get('status') == 'complete' or int(state.get('season') or S) > S:
        return 18
    if state.get('season_type') == 'regular' and int(state.get('season') or 0) == S:
        return max(int(state.get('week') or 1) - 1, 0)
    return 0


GAME_HOURS = 4          # a game counts as final this long after kickoff (overtime included)
HALF_PRE = {**usage.HALF_PPR, 'fum_lost': -2}   # half-PPR, as fit/fit_role.py scores Sleeper's projections (deep-bench roles)
QB_TEAMS_MIN = 24       # NFL teams with a starting QB in Sleeper's week-1 projections for QB roles to be used (32 complete)


def live_games(client, league_id, S, week, fetch_csv=None, now=None):
    """A week under way: (Sleeper's matchups for it, kickoffs by NFL team, the teams whose games are final). Empty
    unless Sleeper already has points for the week and at least one game is over."""
    if week > 18:
        return [], {}, set()
    mups = client.matchups(league_id, week) or []
    if not any(_f(v) for m in mups for v in (m.get('players_points') or {}).values()):
        return [], {}, set()
    try:
        kick = nfl_schedule.kickoffs(S, week, fetch_csv=fetch_csv)
    except Exception:                       # no schedule: can't tell which games are over
        return [], {}, set()
    now = now or datetime.now(timezone.utc)
    done = {t for t, k in kick.items() if now >= k + timedelta(hours=GAME_HOURS)}
    return (mups, kick, done) if done else ([], {}, set())


def line_games(client, season, totals, check):
    """Each player's games with a stat line in a finished season (scoring.stat_line: a game as the player model counts
    one), from Sleeper's weekly stats. None when the weekly stats aren't there or look incomplete: for the players in
    check (QBs, RBs, WRs, TEs), under 70% of Sleeper's own count of games, against 83-86% in 2020-2025. Sleeper's own
    count stands then."""
    if not totals:
        return None
    count = {}
    for w in range(1, 19):
        for pid, x in (client.week_stats(season, w, final=True) or {}).items():
            if sc.stat_line(x):
                count[pid] = count.get(pid, 0) + 1
    gp = sum(sc.games(x) for pid, x in totals.items() if pid in check)
    line = sum(min(count.get(pid, 0), sc.games(x)) for pid, x in totals.items() if pid in check)
    return count if gp > 0 and line >= 0.7 * gp else None


FUTURE_DRAFTS = 3  # Sleeper's tradable horizon, independent of the two simulated orders


def pick_transfers(transfers, season, rid_index):
    """Use the current owner, not the previous owner in the chain of trades."""
    picks = {}
    for t in transfers:
        year = int(t['season'])
        if season < year <= season + FUTURE_DRAFTS:
            key = year, int(t['round']), rid_index[t['roster_id']]
            owner = rid_index[t['owner_id']]
            if picks.setdefault(key, owner) != owner:
                raise ValueError('Conflicting owners for a future pick')
    return picks


def pick_inventory(season, rounds, teams, transfers):
    return [{'season': s, 'round': rd, 'from': o, 'owner': transfers.get((s, rd, o), o)}
            for s in range(season + 1, season + FUTURE_DRAFTS + 1)
            for rd in range(1, rounds + 1) for o in range(teams)]


def super_dynasty(league):
    return league.get('name') == 'Super Dynasty' and 'SUPER_FLEX' in (league.get('roster_positions') or [])


def forecast_scoring(league):
    """Use Super Dynasty's long-term catch rule throughout the model. Keep banked Sleeper results."""
    scoring = league.get('scoring_settings') or {}
    if super_dynasty(league):
        return dict(scoring, rec=0.5, bonus_rec_te=0.5)
    return scoring


def load(client, league_id, include_ir=None, fetch_csv=None, progress=lambda msg: None, fetch_bytes=None, now=None, public_owner=None):
    """fetch_csv() -> NFL games CSV text and fetch_bytes(url) -> bytes replace the downloads in tests; now (UTC) says
    which of a week under way's games are final (default: the clock)."""
    league = client.league(league_id)
    if not league:
        raise RuntimeError(f'League {league_id} not found on Sleeper.')
    state = client.state()
    S = int(league['season'])
    st = league.get('settings') or {}
    notes = []
    slots = parse_slots(league.get('roster_positions') or [])
    if slots.unsupported:
        notes.append(f"Slots this tool can't fill are left empty: {', '.join(sorted(set(slots.unsupported)))}.")
    scoring = forecast_scoring(league)

    use_te_rule = super_dynasty(league)

    def points(stats, pos):
        # Some weekly projections omit the position-specific copy of receptions.
        if use_te_rule and pos == 'TE' and stats and 'rec' in stats:
            stats = dict(stats, bonus_rec_te=stats['rec'])
        return sc.league_points(stats, scoring)

    pws = int(st.get('playoff_week_start') or 15)
    reg_end = pws - 1
    start_week = int(st.get('start_week') or 1)
    last = last_scored_week(league, state)
    P = int(st.get('playoff_teams') or 6)
    rounds = playoff_rounds(pws, P, int(st.get('playoff_round_type') or 0))
    if int(st.get('divisions') or 0) > 1:
        notes.append('Division winners get playoff spots and the top seeds, as Sleeper does.')
    if int(st.get('playoff_seed_type') or 0):
        notes.append("This league re-seeds or uses another playoff seeding; the bracket here doesn't re-seed.")

    progress('Rosters and players')
    rosters = sorted(client.rosters(league_id), key=lambda r: r.get('roster_id', 0))
    if public_owner is None:
        names = team_names(rosters, client.users(league_id))
    else:
        from .desk_names import LEAGUES, labels
        if league_id in LEAGUES:
            names = labels(league_id, rosters, client.users(league_id), public_owner)
        else:
            names = ['cpdodger' if public_owner == r.get('owner_id') or public_owner in (r.get('co_owners') or [])
                     else f'Team {i + 1}' for i, r in enumerate(rosters)]
            if names.count('cpdodger') != 1:
                raise ValueError('Cannot identify the Desk roster')
    rid_index = {r['roster_id']: i for i, r in enumerate(rosters)}
    db = client.players()

    progress('Past seasons')
    past = {j: client.season_stats(S - j, final=True) for j in (1, 2, 3)}
    # Games count as the player model counts them, with a stat line: Sleeper counts a special-teams snap as a game
    # played, which would put a deep-bench player's points per game and games played on another footing than the fit's
    core_ids = {pid for pid, p in db.items() if fantasy_position(p) in CORE}
    past_lines = {j: line_games(client, S - j, past[j], core_ids) for j in (1, 2, 3)}

    def past_games(j, pid, pos, x):
        """Games in season S - j (K and DEF: Sleeper's count)."""
        g = sc.games(x)
        if g > 0 and pos in CORE and past_lines[j] is not None:
            g = min(g, past_lines[j].get(pid, 0))
        return g

    def played(x, pos):
        """A game this season, counted as the player model counts one."""
        return bool(x) and (sc.stat_line(x) if pos in CORE else sc.games(x) > 0)
    done_weeks = list(range(start_week, min(last, 18) + 1))
    progress('This season, week by week')
    weekly = {w: client.week_stats(S, w, final=(w < last)) for w in done_weeks}
    mups_done = {w: client.matchups(league_id, w, final=(w < last)) for w in done_weeks}
    # the week under way: its final games count as scored (and in players' levels); the rest of it is simulated
    live_week = max(last + 1, start_week)
    mups_live, kick_live, done_live = live_games(client, league_id, S, live_week, fetch_csv=fetch_csv, now=now)
    if done_live:
        weekly[live_week] = client.week_stats(S, live_week, final=False)
    else:
        live_week = None
    level_weeks = done_weeks + ([live_week] if live_week else [])

    def counted(w, team):                     # weeks whose game this NFL team has finished
        return w != live_week or team in done_live

    # position averages (M) in this league's scoring: last season's rostered-level pool
    pool_n = model.params()['pool_n']
    M = {}
    rows = []
    for pid, x in (past[1] or {}).items():
        pos, _, _, _ = player_info(pid, db)
        g = past_games(1, pid, pos, x)
        if pos in CORE and g >= 4:
            rows.append((pos, points(x, pos) / g))
    pm = pd.DataFrame(rows, columns=['pos', 'ppg'])
    for pos in CORE:
        v = pm[pm.pos == pos].ppg.nlargest(pool_n[pos])
        M[pos] = float(v.mean()) if len(v) else {'QB': 17.0, 'RB': 10.5, 'WR': 10.0, 'TE': 7.5}[pos]

    # K and DEF: Sleeper's own weekly points for whoever rostered them
    solo_pts = {}
    for w, mu in mups_done.items():
        for m in mu or []:
            for pid, pts in (m.get('players_points') or {}).items():
                pos = player_info(pid, db)[0]
                if pos in SOLO:
                    solo_pts.setdefault(pid, {})[w] = _f(pts)
    for pos in SOLO:
        lv = [np.mean(list(v.values())) for pid, v in solo_pts.items() if player_info(pid, db)[0] == pos and len(v) >= 2]
        M[pos] = float(np.mean(sorted(lv)[-12:])) if lv else (8.0 if pos == 'K' else 7.0)

    progress('Byes')
    final_wk = None
    try:
        bye = nfl_schedule.byes(S, fetch_csv=fetch_csv)
        final_wk = nfl_schedule.final_week(S, fetch_csv=fetch_csv)
    except Exception as e:  # schedule not reachable: no byes
        bye = {}
        notes.append(f'NFL schedule unavailable ({e}); bye weeks are ignored.')
    if not bye:
        notes.append(f'No {S} NFL schedule found; bye weeks are ignored.')

    # which players count: Sleeper scores Max PF from each week's matchup player list. Rebuild past weeks from those
    # lists (to check the lineup rules), and see whether IR and taxi players are on the latest list.
    reserve_ids = {pid for r in rosters for pid in (r.get('reserve') or [])}
    taxi_ids = {pid for r in rosters for pid in (r.get('taxi') or [])}
    check, week_maxpf = rebuild_check(rosters, names, mups_done, db, slots, reg_end, rid_index)
    listed_now = set()
    for w in sorted(mups_done, reverse=True)[:1]:
        listed_now = {pid for m in mups_done[w] or [] for pid in (m.get('players') or [])}
    def on_lists(ids):
        return None if not ids or not listed_now else len(ids & listed_now) / len(ids) >= 0.5
    ir_listed, taxi_listed = on_lists(reserve_ids), on_lists(taxi_ids)
    if include_ir is None:
        include_ir = True if ir_listed is None else ir_listed
    include_taxi = True if taxi_listed is None else taxi_listed
    if ir_listed is not None:
        notes.append(f"IR players {'are' if ir_listed else 'are not'} on Sleeper's weekly lists, so they "
                     f"{'count' if include_ir else 'are left out'} here.")
    if taxi_listed is False:
        notes.append("Taxi players aren't on Sleeper's weekly lists, so they're left out here (check the rebuild table).")

    # usage-based expected points this season (nflverse ffopportunity) and NFL draft slots (for rookies' levels)
    progress('Usage-based expected points')
    luck_w, nfl_picks, use_x = {}, {}, False
    if last:
        try:
            luck_w = usage.weekly_luck(S, scoring, fetch=fetch_bytes)
            use_x = bool(luck_w)
        except Exception as e:  # file not reachable: levels lean on points alone (the fallback fit)
            notes.append(f'Usage-based expected points unavailable ({type(e).__name__}); levels use points scored alone.')
    try:
        nf = usage.nfl_players(fetch=fetch_bytes)
        nfl_picks, match = usage.draft_picks(nf), usage.Matcher(nf)
    except Exception:  # no nflverse player list: Sleeper's own GSIS ids only, rookies at the rounds 1-3 average
        nfl_picks, match = {}, (lambda pid, p: str(p.get('gsis_id') or '').strip() or (pid if str(pid).startswith('00-') else None))

    # Sleeper's projection for the next game: it knows news, depth charts and the matchup that games so far can't show.
    # In season with the in-season weights; before week 1 with its own (fit/fit_role.py), when it matters most: past
    # seasons can't show a new starter
    proj_next, proj_att, proj_half = {}, {}, {}
    SP = model.params().get('sleeper_next' if last >= 1 else 'sleeper_pre') or {}
    QR = model.params().get('qb_role_pre') if last == 0 else None
    if SP:
        try:
            for pid, pj in (client.week_projections(S, last + 1) or {}).items():   # not `st`: that holds the league's settings
                if isinstance(pj, dict):
                    pj = pj.get('stats', pj)
                    proj_next[pid] = points(pj, player_info(pid, db)[0])
                    proj_att[pid] = float(pj.get('pass_att') or 0.0)
                    proj_half[pid] = sc.league_points(pj, HALF_PRE)
        except Exception as e:
            notes.append(f"Sleeper's projections unavailable ({type(e).__name__}); levels use games played alone.")
    qb_start_teams = {player_info(pid, db)[1] for pid, a in proj_att.items()
                      if QR and a >= QR['start_att'] and player_info(pid, db)[0] == 'QB'} - {''}
    if QR and len(qb_start_teams) < QB_TEAMS_MIN:
        QR = None       # Sleeper hasn't projected the starters yet (early offseason: entries without stats): tier chain
        notes.append("Sleeper hasn't projected week 1's starting QBs yet, so QBs' roles come from past seasons alone.")
    # deep-bench backs, receivers and tight ends by role before week 1, from the same projections (fit/fit_role.py): once
    # Sleeper has projected week 1 for real, which the QB check above tells
    DR = model.params().get('depth_role_pre') if QR else None
    # and in season, from Sleeper's projection for the next week (when it has projected the week: in season it always has)
    DRI = model.params().get('depth_role_in') if last >= 1 and sum(v > 3 for v in proj_half.values()) >= 100 else None
    # players back from a miss with no tag, by the same projections (fit/fit_return.py)
    RR = model.params().get('return_role') if last >= 1 and sum(v > 3 for v in proj_half.values()) >= 100 else None
    depth_roles = back_roles = 0
    qb_roles = {'starter': 0, 'backup': 0}

    def level_for(pid, pos, team, p):
        """One player's level as the app computes it: (age, NFL years, history, GSIS id, history weight, rookie,
        preseason level and sd, this season's points by week, games, level and sd now)."""
        age = age_at(p, S)
        yexp = p.get('years_exp')
        hist = []
        for j in (1, 2, 3):
            x = (past[j] or {}).get(pid)
            g = past_games(j, pid, pos, x)
            hist.append((points(x, pos) / g, g) if g > 0 else (0.0, 0.0))
        gsis = match(pid, p)
        W = model.history_weight(pos, hist)
        rookie = pos in model.CORE and W == 0 and (yexp or 0) == 0
        pick = None
        if rookie and gsis and gsis in nfl_picks:
            pick = nfl_picks[gsis] or 300.0             # undrafted: starts like the latest picks
        pre, pre_sd = model.preseason_level(pos, hist, age, M[pos], yexp, pick=pick)
        # this season so far: points, and usage-based expected points where the usage file has the game
        gw = {}
        for w in level_weeks:
            if not counted(w, team):
                continue
            x = (weekly.get(w) or {}).get(pid)
            if played(x, pos):
                gw[w] = points(x, pos)
        if pos in SOLO and not gw and pid in solo_pts:
            gw = dict(solo_pts[pid])
        games = [(w, gw[w], gw[w] - luck_w[(gsis, w)] if use_x and gsis and (gsis, w) in luck_w else None) for w in sorted(gw)]
        level, sd = model.inseason_level(pos, pre, pre_sd, games, W=W, rookie=rookie, started=last >= 2,
                                         tier=model.tier_of(pos, pre, M[pos]), use_x=use_x)
        return age, yexp, hist, gsis, W, rookie, pre, pre_sd, gw, games, level, sd

    # Sleeper is put on our scale over the NFL's players, as in the fits, not over this league's rosters: managers roster
    # the players Sleeper likes, so a rescale over them would take back what Sleeper adds (fit/fit_role.py). Before
    # week 1 over the top players by our level (scale_n a position), in season over every player Sleeper projects
    fac_pop = {}
    if proj_next and (last >= 1 or all('scale_n' in SP[q] for q in SP)):
        pool = {q: [] for q in SP}
        for pid, sp_pts in proj_next.items():
            pos, team, _, p = player_info(pid, db)
            if pos not in pool or not team or sp_pts <= 0.5 or p.get('injury_status'):
                continue
            lv = level_for(pid, pos, team, p)[10]
            if lv > (0.05 if last == 0 else 0.5):
                pool[pos].append((lv, sp_pts))
        for q, v in pool.items():
            top = sorted(v, reverse=True)[:SP[q]['scale_n']] if last == 0 else v
            if top and sum(b for _, b in top) > 0:
                fac_pop[q] = sum(a for a, _ in top) / sum(b for _, b in top)

    players, prow, raw = [], [], []
    for i, r in enumerate(rosters):
        ids = list(dict.fromkeys((r.get('players') or []) + (r.get('taxi') or []) + (r.get('reserve') or [])))
        for pid in ids:
            if (not include_ir and pid in reserve_ids) or (not include_taxi and pid in taxi_ids):
                continue
            pos, team, name, p = player_info(pid, db)
            if pos not in model.SUPPORTED:
                continue
            age, yexp, hist, gsis, W, rookie, pre, pre_sd, gw, games, level, sd = level_for(pid, pos, team, p)
            n, c = len(gw), (np.mean(list(gw.values())) if gw else 0.0)
            xs = [g[2] for g in games if g[2] is not None]
            tier = model.tier_of(pos, level, M[pos])
            status = p.get('injury_status')
            lost, miss, avail_tier, miss_n = 0.0, None, None, None
            if status in LISTED:
                pf, run0 = model.first_game(status, pos, tier)
                if status in model.OUT_LONG:                   # on a reserve list: many never play again this season
                    lost = model.season_out_reserve(pos, tier) if last == 0 else model.reserve_out_now(pos, tier)
            else:
                pf, run0 = model.first_game(None, pos, tier, week1=last == 0)
                team_weeks = [w for w in level_weeks if team and w not in bye.get(team, set()) and counted(w, team)]
                run = 0
                for w in reversed(team_weeks):
                    if w in gw:
                        break
                    run += 1
                if run and team_weeks:            # missed his team's last games but has no tag now: cleared, mostly
                    pf, run0 = model.back_game(pos, tier, run, ever=any(w in gw for w in team_weeks)), run
                    # and if his team's game next week is still to come, the role Sleeper's projection for it gives
                    # him (fit/fit_return.py): a starter it projects plays nearly always
                    if RR and team and last + 1 not in bye.get(team, set()) and not (live_week == last + 1 and team in done_live):
                        pr_ = model.back_role(pos, proj_half.get(pid), proj_att.get(pid))
                        if pr_ is not None:
                            pf = pr_
                            back_roles += 1
                if last == 0:
                    lost = model.season_out(pos, tier, age)
                    if QR and pos == 'QB' and pid in proj_att:
                        # before week 1, a QB's role from Sleeper's projected throws: a starter plays like a tier-1+ QB
                        # whatever the past points, another QB on a team whose starter Sleeper names like a backup. On a
                        # team with no starter named (Sleeper's entry has no stats now and then), the tier chain
                        # (fit/fit_role.py)
                        if proj_att[pid] >= QR['start_att']:
                            qb_roles['starter'] += 1
                            tq = max(tier, 1)
                            if tq != tier:
                                pf = model.first_game(None, pos, tq, week1=True)[0]
                                lost = model.season_out(pos, tq, age)
                                avail_tier = tq
                        elif team in qb_start_teams:
                            qb_roles['backup'] += 1
                            pf, miss = QR['other']['p_first'], QR['other']['miss_after_play']
                    elif DR and pos in DR['pos'] and tier == 0 and team:
                        # a tier-0 back, receiver or tight end: Sleeper's week-1 projection says whether he has a job
                        # (over 4.5 half-PPR points: plays about 80% of the team's games) or none (no projection: under
                        # a third); the tier chain gave them all about 71%
                        band = int(np.digitize(proj_half.get(pid, 0.0), DR['cuts'], right=True))
                        pf, miss = DR['p_first'][band], DR['miss_after_play'][band]
                        depth_roles += 1
                else:                     # the player's own record this season: one who keeps playing misses less (fit/README.md)
                    h0, role = model.availability(pos, tier)['miss_after_play'], False
                    if DRI and pos in DRI['pos'] and tier == 0 and team and last + 1 not in bye.get(team, set()):
                        # a tier-0 back, receiver or tight end with a game next week: Sleeper's projection for it says
                        # whether he has a job, and his record is shrunk toward that band's rates, not the tier's
                        band = int(np.digitize(proj_half.get(pid, 0.0), DRI['cuts'], right=True))
                        h0, role = DRI['miss_prior'][band], True
                        if not run:
                            pf = DRI['p_next'][band]
                        depth_roles += 1
                    miss, miss_n = model.own_miss(pos, tier, [w in gw for w in team_weeks], prior=h0, strength=True)
                    if miss is None and role:
                        miss = h0
                    elif miss is not None and not run:
                        pf = min(1.0, pf * (1 - miss) / (1 - h0))
            players.append(Player(pid, name, pos, team, i, float(level), float(sd), tier, float(pf), int(run0), float(lost),
                                  miss=miss, avail_tier=avail_tier, miss_n=miss_n))
            raw.append({'pid': pid, 'name': name, 'pos': pos, 'team': team, 'owner': i, 'age': age, 'yexp': yexp,
                        'hist': hist, 'n': n, 'c': float(c), 'status': status, 'gsis': gsis,
                        'ir': pid in reserve_ids, 'taxi': pid in (r.get('taxi') or [])})
            prow.append({'Team': names[i], 'Player': name, 'Pos': pos, 'NFL': team or 'FA', 'Age': round(age, 1) if np.isfinite(age) else None,
                         'Level': round(level, 1), 'Preseason level': round(pre, 1), 'Games': n, 'Pts/G': round(c, 1) if n else None,
                         'Expected pts/G': round(float(np.mean(xs)), 1) if xs else None,
                         'Sleeper next wk': round(proj_next[pid], 1) if pid in proj_next and pos in model.CORE else None,
                         'Next game': round(level, 1),
                         'Status': status or '', 'Plays next': round(pf, 2), 'IR': pid in reserve_ids,
                         'Taxi': pid in (r.get('taxi') or [])})

    # blend Sleeper in, for players without an injury tag (for the others the injury model already gives a chance of
    # sitting): rescaled so that, by position, it averages the same as our levels over the league's players, then
    # weighted heavily for the next game and about half for the games after it (fit/README.md)
    if proj_next:
        ok = [(pl, row) for pl, row in zip(players, prow) if pl.pos in SP and not row['Status'] and pl.level > 0.1
              and (proj_next.get(pl.pid) or 0) > 0.5]
        fac = {}
        for q in {pl.pos for pl, _ in ok}:
            grp = [pl for pl, _ in ok if pl.pos == q]
            fac[q] = fac_pop.get(q) or sum(pl.level for pl in grp) / sum(proj_next[pl.pid] for pl in grp)
        later = [w for w in range(last + 2, 19)]
        for pl, row in ok:
            q = SP[pl.pos]
            s_ = proj_next[pl.pid] * fac[pl.pos]
            nxt = float(np.clip(((1 - q['w_next']) * pl.level + q['w_next'] * s_) / pl.level, 0.2, 5))
            lat = float(np.clip(((1 - q['w_later']) * pl.level + q['w_later'] * s_) / pl.level, 0.2, 5))
            pl.week_mult = {last + 1: nxt, **{w: lat for w in later}}
            pl.rel_sd = float(pl.rel_sd * q.get('sd_scale', 1.0))
            row['Next game'] = round(pl.level * nxt, 1)
        if ok:
            notes.append(f"Sleeper's projections for week {last + 1} are blended in for {len(ok)} players without an injury tag.")
    if QR and sum(qb_roles.values()):
        notes.append(f"Before week 1, QB roles come from the throws Sleeper projects (rostered QBs: {qb_roles['starter']} "
                     f"starting, {qb_roles['backup']} backing up a starter Sleeper names).")
    if depth_roles:
        notes.append(f"{depth_roles} deep-bench backs, receivers and tight ends play as often as Sleeper's projection for "
                     f"week {last + 1} says their role does{'' if last == 0 else ', adjusted for their own record'}.")
    if back_roles:
        notes.append(f"{back_roles} player{'s' if back_roles > 1 else ''} back from a missed game with no injury tag "
                     f"play{'' if back_roles > 1 else 's'} week {last + 1} as often as the role Sleeper projects for them says.")

    live = {}
    if live_week:
        live = live_lineups(players, mups_live, kick_live, done_live, live_week, rid_index, db, M)
        n_games, n_done = len(kick_live) // 2, len(done_live) // 2
        notes.append(f'Week {live_week} is under way: {n_done} of {n_games} games are final, so those players\u2019 points '
                     'count as scored and the lineups stand as set; the rest of the week is simulated.')

    with_games = [x for x in prow if x['Games'] and x['Pos'] in model.CORE]
    if use_x and with_games:
        share = sum(x['Expected pts/G'] is not None for x in with_games) / len(with_games)
        if share < 0.9:
            notes.append(f'Usage-based expected points matched {share:.0%} of players with games; the rest lean on points alone.')

    teams = []
    for i, r in enumerate(rosters):
        s_ = r.get('settings') or {}
        ppts = _f(s_.get('ppts')) + _f(s_.get('ppts_decimal')) / 100
        if s_.get('ppts') is None and len(check):
            ppts = float(check.loc[i, 'Rebuilt'])
            notes.append(f"Sleeper didn't report Max PF for {names[i]}; using the rebuilt figure.")
        teams.append(Team(r['roster_id'], names[i], banked_maxpf=ppts if last else 0.0,
                          wins=_f(s_.get('wins')), losses=_f(s_.get('losses')), ties=_f(s_.get('ties')),
                          pf=_f(s_.get('fpts')) + _f(s_.get('fpts_decimal')) / 100))

    # this season's pool averages so far (next season's M), and the best unrostered players for next season
    rostered = {pid for r in rosters for pid in (r.get('players') or []) + (r.get('taxi') or []) + (r.get('reserve') or [])}
    now = {}
    for w in done_weeks:
        for pid, x in (weekly.get(w) or {}).items():
            if played(x, player_info(pid, db)[0]):
                a = now.setdefault(pid, [0.0, 0])
                a[0] += points(x, player_info(pid, db)[0]); a[1] += 1
    M_now = {}
    for pos in CORE:
        v = sorted([t / g for pid, (t, g) in now.items() if g >= 4 and player_info(pid, db)[0] == pos], reverse=True)[:pool_n[pos]]
        M_now[pos] = float(np.mean(v)) if len(v) >= 10 else M[pos]
    for pos in SOLO:
        M_now[pos] = M[pos]
    fa = {pos: [] for pos in CORE}
    fa_raw = []
    for pid in set(now) | set(past[1] or {}):
        pos, team, name, p = player_info(pid, db)
        if pos not in CORE or pid in rostered:
            continue
        t, g = now.get(pid, (0.0, 0))
        hist_next = [(t / g, g) if g else (0.0, 0.0)]
        for j in (1, 2):
            x = (past[j] or {}).get(pid)
            gg = past_games(j, pid, pos, x)
            hist_next.append((points(x, pos) / gg, gg) if gg > 0 else (0.0, 0.0))
        age = age_at(p, S + 1)
        lv, _ = model.preseason_level(pos, hist_next, age, M_now[pos], (p.get('years_exp') or 0) + 1)
        fa[pos].append(lv)
        fa_raw.append({'pid': pid, 'name': name, 'pos': pos, 'team': team, 'age': age_at(p, S), 'yexp': p.get('years_exp'),
                       'hist': hist_next[1:], 'n': g, 'c': t / g if g else 0.0, 'gsis': match(pid, p)})
    waiver_next = {pos: float(np.mean(sorted(v, reverse=True)[:12])) if len(v) >= 12 else 0.5 * M_now[pos] for pos, v in fa.items()}

    progress('Schedule')
    reg_left = [w for w in range(max(last + 1, start_week), reg_end + 1)]
    schedule = {}
    for w in reg_left:
        mu = client.matchups(league_id, w)
        pairs = {}
        for m in mu or []:
            if m.get('matchup_id') is not None and m.get('roster_id') in rid_index:
                pairs.setdefault(m['matchup_id'], []).append(rid_index[m['roster_id']])
        schedule[w] = [tuple(v) for v in pairs.values() if len(v) == 2]
        if not schedule[w]:
            notes.append(f'No week {w} matchups on Sleeper yet; that week counts for MaxPF only, not the standings.')
    po_weeks = [w for rnd in rounds for w in rnd]
    fixed = {}
    for w in po_weeks:
        if w <= last and w in mups_done:
            pts = np.zeros(len(rosters))
            for m in mups_done[w] or []:
                if m.get('roster_id') in rid_index:
                    pts[rid_index[m['roster_id']]] = _f(m.get('points'))
            fixed[w] = pts
    weeks = reg_left + [w for w in po_weeks if w > last or w in fixed]
    division = None
    if int(st.get('divisions') or 0) > 1:
        division = [int((r.get('settings') or {}).get('division') or 0) for r in rosters]
    season = Season(weeks=weeks, reg_weeks=reg_left, schedule=schedule, byes=bye, playoff_teams=P, playoff_rounds=rounds,
                    median_win=bool(st.get('league_average_match')), fixed_points=fixed, division=division, live=live,
                    final_week=final_wk, pool={q: M[q] for q in CORE}, swing_sd=model.season_swing(last))

    # Never silently return transferred rights to their original owners on a
    # failed lookup. The publisher retains the prior snapshot on failure.
    picks = pick_transfers(client.traded_picks(league_id), S, rid_index)
    draft_type = 'linear'                       # rookie drafts are usually linear; a league in its first season
    try:                                        # only has its startup draft to go on, so it keeps the default
        if league.get('draft_id') and league.get('previous_league_id'):
            draft_type = (client.get(f"draft/{league['draft_id']}") or {}).get('type') or 'linear'
    except Exception:
        pass
    fmt = {'superflex': any(len(f) == 4 for f in slots.flex) or slots.dedicated.get('QB', 0) > 1,
           'tep': float(scoring.get('bonus_rec_te') or 0) > 0}
    return LeagueInputs(league_id, league.get('name') or 'League', S, players, teams, slots, season, last, reg_end, P,
                        pd.DataFrame(prow), check, picks, notes, raw=raw, M=M, M_now=M_now, waiver_next=waiver_next,
                        draft_rounds=int(st.get('draft_rounds') or 4), draft_type=draft_type, scoring=scoring, format=fmt,
                        fa_raw=fa_raw, fetch=fetch_bytes, fetch_csv=fetch_csv, week_maxpf=week_maxpf,
                        live_week=live_week, roster_limits=Limits.from_league(league, slots))


def live_lineups(players, mups, kick, done, week, rid_index, db, M):
    """A week under way. Each player whose game is over (or who has no game) gets what he scored, from Sleeper's list of
    the team's players for the week; one who isn't on the team's list scores nothing for it. Sleeper keeps a player on
    the list once his game starts, even if he's dropped or traded after, so players on a list but no longer on the
    roster are added, for that week only. Returns {week: (points the team's starters already scored, [indices of its
    starters still to play])}, the started lineup as set (adds `players` in place)."""
    def over(pid):
        team = player_info(pid, db)[1]
        return not team or team not in kick or team in done
    lists = {rid_index[m['roster_id']]: m for m in mups if m.get('roster_id') in rid_index}
    idx = {(pl.pid, pl.owner): j for j, pl in enumerate(players)}
    for pl in players:
        if over(pl.pid):
            m = lists.get(pl.owner) or {}
            on = pl.pid in (m.get('players') or [])
            pl.fixed = {week: _f((m.get('players_points') or {}).get(pl.pid)) if on else 0.0}
    done_pts, todo = np.zeros(len(rid_index)), [[] for _ in rid_index]
    for i, m in lists.items():
        pts = m.get('players_points') or {}
        for pid in m.get('players') or []:
            if (pid, i) not in idx and over(pid):
                pos, _, name, _ = player_info(pid, db)
                if pos in model.SUPPORTED:
                    idx[(pid, i)] = len(players)
                    players.append(Player(pid, name, pos, '', i, 0.0, 0.0, model.tier_of(pos, 0.0, M[pos]),
                                          fixed={week: _f(pts.get(pid))}))
        for pid in m.get('starters') or []:
            if not pid or pid == '0':
                continue
            if over(pid) or (pid, i) not in idx:
                done_pts[i] += _f(pts.get(pid))
            else:
                todo[i].append(idx[(pid, i)])
    return {week: (done_pts, [np.array(t, int) for t in todo])}


def rebuild_check(rosters, names, mups, db, slots, reg_end, rid_index):
    """Rebuild each team's MaxPF for completed regular-season weeks from Sleeper's weekly player lists and per-player
    points, with this tool's lineup math. A gap near zero means the lineup rules match Sleeper's Max PF. Returns the
    check table and {week: each team's MaxPF that week} (Sleeper reports Max PF only as a season total)."""
    tot = np.zeros(len(rosters))
    weeks = [w for w in mups if w <= reg_end]
    by_week = {}
    for w in sorted(weeks):
        wk = np.zeros(len(rosters))
        for m in mups[w] or []:
            i = rid_index.get(m.get('roster_id'))
            if i is None:
                continue
            pts = m.get('players_points') or {}
            use = [pid for pid in (m.get('players') or []) if pid in pts]
            pos = [player_info(pid, db)[0] for pid in use]
            sc_ = np.array([_f(pts[pid]) for pid in use])
            pos_idx = {}
            for j, p in enumerate(pos):
                pos_idx.setdefault(p, []).append(j)
            pos_idx = {k: np.array(v, int) for k, v in pos_idx.items()}
            combos = count_vectors(slots, {k: len(v) for k, v in pos_idx.items()})
            best, _ = best_and_started(sc_[None, :], sc_[None, :], pos_idx, slots, combos)
            wk[i] += best[0]
        by_week[w] = [round(float(x), 2) for x in wk]
        tot += wk
    sleeper = np.array([_f((r.get('settings') or {}).get('ppts')) + _f((r.get('settings') or {}).get('ppts_decimal')) / 100
                        for r in rosters])
    check = pd.DataFrame({'Team': names, 'Sleeper Max PF': sleeper.round(2), 'Rebuilt': tot.round(2)})
    check['Gap'] = (check['Rebuilt'] - check['Sleeper Max PF']).round(2)
    check.attrs['weeks'] = len(weeks)
    return check, by_week
