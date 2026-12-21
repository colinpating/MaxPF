"""Block unexplained clock cliffs before publishing. Prices stay untouched."""

import gzip
import json
import math
import os
from pathlib import Path

import pandas as pd

FORMATS = ("sf", "1qb")


def limit(before):
    return max(25.0, abs(before) * 0.10)


def dollars(annual, season):
    years = sorted(int(y) for y in annual)
    if years != list(range(season + 1, season + 1 + len(years))) or len(years) not in (
        5,
        6,
        7,
    ):
        raise ValueError("Incomplete absolute years")
    answer = 37 * sum(
        float(v) * 1.08 ** (season + 1 - int(y)) for y, v in annual.items()
    )
    if not math.isfinite(answer) or any(float(v) < 0 for v in annual.values()):
        raise ValueError("Invalid asset price")
    return answer


def vectors(items, season):
    return {
        i: dollars(dict(enumerate(v, season + 1)), season) for i, v in items.items()
    }


def picks(path, season):
    data = json.loads(path.read_text())
    result = {}
    for lg in FORMATS:
        rights = data[lg]["picks"]
        p = {
            f"pick-{r['season']}-{r['round']}-{r['frm']}": dict(
                enumerate(r["t"], season + 1)
            )
            for r in rights
        }
        if len(p) != len(rights) or not p:
            raise ValueError("Missing or duplicate pick")
        result[lg] = p
    return result


def totals(record, lg):
    if any(r["method"] not in ("one", "old") for r in record["players"][lg].values()):
        raise ValueError("Unknown pricing method")
    values = {
        i: dollars(row["annual"], record["season"])
        for i, row in record["players"][lg].items()
        if row["method"] == "one"
    }
    values.update(
        {i: dollars(v, record["season"]) for i, v in record["picks"][lg].items()}
    )
    return values


def read_record(p):
    data = p.read_bytes()
    return json.loads(gzip.decompress(data) if p.suffix == ".gz" else data)


def published(directory, season):
    # Only for the pre-archive boundary and verifying the last published cut.
    doc = json.loads((directory / "roster_titles.json").read_text())
    prices = {}
    for lg, suffix in [("sf", ""), ("1qb", "_1qb")]:
        x = pd.read_csv(
            directory / f"dynasty_title{suffix}.csv", float_precision="round_trip"
        )
        cols = [f"t{i}" for i in range(season + 1, season + 6)]
        if not x.method.isin(["old", "one"]).all() or x.player_id.duplicated().any():
            raise ValueError("Unexpected player file")
        if (
            x.method.eq("old") & ((x.g + x.g_prev >= 4) | x.prior_weight.notna())
        ).any():
            raise ValueError("Legacy price eligibility changed")
        prices[lg] = {
            pid: {
                "method": "one",
                "annual": dict(zip(range(season + 1, season + 6), row)),
            }
            for pid, row in x[x.method == "one"].set_index("player_id")[cols].iterrows()
        }
    return {
        "season": season,
        "week": doc["week"],
        "players": prices,
        "picks": picks(directory / "pick_values.json", season),
        "model_hash": None,
        "as_of": None,
    }


def previous(root, current, record):
    old = published(current, record["season"])
    pointer = current / "calendar.json"
    if pointer.exists():
        stamp = json.loads(pointer.read_text())["as_of"]
        paths = [
            root / (stamp.replace(":", "-") + ext) for ext in (".json.gz", ".json")
        ]
        available = [p for p in paths if p.is_file()]
        if len(available) != 1:
            raise ValueError("Restore the exact previous archive before publishing")
        source = read_record(available[0])
        if (
            source["as_of"] != stamp
            or source["week"] != old["week"]
            or source["season"] != old["season"]
        ):
            raise ValueError("Archive does not match published cut")
        for lg in FORMATS:
            if totals(old, lg) != totals(source, lg):
                raise ValueError("Published prices disagree with the archive")
        old = source
    elif any(root.glob("*.json*")):
        raise ValueError("Missing calendar.json pointer to prior archive")
    if (
        record["week"] < old["week"]
        or old["as_of"]
        and pd.Timestamp(record["as_of"]) <= pd.Timestamp(old["as_of"])
    ):
        raise ValueError("Clock regression or season rollover requires review")
    return old


def split(previous_quote, frozen, advanced, latest):
    # No investment in a missing quote. Eligibility events are named separately.
    if not all(math.isfinite(x) and x >= 0 for x in (frozen, advanced, latest)):
        raise ValueError("Missing replay leg")
    return {
        "old": previous_quote,
        "price": latest,
        "news": None if previous_quote is None else frozen - previous_quote,
        "calendar": advanced - frozen,
        "release": latest - advanced,
        "limit": limit(frozen),
    }


