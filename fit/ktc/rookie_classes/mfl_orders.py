"""Where dynasty drafts took each player, 2010-2020. FantasyPros has no superflex dynasty list before October 2020.

Reads public drafts on MyFantasyLeague and sorts leagues by lineup: one quarterback, or room for two. Rookie drafts held after
the NFL draft give the order of each class (mfl_orders.csv, and mfl_ranks.csv down to 80). Superflex dynasty start-ups held from May on give a board of all
players each summer (superflex_boards.csv). Leagues named as mocks are skipped. Offense only. Responses are cached outside Git.
Asks for a page or two a second.

usage: python3 mfl_orders.py CACHE IDS.csv      (IDS maps mfl_id to gsis_id)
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
ENOUGH = 35                 # drafts a class and format before the search stops
EXTRA = {y: 400 if y <= 2013 else 160 for y in DRAFT}      # most other leagues with dynasty in the name to open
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
    for attempt in range(2):
        with lock:
            time.sleep(max(0, .5 - (time.time() - last[0])))
            last[0] = time.time()
        try:
            request = urllib.request.Request("https://api.myfantasyleague.com/" + path, headers={"User-Agent": "MaxPF rookie study"})
            data = json.loads(urllib.request.urlopen(request, timeout=9).read().decode("utf8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(20 * (attempt + 1))
                continue
            data = {"error": f"http {e.code}"}
        except (OSError, ValueError):
            time.sleep(1)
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
    """This league's rookie drafts since the NFL draft and its superflex dynasty start-up."""
    if "mock" in name.lower():
        return []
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
            summer = year >= BOARDS and (5, 1) <= (first.month, first.day) <= (9, 5)
            kind = "start-up" if summer and len(picks) >= 120 and new(offense[:60]) <= 25 and DYNASTY.search(name) and not REDRAFT.search(name) else None
        limits = kind and {p["name"]: p["limit"] for p in rows(get(year, TYPE="league", L=league), "league", "starters", "position")}
        form = kind and ("sf" if two_quarterbacks(limits.get("QB", "")) else "1qb" if limits.get("QB") in ("1", "1-1") else None)
        if form and (kind, form) != ("start-up", "1qb"):
            found.append((kind, form, league, first, [p["player"] for p in sorted(offense, key=lambda p: (int(p["round"]), int(p["pick"])))]))
    return found


def search(year, players):
    named = {}
    for term in TERMS:
        for l in rows(get(year, TYPE="leagueSearch", SEARCH=term), "leagues", "league"):
            named.setdefault(l["id"], l.get("name") or "")
    sure = re.compile(r"super.?-?flex|2.?-?qb|two.?-?qb|sflex|qb.?flex|2.?-?quarter", re.I)
    kept = re.compile(r"dynasty|rookie|keeper|devy|empire|legacy|contract", re.I)
    ids = sorted(named, key=lambda i: -(2 * bool(sure.search(named[i])) + bool(kept.search(named[i]))))
    more = [l for l in rows(get(year, TYPE="leagueSearch", SEARCH="dynasty"), "leagues", "league") if l["id"] not in named]
    random.Random(1).shuffle(more)
    more = more[:EXTRA[year]]
    named |= {l["id"]: l.get("name") or "" for l in more}
    out = []
    count = lambda form: sum(d[:2] == ("rookies", form) and (d[3].month, d[3].day) <= CUTOFF for d in out)
    with ThreadPoolExecutor(16) as pool:
        for batch, done in ((ids, lambda: count("sf") >= ENOUGH),
                            ([l["id"] for l in more], lambda: count("1qb") >= ENOUGH and count("sf") >= (ENOUGH if year > 2013 else 999))):
            for i in range(0, len(batch), 20):
                if done():
                    break
                for found in pool.map(lambda x: drafts(year, x, named[x], players), batch[i:i + 20]):
                    out += found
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


def deep(orders):
    """Every rookie by average place. Missing a draft counts as after it ended, or 60th if later, so long drafts set the tail."""
    players = dict.fromkeys(g for o in orders for g in o)
    return sorted(players, key=lambda g: np.mean([o.index(g) + 1 if g in o else max(len(o) + 6, 60) for o in orders]))


