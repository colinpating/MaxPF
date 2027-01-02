"""Exact best-lineup math for MaxPF, vectorized over simulations and weeks.

With every score >= 0, the best lineup takes the top n_p scorers at each position for some count vector
(n_QB, n_RB, n_WR, n_TE) that the slots can hold. So the best total is the max, over the count vectors the slots allow,
of the sum of each position's top-n prefix sums. Which count vectors are allowed follows from Hall's condition on the
flex slots: for every set of positions A, the players beyond A's dedicated slots must fit in the flex slots that take
any position in A. K and DEF only fill their own slots.

The same count vectors give the lineup a manager would start: pick the count vector that is best on expected points,
start those players, and score what they actually did.
"""
from dataclasses import dataclass, field
from itertools import combinations, product

import numpy as np

CORE = ('QB', 'RB', 'WR', 'TE')
SOLO = ('K', 'DEF')
FLEX_ELIGIBLE = {
    'FLEX': frozenset({'RB', 'WR', 'TE'}),
    'WRRB_FLEX': frozenset({'RB', 'WR'}),
    'REC_FLEX': frozenset({'WR', 'TE'}),
    'SUPER_FLEX': frozenset({'QB', 'RB', 'WR', 'TE'}),
}
ALIASES = {'SUPERFLEX': 'SUPER_FLEX', 'SF': 'SUPER_FLEX', 'OP': 'SUPER_FLEX', 'WR/RB': 'WRRB_FLEX', 'W/R': 'WRRB_FLEX',
           'WR/TE': 'REC_FLEX', 'W/T': 'REC_FLEX', 'WR/RB/TE': 'FLEX', 'RB/WR/TE': 'FLEX', 'W/R/T': 'FLEX'}
BENCH = frozenset({'BN', 'BE', 'IR', 'TAXI'})


@dataclass
class Slots:
    dedicated: dict = field(default_factory=dict)      # position -> number of slots (QB, RB, WR, TE, K, DEF)
    flex: list = field(default_factory=list)           # one frozenset of eligible positions per flex slot
    unsupported: list = field(default_factory=list)    # slots this tool can't fill (IDP etc.)

    @property
    def n_starters(self):
        return sum(self.dedicated.values()) + len(self.flex)

    def label(self):
        parts = [f'{n} {p}' for p, n in self.dedicated.items() if n]
        names = {FLEX_ELIGIBLE['FLEX']: 'flex', FLEX_ELIGIBLE['SUPER_FLEX']: 'superflex',
                 FLEX_ELIGIBLE['WRRB_FLEX']: 'WR/RB flex', FLEX_ELIGIBLE['REC_FLEX']: 'WR/TE flex'}
        for f in sorted(set(self.flex), key=lambda x: len(x)):
            parts.append(f'{self.flex.count(f)} {names.get(f, "/".join(sorted(f)))}')
        return ', '.join(parts)


def parse_slots(roster_positions):
    s = Slots(dedicated={p: 0 for p in CORE + SOLO})
    for raw in roster_positions:
        p = ALIASES.get(str(raw).upper(), str(raw).upper())
        if p in BENCH:
            continue
        if p in s.dedicated:
            s.dedicated[p] += 1
        elif p in FLEX_ELIGIBLE:
            s.flex.append(FLEX_ELIGIBLE[p])
        else:
            s.unsupported.append(p)
    return s


def _feasible(n, slots):
    """Can count vector n (dict position -> players started) fill the slots without breaking eligibility?"""
    extra = {p: max(n[p] - slots.dedicated[p], 0) for p in CORE}
    present = [p for p in CORE if extra[p] > 0]
    for k in range(1, len(present) + 1):
        for A in combinations(present, k):
            cap = sum(1 for f in slots.flex if f & set(A))
            if sum(extra[p] for p in A) > cap:
                return False
    return True


def count_vectors(slots, have):
    """Count vectors (n_QB, n_RB, n_WR, n_TE) worth checking for a roster with `have[p]` players at each position:
    feasible ones that can't take one more player."""
    hi = {p: min(have.get(p, 0), slots.dedicated[p] + sum(1 for f in slots.flex if p in f)) for p in CORE}
    feas = []
    for v in product(*[range(hi[p] + 1) for p in CORE]):
        n = dict(zip(CORE, v))
        if _feasible(n, slots):
            feas.append(v)
    fs = set(feas)
    out = []
    for v in feas:
        grow = False
        for i in range(4):
            w = list(v); w[i] += 1
            if tuple(w) in fs:
                grow = True
                break
        if not grow:
            out.append(v)
    return np.array(out, dtype=int).reshape(-1, 4)


def prefix(x):
    """Sorted-descending prefix sums along the last axis, with a leading 0: shape (..., n+1)."""
    s = -np.sort(-x, axis=-1)
    return np.concatenate([np.zeros(x.shape[:-1] + (1,), x.dtype), np.cumsum(s, axis=-1)], axis=-1)


def best_and_started(scores, expected, pos_idx, slots, combos, *, starter_scores=None):
    """scores, expected: (..., n_players) actual points and what a manager expects (0 when out).
    pos_idx: dict position -> array of player columns. Returns (max_total, started_total) with shape (...).

    max_total: best lineup in hindsight (MaxPF). started_total: the lineup that is best on expected points.
    """
    # In short-handed lineups even a zero-expectation player can be picked.
    # Taxi-only players count for MaxPF, but cannot score in those empty slots.
    if starter_scores is None:
        starter_scores = scores
    lead = scores.shape[:-1]
    best = np.zeros(lead, scores.dtype)
    started = np.zeros(lead, scores.dtype)
    # K / DEF: own slots only
    for p in SOLO:
        k = slots.dedicated.get(p, 0)
        cols = pos_idx.get(p, np.array([], int))
        if k and len(cols):
            k = min(k, len(cols))
            best += prefix(scores[..., cols])[..., k]
            order = np.argsort(-expected[..., cols], axis=-1, kind='stable')
            started += np.take_along_axis(starter_scores[..., cols], order[..., :k], axis=-1).sum(-1)
    if not len(combos):
        return best, started
    pre_best, pre_exp, pre_act = {}, {}, {}
    for p in CORE:
        cols = pos_idx.get(p, np.array([], int))
        if len(cols):
            pre_best[p] = prefix(scores[..., cols])
            order = np.argsort(-expected[..., cols], axis=-1, kind='stable')
            ex = np.take_along_axis(expected[..., cols], order, axis=-1)
            ac = np.take_along_axis(starter_scores[..., cols], order, axis=-1)
            z = np.zeros(lead + (1,), scores.dtype)
            pre_exp[p] = np.concatenate([z, np.cumsum(ex, -1)], -1)
            pre_act[p] = np.concatenate([z, np.cumsum(ac, -1)], -1)
        else:
            pre_best[p] = pre_exp[p] = pre_act[p] = np.zeros(lead + (1,), scores.dtype)
    tot_best = np.full(lead, -np.inf, scores.dtype)
    tot_exp = np.full(lead, -np.inf, scores.dtype)
    chosen = np.zeros(lead, scores.dtype)
    for v in combos:
        tb = sum(pre_best[p][..., v[i]] for i, p in enumerate(CORE))
        te = sum(pre_exp[p][..., v[i]] for i, p in enumerate(CORE))
        ta = sum(pre_act[p][..., v[i]] for i, p in enumerate(CORE))
        tot_best = np.maximum(tot_best, tb)
        better = te > tot_exp + 1e-9
        tot_exp = np.where(better, te, tot_exp)
        chosen = np.where(better, ta, chosen)
    return best + tot_best, started + chosen
