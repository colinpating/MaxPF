"""2026 player sheets ONLY. Never a model, price, insight, grading or research input.

The optional viewer path reports only the effect of their own completed starts.
The legacy average is retained for offline reconciliation. Like fit/payout/replay, compare the recipient's prizes without and with the
player. For games played, vary opponent assignments within divisions as
in the historical replays. Compare full use to future-only use under the
same calendar, keeping future lineups identical in both arms. For projected
value compare future-only use to none on the real standings and bracket.
"""
import re
from io import BytesIO
from dataclasses import replace

import numpy as np

from maxpf import league, sim, usage
from maxpf.lineup import CORE, count_vectors
from maxpf.scoring import league_points

PRIZES = np.array([0, 3700, 1250, 500, 0, 0, 0])


def starter_estimate(status, projection, submitted, position, prior):
    """Use only information available when deciding who to start.
    A dressed backup QB cannot inherit an earlier starting workload.
    Prior contains genuine forecasts only, never our imputations.
    """
    if status in ('INA', 'RES', 'PUP', 'EXE', 'RET', 'CUT', 'DEV'):
        return None
    if projection > 0:
        return projection
    if status == 'ACT' and submitted and position != 'QB' and prior:
        return float(np.median(prior[-3:]))
    return None


def game_status(L):
    """Dated NFL designations, not today's injury tag or a participation mask.
    Use GSIS first, including players without a Sleeper ID in the weekly file.
    """
    import pandas as pd
    name = f'roster_weekly_{L.season}.parquet'
    raw = usage._cached('https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/' + name,
                        name, 3600, L.fetch)
    table = pd.read_parquet(BytesIO(raw), columns=['week', 'game_type', 'gsis_id', 'sleeper_id', 'status'])
    gsis = {r['gsis']: r['pid'] for r in L.raw if r.get('gsis')}
    result = {}
    for r in table[table.game_type == 'REG'].itertuples():
        pid = gsis.get(r.gsis_id)
        if not pid and pd.notna(r.sleeper_id):
            pid = str(r.sleeper_id).split('.')[0]
        if pid:
            result.setdefault(int(r.week), {})[pid] = r.status
    if not result or not set(range(1, min(L.last_scored, 17) + 1)) <= result.keys():
        raise ValueError('No NFL roster status for replay')
    return result


def _calendars(season, draws, teams):
    """Assign actual teams to fixture slots once per draw, keeping divisions,
    repeats and byes intact. Independent of the simulator's random stream."""
    rng = np.random.default_rng(2026)
    groups = np.zeros(teams, int) if season.division is None else np.asarray(season.division)
    order = np.empty((draws, teams), int)
    for division in np.unique(groups):
        members = np.flatnonzero(groups == division)
        order[:, members] = members[rng.random((draws, len(members))).argsort(1)]
    return order


def _prizes(teams, season, points, order=None):
    # MaxPF only breaks non-playoff draft order, which pays nothing.
    weeks = {w: i for i, w in enumerate(season.weeks)}
    if order is not None:
        points = np.take_along_axis(points, order[:, None, :], axis=2)
    r = sim._finish(teams, season, np.zeros_like(points), points, weeks, len(points))
    cash = PRIZES[r.place] + 40 * r.high_wins
    if order is None:
        return cash
    original = np.empty_like(cash)
    np.put_along_axis(original, order, cash, axis=1)
    return original


def _margin(teams, season, points, loss, gain, settled=0, order=None, future=None):
    """Equal weight to every recipient, including the original owner."""
    if not np.any(gain):
        return 0.
    without = points - loss
    # Sleeper banks two decimals. Round after substitutions to preserve
    # head-to-head and weekly high ties. Keep forecast draws at native precision.
    if settled:
        np.round(without[:, :settled], 2, out=without[:, :settled])
    base = _prizes(teams, season, without, order)
    total = 0.
    for team in range(len(teams)):
        changed = gain[:, :, team].any(axis=1)
        if not changed.any():
            continue
        added = without[changed]
        calendar = order[changed] if order is not None else None
        reference = base[changed, team]
        if future is not None and future[changed, :, team].any():
            # A player can both help qualify and play in the playoffs.
            # Attribute that interaction once, to his qualifying games.
            added[:, :, team] += future[changed, :, team]
            reference = _prizes(teams, season, added, calendar)[:, team]
        added[:, :, team] += gain[changed, :, team]
        if settled:
            settled_scores = added[:, :settled, team]
            np.round(settled_scores, 2, out=settled_scores)
        total += (_prizes(teams, season, added, calendar)[:, team] - reference).sum()
    return total / base.size


