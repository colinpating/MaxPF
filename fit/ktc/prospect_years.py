"""Annual title percentage points, before time discounting. Older exports only carry a total."""
import numpy as np


def fields(key):
    return [f'title_points_{key}_{i}' for i in range(1, 6)]


def annual_prices(board, key, total):
    cols = fields(key)
    if not any(c in board for c in cols):
        if any(c.startswith('title_points_') for c in board):
            raise ValueError(f'Missing {key} prospect seasons')
        return None
    values = board.reindex(columns=cols).to_numpy(float)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError(f'Invalid {key} prospect seasons')
    if not np.allclose(values @ (1.08 ** -np.arange(5)), total, atol=.000051, rtol=0):
        raise ValueError(f'{key} prospect seasons disagree with discounted title odds')
    return values


def future(row, key, year, share):
    # Years 6 and 7 still use historical shares relative to discounted first-five value.
    h = year - int(row.draft_class)
    if h < 0 or h >= len(share):
        return 0.
    if h < 5 and fields(key)[h] in row:
        return float(row[fields(key)[h]])
    return float(row['title_' + key]) * share[h]
