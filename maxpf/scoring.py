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