def _forecast_starters(expected, pos, members, slots):
    """Recover starter identities using best_and_started's order and tie break."""
    n = len(expected)
    ranked, prefix = {}, {}
    for p in CORE:
        ids = members[pos[members] == p]
        order = np.argsort(-expected[:, ids], axis=1, kind='stable')
        ranked[p] = ids[order]
        sorted_values = np.take_along_axis(expected, ranked[p], axis=1)
        prefix[p] = np.column_stack((np.zeros(n, expected.dtype), sorted_values.cumsum(1)))
    combos = count_vectors(slots, {p: a.shape[1] for p, a in ranked.items()})
    if not len(combos):
        raise ValueError("No legal lineup")
    best = np.full(n, -np.inf)
    ids = np.empty((n, sum(combos[0])), int)
    for v in combos:
        value = sum(prefix[p][:, k] for p, k in zip(CORE, v))
        better = value > best + 1e-9
        if better.any():
            ids[better] = np.concatenate([ranked[p][better, :k] for p, k in zip(CORE, v)], axis=1)
            best[better] = value[better]
    return ids


def _swaps(slots, pos, owners, starters, expected, scores, candidates, locked, unknown=()):
    """Single legal insertion, allowing flex moves, never choosing on actual scores.

    Original starters stay as submitted in played/live weeks. When a starter
    is removed, use the best projected eligible bench player (or zero). For
    games left in a live week a new entrant cannot displace a locked starter.
    """
    n = len(expected)
    row = np.arange(n)[:, None]
    loss = np.zeros((n, len(candidates)), np.float32)
    gain = np.zeros((n, len(starters), len(candidates)), np.float32)
    qb_max = slots.dedicated['QB'] + sum('QB' in f for f in slots.flex)
    to_candidate = np.full(len(pos), -1, int)
    to_candidate[candidates] = np.arange(len(candidates))
    for team, ids in enumerate(starters):
        # Dedicated slots must still be covered after a flex reshuffle.
        start_pos = pos[ids]
        priced = ~np.isin(ids, unknown)
        expendable = np.zeros_like(ids, bool)
        for p in CORE:
            same = start_pos == p
            expendable |= same & (same.sum(1, keepdims=True) > slots.dedicated[p])
        qb_open = (start_pos == 'QB').sum(1, keepdims=True) < qb_max
        # A locked flex player cannot move to a dedicated slot. In a live
        # week ids retain Sleeper slot order, dedicated positions first.
        still_flexible = expendable.copy()
        can_add_qb = qb_open.copy()
        if locked[ids].any() and not locked[ids].all():
            offset = sum(slots.dedicated[p] for p in CORE)
            free_flex = ~locked[ids[:, offset:]]
            for p in CORE:
                movable = (free_flex & (start_pos[:, offset:] == p)).any(1, keepdims=True)
                still_flexible &= (start_pos != p) | movable
            for f, eligible in enumerate(slots.flex):
                if 'QB' in eligible:
                    can_add_qb &= free_flex[:, f:f+1]
        bench = np.flatnonzero(owners == team)
        reserve = expected[:, bench].copy()
        on_field = np.zeros_like(expected, bool)
        on_field[row, ids] = True
        reserve[on_field[:, bench]] = 0
        best = np.zeros(ids.shape, np.float32)
        replacement = np.zeros_like(best)
        for p in CORE:
            legal = (start_pos == p) | (expendable & (qb_open if p == 'QB' else True))
            live_legal = ~locked[ids] & ((start_pos == p) |
                                         (still_flexible & (can_add_qb if p == 'QB' else True)))
            incoming = np.flatnonzero((pos[candidates] == p) & (owners[candidates] != team))
            for done in (False, True):
                use = incoming[locked[candidates[incoming]] == done]
                if not len(use):
                    continue
                can = legal if done else live_legal
                cut = np.where(can & priced, expected[row, ids], np.inf)
                lowest = cut.argmin(1)[:, None]
                displaced = ids[row, lowest]
                starts = expected[:, candidates[use]] > cut[row, lowest]
                gain[:, team, use] = np.where(starts, scores[:, candidates[use]] - scores[row, displaced], 0)
            cols = np.flatnonzero(pos[bench] == p)
            if not len(cols):
                continue
            for done in (False, True):
                # For a completed starter the alternative was chosen pregame.
                eligible = cols if done else cols[~locked[bench[cols]]]
                if not len(eligible) or not (locked[ids] == done).any():
                    continue
                column = eligible[reserve[:, eligible].argmax(1)[:, None]]
                sub = bench[column]
                take = (legal if done else live_legal) & (locked[ids] == done) & (reserve[row, column] > best)
                best = np.where(take, expected[row, sub], best)
                replacement = np.where(take, scores[row, sub], replacement)
        r, s = np.where((to_candidate[ids] >= 0) & priced)
        col = to_candidate[ids[r, s]]
        loss[r, col] = gain[r, team, col] = scores[r, ids[r, s]] - replacement[r, s]
    return loss, gain


