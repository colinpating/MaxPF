"""Next season only. Make cuts from preseason information, before drawing weekly scores.

Rostered players on taxi count in Sleeper's MaxPF. They enter a starting
lineup only after promotion. Waiver proxies are weekly substitutes, not four permanent bench slots.
"""
from dataclasses import dataclass

import numpy as np

from . import model


@dataclass(frozen=True)
class Limits:
    active: int                      # starters + bench
    taxi: int
    reserve: int
    taxi_years: int = 0
    allow_vets: bool = False
    free_waivers: bool = False       # isolate the effect of cuts in replays

    @classmethod
    def from_league(cls, league, slots):
        if not slots.n_starters or slots.unsupported:
            return None
        st = league.get('settings') or {}
        bench = sum(p in ('BN', 'BE') for p in league['roster_positions'])
        # The simulation has absences, not designations. Only use the IR proxy
        # in leagues that accept Out players. A bye alone never creates room.
        return cls(slots.n_starters + bench, int(st.get('taxi_slots') or 0),
                   int(st.get('reserve_slots') or 0) if st.get('reserve_allow_out') else 0,
                   int(st.get('taxi_years') or 0), bool(st.get('taxi_allow_vets')))

    def carry(self, row):
        if not self.allow_vets and not row.get('taxi'):
            return False
        return not self.taxi_years or (row.get('yexp') is not None and row['yexp'] + 1 <= self.taxi_years)


def _top(values, count):
    """Mask of up to count positive entries per row. Resolve ties by input order."""
    order = np.argsort(-values, axis=-1, kind='stable')
    out = np.zeros_like(values, dtype=bool)
    np.put_along_axis(out, order[..., :count], True, axis=-1)
    return out & (values > 0)


def cut(priority, eligible, limits, protected=None):
    """Keep the strongest legal roster. Park eligible depth, never a starter.

    First cap players who must have regular spots, then the total squad.
    Use only the taxi spots needed to prevent cutting another player.
    """
    can_park = np.broadcast_to(eligible, priority.shape)
    if protected is not None:
        can_park = can_park & ~protected
    regular = _top(np.where(can_park, 0, priority), limits.active)
    held = _top(np.where(regular | can_park, priority, 0), limits.active + limits.taxi)
    n = np.maximum(0, held.sum(1, keepdims=True) - limits.active)
    taxi = _lowest(priority, held & can_park, n)
    return held & ~taxi, taxi


def _lowest(priority, candidates, count):
    order = np.argsort(np.where(candidates, priority, np.inf), axis=1, kind='stable')
    out = np.zeros_like(candidates)
    np.put_along_axis(out, order, np.arange(order.shape[1]) < count, axis=1)
    return out & candidates


def roster_masks(players, slots, season, base, lost, available):
    """One team. Return weekly holdings, taxi and waiver claims before scores.

    Assume season-long exits and rookie zero-role draws are known at cutdown.
    No weekly scores, talent shocks or future absences enter a decision.
    """
    limits = season.roster_limits
    eligible = np.array([p.taxi_eligible for p in players])
    waiver = np.array([p.nfl_team == 'WAIVER' for p in players])
    miss = np.array([p.miss if p.miss is not None else
                     model.availability(p.pos, p.tier)['miss_after_play'] for p in players])
    # Projected level relative to the position pool, downweighted by the
    # probability of missing a game after playing. Protect dedicated starters.
    scale = np.array([season.pool[p.pos] for p in players])
    value = base * (1 - miss) / np.maximum(0.01, scale)
    priority = np.where(lost | waiver, 0., value)
    pos = np.array([p.pos for p in players])
    protected = np.zeros_like(priority, dtype=bool)
    for q, count in slots.dedicated.items():
        if count:
            protected |= _top(np.where(pos == q, priority, 0), count)
    # A second kicker or defense is mostly bye cover.
    priority[:, np.isin(pos, model.SOLO)] /= len(season.reg_weeks)
    priority += protected * (1 + priority.max(axis=1, keepdims=True))
    active, taxi = cut(priority, eligible, limits, protected)
    held = active | taxi
    if limits.free_waivers:  # historical ablation: cuts, old four free profiles
        free = waiver & np.isin(pos, model.CORE)
        return held[:, None], taxi[:, None], available & free

    # One-way taxi promotions to cover a missing dedicated starter. Never
    # demote him on the starter's return. Fund promotions with bench cuts.
    safe = _top(np.where(active, priority, 0), slots.n_starters)
    droppable = active & ~safe
    spare = limits.active - active.sum(1)
    candidates = np.flatnonzero(waiver)
    roles = [(np.flatnonzero((pos == q) & ~waiver), k) for q, k in slots.dedicated.items() if k]
    parked = np.empty_like(available)
    retained = np.empty_like(available)
    for t in range(available.shape[1]):
        playing = available[:, t]
        for idx, k in roles:
            if not eligible[idx].any():
                continue
            possible = taxi[:, idx] & playing[:, idx]
            need = ((active[:, idx] & playing[:, idx]).sum(1) < k) & possible.any(1)
            promote = need & ((spare > 0) | droppable.any(1))
            if not promote.any():
                continue
            winner = idx[np.argmax(np.where(possible, base[:, idx], -1), axis=1)]
            full = promote & (spare == 0)
            drop = np.argmin(np.where(droppable, priority, np.inf), axis=1)
            held[full, drop[full]] = active[full, drop[full]] = droppable[full, drop[full]] = False
            active[promote, winner[promote]] = True
            taxi[promote, winner[promote]] = False
            spare -= promote & ~full
        parked[:, t] = taxi
        retained[:, t] = held

    claims = np.zeros_like(available)
    if not candidates.size:
        return retained, parked, claims
    regular = retained & ~parked
    room = limits.active - regular.sum(2)
    stream = regular & ~safe[:, None] & ~eligible
    if limits.reserve:
        # Use consecutive misses in non-bye weeks as a proxy for Out.
        # A returning player reclaims his spot before new waiver decisions.
        games = np.array([[w not in season.byes.get(p.nfl_team, ()) for p in players] for w in season.weeks])
        out = regular & ~available & games
        extended = np.zeros_like(out)
        extended[:, 1:] = out[:, 1:] & out[:, :-1]
        room += np.minimum(extended.sum(2), limits.reserve)
        stream &= ~extended

    options = available[..., candidates] & (base[:, None, candidates] > 0)
    needs = np.zeros_like(options)
    playing = regular & available
    for j, col in enumerate(candidates):
        q = pos[col]
        idx = np.flatnonzero((pos == q) & ~waiver)
        count = playing[..., idx].sum(2)
        minimum = slots.dedicated.get(q, 0)
        needs[..., j] = count < minimum
        if q in model.SOLO:
            options[..., j] &= needs[..., j]
        # A backup may be the last available starter this week.
        stream[..., idx] &= ~playing[..., idx] | (count > minimum)[..., None]
    # Stream one fringe bench spot if a dedicated slot would stay empty.
    # The spot returns to the same bench-level proxy when the need passes.
    swap = ((needs & options).sum(2) > room) & stream.any(2)
    if swap.any():
        weakest = np.argmin(np.where(stream, priority[:, None, :], np.inf), axis=2)
        rows, weeks = np.nonzero(swap)
        retained[rows, weeks, weakest[rows, weeks]] = False
        room += swap
    score = base[:, None, candidates] + needs * (1 + base.max(axis=1)[:, None, None])
    order = np.argsort(-np.where(options, score, -1), axis=2, kind='stable')
    claims[..., candidates] = options & (np.argsort(order, axis=2) < room[..., None])
    return retained, parked, claims
