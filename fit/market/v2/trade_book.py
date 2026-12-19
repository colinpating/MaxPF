"""Private, dated, two-sided trade ledger. Only aggregates and generic examples leave scratch."""

import pickle
from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np
import pandas as pd
from archetype_panel import nfl_outcomes
from panels import ROLES, unique
from trade_boards import ARCH, RAW, Market, Prices, before, calendar, checkpoint
from trade_cache import T, cached, fmt, key, regular, root


def settings(a):
    sc = a["scoring_settings"]
    slots = a["roster_positions"]
    return {
        "lg": fmt(a),
        "teams": a["total_rosters"],
        "bench": slots.count("BN"),
        "roster": len(slots),
        "ir": a["settings"].get("reserve_slots", 0),
        "taxi": a["settings"].get("taxi_slots", 0),
        "ppr": sc.get("rec", 0),
        "tep": sum(sc.get(k) or 0 for k in ("rec_te", "bonus_rec_te")),
    }


@lru_cache(None)
def drafts(i):
    out = []
    for a in cached(f"league/{i}/drafts") or []:
        did = a["draft_id"]
        b = cached(f"draft/{did}") or a
        if b["status"] != "complete" or b["type"] not in ("linear", "snake"):
            continue
        slots = {
            int(k): v
            for k, v in (b.get("slot_to_roster_id") or {}).items()
            if k and k.isdigit()
        }
        if not slots:
            users = {
                x["owner_id"]: x["roster_id"]
                for x in cached(f"league/{i}/rosters") or []
                if x.get("owner_id")
            }
            slots = {
                int(slot): users[u]
                for u, slot in (b.get("draft_order") or {}).items()
                if u in users and slot
            }
        picks = defaultdict(list)
        for p in cached(f"draft/{did}/picks") or []:
            picks[p["round"], p["draft_slot"]].append(p)
        ledger = cached(f"draft/{did}/traded_picks")
        if ledger is not None:
            actual = {(p["round"], p["roster_id"]): p["owner_id"] for p in ledger}
            for (rd, slot), hits in picks.items():
                if slot in slots and len(hits) == 1:
                    orig = slots[slot]
                    if actual.get((rd, orig), orig) != hits[0]["roster_id"]:
                        hits.clear()
        out.append((b, slots, picks))
    return out


def resolve(i, p, ms, targets):
    y, rd, orig = int(p["season"]), int(p["round"]), int(p["roster_id"])
    dest = targets.get((i, y))
    choices = []
    if dest:
        for info, slots, picks in drafts(dest):
            if (
                int(info["season"]) != y
                or rd > info["settings"]["rounds"]
                or (info.get("last_picked") or ms) < ms
            ):
                continue
            startup = info["settings"]["rounds"] > 10
            match = [k for k, v in slots.items() if v == orig]
            slot = match[0] if len(match) == 1 else None
            hits = picks.get((rd, slot), [])
            selected = hits[0] if len(hits) == 1 else None
            # Post-draft slot maps identify realized selections. Use as opening information
            # only after a timed start and before the last actual selection.
            known = (
                slot
                if (info.get("start_time") or ms + 1)
                < ms
                <= (info.get("last_picked") or 0)
                else None
            )
            choices.append((info.get("draft_id"), (slot, selected, known, startup)))
    if len(choices) > 1:
        # Double drafts can share a year, round and franchise. Reconstruct the
        # contract only from a unique transfer, never from the selected player's worth.
        fields = ("round", "roster_id", "previous_owner_id", "owner_id")
        exact = []
        for did, selection in choices:
            transfers = cached(f"draft/{did}/traded_picks") if did else None
            if transfers is None:
                return None, None, None, None
            if any(all(entry[k] == p[k] for k in fields) for entry in transfers):
                exact.append(selection)
        if len(exact) == 1:
            return exact[0]
        return None, None, None, None
    if len(choices) != 1:
        return None, None, None, False
    return choices[0][1]


