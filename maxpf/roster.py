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
    free_waivers: bool = False       # historical ablation only
    promotions: bool = True          # disable only to measure the effect of promotion
    wait_for_repeat: bool = True     # avoid burning a taxi spot for a one-week edge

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


def cut(priority, eligible, limits, protected=None, *, lineup_value=None):
    """Keep the strongest legal roster. Park eligible depth, never a starter.

    First cap players who must have regular spots, then the total squad.
    Keep based on dynasty priority. Park based on near-term lineup value.
    When given a lineup, use spare taxi slots for eligible depth so a manager
    can work the waiver wire before the taxi deadline.
    """
    can_park = np.broadcast_to(eligible, priority.shape)
    if protected is not None:
        can_park = can_park & ~protected
    regular = _top(np.where(can_park, 0, priority), limits.active)
    held = _top(np.where(regular | can_park, priority, 0), limits.active + limits.taxi)
    n = np.maximum(0, held.sum(1, keepdims=True) - limits.active)
    if lineup_value is not None:
        n = np.full_like(n, limits.taxi)
    taxi = _lowest(priority if lineup_value is None else lineup_value, held & can_park, n)
    return held & ~taxi, taxi


def _lowest(priority, candidates, count):
    order = np.argsort(np.where(candidates, priority, np.inf), axis=1, kind='stable')
    out = np.zeros_like(candidates)
    np.put_along_axis(out, order, np.arange(order.shape[1]) < count, axis=1)
    return out & candidates


def _starters(values, roles):
    """Pre-game depth chart for roster decisions. Fill narrow slots before flex.

    Both home leagues have nested flex eligibility. The scoring optimizer
    independently handles all possible lineups, including mixed flex types.
    """
    chosen = np.zeros_like(values, dtype=bool)
    for idx, count in roles:
        if len(idx):
            group = np.where(chosen[:, idx], 0., values[:, idx])
            chosen[:, idx] |= _top(group, count)
    return chosen