def check(old, new, bridge, notes):
    if (
        bridge["previous"] != old["as_of"]
        or bridge["model_hash"] != old["model_hash"]
        or bridge["inputs"] != identity(new)
    ):
        raise ValueError(
            "Bridge must use the prior model and exactly the new observations"
        )
    rows = []
    for lg in FORMATS:
        prior, now = totals(old, lg), totals(new, lg)
        steps = bridge["quotes"][lg]
        clocks = list(range(old["week"], new["week"] + 1))
        if (
            not clocks
            or len(steps) != len(clocks)
            or any(set(x) != set(now) for x in steps)
        ):
            raise ValueError("Incomplete comparison set or skipped week")
        for pid in sorted(prior.keys() | now.keys()):
            if pid not in now:
                rows.append(
                    {"lg": lg, "id": pid, "status": "unpriced", "old": prior[pid]}
                )
                continue
            values = [step[pid] for step in steps]
            if not all(math.isfinite(v) and v >= 0 for v in values):
                raise ValueError("Invalid intermediate quote")
            row = split(prior.get(pid), values[0], values[-1], now[pid])
            if old["model_hash"] == new["model_hash"] and abs(row["release"]) > 1e-6:
                raise ValueError("Release attributed without a changed model")
            if (
                pid in new["picks"][lg]
                and old.get("pick_model_hash")
                and old["pick_model_hash"] == new["pick_model_hash"]
                and abs(row["release"]) > 1e-6
            ):
                raise ValueError(
                    "Unchanged pick method gave different prices. Check board inputs"
                )
            row.update(lg=lg, id=pid, status="matched" if pid in prior else "new")
            # Check net and every step so skipped Wednesdays cannot mask a cliff.
            spans = [(a, b, a + 1) for a, b in enumerate(values[1:])]
            if len(values) > 2:
                spans.append((0, values[-1], len(values) - 1))
            for i, end, j in spans:
                delta = end - values[i]
                if abs(delta) <= limit(values[i]) + 1e-8:
                    continue
                key = {
                    "previous": old["as_of"],
                    "season": new["season"],
                    "lg": lg,
                    "id": pid,
                    "start": clocks[i],
                    "end": clocks[j],
                    "model_hash": new["model_hash"],
                    "before": round(values[i], 2),
                    "after": round(end, 2),
                }
                match = [
                    n
                    for n in notes
                    if all(k in n and n[k] == v for k, v in key.items())
                    and str(n.get("reviewer") or "").strip()
                    and str(n.get("reason") or "").strip()
                ]
                row.setdefault("reviews" if len(match) == 1 else "blocked", []).append(
                    match[0] if len(match) == 1 else key
                )
            rows.append(row)
    return rows


def identity(record):
    return {
        k: record[k]
        for k in ("input_sha256", "roster_sha256", "season", "week", "board_version")
    }


def make_bridge(old, new, directory, engine, price_picks, *, force=False):
    out = {lg: [] for lg in FORMATS}
    release = old["model_hash"] is not None and old["model_hash"] != new["model_hash"]
    for w in range(old["week"], new["week"] + 1):
        if w == new["week"] and not release and not force:
            values = {lg: totals(new, lg) for lg in FORMATS}
        else:
            v = engine(directory, new["week"], w)
            values = {}
            for lg in FORMATS:
                values[lg] = vectors(v[lg], new["season"])
                # No clock in pick pricing once board and odds are fixed.
                values[lg].update(
                    {i: dollars(a, new["season"]) for i, a in price_picks[lg].items()}
                )
        for lg in FORMATS:
            out[lg].append(values[lg])
    return {
        "previous": old["as_of"],
        "model_hash": old["model_hash"],
        "inputs": identity(new),
        "quotes": out,
    }


def report(rows, names, bootstrap):
    lines = ["", "Calendar guard · discounted dollars · news / clock / release"]
    if bootstrap:
        lines.append(
            "First comparison without an archived method. News includes any prior method difference."
        )
    for lg in FORMATS:
        active = [r for r in rows if r["lg"] == lg]
        matched = [r for r in active if r["status"] == "matched"]
        top = sorted(matched, key=lambda r: abs(r["price"] - r["old"]), reverse=True)[
            :5
        ]
        lines.append(
            f"{lg}: {len(matched)} matched, {len(active) - len(matched)} entering or leaving. Largest total changes and all exceptions"
        )
        for r in active:
            if r not in top and not (r.get("blocked") or r.get("reviews")):
                continue
            name = names.get(r["id"], r["id"])
            values = " / ".join(
                f"{r[k]:+.2f}" if r[k] is not None else "new"
                for k in ("news", "calendar", "release")
            )
            lines.append(f"  {name}  {values}  -> ${r['price']:.2f}")
            for flag in ("blocked", "reviews"):
                for n in r.get(flag, []):
                    lines.append(f"  {flag} {json.dumps(n, sort_keys=True)}")
    return "\n".join(lines) + "\n"


def audit(new, root, directory, current, engine):
    old = previous(root, current, new)
    release = old["model_hash"] is not None and old["model_hash"] != new["model_hash"]
    if release:
        path = os.environ.get("REDUX_BRIDGE")
        if not path:
            raise ValueError(
                "Changed model. Reprice the fresh inputs with the prior checkout and supply REDUX_BRIDGE"
            )
        bridge = json.loads(Path(path).read_text())
    else:
        bridge = make_bridge(old, new, directory, engine, new["picks"])
    reviews = current.parent / "calendar_reviews.json"
    rows = check(
        old, new, bridge, json.loads(reviews.read_text()) if reviews.exists() else []
    )
    names = (
        pd.read_csv(directory / "dynasty_title.csv")
        .set_index("player_id")
        .name.dropna()
        .to_dict()
    )
    summary = report(rows, names, old["model_hash"] is None)
    if release:
        summary += (
            f"Separate model release {old['model_hash']} to {new['model_hash']}\n"
        )
    print(summary)

    doc = {
        "as_of": new["as_of"],
        "previous": old["as_of"],
        "model_hash": new["model_hash"],
        "prior_model": old["model_hash"],
        "changes": rows,
    }
    (directory / "calendar.json").write_text(
        json.dumps(doc, allow_nan=False, separators=(",", ":")) + "\n"
    )
    with (directory / "summary.txt").open("a") as f:
        f.write(summary)
    if any(r.get("blocked") for r in rows):
        raise ValueError(
            "Calendar cliff. Review staged calendar.json before replacing current/"
        )
