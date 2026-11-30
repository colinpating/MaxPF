"""Title odds a player-season adds to a team, from the replays of Colin's two leagues (fit/title_value.py, 2015-2025,
150 drafts x 40 schedules a season; the 'title' fit in its output json):

    title odds (percentage points) = 100 x k x (v / 100) ^ g,   v = season points above the curve's level x games, >= 0

It rises faster than points for big seasons (g about 1.7). On the replays a straight line (0.0712 per 100 points in
Super Dynasty) fits the middle but undervalues seasons worth 12 or more points of title odds by a fifth to a third, and
gives nothing to the near-replacement seasons that still help a team now and then. Ranges from resampling the
replays: Super Dynasty g 1.48-2.06, Die Nasty 1.54-2.26.
"""
import numpy as np
import pandas as pd

CURVE = {
    'sf': dict(k=0.034898163849550745, g=1.7152122792902063,
               LV=dict(QB=11.269263194583703, RB=5.520405770307528, WR=6.32812455654035, TE=5.580071295677071)),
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
