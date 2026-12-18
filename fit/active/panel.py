"""Convert the private cache to anonymous numerical panels. Never print a key."""

import json
from collections import Counter
from functools import lru_cache

import numpy as np
import pandas as pd
from collect import cached, fmt, key, recall, regular, root
from discover import candidate
from pre import RAW, S
from sim import Format, replay


@lru_cache(maxsize=6)
def weekdata(y):
    weeks = [cached(f"stats/nfl/regular/{y}/{w}") for w in range(1, regular(y) + 4)]
    r = pd.read_parquet(
        RAW / f"roster_weekly_{y}.parquet", columns=["sleeper_id", "gsis_id"]
    )
    r = r.dropna().drop_duplicates()
    ids = json.loads((S / "ids.json").read_text())
    ids.update(dict(zip(r.sleeper_id.astype(str).str.split(".").str[0], r.gsis_id)))
    ids.update({"5133": "00-0034270", "11510": "00-0038738"})
    return weeks, ids


@lru_cache(maxsize=1)
def projections():
    d = pd.read_csv(
        S / "sleeper_projections.csv.gz", dtype={"player_id": str}, low_memory=False
    )
    d = d[
        d.position.isin(["QB", "RB", "WR", "TE"])
        & d.pts_half_ppr.gt(0)
        & d.season.lt(2026)
    ]
    return {t: g.fillna(0).to_dict("records") for t, g in d.groupby("season")}


@lru_cache(maxsize=6)
def raw(y):
    p = Format("sf", y)
    stats, ids = weekdata(y)
    positions = {k: i for i, k in enumerate(p.pid)}
    mapping = {k: positions[v] for k, v in ids.items() if v in positions}

    def matrix(rows):
        result = {}
        for w, i, x in rows:
            for k, v in x.items():
                if not v or not isinstance(v, (int, float)):
                    continue
                if k not in result:
                    result[k] = np.zeros_like(p.exp)
                result[k][w, i] = v
        return result

    d = matrix(
        (w, mapping[s], x)
        for w, g in enumerate(stats)
        for s, x in g.items()
        if s in mapping
    )
    e = matrix(
        (int(a["week"]) - 1, mapping[a["player_id"]], a)
        for a in projections()[y]
        if a["player_id"] in mapping and a["week"] <= p.W
    )
    for pos in ["TE", "WR", "RB"]:
        k = "bonus_rec_" + pos.lower()
        e[k] = e["rec"] * (p.pos == pos)
    return p.pid, mapping, d, e


def core_rank(p):
    from sim import core

    return core(p.lg, p.y)[1]["exp"]


def score(d, scoring):
    return np.ascontiguousarray(
        sum(v * d[k] for k, v in scoring.items() if k in d and v)
    )


