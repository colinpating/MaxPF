"""Preselect on format and renewal only. No score or activity sorting."""

import gzip
import json
import sys
from collections import Counter, defaultdict

from discover import batch, cache, candidate, counts, key, recall, remember


def cached(path):
    file = cache(path)
    if file.exists():
        return json.loads(gzip.decompress(file.read_bytes()))


def regular(y):
    return 13 if int(y) < 2021 else 14


def fmt(a):
    return "sf" if "SUPER_FLEX" in a["roster_positions"] else "1qb"


def ok(a):
    s = a["settings"]
    pos = a["roster_positions"]
    return (
        s.get("playoff_teams") == 6
        and s.get("playoff_week_start") == regular(a["season"]) + 1
        and not any(
            s.get(k)
            for k in (
                "playoff_round_type",
                "playoff_seed_type",
                "league_average_match",
                "best_ball",
                "playoff_reseed",
            )
        )
        and (s.get("divisions") or 0) in [0, 2]
        and not {"WRRB_FLEX", "REC_FLEX"}.intersection(pos)
        and pos.count("SUPER_FLEX") <= 1
        and pos.count("FLEX") <= 5
        and pos.count("K") <= 1
        and pos.count("DEF") <= 1
    )


def root(i, d):
    while i in d and d[i].get("previous_league_id") not in (None, "0", 0, ""):
        i = d[i]["previous_league_id"]
    return i


def sample(n):
    d = recall("discovery")
    nxt = {a.get("previous_league_id"): a for a in d.values()}
    good = [i for i, a in d.items() if candidate(a)]
    renewed = [
        i
        for i in good
        if i in nxt
        and d[i]["status"] == "complete"
        and int(nxt[i]["season"]) == int(d[i]["season"]) + 1
    ]
    matched = [i for i in renewed if ok(d[i])]
    print(
        "funnel",
        [(len(a), len({root(i, d) for i in a})) for a in [d, good, renewed, matched]],
        flush=True,
    )
    # Rotate formats, preferring distinct histories before a second season.
    used = Counter()
    groups = defaultdict(list)
    for i in sorted(matched, key=key):
        f = root(i, d)
        groups[fmt(d[i])].append((used[f], d[i]["total_rosters"] != 12, key(f), i))
        used[f] += 1
    stacks = [sorted(g, reverse=True) for g in groups.values()]
    ids = []
    while any(stacks):
        for g in stacks:
            if g:
                ids.append(g.pop()[-1])
    # One hash-selected training season per history. Keep additional
    # seasons on the validation side for independent roster/fixture checks.
    histories = set()
    formats = Counter()
    train, held, extra = [], [], []
    for i in ids:
        h = root(i, d)
        test = int(key(h), 16) % 3 == 0
        if h in histories:
            if test:
                extra.append(i)
            continue
        lg = fmt(d[i])
        if formats[lg] >= 36:
            continue
        histories.add(h)
        formats[lg] += 1
        (held if test else train).append(i)
    ids = train + held + extra
    print("split", len(train), len(held), len(extra), flush=True)
    print(
        "panel",
        Counter((fmt(d[i]), d[i]["total_rosters"]) for i in ids[:n]),
        flush=True,
    )
    return ids[:n]


def block(i, a):
    l = "league/" + i + "/"
    reg = regular(a["season"])
    rs, b = batch([l + "rosters", l + "winners_bracket"])
    if not rs or not b:
        return "missing"
    if len(rs) != a["total_rosters"] or any(not x.get("owner_id") for x in rs):
        return "vacant"
    if not {1, 3} <= {
        x.get("p") for x in b if x.get("r") == 3 and x.get("w") and x.get("l")
    }:
        return "unfinished"
    tx = batch([l + "transactions/" + str(w) for w in range(1, reg + 1)])
    if any(r is None for r in tx):
        return "missing"
    events = {
        e["transaction_id"]: e
        for row in tx
        for e in row
        if e.get("status") == "complete"
    }
    trades = sum(e["type"] == "trade" for e in events.values())
    adds = sum(
        len(e.get("adds") or {})
        for e in events.values()
        if e["type"] in ["waiver", "free_agent"]
    )
    if trades < 3:
        return "few trades"
    if adds < len(rs) * 2:
        return "few adds"
    weeks = batch([l + "matchups/" + str(w) for w in range(1, reg + 4)])
    if any(not w or len(w) != len(rs) for w in weeks):
        return "missing"
    return "ready"


def run(n):
    d = recall("discovery")
    ids = sample(n)
    remember("panel", ids)
    states = {}
    for i in ids:
        assert candidate(d[i]) and ok(d[i])
        if int(key(root(i, d)), 16) % 3 == 0 and not any(
            int(key(root(k, d)), 16) % 3 == 0 for k in states
        ):
            print("training complete", flush=True)
        states[i] = block(i, d[i])
        remember("states", states)
        print(len(states), Counter(states.values()), counts, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "stats":
        for y in range(2025, 2014, -1):
            x = batch([f"stats/nfl/regular/{y}/{w}" for w in range(1, regular(y) + 4)])
            print(y, sum(bool(t) for t in x), counts, flush=True)
    else:
        from widen import supplement

        supplement()
        run(int(sys.argv[1]))
