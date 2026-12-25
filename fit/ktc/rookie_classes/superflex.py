"""Where superflex drafts took each player, 2010-2020. FantasyPros has no superflex dynasty list before October 2020.

Finds leagues on MyFantasyLeague whose lineup allows two quarterbacks. Their rookie drafts held after the NFL draft give the
order of each class (superflex_orders.csv) and their dynasty start-ups give a board of all players each summer
(superflex_boards.csv). Offense only. Responses are cached outside Git. Asks for about one page a second.

usage: python3 superflex.py CACHE IDS.csv ORDERS.pkl      (IDS maps mfl_id to gsis_id, ORDERS holds the one-QB consensus)
"""
import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
CACHE = Path(sys.argv[1])
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
# the last day of each NFL draft
DRAFT = {2010: (4, 24), 2011: (4, 30), 2012: (4, 28), 2013: (4, 27), 2014: (5, 10), 2015: (5, 2), 2016: (4, 30),
         2017: (4, 29), 2018: (4, 28), 2019: (4, 27), 2020: (4, 25)}
TERMS = ["superflex", "super flex", "super-flex", "2qb", "2 qb", "2-qb", "two qb", "twoqb", "qb flex", "sflex", "sf dynasty",
         "quarterback", "dynasty sf", "start 2", "q flex", "qflex", "op flex", "offensive player", "superflx"]
ENOUGH = 35                 # drafts a class before the search stops
EXTRA = 400                 # other leagues with dynasty in the name, for the thin early classes
BOARDS = 2014               # the first summer with enough superflex start-ups
CUTOFF = (7, 15)            # later drafts know about training camp
OFFENSE = ("QB", "RB", "WR", "TE", "FB")
DYNASTY = re.compile(r"dynasty|devy|empire|keeper|contract|startup|start-up|salary|legacy|dlf|twoqb|adp", re.I)
REDRAFT = re.compile(r"redraft|re-draft|best ?ball|bestball|idp only|one.?year|orphan", re.I)
lock, last = threading.Lock(), [0.0]


