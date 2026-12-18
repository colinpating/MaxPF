"""Expand via the most underrepresented format, before activity/outcome screening."""

import csv
from collections import Counter

from collect import fmt, ok, root
from discover import C, S, batch, candidate, counts, key, owners, recall, remember


def eligible(d):
    nxt = {a.get("previous_league_id"): a for a in d.values()}
    return [
        i
        for i, a in d.items()
        if candidate(a)
        and i in nxt
        and a["status"] == "complete"
        and int(nxt[i]["season"]) == int(a["season"]) + 1
        and ok(a)
    ]


def run():
    seeds = {a["league_id"] for a in csv.DictReader((S / "league/leagues.csv").open())}
    if not (C / "initial.json").exists():
        remember("initial", recall("discovery"))
    d = recall("initial")
    seen = set()
    for hop in [3, 4]:
        groups = {
            f: [i for i, a in d.items() if candidate(a) and fmt(a) == f]
            for f in ["1qb", "sf"]
        }
        for f, group in groups.items():
            ids = list({root(i, d): i for i in sorted(group, key=key)}.values())
            users = sorted(owners(ids[:36]) - seen, key=key)
            for j in range(0, len(users), 3):
                n = Counter(
                    fmt(d[i]) for i in {root(i, d): i for i in eligible(d)}.values()
                )
                print(hop, f, j, len(d), n, counts, flush=True)
                if min(n["sf"], n["1qb"]) >= 26 or len(seen) >= 180:
                    return
                if n[f] >= 26:
                    break
                u = users[j : j + 3]
                seen.update(u)
                for row in batch(
                    [
                        "user/" + m + "/leagues/nfl/" + str(y)
                        for m in u
                        for y in range(2026, 2019, -1)
                    ]
                ):
                    for a in row or []:
                        if a["league_id"] not in seeds:
                            d.setdefault(a["league_id"], a)
                remember("discovery", d)


if __name__ == "__main__":
    run()


def supplement():
    """If the validation side remains sparse, one targeted 1QB hop."""
    from discover import cache

    d = recall("discovery")

    def ready():
        return len(
            {
                root(i, d)
                for i in eligible(d)
                if fmt(d[i]) == "1qb" and int(key(root(i, d)), 16) % 3 == 0
            }
        )

    if ready() >= 8:
        return
    seeds = {a["league_id"] for a in csv.DictReader((S / "league/leagues.csv").open())}
    group = [i for i, a in d.items() if candidate(a) and fmt(a) == "1qb"]
    ids = list({root(i, d): i for i in sorted(group, key=key)}.values())
    users = [
        u
        for u in sorted(owners(ids[:60]), key=key)
        if not cache("user/" + u + "/leagues/nfl/2026").exists()
    ][:90]
    for j in range(0, len(users), 3):
        if ready() >= 8:
            break
        for row in batch(
            [
                "user/" + u + "/leagues/nfl/" + str(y)
                for u in users[j : j + 3]
                for y in range(2026, 2019, -1)
            ]
        ):
            for a in row or []:
                if a["league_id"] not in seeds:
                    d.setdefault(a["league_id"], a)
        remember("discovery", d)
        print("additional", j, len(d), ready(), counts, flush=True)
