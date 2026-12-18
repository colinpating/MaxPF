"""Title odds a player-season adds to a team, from the replays of Colin's two leagues (fit/title_value.py, 2015-2025,
150 drafts x 40 schedules a season; the 'title' fit in its output json):

    title odds (percentage points) = 100 x k x (v / 100) ^ g,   v = season points above the curve's level x games, >= 0

The optional SF sensitivity uses the 1.00 replay in superflex_levels.json.
The default player and pick paths use linear rates.
"""
import numpy as np
import pandas as pd

CURVE = {
    'sf': dict(k=0.04704420627904999, g=1.5502546335933467,
               LV=dict(QB=12.823963833380983, RB=6.948220523201832, WR=7.299791450550725, TE=6.670786636565853)),
    '1qb': dict(k=0.04228040699798675, g=1.7712366606552856,
                LV=dict(QB=15.239603314541082, RB=6.370931137209225, WR=7.0314308777707595, TE=5.088825191395005)),
}


def title_odds(pts, games, pos, lg):
    """Percentage points of title odds for season points `pts` over `games` games at position `pos` (TE points with the
    league's premium already in them)."""
    c = CURVE[lg]
    lv = pd.Series(np.atleast_1d(pos)).map(c['LV']).values
    v = np.maximum(0.0, np.atleast_1d(np.asarray(pts, float)) - lv * np.atleast_1d(np.asarray(games, float)))
    return 100 * c['k'] * (v / 100) ** c['g']
