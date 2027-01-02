"""Backtest-only movement of existing fantasy players. See MOVEMENT.md.

A donor is one earlier league season. Map its teams to this league by winter
strength, then by the simulated Week 7 standings for late moves. Never use
an NFL player's sampled scoring or future availability to choose a trade.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from fit.roster_fixes import expected_games
from maxpf import lineup, sim


@dataclass(frozen=True)
class Move:
    seller: int
    buyer: int
    pos: str
    level: float
    age: float


@dataclass(frozen=True)
class Path:
    year: int
    history: str
    windows: tuple


def earlier(paths, year, history):
    """No years at or after the forecast, and no part of the target's linked history."""
    library = [p for p in paths if p.year < year and p.history != history]
    if not library:
        raise ValueError('No eligible earlier seasons')
    return library


def profiles(L, players):
    """Use the same scale in donor and recipient. Rank teams on veteran lineups only."""
    ages = {p['pid']: p.get('age') for p in L.raw}
    values = np.array([p.level * expected_games(p) / 13 if p.pid in ages and p.pos in lineup.CORE
                       else 0. for p in players])
    age = np.array([float(ages.get(p.pid) or 26.) for p in players])
    age[~np.isfinite(age)] = 26.
    level = values / [L.M_now.get(p.pos, L.M[p.pos]) for p in players]
    strength = []
    for t in range(len(L.teams)):
        idx = {q: np.array([i for i, p in enumerate(players) if p.owner == t and p.pos == q], int)
               for q in lineup.CORE}
        combos = lineup.count_vectors(L.slots, {k: len(v) for k, v in idx.items()})
        strength.append(float(lineup.best_and_started(values, values, idx, L.slots, combos)[0]))
    return level, age, np.argsort(-np.array(strength), kind='stable')


def transfer(owners, players, profile, library, draws, stage, order):
    """Apply simultaneous transfers, conserving every player's identity.

    A historical move takes the closest veteran at the same position on the
    mapped seller, within 0.30 positional means. Process the most productive
    players first. A player can move only once per window.
    """
    level, age, _ = profile
    result = owners.copy()
    if not len(owners):
        return result
    pos = np.array([p.pos for p in players])
    available = {q: np.flatnonzero((pos == q) & (level > 0)) for q in lineup.CORE}
    for index in np.unique(draws):
        selected = np.flatnonzero(draws == index)
        for move in library[index].windows[stage]:
            cols = available[move.pos]
            delta = np.abs(level[cols] - move.level)
            # One age year breaks a tie of about half a point per game.
            cost = delta + .04 * np.abs(age[cols] - move.age)
            allowed = np.flatnonzero(delta <= .30)
            choices = cols[allowed[np.argsort(cost[allowed], kind='stable')]]
            if not len(choices):
                continue
            take = np.ix_(selected, choices)
            valid = ((owners[take] == order[selected, move.seller, None]) & (owners[take] == result[take]))
            held = valid.any(1)
            rows = selected[held]
            result[rows, choices[valid[held].argmax(1)]] = order[rows, move.buyer]
    return result


@lru_cache(None)
def _positions(counts, dedicated, flex):
    slots = lineup.Slots(dict(zip(lineup.CORE + lineup.SOLO, dedicated)), list(flex))
    sizes = dict(zip(lineup.CORE + lineup.SOLO, counts))
    starts = np.cumsum((0,) + counts)
    groups = {p: np.arange(starts[i], starts[i+1]) for i, p in enumerate(sizes)}
    return groups, lineup.count_vectors(slots, sizes)


def lineups(slots, pos, owners, scores, expected, pairs):
    """Repack changing rosters in stable column order, with zero padding by position."""
    r, t = pairs
    held = owners[r] == t[:, None]
    cols, counts = [], []
    for q in lineup.CORE + lineup.SOLO:
        rows, players = np.where(held & (pos == q))
        n = np.bincount(rows, minlength=len(r))
        width = int(n.max(initial=0))
        block = np.full((len(r), width), -1, dtype=int)
        block[rows, np.arange(len(rows)) - (n.cumsum() - n)[rows]] = players
        cols.append(block)
        counts.append(width)
    idx, combos = _positions(tuple(counts), tuple(slots.dedicated.get(p, 0) for p in lineup.CORE + lineup.SOLO),
                             tuple(slots.flex))
    columns = np.concatenate(cols, axis=1)

    def take(values):
        return (values[r[:, None], :, columns] * (columns >= 0)[..., None]).swapaxes(1, 2)
    return lineup.best_and_started(take(scores), take(expected), idx, slots, combos)


def rescore(original, owners, previous, scores, expected, slots, pos, start, end):
    """Re-evaluate only teams with changed rosters, leaving past weeks intact."""
    result = original.copy()
    r, j = np.where(owners != previous)
    changed = np.zeros((len(owners), original.shape[-1]), dtype=bool)
    for state in (owners, previous):
        t = state[r, j]
        changed[r[t >= 0], t[t >= 0]] = True
    pairs = np.where(changed)
    if len(pairs[0]):
        mx, pf = lineups(slots, pos, owners, scores[:, start:end], expected[:, start:end], pairs)
        result[:, pairs[0], start:end, pairs[1]] = np.stack([mx, pf], axis=1)
    return result


