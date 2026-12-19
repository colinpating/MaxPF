"""Read the fixed regular-feed sample and Colin's linked seasons into an external cache."""

import csv
import os
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "active"))
from collect import cached, fmt, regular, root
from discover import candidate, counts, get, key, recall

T = Path(os.environ["T"]).resolve()
assert not any(
    (p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in [T, *T.parents]
)
T.mkdir(exist_ok=True, mode=0o700)


def census():
    d = recall("discovery")
    sample = {}
    records = {}

    def add(i, weeks, own):
        for w in weeks:
            for tx in w:
                if tx.get("type") == "trade" and tx.get("status") == "complete":
                    tid = tx["transaction_id"]
                    if tid not in records or own:
                        records[tid] = (i, tx, own)

    for i, a in d.items():
        y = int(a["season"])
        if 2020 <= y <= 2025 and candidate(a):
            weeks = [
                cached(f"league/{i}/transactions/{w}") for w in range(1, regular(y) + 1)
            ]
            if all(isinstance(t, list) for t in weeks):
                sample[i] = a
                add(i, weeks, False)
    print(
        "initial",
        len(sample),
        len({root(i, d) for i in sample}),
        len(records),
        flush=True,
    )
    assert len(records) == 2871
    with Path(os.environ["LEAGUES"]).open() as fp:
        own = {x["league_id"] for x in csv.DictReader(fp)}
    todo = sorted(own, key=key)
    while todo:
        i = todo.pop()
        a = get("league/" + i)
        assert a and a["league_id"] == i
        sample[i] = d[i] = a
        prev = a.get("previous_league_id")
        if prev and str(prev) != "0" and prev not in own:
            own.add(prev)
            todo.append(prev)
        weeks = [get(f"league/{i}/transactions/{w}") for w in range(23)]
        assert all(isinstance(t, list) for t in weeks)
        add(i, weeks, True)
    print(
        "own",
        len(own),
        len(records),
        Counter((fmt(d[i]), d[i]["season"]) for i, t, b in records.values() if b),
        flush=True,
    )
    print(
        "side counts",
        Counter(len(t["roster_ids"]) for i, t, b in records.values()),
        "payments",
        sum(bool(t.get("waiver_budget")) for i, t, b in records.values()),
    )
    return d, sample, records


def paths(d, records):
    links = defaultdict(list)
    for i, a in d.items():
        links[a.get("previous_league_id")].append(i)
    targets = {}
    for i, t, b in records.values():
        for pick in t["draft_picks"] or []:
            y = int(pick["season"])
            if y > 2026:
                continue
            k = i
            while k and int(d[k]["season"]) < y:
                q = [
                    z
                    for z in links[k]
                    if int(d[z]["season"]) == int(d[k]["season"]) + 1
                ]
                k = q[0] if len(q) == 1 else None
            if k and int(d[k]["season"]) == y:
                targets[i, y] = k
    return targets


def run():
    d, sample, records = census()
    targets = paths(d, records)
    (T / "raw.pkl").write_bytes(pickle.dumps((d, sample, records, targets)))
    print(
        "draft targets",
        Counter(int(d[k]["season"]) for k in set(targets.values())),
        flush=True,
    )
    for j, k in enumerate(sorted(set(targets.values()), key=lambda x: d[x]["season"])):
        drafts = get("league/" + k + "/drafts")
        for a in drafts or []:
            if a["status"] == "complete" and a["season"] == d[k]["season"]:
                did = a["draft_id"]
                get(f"draft/{did}/picks")
                get(f"draft/{did}/traded_picks")
                if not a.get("slot_to_roster_id"):
                    get(f"draft/{did}")
                    get("league/" + k + "/rosters")
        if j % 20 == 0:
            print(j, counts, flush=True)
    print("drafts", counts, flush=True)
    for i in sample:
        for j in range(1, regular(sample[i]["season"]) + 1):
            if cached(f"league/{i}/matchups/{j}") is None:
                get(f"league/{i}/matchups/{j}")
    print("fixtures", counts, flush=True)


if __name__ == "__main__":
    run()