def roster_masks(players, slots, season, base, lost, available, *, expected=None, offset=0):
    """Resolve camp, then make weekly decisions before the week's scores.

    Each mask is (draw, week, player). A dropped player stays gone. A waiver
    column represents a replacement at that position, never an extra slot.
    """
    limits = season.roster_limits
    eligible = np.array([p.taxi_eligible for p in players])
    waiver = np.array([p.nfl_team == 'WAIVER' for p in players])
    pos = np.array([p.pos for p in players])
    solo = np.isin(pos, model.SOLO)
    miss = np.array([p.miss if p.miss is not None else
                     model.availability(p.pos, p.tier)['miss_after_play'] for p in players])
    scale = np.array([season.pool[p.pos] for p in players])
    dedicated = [(np.flatnonzero(pos == q), k) for q, k in slots.dedicated.items() if k]
    flex = [(np.flatnonzero(np.isin(pos, sorted(f))), slots.flex.count(f))
            for f in sorted(set(slots.flex), key=lambda f: (len(f), sorted(f)))]
    roles = dedicated + flex

    # The exit model mixes injuries and departures. Retain a productive
    # veteran who still has a team as an injury stash on a lost draw.
    # An explicit sale always removes him. Use the rookie's draft
    # projection at cutdown, even when he ends up missing the whole season.
    stash = (base >= scale) & np.array([p.pos in model.CORE and p.nfl_team not in ('', 'FA', 'WAIVER')
                                        and p.p_lost < 1 and p.draft_level is None for p in players])
    camp = np.where((lost & ~stash) | waiver, 0., base)
    for j, p in enumerate(players):
        if p.draft_level is not None:
            camp[:, j] = p.draft_level[offset:offset + len(base)]
    early = (camp > 0) & np.array([1 <= p.rookie_round <= 3 for p in players])
    protected = _starters(camp, roles)
    priority = camp * (1 - miss) / np.maximum(.01, scale)
    priority[:, solo] /= len(season.reg_weeks)
    # Keep projected starters first, then the first three rookie rounds
    # before fringe depth. A high-priority stash need not occupy the bench.
    priority += (2 * protected + early) * (1 + priority.max(axis=1, keepdims=True))
    active, taxi = cut(priority, eligible, limits, protected, lineup_value=camp)
    if limits.free_waivers:
        free = waiver & np.isin(pos, model.CORE)
        return (active | taxi)[:, None], taxi[:, None], available & free

    # A no-games rookie has no playable weeks. His stash remains rostered.
    playing = available & (base[:, None, :] > 0)
    if expected is None:
        expected = base[:, None, :] * playing
    extended = np.zeros_like(playing)
    if limits.reserve:
        games = np.array([[w not in season.byes.get(p.nfl_team, ()) for p in players] for w in season.weeks])
        # Conservative proxy for an Out tag. Neither a bye nor a rookie
        # without an NFL role makes a free reserve slot.
        missed = np.zeros_like(base, dtype=bool)
        for t, game in enumerate(games):
            out = ~playing[:, t] & (base > 0)
            extended[:, t] = np.where(game, out & missed, extended[:, t - 1] if t else False)
            missed = np.where(game, out, missed)
    parked = np.empty_like(available)
    retained = np.empty_like(available)
    claims = np.zeros_like(available)
    candidates = np.flatnonzero(waiver)
    eligible_wire = np.array([bool(slots.dedicated.get(q) or any(q in f for f in slots.flex))
                              for q in pos[candidates]])
    value = base[:, candidates] / np.maximum(.01, scale[candidates])
    prior_start = np.zeros_like(active)
    for t in range(available.shape[1]):
        line = _starters(expected[:, t] * (active | taxi), roles)
        ir = _top(priority * (active & extended[:, t]), limits.reserve)
        room = limits.active - (active & ~ir).sum(1, keepdims=True)

        # A return ends temporary room. A promoted player cannot go back
        # to taxi after the deadline. Release the least valuable depth.
        if (room < 0).any():
            cost = priority + line * (priority.max(1, keepdims=True) + 1)
            active &= ~_lowest(cost, active & ~ir, np.maximum(0, -room))
            room = np.maximum(0, room)

        # Never sacrifice a projected starter or early pick to cover a bye.
        # A promotion using IR may require a cut when the injured player returns.
        bench = active & ~(line | protected | early | ir)
        want = taxi & line
        if limits.wait_for_repeat:
            # A small one-week edge is rarely worth losing a taxi spot
            # for the season. Act immediately for an uncovered position.
            repeated = want & prior_start
            if want.any():
                for idx, k in dedicated:
                    coverage = playing[:, t, idx] & (active[:, idx] | waiver[idx])
                    repeated[:, idx] |= want[:, idx] & (coverage.sum(1) < k)[:, None]
            prior_start, want = want, repeated
        if limits.promotions and want.any():
            # If a permanent cut is necessary, avoid trading stronger bench
            # depth for a weaker one-week fill-in.
            upgrade = np.where(want, expected[:, t], 0.).max(1, keepdims=True)
            expendable = bench & (camp <= upgrade)
            count = np.minimum(want.sum(1, keepdims=True), room + expendable.sum(1, keepdims=True))
            promote = _lowest(-expected[:, t], want, count)
            drop = _lowest(priority, expendable, np.maximum(0, count - room))
            active = (active & ~drop) | promote
            taxi &= ~promote
            bench &= ~drop
            room = np.maximum(0, room - count)

        if candidates.size:
            # Waivers fill an opening, including a temporary IR vacancy.
            # To stream with a full bench, cut a fringe player for a
            # missing starter. He cannot reappear when the bye ends.
            room = room[:, 0]
            on_field = active & playing[:, t]
            options = playing[:, t, candidates] & eligible_wire
            needs = np.zeros_like(options)
            for j, col in enumerate(candidates):
                q = pos[col]
                needs[:, j] = on_field[:, pos == q].sum(1) < slots.dedicated.get(q, 0)
                if solo[col]:
                    options[:, j] &= needs[:, j]
            need = (options & needs).sum(1) - room
            if (need > 0).any():
                wire = np.where(options & needs, value, 0.).max(1, keepdims=True)
                drop = _lowest(priority, bench & (priority <= wire), np.maximum(0, need[:, None]))
                active &= ~drop
                room += drop.sum(1)
            score = value + needs * (1 + value.max(axis=1, keepdims=True))
            claims[:, t, candidates] = _lowest(-score, options, room[:, None])
        parked[:, t] = taxi
        retained[:, t] = active | taxi
    return retained, parked, claims