@lru_cache(None)
def standings(i, n, teams):
    wins = Counter()
    points = Counter()
    for w in range(1, n + 1):
        fixtures = cached(f"league/{i}/matchups/{w}")
        if not fixtures or len(fixtures) != teams:
            return {}
        groups = defaultdict(list)
        for f in fixtures:
            if f.get("matchup_id") is None or f.get("points") is None:
                return {}
            groups[f["matchup_id"]].append((f["roster_id"], float(f["points"])))
        if any(len(g) != 2 for g in groups.values()):
            return {}
        for g in groups.values():
            for j, (roster, pf) in enumerate(g):
                other = g[1 - j][1]
                wins[roster] += int(pf > other) + 0.5 * int(pf == other)
                points[roster] += pf
    if len(wins) != teams:
        return {}
    order = sorted(wins, key=lambda x: (wins[x], points[x]), reverse=True)

    def result(x):
        vals = [(wins[j], points[j]) for j in order]
        equal = [k for k, v in enumerate(vals) if v == (wins[x], points[x])]
        if max(equal) < teams // 3:
            return 1
        if min(equal) >= teams - teams // 3:
            return -1
        return 0

    return {i: result(i) for i in order}


def position_map():
    ids = pd.read_csv(ARCH / "ids.csv", low_memory=False)
    lookup = {str(int(k)): v for k, v in unique(ids, "sleeper_id").items()}
    players = (
        pd.read_parquet(RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    pos = players.position.replace("FB", "RB").to_dict()
    birth = pd.to_datetime(players.birth_date, errors="coerce").to_dict()
    pos["00-0040718"] = "WR"
    return lookup, pos, birth


class Replay:
    def __init__(self, lg):
        self.pay = {y: nfl_outcomes(lg, y) for y in range(2020, 2026)}

    def dollars(self, who, y, entry):
        if entry and y < entry:
            return np.zeros(2)
        if not who:
            return np.array([np.nan] * 2)
        a, b, played = self.pay[y]
        if who in played and (who not in a or who not in b):
            return np.array([np.nan] * 2)
        return np.array([a.get(who, 0.0), b.get(who, 0.0)])


def startup_quote(i, p, ms, targets, known, market, model, lg, stamp, when):
    # A separate, ungraded rank proxy. Nothing from the eventual pick enters a quote.
    if not known:
        return None
    dest = targets.get((i, int(p["season"])))
    rd = int(p["round"])
    options = [
        info
        for info, _, _ in drafts(dest)
        if info["settings"]["rounds"] > 10
        and info["settings"]["rounds"] >= rd
        and (info.get("start_time") or ms + 1) < ms <= (info.get("last_picked") or 0)
    ]
    if len(options) != 1:
        return None
    info = options[0]
    rule = info["settings"]
    assert rule["teams"] == 12 and info["type"] == "snake"
    rev = rule.get("reversal_round") or 0
    flip = (rd % 2 == 0) != bool(rev and rd >= rev)
    at = 12 * (rd - 1) + (13 - known if flip else known)
    dt = before(market.stamps, stamp)
    if dt is None:
        return None
    board = market.dp[dt][0]
    players = [asset for asset in board if isinstance(asset, str)]
    if at > len(players):
        return None
    span = max(2, int(at * 0.1))
    pool = players[max(0, at - 1 - span) : at + span]
    quotes = [v for p in pool if (v := model.quote(lg, stamp, when, p)) is not None]
    if len(quotes) * 2 < len(pool):
        return None
    return board[players[at - 1]], np.mean(quotes, axis=0)


def prices(items, lg, market, model, stamp, when):
    for a in items:
        asset = a["asset"]
        vintage = (
            market.observe(stamp, asset)
            if asset and a["startup"] is False
            else (np.nan, "none", None)
        )
        quote, source, when_dp = vintage
        a["market"] = quote
        a["source"] = source
        a["stale"] = when_dp is not None and stamp - when_dp > pd.Timedelta(days=21)
        a["drop"] = market.drop(stamp, asset) if a["pos"] != "Pick" else False
        value = (
            model.quote(lg, stamp, when, asset)
            if asset and a["startup"] is False
            else None
        )
        a["model"] = np.full(5, np.nan) if value is None else value


def summarize(items, n):
    market = sum(a["market"] for a in items)
    model = np.stack([a["model"] for a in items]).sum(axis=0)
    cash = np.stack([a["cash"] for a in items]).sum(axis=0)
    idx = 1.08 ** -np.arange(n)
    return {
        "market": market,
        "first": model[0],
        "full": model @ (1.08 ** -np.arange(5)),
        "matched": model[:n] @ idx if 0 < n <= 5 else np.nan,
        "real": cash[0, 0] if n else np.nan,
        "redraw": cash[0, 1] if n else np.nan,
        "allcash": cash[:, 0] @ idx if n else np.nan,
    }


def classify(sides, totals, team, lg, tep):
    out = {}
    for j, a in enumerate(sides):
        b = sides[1 - j]
        left, right = totals[j], totals[1 - j]
        roles = {v["pos"] for v in a}
        other = {v["pos"] for v in b}
        if (
            len(a) == 1
            and len(b) in (2, 3)
            and np.isfinite(right["market"])
            and left["market"] > max(v["market"] for v in b)
        ):
            out["consolidation"] = j
        if roles == {"Pick"} and "Pick" not in other:
            out["picks"] = j
        if (
            "Pick" not in roles | other
            and np.mean([v["age"] for v in b]) - np.mean([v["age"] for v in a]) >= 3
        ):
            out["younger"] = j
        if lg == "sf" and "QB" in roles - other:
            out["qb"] = j
        if tep > 0 and "TE" in roles - other:
            out["te"] = j
        if roles == {"RB"} and other == {"WR"}:
            out["rb"] = j
        if team[j] == 1 and team[1 - j] == -1:
            out["contender"] = j
        if (
            all(v["drop"] is not None for v in a + b)
            and any(v["drop"] for v in a)
            and not any(v["drop"] for v in b)
        ):
            out["drop"] = j
        if left["market"] < right["market"] and left["first"] > right["first"]:
            out["disagree"] = j
    return out


def private_label(q, own, names):
    # Names only in the owner's local ledger. Prices never use this label.
    player = names.get(q["who"]) if own else None
    if not q["y"]:
        return player or q["pos"]
    y, rd, _ = q["asset"]
    typ = "startup" if q["startup"] else "draft"
    slot = f" slot {q['slot']}" if q["slot"] and own else ""
    selection = f" ({player})" if player else ""
    return f"{y} {typ} R{rd}{slot}{selection}"


def build():
    d, _, records, targets = pickle.loads((T / "raw.pkl").read_bytes())
    lookup, pos, birth = position_map()
    names = (
        pd.read_parquet(RAW / "players.parquet", columns=["gsis_id", "display_name"])
        .dropna()
        .set_index("gsis_id")
        .display_name.to_dict()
    )
    starts, closes = calendar()
    model = Prices()
    book = []
    audit = []
    assets = []
    for lg in ["sf", "1qb"]:
        market = Market(lg)
        replay = Replay(lg)
        for tid in sorted(records, key=key):
            i, t, own = records[tid]
            a = d[i]
            if fmt(a) != lg:
                continue
            ms = int(t.get("status_updated") or t["created"])
            stamp = pd.Timestamp(ms, unit="ms")
            when = checkpoint(stamp, starts, closes)
            y = when[0]
            n = max(0, 2026 - y)
            rd = [int(j) for j in t["roster_ids"]]
            info = settings(a)
            r = root(i, d)
            tx = dict(
                **info,
                own=own,
                date=stamp,
                year=y,
                n=n,
                root=r,
                league=i,
                id=tid,
                when=when,
            )
            sides = [[] for j in rd]
            played = int(a["season"])
            w = sum(closes[played, j] <= stamp for j in range(1, regular(played) + 1))
            ranks = standings(i, w, info["teams"]) if w >= 4 else {}
            adds = t.get("adds") or {}
            drops = t.get("drops") or {}
            assert adds.keys() == drops.keys() and all(
                v != drops[k] and drops[k] in rd for k, v in adds.items()
            )
            for k, v in adds.items():
                who = lookup.get(k)
                age = (stamp - birth.get(who, pd.NaT)).days / 365.25
                role = pos.get(who, "?")
                if role not in ROLES:
                    who = None
                sides[rd.index(v)].append(
                    {
                        "pos": role,
                        "age": age,
                        "who": who,
                        "asset": who,
                        "y": 0,
                        "slot": None,
                        "startup": False,
                        "identity": who,
                        "selected": False,
                    }
                )
            for p in t["draft_picks"] or []:
                assert (
                    p["previous_owner_id"] in rd
                    and p["previous_owner_id"] != p["owner_id"]
                )
                slot, selected, known, startup = resolve(i, p, ms, targets)
                year, roundno = int(p["season"]), int(p["round"])
                who = lookup.get(str(selected["player_id"])) if selected else None
                if pos.get(who) not in ROLES:
                    who = None
                identity = (
                    who
                    if who and year <= y
                    else key((r, year, roundno, p["roster_id"]))
                )
                asset = (year, roundno, known or "")
                proxy = (
                    startup_quote(
                        i, p, ms, targets, known, market, model, lg, stamp, when
                    )
                    if startup
                    else None
                )
                sides[rd.index(p["owner_id"])].append(
                    {
                        "proxy": proxy,
                        "pos": "Pick",
                        "age": np.nan,
                        "who": who,
                        "asset": asset,
                        "y": year,
                        "slot": slot,
                        "startup": startup,
                        "identity": identity,
                        "selected": bool(selected),
                    }
                )
                audit.append(
                    {
                        "lg": lg,
                        "own": own,
                        "startup": startup,
                        "slot": slot,
                        "known": known,
                        "selected": bool(selected),
                        "linked": bool(who),
                        "year": year,
                        "round": roundno,
                        "root": r,
                        "orig": p["roster_id"],
                        "tm": ms,
                        "last": selected["roster_id"] if selected else None,
                        "received": p["owner_id"],
                    }
                )
            items = [a for side in sides for a in side]
            prices(items, lg, market, model, stamp, when)
            for asset in items:
                asset["cash"] = np.array(
                    [
                        replay.dollars(asset["who"], yy, asset["y"])
                        for yy in range(y, 2026)
                    ]
                ).reshape(n, 2)
            assets.extend(dict(lg=lg, own=own, year=y, **q) for q in items)
            tx.update(
                startup=any(q["startup"] for q in items),
                pending=any(q["y"] > y for q in items),
                waiting=any(q["y"] > 2025 for q in items),
                alt=any(q["source"] in ("daily", "capture") for q in items),
                stale=any(q["stale"] for q in items),
                singles=all(len(v) == 1 and v[0]["pos"] != "Pick" for v in sides),
                identities=[q["identity"] for q in items],
                kind=[tuple(q["pos"] for q in v) for v in sides],
                details=[tuple(private_label(q, own, names) for q in v) for v in sides],
                ranks=bool(ranks),
                w=w,
                eligible="multi"
                if len(rd) != 2
                else "payment"
                if t.get("waiver_budget")
                else "empty"
                if not all(sides)
                else "two",
            )
            if tx["eligible"] == "two":
                totals = [summarize(v, n) for v in sides]
                if tx["startup"]:
                    for j, v in enumerate(sides):
                        q = summarize(
                            [
                                dict(
                                    asset,
                                    market=asset["proxy"][0],
                                    model=asset["proxy"][1],
                                )
                                if asset.get("proxy")
                                else asset
                                for asset in v
                            ],
                            n,
                        )
                        tx["proxyMarket" + str(j)] = q["market"]
                        tx["proxyFirst" + str(j)] = q["first"]
                tx["types"] = classify(
                    sides, totals, [ranks.get(j) for j in rd], lg, info["tep"]
                )
                for j, total in enumerate(totals):
                    for k, v in total.items():
                        tx[k + str(j)] = v
                tx["ratio"] = (
                    max(v["market"] for v in totals) / min(v["market"] for v in totals)
                    if all(np.isfinite(v["market"]) and v["market"] > 0 for v in totals)
                    else np.nan
                )
            book.append(tx)
        print(lg, "processed", len(book), flush=True)
    for name, data in [("ledger", book), ("rights", audit), ("legs", assets)]:
        pd.DataFrame(data).to_pickle(T / (name + ".pkl"))


if __name__ == "__main__":
    build()
