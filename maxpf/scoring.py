"""League fantasy points from a Sleeper stat line: sum of scoring setting x stat, which is how Sleeper scores."""

PTS_ALLOW = [(0, 0, 'pts_allow_0'), (1, 6, 'pts_allow_1_6'), (7, 13, 'pts_allow_7_13'), (14, 20, 'pts_allow_14_20'),
             (21, 27, 'pts_allow_21_27'), (28, 34, 'pts_allow_28_34'), (35, 10 ** 6, 'pts_allow_35p')]


def league_points(stats, scoring):
    if not stats:
        return 0.0
    total = 0.0
    for k, v in scoring.items():
        if not v:
            continue
        x = stats.get(k)
        if x is None:
            continue
        try:
            total += float(x) * float(v)
        except (TypeError, ValueError):
            pass
    # a defense's points-allowed bucket, when the stat line carries only the total allowed (single games)
    if 'pts_allow' in stats and not any(k in stats for _, _, k in PTS_ALLOW) and float(stats.get('gp') or 1) <= 1:
        pa = float(stats['pts_allow'])
        for lo, hi, k in PTS_ALLOW:
            if lo <= pa <= hi:
                total += float(scoring.get(k) or 0)
                break
    return total


def games(stats):
    if not stats:
        return 0.0
    gp = stats.get('gp')
    if gp is not None:
        try:
            return float(gp)
        except (TypeError, ValueError):
            return 0.0
    return 1.0 if any(float(stats.get(k) or 0) for k in ('pts_ppr', 'pts_std', 'pts_half_ppr')) else 0.0


# Keys that only say a player was in the game: games active, played or started, snap counts, his team's snaps, ranks.
# Sleeper counts a game played for any snap, special teams included; the player model is fitted on nflverse's weekly
# stats, which have a row only when the player did something (a throw, carry, target, return, tackle or penalty).
# Sleeper's count runs 18% higher for QBs, RBs, WRs and TEs in 2020-2025 and 40% higher for tight ends, nearly
# all of it deep-bench players on special teams. Checked week by week against nflverse for 2020-2025: the two agree on
# 98% of the games either one counts.
_PRESENCE = {'gp', 'gms_active', 'gs', 'off_snp', 'def_snp', 'st_snp'}


def stat_line(stats):
    """True when one game's stats show the player doing something, not just taking snaps: a game played as the player
    model counts games."""
    if games(stats) <= 0:
        return False
    for k, v in stats.items():
        if k in _PRESENCE or k.startswith(('tm_', 'pos_rank', 'rank')):
            continue
        try:
            if float(v):
                return True
        except (TypeError, ValueError):
            pass
    return False
