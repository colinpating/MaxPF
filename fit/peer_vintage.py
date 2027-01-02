"""Sensitivity using roster_forward's expanding veteran fits.

The earlier fit uses the complete preceding NFL season, including Week 18.
Hold Week 17 fantasy rosters fixed and keep the standard fallback for players
outside the fitted cohort. No target scoring or attendance columns are read.
"""
from collections import Counter
from math import isfinite

from maxpf.nextmodel import TEAM_GAMES


def earlier(L, inputs, rows, forward):
    """Return nextseason.build inputs and aggregate veteran coverage."""
    fields = ['player_id', 'position', 'M', 'level', 'p_lost', 'availability']
    vintage = forward.loc[forward.season == L.season + 1, fields]
    if vintage.empty or vintage.player_id.duplicated().any():
        raise ValueError('Expected one expanding forecast per player for the target year')

    # A GSIS ID can have a second, dormant Sleeper listing. Give the refit
    # to the listing with the most appearances in the three input seasons.
    prod, notes = inputs
    index = {}
    for pid, row in rows.items():
        if not row.get('gsis') or pid not in prod:
            continue
        games = row['n'] + sum(g for _, g in row['hist'][:2])
        key = row['gsis'], row['pos']
        index[key] = max(index.get(key, (-1, '')), (games, pid))

    out = prod.copy()
    counts = Counter(forecasts=len(vintage))
    for p in vintage.itertuples(index=False):
        key = p.player_id, p.position
        if key not in index:
            continue
        _, pid = index[key]
        # Convert using only the previous winter's positional means.
        level = p.level * (L.M_now['TE'] / p.M if p.position == 'TE' else 1.)
        if not (isfinite(level) and 0 <= p.p_lost <= 1 and 0 <= p.availability <= 1):
            raise ValueError('Invalid expanding forecast')
        lost = min(.98, p.p_lost)
        share = min(.995, max(.2, p.availability / (1 - lost)))
        out[pid] = dict(level=level, p_lost=lost, games=p.availability * TEAM_GAMES,
                        share=share, matched=True)
        counts['matched'] += 1
        counts[p.position] += 1
    return (out, list(notes)), dict(counts)