def standings(started, season, through):
    """The same head-to-head, median win and division rules as the season engine."""
    wins = np.zeros((len(started), started.shape[2]))
    for w in range(through):
        p = started[:, w]
        for x, y in season.schedule[w+1]:
            a = (p[:, x] > p[:, y]) + .5 * (p[:, x] == p[:, y])
            wins[:, x] += a
            wins[:, y] += 1 - a
        if season.median_win:
            wins += (-p).argsort(1).argsort(1) < p.shape[1] // 2
    order = sim._seeds(wins, np.zeros_like(wins), started[:, :through].sum(1, dtype=float), season)
    return order, wins / (1 + season.median_win)


def wire(owners, columns, eligible, chosen=None):
    """Withhold one randomly preselected waiver option, or all four in a stress test."""
    out = owners.copy()
    r, t = np.where(eligible)
    if chosen is None:
        out[r[:, None], columns[t]] = -1
    else:
        out[r, columns[t, chosen[r, t]]] = -1
    return out


def replay(slots, players, season, profile, library, scores, expected, base, own, rng):
    """Score counterfactual rosters on the original player draws, Weeks 1–14 only."""
    n, _, teams = base[0].shape
    if season.roster_limits or season.reg_weeks != list(range(1, 15)) or teams != 12:
        raise ValueError('Expected uncapped 12-team, 14-week simulations')
    winter = np.broadcast_to([p.owner for p in players], (n, len(players)))
    pos = np.array([p.pos for p in players])
    waivers = np.array([[j for j, p in enumerate(players) if p.owner == t and p.nfl_team == 'WAIVER']
                        for t in range(teams)])
    if waivers.shape != (teams, 4):
        raise ValueError('Expected four waiver options')
    draws = rng.integers(len(library), size=n)
    random = rng.random((n, teams)).argsort(1)
    preseason = np.broadcast_to(profile[2], (n, teams))
    chosen = rng.integers(4, size=(n, teams))

    def score(prev, owners, state, start=0, end=14):
        return rescore(prev, owners, state, scores, expected, slots, pos, start, end)

    def shuffled(order):
        # Keep contenders, middle and rebuilders together. Avoid matching one
        # specific historical team deterministically to each exact rank.
        within = random.reshape(n, 3, 4).argsort(2)
        return np.take_along_axis(order.reshape(n, 3, 4), within, axis=2).reshape(n, teams)

    def movement(mode):
        order = preseason
        if mode == 'random':
            order = random
        elif mode == 'tiers':
            order = shuffled(preseason)
        opening = winter if mode in ('late', 'season') else transfer(winter, players, profile, library, draws, 0, order)
        mid = winter if mode == 'late' else transfer(opening, players, profile, library, draws, 1, order)
        early = score(base, opening, winter, 0, 3)
        early = score(early, mid, winter, 3, 14)
        late_order = random if mode == 'random' else standings(early[1], season, 7)[0]
        if mode == 'tiers':
            late_order = shuffled(late_order)
        late = transfer(mid, players, profile, library, draws, 2, late_order)
        moved = score(early, late, mid, 10, 14)
        return early, moved, opening, mid, late

    def reduce_wire(prev, mid, late, eligible, picks=chosen):
        tmp = score(prev, wire(mid, waivers, eligible, picks), mid, 7, 10)
        return score(tmp, wire(late, waivers, eligible, picks), late, 10, 14)

    yield 'base', base
    bottom = standings(base[1], season, 7)[0].argsort(1) >= 9
    yield 'wire', reduce_wire(base, winter, winter, bottom)
    yield 'wire_random', reduce_wire(base, winter, winter, random >= 9)
    yield 'skip', reduce_wire(base, winter, winter, bottom, None)
    yield 'random', movement('random')[1]
    yield 'late', movement('late')[1]
    early, moved, opening, mid, late = movement('moves')
    yield 'early', early
    yield 'moves', moved
    bottom = standings(moved[1], season, 7)[0].argsort(1) >= 9
    combined = reduce_wire(moved, mid, late, bottom)
    yield 'both', combined
    # A separate incentive sensitivity on the winter owner of the FOLLOWING first.
    yield 'own', np.where(own[None, None, None, :], combined, moved)

    # Follow-up checks after inspecting the two main runs.
    yield 'offseason', score(base, opening, winter)
    yield 'season', movement('season')[1]
    yield 'tiers', movement('tiers')[1]
    # Reconsider after each completed game. The team keeps its prior rights
    # in this scenario, since no future pick exchanges are being predicted.
    reduced = score(base, wire(winter, waivers, np.ones((n, teams), bool), chosen), winter, 7, 14)
    weekly = base.copy()
    for w in range(7, 14):
        outside = standings(weekly[1], season, w)[0].argsort(1) >= 6
        weekly[:, :, w] = np.where(outside & own, reduced[:, :, w], base[:, :, w])
    yield 'weekly', weekly