def _week(L, client, db, w, games, players, ids, draws, history=None, statuses=None, scoring=None, production=None):
    """One row for a played week, one per MaxPF draw otherwise."""
    def position(pid):
        # A starter listed primarily at DB can occupy a WR or flex spot.
        # Bank his real score even though he has no MaxPF WR forecast.
        primary = league.player_info(pid, db)[0]
        if primary in CORE:
            return primary
        eligible = db.get(pid, {}).get('fantasy_positions') or []
        return next((p for p in eligible if p in CORE), primary)

    index = {p.pid: i for i, p in enumerate(players)}
    owners = {p.pid: p.owner for p in players}
    locked = {p.pid for p in players if w in (p.fixed or {})}
    if draws is None:
        owners = {}
        for t, game in enumerate(games):
            for pid in game['players']:
                if position(pid) in CORE:
                    index.setdefault(pid, len(index))
                    owners[pid] = t
        locked = set(index)
    pos = np.array([position(pid) or '' for pid in index])
    team = np.array([owners.get(pid, -1) for pid in index])
    candidates = np.array([index[pid] for pid in ids])
    if draws is None:
        exp = np.zeros((1, len(index)), np.float32)
        scores = np.zeros_like(exp)
    else:
        scores, exp = draws
        exp = exp.copy()
    unknown = []
    if games:
        projections = client.week_projections(L.season, w)
        if not projections:
            raise ValueError(f"No weekly lineup projections for week {w}")
        scoring = scoring or L.scoring

        def points(pid, data, rules=scoring):
            stats = data.get(pid) or {}
            stats = stats.get('stats', stats)
            if pos[index[pid]] == 'TE' and 'rec' in stats and rules.get('bonus_rec_te'):
                stats = dict(stats, bonus_rec_te=stats['rec'])
            return league_points(stats, rules)
        # Live unplayed games retain MaxPF expected points and availability.
        # Blank projections and actual inactives are different. Require
        # independent evidence before carrying a starter's projection forward.
        # No scoring, snaps or subsequent injury tags enter start decisions.
        submitted = {pid for g in games for pid in g['starters']}
        for pid in locked:
            status = (statuses or {}).get(pid)
            projection = points(pid, projections)
            col = index[pid]
            prior = (history or {}).get(pid, [])
            # Don't charge a player for being left in a lineup while out,
            # or treat a missing starter estimate as a free opening.
            estimate = starter_estimate(status, projection, pid in submitted, pos[col], prior)
            exp[:, col] = estimate or 0
            if estimate is None:
                unknown.append(col)
            elif projection > 0 and history is not None:
                history.setdefault(pid, []).append(projection)
        if draws is None:
            actual = {pid: v for g in games for pid, v in (g['players_points'] or {}).items()}
            stats = client.week_stats(L.season, w, final=w < L.last_scored)
            if production is not None:
                # Profile production uses today’s scoring through completed
                # weeks, independently of the original banked prize replay.
                for pid in ids:
                    if stats.get(pid):
                        production[pid] = production.get(pid, 0.) + points(pid, stats, L.scoring)
            for pid, i in index.items():
                scores[0, i] = (actual[pid] or 0) if pid in actual else points(pid, stats)
        # The two public formats share this starter order. Give empty
        # slots zero cost, including flex openings. K and DEF stay banked.
        template = [p for p in CORE for _ in range(L.slots.dedicated[p])] + ['RB'] * len(L.slots.flex)
        starters = []
        for g in games:
            lineup = []
            for slot, pid in zip(template, g['starters']):
                if pid in index and pos[index[pid]] in CORE:
                    lineup.append(index[pid])
                    continue
                # Empty or outside MaxPF's player pool. Keep whatever
                # Sleeper has banked, with no unmodelled future points.
                extra = 'slot' + str(len(index))
                lineup.append(len(index))
                index[extra] = len(index)
                pos = np.append(pos, position(pid) if pid and position(pid) in CORE else slot)
                team = np.append(team, -1)
                pts = (g.get('players_points') or {}).get(pid) or 0
                scores = np.pad(scores, ((0, 0), (0, 1)), constant_values=pts)
                exp = np.pad(exp, ((0, 0), (0, 1)))
                if pts:
                    locked.add(extra)
            if len(lineup) != len(template):
                raise ValueError("Missing starter list")
            starters.append(np.tile(lineup, (len(exp), 1)))
    else:
        starters = [_forecast_starters(exp, pos, np.flatnonzero(team == t), L.slots)
                    for t in range(len(L.teams))]
    return _swaps(L.slots, pos, team, starters, exp, scores, candidates,
                  np.array([pid in locked for pid in index]), unknown), team[candidates]