def clean(name):
    return re.sub(r"\s+", " ", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", re.sub(r"[^a-z ]", "", name.lower().replace("-", " ")))).strip()


def main():
    ids = pd.read_csv(sys.argv[2], dtype=str, usecols=["mfl_id", "gsis_id"]).dropna().drop_duplicates("mfl_id")
    ids = ids.set_index("mfl_id").gsis_id.to_dict()
    people = pd.read_parquet(RAW / "players.parquet", columns=["gsis_id", "display_name", "rookie_season"])
    people = people.dropna(subset=["gsis_id"]).drop_duplicates("gsis_id")
    rookies = {(clean(p.display_name), p.rookie_season): p.gsis_id for p in people.itertuples()}
    known, entered = people.set_index("gsis_id").display_name.to_dict(), people.set_index("gsis_id").rookie_season.to_dict()
    classes, ranks, boards = [], [], []
    for year in DRAFT:
        players = {p["id"]: p for p in rows(get(year, TYPE="players", DETAILS=1), "players", "player")}

        def full(i):
            return " ".join(players[i]["name"].split(", ")[::-1])

        def person(i):
            """nflverse id, or a made-up one for those who never played. Dropping them would hide busts."""
            return ids.get(i) or rookies.get((clean(full(i)), year)) or "mfl-" + i

        pos = {person(i): "RB" if p["position"] == "FB" else p["position"] for i, p in players.items() if p.get("position") in OFFENSE}
        names = {person(i): known.get(person(i)) or full(i) for i in players}
        class_of = {person(i): entered.get(person(i)) or int(p.get("draft_year") or 0) for i, p in players.items()}
        orders, startups = {"1qb": {}, "sf": {}}, []
        for kind, form, league, first, picks in search(year, players):
            order = list(dict.fromkeys(map(person, picks)))
            if kind == "start-up":
                startups.append(order)
            else:
                order = [g for g in order if class_of[g] == year]       # leagues also take veterans (Marshawn Lynch in 2017)
                orders[form][league, tuple(order[:12])] = (first, order)
        spring = lambda form: [o for first, o in orders[form].values() if (first.month, first.day) <= CUTOFF]
        # A short draft, or one where a third of the best rookies were already rostered, can't rank the class.
        top = [g for g, _ in average(spring("1qb"))[:12]]
        whole = lambda some: [o for o in some if sum(g in o[:40] for g in top) >= 9]
        consensus = average(whole(spring("1qb")))
        for form in ("1qb", "sf"):
            ranks += [dict(league=form, cls=year, rank=i, gsis_id=g) for i, g in enumerate(deep(whole(spring(form)))[:80], 1)]
            use, basis = whole(spring(form)), "order"
            if len(use) >= 7:
                order = average(use)
            else:
                # Too few for a full order. Take the quarterbacks' places from every draft before the season and keep
                # everyone else where one-quarterback drafts had them.
                use, basis = whole(o for _, o in orders[form].values()), "quarterbacks"
                place = dict(average(use))
                passers = sorted((place[g], g) for g in place if pos.get(g) == "QB")
                order, rest = [], [g for g, _ in consensus if pos.get(g) != "QB"]
                while passers or rest:
                    early = passers and (passers[0][0] <= len(order) + 1.5 or not rest)
                    order.append((passers.pop(0)[1], None) if early else (rest.pop(0), None))
            classes += [dict(league=form, cls=year, slot=i, player=names.get(g), pos=pos.get(g), gsis_id=g,
                             place=place and round(place, 1), basis=basis, drafts=len(use)) for i, (g, place) in enumerate(order[:36], 1)]
            print(year, form, "| rookie drafts by Jul 15", len(whole(spring(form))), "of", len(orders[form]), "|", basis, "| used", len(use), flush=True)
        startups = full_boards(startups)
        if len(startups) >= 4:
            boards += [dict(year=year, rank=i, player=names.get(g), pos=pos.get(g), gsis_id=g, place=round(place, 1), drafts=len(startups))
                       for i, (g, place) in enumerate(average(startups)[:200], 1)]
    pd.DataFrame(classes).to_csv(HERE / "mfl_orders.csv", index=False)
    pd.DataFrame(ranks).to_csv(HERE / "mfl_ranks.csv", index=False)
    pd.DataFrame(boards).to_csv(HERE / "superflex_boards.csv", index=False)


if __name__ == "__main__":
    main()
