"""Public discovery. All API results and keys in the private external cache only."""

import collections
import csv
import gzip
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

C = Path(os.environ["C"]).resolve()
if any(
    (d / ".git" / "HEAD").exists() or (d / ".git").is_file() for d in [C, *C.parents]
):
    raise ValueError("Use an external, private cache")
C.mkdir(mode=0o700, parents=True, exist_ok=True)
S = Path(os.environ["S"])
lock = threading.Lock()
last = 0.0
counts = collections.Counter()
local = threading.local()


def key(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


def cache(path):
    return C / (key(path) + ".json.gz")


def get(path):
    global last
    dest = cache(path)
    if dest.exists():
        return json.loads(gzip.decompress(dest.read_bytes()))
    if not hasattr(local, "http"):
        local.http = requests.Session()
    for host in ["api.sleeper.app", "api.sleeper.com"]:
        with lock:
            time.sleep(max(0, last + 0.38 - time.monotonic()))
            last = time.monotonic()
        try:
            r = local.http.get("https://" + host + "/v1/" + path, timeout=12)
            counts[r.status_code] += 1
            if r.status_code == 429:
                with lock:
                    last = time.monotonic() + 60
                continue
            if r.ok:
                obj = r.json()
                temp = dest.with_suffix("." + str(threading.get_ident()) + ".tmp")
                temp.write_bytes(gzip.compress(r.content, compresslevel=2))
                temp.replace(dest)
                return obj
        except (ValueError, requests.RequestException):
            counts["failed"] += 1
    return None


def batch(paths):
    with ThreadPoolExecutor(5) as pool:
        return list(pool.map(get, paths))


def remember(name, data):
    path = C / (name + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def recall(name):
    return json.loads((C / (name + ".json")).read_text())


def owners(ids):
    return {
        t["owner_id"]
        for a in batch(["league/" + i + "/rosters" for i in ids])
        for t in (a or [])
        if t.get("owner_id")
    }


def broad(a):
    s = a.get("settings") or {}
    slots = a.get("roster_positions") or []
    rec = (a.get("scoring_settings") or {}).get("rec", 0)
    return (
        s.get("type") == 2
        and 10 <= a.get("total_rosters", 0) <= 14
        and 0.5 <= rec <= 1
        and slots.count("QB") == 1
        and 2 <= slots.count("RB") <= 3
        and 2 <= slots.count("WR") <= 4
        and 1 <= slots.count("TE") <= 2
        and set(slots)
        <= {
            "QB",
            "RB",
            "WR",
            "TE",
            "FLEX",
            "SUPER_FLEX",
            "REC_FLEX",
            "WRRB_FLEX",
            "K",
            "DEF",
            "BN",
        }
    )


def candidate(a):
    if not broad(a) or a.get("total_rosters") != 12:
        return False
    slots = a["roster_positions"]
    sf = "SUPER_FLEX" in slots
    bn = slots.count("BN")
    skill = len(slots) - bn - slots.count("K") - slots.count("DEF")
    return (
        abs(bn - (10 if sf else 11)) <= 2
        and abs(skill - (10 if sf else 8)) <= 1
        and slots.count("WR") <= 3
        and abs(slots.count("FLEX") - (3 if sf else 2)) <= 1
    )


def run():
    seeds = {a["league_id"] for a in csv.DictReader((S / "league/leagues.csv").open())}
    members = owners(sorted(seeds))
    found = {}
    print("initial members", len(members), counts, flush=True)
    for hop in [1, 2]:
        for j in range(0, len(members), 3):
            paths = [
                "user/" + u + "/leagues/nfl/" + str(y)
                for u in sorted(members, key=key)[j : j + 3]
                for y in range(2026, 2019, -1)
            ]
            for group in batch(paths):
                for a in group or []:
                    i = a["league_id"]
                    if i not in seeds and len(found) < 1500:
                        found[i] = a
            remember("discovery", found)
            print(
                hop,
                j,
                len(found),
                sum(map(candidate, found.values())),
                counts,
                flush=True,
            )
            if len(found) >= 1500:
                break
        if hop == 1 and len(found) < 1500:
            ids = [i for i, a in found.items() if broad(a)]
            nxt = owners(sorted(ids, key=key)[:80]) - members
            print("second hop members", len(nxt), flush=True)
            members = nxt


if __name__ == "__main__":
    run()