def _check_bracket(L, client):
    """MaxPF plays 1 vs winner of 4/5 and 2 vs winner of 3/6. Verify Sleeper."""
    if L.last_scored < L.reg_end:
        return
    fields = [np.array([[getattr(t, key) for t in L.teams]]) for key in ('wins', 'ties', 'pf')]
    top = [L.teams[i].rid for i in sim._seeds(*fields, L.sim)[0, :6]]
    bracket = client.winners_bracket(L.league_id)
    pairs = {g['m']: {g['t1'], g['t2']} for g in bracket if g['r'] == 1}
    sides = {g['t1']: pairs[g['t2_from']['w']] for g in bracket
             if g['r'] == 2 and 'w' in (g.get('t2_from') or {})}
    if sides != {top[0]: set(top[3:5]), top[1]: {top[2], top[5]}}:
        raise ValueError("Sleeper bracket differs from replay")
    index = {t.rid: i for i, t in enumerate(L.teams)}
    for game in bracket:
        if not game.get('w') or game.get('p') == 5:
            continue
        weeks = L.sim.playoff_rounds[game['r'] - 1]
        if max(weeks) <= L.last_scored:
            # A historical override must not silently change a locked winner.
            margin = sum(L.sim.fixed_points[w][index[game['w']]] -
                         L.sim.fixed_points[w][index[game['l']]] for w in weeks)
            if margin < 0:
                raise ValueError("Completed playoff result differs from replay")


def _viewer_swings(teams, season, points, viewer, losses):
    """Actual fixtures. Change one starter at a time only in the viewer's
    completed lineups. Keep all other scores and unplayed draws paired."""
    if not losses:
        return {}
    baseline = _prizes(teams, season, points)[:, viewer]
    result = {}
    for pid, by_week in losses.items():
        without = points.copy()
        for j, loss in by_week.items():
            without[:, j, viewer] = np.round(points[:, j, viewer] - loss, 2)
        swing = baseline - _prizes(teams, season, without)[:, viewer]
        result["n" + pid] = round(float(swing.mean()), 2)
    return result


