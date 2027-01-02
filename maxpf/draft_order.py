"""Opponents' rookie draft priorities. Consensus stays visible and unchanged.

The league and position curves are log-average rookie draft ranks against NFL pick
from 2014–20 MyFantasyLeague drafts. See fit/draft_order/replay.py to reproduce.
"""
import numpy as np

PROJECTED_WEIGHT = .50
ACTUAL_WEIGHT = .65
SLOTS = (1, 5, 12, 24, 40, 64, 100, 150, 220, 300)
RANKS = {
    'sf': {
        'QB': [5.8, 7.6, 8.3, 11.1, 18.9, 33.8, 46.6, 56.5, 65.1, 70.4],
        'RB': [1.6, 2.4, 3.9, 5.6, 8.5, 15.2, 25.6, 36.1, 45.2, 51.1],
        'TE': [7.7, 8.1, 10.7, 18.6, 28.3, 41.0, 55.3, 67.2, 76.1, 80.9],
        'WR': [1.7, 2.9, 6.2, 10.8, 16.0, 24.8, 40.0, 54.7, 63.2, 66.7],
    },
    '1qb': {
        'QB': [18.8, 22.3, 24.0, 26.3, 35.4, 50.3, 62.4, 72.2, 79.4, 83.1],
        'RB': [1.1, 1.3, 2.0, 3.8, 6.6, 12.6, 22.2, 32.2, 41.4, 47.5],
        'TE': [7.4, 7.7, 10.5, 17.9, 27.0, 39.6, 53.5, 65.0, 73.9, 79.0],
        'WR': [2.4, 3.6, 6.1, 9.4, 14.0, 22.4, 37.6, 52.5, 61.4, 65.1],
    },
}


def opponent_ranks(board, fmt, *, projected=PROJECTED_WEIGHT, actual=ACTUAL_WEIGHT):
    """Return 1-based ranks aligned to the input board, already sorted by consensus.

    Blend consensus and the position-specific NFL prior in log-rank space.
    A slot imputed from the fantasy ranking adds no independent information. Leave
    its score at consensus. A measured slot can still move its neighbors past it.
    """
    rank = np.arange(1, len(board) + 1, dtype=float)
    if not {'rank_sf', 'rank_1qb', 'pos', 'proj_pick', 'nfl_slot'} <= set(board.columns):
        return rank
    score = np.log(rank)
    table = RANKS['sf' if fmt.get('superflex') else '1qb']
    picks = board.proj_pick.to_numpy(dtype=float, na_value=np.nan)
    weight = board.nfl_slot.map({'prospect model': projected, 'actual': actual}).fillna(0).to_numpy()
    for pos, curve in table.items():
        use = board.pos.eq(pos).fillna(False).to_numpy(dtype=bool) & (weight > 0) & np.isfinite(picks) & (picks > 0)
        prior = np.interp(picks[use], SLOTS, np.log(curve))
        score[use] += weight[use] * (prior - score[use])
    return np.argsort(np.argsort(score, kind='stable')).astype(float) + 1
