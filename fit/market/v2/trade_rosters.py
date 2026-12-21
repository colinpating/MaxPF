"""Pre-trade roster reconstruction for the real-trade experiment. Local cache only."""

from functools import lru_cache

from trade_cache import cached, regular

LEAGUES = {}


def clock(tx):
    return int(tx.get("status_updated") or tx["created"]), int(tx["transaction_id"])


@lru_cache(maxsize=64)
def transactions(league, week):
    tx = cached(f"league/{league}/transactions/{week}") or []
    return sorted((x for x in tx if x["status"] == "complete"), key=clock)


def reverse(players, tx):
    for pid, team in (tx.get("adds") or {}).items():
        players[team].discard(pid)
    for pid, team in (tx.get("drops") or {}).items():
        players[team].add(pid)


@lru_cache(maxsize=256)
def snapshot(league, w):
    return {
        r["roster_id"]: set(r["players"] or [])
        for r in cached(f"league/{league}/matchups/{w}") or []
    }


def right(p):
    return int(p["season"]), p["round"], p["roster_id"]


@lru_cache(maxsize=128)
def history(league):
    """Only earlier transfers, including carry-ins from available predecessor seasons."""
    prev, out = league, []
    for _ in range(4):
        info = LEAGUES.get(prev) if prev else None
        if not info or int(info["season"]) > 2025:
            break
        for w in range(1, regular(int(info["season"])) + 1):
            for x in transactions(prev, w):
                for p in x.get("draft_picks") or []:
                    out.append((clock(x), right(p), p["owner_id"]))
        prev = info.get("previous_league_id")
    return sorted(out)


def inventory(league, info, tx, start):
    """Tradeable inventory only. Unknown owners default to originating teams."""
    year = int(info["season"])
    rights = {}
    for stamp, k, team in history(league):
        if stamp >= clock(tx):
            break
        rights[k] = team
    # A transferred right itself establishes ownership even for a missing predecessor.
    for p in tx.get("draft_picks") or []:
        rights[right(p)] = p["previous_owner_id"]
    return {
        (y, rd, t): rights.get((y, rd, t), t)
        for y in range(start, year + 4)
        for rd in range(1, 1 + min(info["settings"]["draft_rounds"], 5))
        for t in range(1, info["total_rosters"] + 1)
    }


@lru_cache(maxsize=128)
def calendar(league):
    return [
        (d, {p["player_id"] for p in cached("draft/" + d["draft_id"] + "/picks") or []})
        for d in (cached(f"league/{league}/drafts") or [])
        if d["status"] == "complete"
    ]


def before(league, start, end, tx):
    players = {t: p.copy() for t, p in snapshot(league, end).items()}
    if not players:
        return {}
    for w in range(end, start - 1, -1):
        for a in reversed(transactions(league, w)):
            if clock(a) >= clock(tx):
                reverse(players, a)
    return players


def restore(league, info, tx):
    """Locked players can still show on the old team during the transaction week.
    Cross-check the next two independent snapshots, reversing subsequent transactions.
    """
    w, teams = tx["leg"], tx["roster_ids"]

    players = before(league, w, w + 1, tx)
    check = before(league, w, w + 2, tx)
    if not all(players.get(t) for t in teams):
        return None
    given = set((tx.get("drops") or {}).keys())
    year = int(info["season"])
    during, predraft, late = False, False, set()
    for d, picks in calendar(league):
        if int(d["season"]) != year or clock(tx)[0] > (d.get("last_picked") or 0):
            continue
        during |= (d.get("start_time") or 0) <= clock(tx)[0]
        late.update(picks)
        predraft |= d["settings"]["rounds"] <= 5
    for t in players:
        players[t] -= late - given
        check.get(t, set()).difference_update(late - given)
    verify = all(players[t] == check.get(t) for t in teams)
    consistent = all(
        pid in players[t] and pid not in players[tx["adds"][pid]]
        for pid, t in (tx.get("drops") or {}).items()
    )
    flag = (
        "draft"
        if during
        else "ownership" if not consistent else "snapshot" if not verify else "verified"
    )
    return players, inventory(league, info, tx, year + int(not predraft)), flag
