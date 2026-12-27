"""Project active Redux rows only. Preserve price inputs and annual precision."""

import csv
import json
from collections import Counter
from pathlib import Path

from maxpf.desk_names import validate
from fit.ktc.market_names import canon
from fit.ktc.schedule_log import preview

HISTORY = Path(__file__).resolve().parents[1] / "fit/ktc/history"


def roster_comparisons(league, market, blocked=()):
    """Current model estimate, never a realized individual study outcome.

    Use KTC's complete player board for membership, including unrostered WRs.
    Compare only against other managers' priced players. Asset indexes refer
    to the accompanying values file, never to Sleeper IDs.
    """
    field = "sf" if league["key"] == "sf" else "oneqb"
    with (HISTORY.parent / "current/ktc.csv").open() as f:
        board = [r for r in csv.DictReader(f) if r["pos"] in ("QB", "RB", "WR", "TE") and r[field]]
    if {r["scraped"][:10] for r in board} != {market}:
        raise ValueError("KTC board does not match the roster release")

    def quotes(pos=None):
        return sorted((int(float(r[field])) for r in board if not pos or r["pos"] == pos), reverse=True)

    floor = quotes()[179]
    wr = quotes("WR")
    players = league["players"]
    me = league["me"]
    pool = {i: p for i, p in enumerate(players)
            if i not in blocked and p["p"] != "PICK" and (p.get("k") or 0) >= floor}

    def depth(p):
        return p["p"] == "WR" and bool(p.get("k")) and p["k"] < wr[11]

    def compare(p, code, applies):
        if not p.get("t") or not p.get("k"):
            return None
        peers = []
        for i, q in pool.items():
            if q["o"] == me or not q.get("t"):
                continue
            if code == "swap":
                if q["p"] not in ("RB", "WR") or q["p"] == p["p"]:
                    continue
            elif applies(q):
                continue
            if max(q["k"], p["k"]) * 100 <= min(q["k"], p["k"]) * 105:
                peers.append(i)
        if peers:
            average = sum(sum(players[i]["t"]) for i in peers) / len(peers)
            return dict(gap=round(37 * (sum(p["t"]) - average), 2), peers=peers)

    groups = {"depth": depth}
    if league["key"] == "sf":
        groups.update(D=lambda p: p["p"] == "QB" and (p.get("age") or 0) >= 30,
                      TE=lambda p: p["p"] == "TE")
    else:
        groups.update(G=lambda p: p.get("rd") == 1 and p["season"] == league["years"][0],
                      QB=lambda p: p["p"] == "QB",
                      swap=lambda p: p["p"] in ("RB", "WR"))
    output = {}
    for code, applies in groups.items():
        results = []
        for index, p in enumerate(players):
            if index in blocked or p["o"] != me or not applies(p):
                continue
            eligible = code == "G" or index in pool
            rank = wr.index(p["k"]) + 1 if p["p"] == "WR" and p.get("k") else None
            results.append(dict(asset=index, rank=rank, eligible=eligible,
                                comparison=compare(p, code, applies) if eligible else None))
        output[code] = results
    return output


def values(league, needs, blocked=()):
    key = league["key"]
    expected = league["teams"]
    validate(expected, league["me"])
    identities = Counter((canon(p["n"]), p["p"]) for p in league["players"])
    prices = {}
    field = "sf" if key == "sf" else "oneqb"
    for path in sorted(HISTORY.glob("ktc_????-??-??.csv"))[-4:]:
        if path.stem[4:] >= needs["market"]:
            continue
        with path.open() as f:
            history = {}
            for r in csv.DictReader(f):
                identity = canon(r['name']), r['pos']
                # Do not match two players who collapse to the same key.
                price = float(r[field] or 0)
                if key == "sf" and r["pos"] == "TE" and price:  # KTC's TE+ setting, as in compare_ktc.tep_value
                    price = min(9998, round(1.1 * price + float(r["sf_rank"]) / 500 * 250 + 50))
                history[identity] = None if identity in history else int(price) or None
            prices[path.stem[4:]] = history
    rows = []
    for player in league["players"]:
        row = {
            k: player[k]
            for k in (
                "n",
                "p",
                "o",
                "nfl",
                "age",
                "s",
                "t",
                "extra",
                "generic",
                "k",
                "gap",
                "season",
                "rd",
                "frm",
                "x",
                "lo",
                "hi",
            )
            if k in player
        }
        if row["p"] != "PICK":
            identity = canon(row["n"]), row["p"]
            row["history"] = [h.get(identity) if identities[identity] == 1 else None for h in prices.values()]
        rows.append(row)
    return dict(
        schema=1,
        league=key,
        run=needs["run"],
        assets=rows,
        comparisons=roster_comparisons(league, needs["market"], blocked),
        teams=expected,
        me=league["me"],
        lineup=league["lineup"],
        history=list(prices),
        roles={y: r["roles"] for y, r in needs["needs"].items()},
    )