def get(year, **query):
    path = f"{year}/export?" + urllib.parse.urlencode(query | {"JSON": 1})
    file = CACHE / (hashlib.md5(path.encode()).hexdigest() + ".json")
    if file.exists():
        return json.loads(file.read_text())
    for attempt in range(3):
        with lock:
            time.sleep(max(0, .75 - (time.time() - last[0])))
            last[0] = time.time()
        try:
            request = urllib.request.Request("https://api.myfantasyleague.com/" + path, headers={"User-Agent": "MaxPF rookie study"})
            data = json.loads(urllib.request.urlopen(request, timeout=25).read().decode("utf8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(20 * (attempt + 1))
                continue
            data = {"error": f"http {e.code}"}
        except (OSError, ValueError):
            time.sleep(3)
            continue
        file.write_text(json.dumps(data))
        return data
    file.write_text('{"error": "unreachable"}')     # a few old league servers are gone
    return {}


def rows(data, *keys):
    for k in keys:
        data = data.get(k) if isinstance(data, dict) else None
    return data if isinstance(data, list) else [data] if data else []


def two_quarterbacks(limit):
    return bool(limit) and not limit.startswith("0") and limit not in ("1", "1-1")


def drafts(year, league, name, players):
    """This league's rookie drafts since the NFL draft and its dynasty start-up, if its lineup allows two quarterbacks."""
    start, found = dt.datetime(year, *DRAFT[year], 22).timestamp(), []
    for unit in rows(get(year, TYPE="draftResults", L=league), "draftResults", "draftUnit"):
        picks = [p for p in rows(unit, "draftPick") if p.get("player") not in (None, "", "----", "0000")]
        offense = [p for p in picks if players.get(p["player"], {}).get("position") in OFFENSE]
        new = lambda some: [str(players.get(p["player"], {}).get("draft_year")) for p in some].count(str(year))
        times = [int(p["timestamp"]) for p in picks if str(p.get("timestamp", "")).isdigit()]
        if len(picks) < 12 or not times:
            continue
        first = dt.datetime.fromtimestamp(min(times))
        if new(picks[:30]) >= .75 * len(picks[:30]):
            kind = "rookies" if min(times) >= start else None
        else:
            summer = year >= BOARDS and (2, 1) <= (first.month, first.day) <= (9, 5)
            kind = "start-up" if summer and len(picks) >= 120 and new(offense[:60]) <= 25 and DYNASTY.search(name) and not REDRAFT.search(name) else None
        limits = kind and {p["name"]: p["limit"] for p in rows(get(year, TYPE="league", L=league), "league", "starters", "position")}
        if kind and two_quarterbacks(limits.get("QB", "")):
            found.append((kind, league, first, [p["player"] for p in sorted(offense, key=lambda p: (int(p["round"]), int(p["pick"])))]))
    return found


def search(year, players):
    named = {}
    for term in TERMS:
        for l in rows(get(year, TYPE="leagueSearch", SEARCH=term), "leagues", "league"):
            named.setdefault(l["id"], l.get("name") or "")
    sure = re.compile(r"super.?-?flex|2.?-?qb|two.?-?qb|sflex|qb.?flex|2.?-?quarter", re.I)
    kept = re.compile(r"dynasty|rookie|keeper|devy|empire|legacy|contract", re.I)
    ids = sorted(named, key=lambda i: -(2 * bool(sure.search(named[i])) + bool(kept.search(named[i]))))
    if year <= 2013:
        more = [l for l in rows(get(year, TYPE="leagueSearch", SEARCH="dynasty"), "leagues", "league") if l["id"] not in named]
        random.Random(1).shuffle(more)
        named |= {l["id"]: l.get("name") or "" for l in more[:EXTRA]}
        ids += [l["id"] for l in more[:EXTRA]]
    out = []
    with ThreadPoolExecutor(5) as pool:
        for i in range(0, len(ids), 20):
            for found in pool.map(lambda x: drafts(year, x, named[x], players), ids[i:i + 20]):
                out += found
            if sum(d[0] == "rookies" for d in out) >= ENOUGH:
                break
    return out


def full_boards(orders):
    """Drop start-ups held after teams had kept their stars: most of the usual top 24 have to go in the first 48."""
    count = {}
    for o in orders:
        for g in o[:24]:
            count[g] = count.get(g, 0) + 1
    stars = sorted(count, key=lambda g: -count[g])[:24]
    return [o for o in orders if sum(g in o[:48] for g in stars) >= 18]


def average(orders):
    """Trimmed mean place per player. A player missing from a draft counts as taken after it ended, and the trim drops the
    leagues that already held him."""
    seen = {}
    for order in orders:
        for g in order:
            seen[g] = seen.get(g, 0) + 1
    out = {}
    for g, n in seen.items():
        if n >= max(1, .25 * len(orders)):
            places = sorted(o.index(g) + 1 if g in o else len(o) + 6 for o in orders)
            cut = len(places) // 4
            out[g] = float(np.mean(places[cut:len(places) - cut]))
    return sorted(out.items(), key=lambda x: x[1])


def clean(name):
    return re.sub(r"\s+", " ", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", re.sub(r"[^a-z ]", "", name.lower().replace("-", " ")))).strip()


def main():
    ids = pd.read_csv(sys.argv[2], dtype=str, usecols=["mfl_id", "gsis_id"]).dropna().drop_duplicates("mfl_id")
    ids = ids.set_index("mfl_id").gsis_id.to_dict()
    one_qb = pd.read_pickle(sys.argv[3])["1qb"]
    people = pd.read_parquet(RAW / "players.parquet", columns=["gsis_id", "display_name", "rookie_season"])
    people = people.dropna(subset=["gsis_id"]).drop_duplicates("gsis_id")
    rookies = {(clean(p.display_name), p.rookie_season): p.gsis_id for p in people.itertuples()}
    names = people.set_index("gsis_id").display_name.to_dict()
    classes, boards = [], []
    for year in DRAFT:
        players = {p["id"]: p for p in rows(get(year, TYPE="players", DETAILS=1), "players", "player")}

        def person(i):
            return ids.get(i) or rookies.get((clean(" ".join(players[i]["name"].split(", ")[::-1])), year))

        pos = {person(i): "RB" if p["position"] == "FB" else p["position"] for i, p in players.items() if p.get("position") in OFFENSE}
        top, rookie_orders, startups = [g for _, g, _, _ in one_qb[year][:12]], {}, []
        for kind, league, first, picks in search(year, players):
            order = list(dict.fromkeys(g for g in map(person, picks) if g))
            if kind == "start-up":
                startups.append(order)
            # A short draft, or one where a third of the best rookies were already rostered, can't rank the class.
            elif sum(g in order[:40] for g in top) >= 9:
                rookie_orders[league, tuple(order[:12])] = (first, order)
        spring = [o for first, o in rookie_orders.values() if (first.month, first.day) <= CUTOFF]
        every = [o for _, o in rookie_orders.values()]
        if len(spring) >= 7:
            order, basis, n = average(spring), "order", len(spring)
        else:
            # Too few for a full order. Take the quarterbacks' places from every draft before the season and keep
            # everyone else in the one-quarterback consensus.
            place = dict(average(every))
            passers = sorted((place[g], g) for g in place if pos.get(g) == "QB")
            order, rest = [], [g for _, g, _, _ in one_qb[year] if pos.get(g) != "QB"]
            while passers or rest:
                early = passers and (passers[0][0] <= len(order) + 1.5 or not rest)
                order.append((passers.pop(0)[1], None) if early else (rest.pop(0), None))
            basis, n = "quarterbacks", len(every)
        classes += [dict(cls=year, slot=i, player=names.get(g), pos=pos.get(g), gsis_id=g, place=place and round(place, 1), basis=basis, drafts=n)
                    for i, (g, place) in enumerate(order[:36], 1)]
        startups = full_boards(startups)
        if len(startups) >= 4:
            boards += [dict(year=year, rank=i, player=names.get(g), pos=pos.get(g), gsis_id=g, place=round(place, 1), drafts=len(startups))
                       for i, (g, place) in enumerate(average(startups)[:200], 1)]
        print(year, "| rookie drafts by Jul 15", len(spring), "of", len(every), "|", basis, "| start-ups", len(startups), flush=True)
    pd.DataFrame(classes).to_csv(HERE / "superflex_orders.csv", index=False)
    pd.DataFrame(boards).to_csv(HERE / "superflex_boards.csv", index=False)


if __name__ == "__main__":
    main()