def game(i, a):
    assert candidate(a) and a["total_rosters"] == 12
    lg = fmt(a)
    y = int(a["season"])
    T = a["total_rosters"]
    reg = regular(y)
    slots = [k for k in a["roster_positions"] if k != "BN"]
    core = [k for k, v in enumerate(slots) if v not in ("K", "DEF")]
    fetch = lambda suffix: cached("league/" + i + "/" + suffix)
    weeks = [
        sorted(fetch("matchups/" + str(w + 1)), key=lambda m: m["roster_id"])
        for w in range(reg + 3)
    ]
    rs = sorted(fetch("rosters"), key=lambda r: r["roster_id"])
    if any([m["roster_id"] for m in row] != list(range(1, T + 1)) for row in weeks):
        return "rosters"
    if any(len(m["starters"] or []) != len(slots) for row in weeks for m in row):
        return "slot mismatch"
    if any(not m["players"] for row in weeks for m in row):
        return "missing roster"
    stats, _ = weekdata(y)
    attempts = [
        (w, m["starters"][j])
        for w, row in enumerate(weeks[:reg])
        for m in row
        for j in core
    ]
    empty = sum(k in ("0", None, "") for w, k in attempts)
    inactive = sum(
        not stats[w].get(k, {}).get("gp", 0)
        for w, k in attempts
        if k not in ("0", None, "")
    )
    if empty > 0.01 * len(attempts):
        return "empty"
    if inactive > 0.04 * len(attempts):
        return "inactive"
    p = Format(lg, y, T, slots)
    pid, mapping, d, e = raw(y)
    assert np.array_equal(p.pid, pid)
    rule = a["scoring_settings"]
    p.pts = score(d, rule)
    p.exp = score(e, rule)
    # Carry over the legacy mask and ranking but adapt projected scoring
    # for catches, bonuses and passing in each validation league.
    p.legacy = np.where(
        p.legacy > 0, np.maximum(0.001, p.legacy + p.exp - core_rank(p)), 0.0
    )
    p.div = np.array([r["settings"].get("division") or 0 for r in rs], "i")
    if a["settings"].get("divisions"):
        if len(set(p.div)) != 2:
            return "divisions"
        p.div += 1
    else:
        p.div[:] = 0
    p.real = np.zeros((p.W, T))
    p.fx = np.empty((1, reg, T), "i")
    p.own = np.full(p.pts.shape, -1, "i")
    p.human = np.full((p.W, T, len(core)), -1, "i")
    fresh = miss = linked = changed = 0
    p.new = np.zeros_like(p.own, dtype=bool)
    for w, row in enumerate(weeks):
        moves = set()
        if 0 < w < reg:
            for k in [w, w + 1]:
                for z in fetch("transactions/" + str(k)):
                    if (
                        z["type"] in ("waiver", "free_agent")
                        and z.get("status") == "complete"
                    ):
                        moves.update(
                            (v - 1, k) for k, v in (z.get("adds") or {}).items()
                        )
        for t, m in enumerate(row):
            if w < reg:
                opp = [
                    u
                    for u, x in enumerate(row)
                    if u != t and x["matchup_id"] == m["matchup_id"]
                ]
                if len(opp) != 1:
                    return "fixtures"
                p.fx[0, w, t] = opp[0]
            scores = m["players_points"] or {}
            total = sum(scores.get(k, 0) for k in m["starters"])
            if abs(total - m["points"]) > 0.025:
                return "override"
            p.real[w, t] = m["points"]
            p.extra[w, t] = sum(
                scores.get(k, 0) for j, k in enumerate(m["starters"]) if j not in core
            )
            for k in m["players"] or []:
                if k not in mapping:
                    continue
                u = mapping[k]
                if p.own[w, u] >= 0 and p.own[w, u] != t:
                    return "duplicate"
                p.own[w, u] = t
                if (
                    0 < w < reg
                    and (t, k) in moves
                    and k not in weeks[w - 1][t]["players"]
                ):
                    p.new[w, u] = True
                if k in scores:
                    linked += 1
                    changed += abs(p.pts[w, u] - scores[k]) > 0.025
                    p.pts[w, u] = scores[k]
            for j, x in enumerate(core):
                k = m["starters"][x]
                if k in mapping:
                    p.human[w, t, j] = mapping[k]
                elif scores.get(k):
                    miss += 1
                if (
                    0 < w < reg
                    and (t, k) in moves
                    and k not in weeks[w - 1][t]["players"]
                ):
                    fresh += 1
    if miss > 0.005 * len(attempts):
        return "mapping"
    path = replay.outcomes(p.real[None], p.fx, p.div)[0, 0] + 1
    final = {x.get("p"): x for x in fetch("winners_bracket") if x["r"] == 3}
    if list(path[6:]) != [final[1]["w"], final[1]["l"], final[3]["w"]]:
        return "bracket"
    # Check playoff field and both early matchups as well as finish order.
    first = {
        frozenset((x["t1"], x["t2"])) for x in fetch("winners_bracket") if x["r"] == 1
    }
    if first != {frozenset(path[3:5]), frozenset(path[[2, 5]])}:
        return "seeds"
    p.counts = np.array(
        [np.bincount(p.p[p.own[0] == j], minlength=4) for j in range(T)]
    )
    if any(
        len(np.where(p.draft & (p.p == j))[0]) < p.counts[:, j].sum() for j in range(4)
    ):
        return "draft"
    p.adds = fresh / (reg - 1)
    p.audit = np.array([len(attempts), empty, inactive, miss, linked, changed])
    p.params = [
        slots.count("BN"),
        len(core),
        a["settings"].get("taxi_slots") or 0,
        a["settings"].get("reserve_slots") or 0,
        int("K" in slots),
        int("DEF" in slots),
        int(p.div[0] > 0),
        rule["rec"],
    ]
    p.params[0] = a["roster_positions"].count("BN")
    p.prep()
    return p


def screen():
    outcomes = recall("states")
    d = recall("discovery")
    audit = Counter()
    for j, (i, status) in enumerate(outcomes.items()):
        test = int(key(root(i, d)), 16) % 3 == 0
        if status != "ready":
            audit[status] += 1
            continue
        obj = game(i, d[i])
        if isinstance(obj, str):
            audit[obj] += 1
            continue
        audit["active"] += 1
        yield j, root(i, d), test, obj
    print("screen", len(outcomes), audit, flush=True)


if __name__ == "__main__":
    size = Counter()
    check = np.zeros(6)
    for j, _, test, p in screen():
        size[p.lg, test] += 1
        check += p.audit
    print(size, check)
