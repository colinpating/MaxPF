"""Exchange a dashboard request for paired five-season outcomes. No write access to Sleeper."""
from copy import copy
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np


def apply(request, fmt, league, players):
    """Move only confirmed assets. Keep player columns and the archived baseline intact."""
    if (request.get("version") != 1 or request.get("league") != fmt
            or request.get("years") != list(range(league.season + 1, league.season + 6))
            or request.get("teams") != [t.name for t in league.teams]):
        raise ValueError("Match the Redux league, teams and years to the simulation")
    a, b = request["team"], request["partner"]
    valid_team = lambda t: type(t) is int and 0 <= t < len(league.teams)
    if not valid_team(a) or not valid_team(b) or a == b:
        raise ValueError("Select two different teams")
    alt = copy(league)
    alt.picks = dict(league.picks)
    result = list(players)
    seen = set()
    for side, src, dst in [("give", a, b), ("get", b, a)]:
        if not isinstance(request.get(side), list) or not request[side]:
            raise ValueError("Both sides must send at least one asset")
        for asset in request[side]:
            if not isinstance(asset, list) or len(asset) not in (2, 4) or tuple(asset) in seen:
                raise ValueError("Invalid or repeated asset")
            seen.add(tuple(asset))
            if asset[0] == "PICK":
                year, rd, original = asset[1:]
                if (type(year) is not int or year not in (2027, 2028) or type(rd) is not int
                        or not 1 <= rd <= league.draft_rounds or not valid_team(original)
                        or league.picks.get((year, rd, original), original) != src):
                    raise ValueError(f"Invalid pick or ownership changed for {asset}")
                alt.picks[year, rd, original] = dst
                if year == 2027:
                    # Transfer every position column for this right. A scoreless pick may
                    # have none, but it still has an owner when its career rolls forward.
                    for i, player in enumerate(players):
                        if player.draws is not None and player.nfl_team == f"ROOKIE.{rd}.{original}":
                            if player.owner != src:
                                raise ValueError("Inconsistent 2027 pick ownership")
                            result[i] = replace(player, owner=dst)
            else:
                pos, name = asset
                matches = [i for i,p in enumerate(players) if p.pos == pos and p.name == name
                           and p.draws is None and p.nfl_team != "WAIVER"]
                if pos not in ("QB","RB","WR","TE") or len(matches) != 1 or players[matches[0]].owner != src:
                    raise ValueError(f"Ambiguous player or ownership changed for {asset}")
                i = matches[0]
                result[i] = replace(players[i], owner=dst)
    return alt, result


def report(request, base, traded, batches, seed):
    """One championship indicator per season and one per complete path, never a sum of odds."""
    team = request["team"]
    before, after = [p.outcomes(team)[:, :6] for p in (base, traded)]
    n = len(before)
    if before.shape != after.shape or batches < 2 or n % batches:
        raise ValueError("Expected matching paths and at least two equal batches")
    diffs = (after - before).reshape(batches, n // batches, 6).mean(axis=1)
    return dict(request=request, sims=n, batches=batches, seed=seed,
                run=datetime.now(timezone.utc).date().isoformat(),
                before=before.mean(axis=0).tolist(), after=after.mean(axis=0).tolist(),
                se=(diffs.std(axis=0, ddof=1)/np.sqrt(batches)).tolist())