def price_steps(key, week):
    """What builds each price (fit/ktc/price_steps.py). Display only, so a missing or older file leaves the chart out."""
    path = HISTORY.parent / "current/price_steps.json"
    steps = json.loads(path.read_text()) if path.exists() else {}
    return steps.get(key, {}) if steps.get("week") == week else {}


def last_step(step):
    """Where the steps end, which is the price. The ones after the first six are there only when they moved it."""
    return next((step[k] for k in ("out", "draft", "role", "job") if k in step), step["s"][-1])


def profile_basis(league, report, snapshot, schedule=None):
    """A lazy evidence file. Never reprice the rounded, displayed annual rows."""

    key = league["key"]
    filename = "dynasty_title" + ("_1qb" if key == "1qb" else "") + ".csv"
    with (HISTORY.parent / "current" / filename).open() as source:
        seasons = {r["player_id"]: r for r in csv.DictReader(source)}
    players = {(r["owner"], r["pos"], r["name"]): r for r in snapshot["rosters"]}
    if len(players) != len(snapshot["rosters"]):
        raise ValueError("Ambiguous roster identity")
    built = price_steps(key, report["week"])
    rows = {}
    for p in league["players"]:
        if p["p"] == "PICK":
            uid = f"{key}-{p['season']}-{p['rd']}-{p['frm']}"
            row = {}
        else:
            source = players[p["o"], p["p"], p["n"]]
            uid = "n" + source["pid"]
            row = {k: p[k] for k in ("r", "g", "career", "src", "weight", "cls", "pick", "f") if k in p}
            evidence = seasons.get(source.get("gsis"))
            if evidence and evidence["pos"] == p["p"]:
                if evidence["career_games"]:
                    row.setdefault("career", int(float(evidence["career_games"])))
                if evidence["exp"] and evidence["pick"] and float(evidence["pick"]) > 0:
                    row.setdefault("cls", snapshot["season"] - int(float(evidence["exp"])))
                    row.setdefault("pick", int(float(evidence["pick"])))
            if source["yexp"] is not None:
                row["entry"] = snapshot["season"] - int(source["yexp"])
            pair = (schedule or {}).get(source.get("gsis"))
            if pair and p.get("t") and evidence and evidence["pos"] == p["p"]:
                # Prices on the Desk round each of five discounted seasons to 0.01 units.
                path = [v / (37 * 1.08**h) for h, v in enumerate(pair["live"])]
                if len(p["t"]) != len(path) or any(abs(a-b) > .005001 for a, b in zip(p["t"], path)):
                    raise ValueError("Desk and schedule trial differ on the live price")
                row["schedule"] = preview(pair)
            step = built.get(source.get("gsis"))
            if step and p.get("t") and abs(last_step(step) - 37 * sum(p["t"])) < 2:
                row["steps"] = step
        if uid in rows:
            raise ValueError("Duplicate asset identity")
        rows[uid] = dict(n=p["n"], p=p["p"], o=p["o"], **row)
    return dict(
        schema=1,
        league=key,
        rows=rows,
        season=snapshot["season"],
        deadline=snapshot.get("trade_deadline"),
        scored=snapshot["last_scored"],
        **{k: report[k] for k in ("run", "market", "built", "week", "levels", "years")},
    )