def build(L, client, capture, *, statuses, viewer=None):
    """No IDs except public player IDs leave this function."""
    if L.season != 2026 or len(L.teams) != 12 or L.playoff_teams != 6:
        raise ValueError("Unsupported replay")
    _check_bracket(L, client)
    db = client.players()
    # Reprice missing (e.g. then-free-agent) box scores and archived
    # projections under the rules that produced the submitted totals.
    # Do not mutate the MaxPF forecast rules or any captured player draw.
    scoring = client.league(L.league_id)['scoring_settings']
    ids = [x['pid'] for x in L.raw if x['pos'] in CORE]
    if (len(set(ids)) != len(ids) or not all(re.fullmatch(r'[0-9]{1,8}', pid) for pid in ids)
            or len({p.pid for p in L.players}) != len(L.players)):
        raise ValueError("Ambiguous roster")
    schedule = dict(L.sim.schedule)
    weeks = list(range(1, max(max(r) for r in L.sim.playoff_rounds) + 1))
    reg = list(range(1, L.reg_end + 1))
    scores, expected, started = (np.concatenate(batch) for batch in zip(*capture))
    capture.clear()
    n = len(started)
    table = np.zeros((n, len(weeks), len(L.teams)))
    swaps, owners, history, production = [], [], {}, {}
    losses = {}
    for i, w in enumerate(weeks):
        games = draws = None
        if w <= L.last_scored or w in L.sim.live:
            by_team = {m['roster_id']: m for m in client.matchups(
                L.league_id, w, final=w < L.last_scored)}
            games = [by_team[t.rid] for t in L.teams]
        if w <= L.last_scored:
            table[:, i] = [float(m['points'] or 0) for m in games]
            if w in reg:
                pairs = {}
                for t, m in enumerate(games):
                    pairs.setdefault(m['matchup_id'], []).append(t)
                if None in pairs or any(len(pair) != 2 for pair in pairs.values()):
                    raise ValueError("Incomplete fixture")
                schedule[w] = list(pairs.values())
        else:
            j = L.sim.weeks.index(w)
            table[:, i] = started[:, j]
            draws = scores[:, j], expected[:, j]
        if viewer is not None and w > L.last_scored:
            continue
        week, owner = _week(L, client, db, w, games, L.players, ids, draws,
                            history, statuses.get(w), scoring, production)
        if viewer is not None:
            for pid in games[viewer]["starters"]:
                if pid in ids and owner[ids.index(pid)] == viewer:
                    losses.setdefault(pid, {})[i] = float(week[0][0, ids.index(pid)])
            continue
        swaps.append(week)
        owners.append(owner)
    season = replace(L.sim, weeks=weeks, reg_weeks=reg, schedule=schedule)
    teams = [replace(t, wins=0, ties=0, losses=0, pf=0, banked_maxpf=0) for t in L.teams]
    # Check the unmodified scores reproduce the checkpoint before replaying.
    through = min(L.last_scored, L.reg_end)
    bank = replace(season, reg_weeks=reg[:through])
    actual = sim._finish(teams, bank, np.zeros_like(table[:1]), table[:1], {w: w-1 for w in weeks}, 1)
    if (not np.allclose(actual.pf[0], [t.pf for t in L.teams], atol=.01, rtol=0)
            or not np.array_equal(actual.wins[0], [t.wins + .5*t.ties for t in L.teams])):
        raise ValueError("Weekly scores do not match standings")
    if viewer is not None:
        return _viewer_swings(teams, season, table, viewer, losses)
    calendars = _calendars(season, n, len(teams))
    rows = {}
    fixed = {p.pid: p.fixed or {} for p in L.players}
    for col, pid in enumerate(ids):
        loss = np.zeros_like(table)
        gain = np.empty_like(table)
        for i, ((removed, added), owner) in enumerate(zip(swaps, owners)):
            if owner[col] >= 0:
                loss[:, i, owner[col]] = removed[:, col]
            gain[:, i] = added[:, :, col]
        # Don't subtract two different schedules or attribute a future
        # substitution to games already played. A final live game counts once.
        played = np.array([w <= L.last_scored or w in fixed[pid] for w in weeks])[None, :, None]
        past = _margin(teams, season, table, loss, gain * played, settled=L.last_scored,
                       order=calendars, future=gain * ~played)
        # Only unplayed games can change the run from today's bracket.
        pending = [w for w in L.sim.weeks if w > L.last_scored and w not in fixed[pid]]
        rest = 0.
        if pending:
            cols = [w-1 for w in L.sim.weeks]
            keep = np.array([w in pending for w in L.sim.weeks])[None, :, None]
            rest = _margin(L.teams, L.sim, started, loss[:, cols]*keep, gain[:, cols]*keep)
        rows['n' + pid] = [float(round(past, 2)), float(round(rest, 2))]
    return dict(through=L.last_scored, live=L.live_week or None, rows=rows,
                points={"n" + pid: round(float(x), 2) for pid, x in production.items()})
