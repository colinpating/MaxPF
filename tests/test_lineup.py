"""The fast lineup math must match an exact assignment solver on random rosters and scores."""
import os, sys
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
from maxpf.lineup import parse_slots, count_vectors, best_and_started, CORE, FLEX_ELIGIBLE

LEAGUES = {
    'superflex 3 flex': ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'FLEX', 'SUPER_FLEX'] + ['BN'] * 15,
    '1QB 2 flex K DEF': ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'FLEX', 'FLEX', 'K', 'DEF'] + ['BN'] * 15,
    'mixed flex': ['QB', 'RB', 'WR', 'WR', 'TE', 'WRRB_FLEX', 'REC_FLEX', 'FLEX', 'SUPER_FLEX'],
}


def brute(scores, positions, slots_list):
    elig = []
    for sl in slots_list:
        elig.append({sl} if sl in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF') else set(FLEX_ELIGIBLE[sl]))
    cost = np.array([[(-scores[j] if positions[j] in e else 1e9) for j in range(len(positions))] for e in elig])
    r, c = linear_sum_assignment(cost)
    return sum(-cost[i, j] for i, j in zip(r, c) if cost[i, j] < 1e8)


def test_matches_assignment_solver():
    rng = np.random.default_rng(1)
    for name, rp in LEAGUES.items():
        slots = parse_slots(rp)
        slots_list = [p for p in (x.upper() for x in rp) if p not in ('BN',)]
        for trial in range(150):
            counts = {p: int(rng.integers(0, 8)) for p in CORE}
            counts.update({'K': int(rng.integers(0, 3)), 'DEF': int(rng.integers(0, 3))})
            positions = [p for p, n in counts.items() for _ in range(n)]
            if not positions:
                continue
            scores = rng.gamma(1.5, 6, size=len(positions)) * (rng.random(len(positions)) > 0.15)
            pos_idx = {p: np.array([i for i, q in enumerate(positions) if q == p], int) for p in counts}
            combos = count_vectors(slots, counts)
            best, _ = best_and_started(scores[None, :], scores[None, :], pos_idx, slots, combos)
            want = brute(scores, positions, slots_list)
            assert abs(best[0] - want) < 1e-6, (name, trial, best[0], want)


def test_started_lineup_uses_expected_points():
    slots = parse_slots(['QB', 'RB', 'WR', 'FLEX'])
    positions = ['QB', 'RB', 'RB', 'WR']
    pos_idx = {p: np.array([i for i, q in enumerate(positions) if q == p], int) for p in set(positions)}
    combos = count_vectors(slots, {'QB': 1, 'RB': 2, 'WR': 1, 'TE': 0})
    scores = np.array([[20.0, 3.0, 25.0, 10.0]])
    expected = np.array([[18.0, 15.0, 9.0, 12.0]])           # the RB2 blows up from the bench
    best, started = best_and_started(scores, expected, pos_idx, slots, combos)
    assert best[0] == 58.0 and started[0] == 58.0             # both RBs start (FLEX) either way here
    expected = np.array([[18.0, 15.0, 9.0, 12.0]])
    slots = parse_slots(['QB', 'RB', 'WR'])
    combos = count_vectors(slots, {'QB': 1, 'RB': 2, 'WR': 1, 'TE': 0})
    best, started = best_and_started(scores, expected, pos_idx, slots, combos)
    assert best[0] == 55.0 and started[0] == 33.0


if __name__ == '__main__':
    test_matches_assignment_solver(); test_started_lineup_uses_expected_points(); print('ok')
