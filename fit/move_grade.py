"""Regular-season labels for movement experiments. No playoff games or actual draft slots.

Use standings(a, w) for a peer's through-week outlook. Call labels(a) only after
freezing forecasts. Peer qualification follows the native regular-season record,
with division winners first. The ascending MaxPF order for the six nonqualifiers
is a proxy for the original picks under our leagues' rule. A commissioner can
override the field or use other draft rules. Never infer ownership from the slot.
"""
from types import SimpleNamespace

import numpy as np

from maxpf.sim import _seeds


def _records(a, w):
    from fit.peer_replay import week
    s = a['settings']
    if not 0 <= w <= 14 or (s['start_week'], s['playoff_week_start'], s['playoff_teams']) != (1, 15, 6):
        raise ValueError('Expected a 14-week regular season and six berths')
    median = bool(s.get('league_average_match'))
    wins, ties, pf = np.zeros((3, 12), dtype=int)
    for k in range(1, w + 1):
        games = week(a['league_id'], k)  # roster order, verified 1..12
        points = np.array([round(g['points'] * 100) for g in games])
        ids = [g['matchup_id'] for g in games]
        if None in ids or any(ids.count(i) != 2 for i in ids):
            raise ValueError('Incomplete head-to-head schedule')
        pairs = np.argsort(ids).reshape(-1, 2)
        opponent = np.empty_like(points)
        opponent[pairs] = points[pairs[:, ::-1]]
        wins += points > opponent
        ties += points == opponent
        if median:
            line = np.median(points)
            wins += points > line
            ties += points == line
        pf += points
    return wins, ties, pf


def _division(a, rows):
    count = a['settings'].get('divisions') or 0
    if count <= 1:
        return None
    div = [r['settings'].get('division') for r in rows]
    if None in div or len(set(div)) != count:
        raise ValueError('Missing divisions')
    return div


def _table(a, wins, ties, pf, div):
    season = SimpleNamespace(division=div, playoff_teams=6)
    ordered = _seeds(wins[None], ties[None], pf[None], season)[0]
    median = bool(a['settings'].get('league_average_match'))
    record = (wins + .5 * ties) / (1 + median)
    # Midranks keep a regular-season tie from becoming a roster-ID signal.
    same = (record[:, None] == record) & (pf[:, None] == pf)
    rank = (same @ (1 + ordered.argsort())) / same.sum(1)
    return dict(rank=rank, wins=record, pf=pf / 100, median=median, divisions=div is not None)


def standings(a, w):
    """Team arrays from weeks 1..w only. Rank 1 leads, ties count half, median wins normalized."""
    from fit.peer_replay import rosters
    record = _records(a, w)
    rows = rosters(a['league_id']) if (a['settings'].get('divisions') or 0) > 1 else None
    return _table(a, *record, _division(a, rows))


def labels(a):
    """Check all three record fields against the native bank. Use its PF as tiebreaker."""
    from fit.peer_replay import rosters
    wins, ties, _ = _records(a, 14)
    rows = rosters(a['league_id'])
    losses = 14 * (1 + bool(a['settings'].get('league_average_match'))) - wins - ties
    for key, actual in [('wins', wins), ('losses', losses), ('ties', ties)]:
        if not np.array_equal(actual, [r['settings'][key] for r in rows]):
            raise ValueError('Mismatch with regular-season records')

    def cents(field):
        return np.array([r['settings'][field] * 100 + r['settings'][field + '_decimal'] for r in rows])

    result = _table(a, wins, ties, cents('fpts'), _division(a, rows))
    field = result['rank'] <= 6
    if field.sum() != 6:
        raise ValueError('Unresolved playoff cutoff')
    maxpf = cents('ppts')
    outside = np.flatnonzero(~field)
    if len(np.unique(maxpf[outside])) != 6:
        raise ValueError('Unresolved non-playoff MaxPF tie')
    slot = np.full(12, np.nan)
    slot[outside] = 1 + maxpf[outside].argsort().argsort()
    return dict(**result, playoffs=field, slot=slot, override=bool(a.get('bracket_overrides_id')))


def grade(labels, playoff, top1, top3, wins=None):
    """Per-team Brier contributions. Optional expected wins are on a 14-game scale."""
    out = {}
    for key, p, observed in [('playoff', playoff, labels['playoffs']),
                              ('top1', top1, labels['slot'] <= 1),
                              ('top3', top3, labels['slot'] <= 3)]:
        p = np.asarray(p, float)
        if p.shape != (12,) or not np.all((0 <= p) & (p <= 1)):
            raise ValueError('Expected 12 finite probabilities')
        out[key + '_brier'] = (p - observed) ** 2
    if wins is not None:
        wins = np.asarray(wins, float)
        if wins.shape != (12,) or not np.all((0 <= wins) & (wins <= 14)):
            raise ValueError('Expected 12 win totals normalized to 14')
        out['wins_se'] = (wins - labels['wins']) ** 2
    return out
