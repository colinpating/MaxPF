"""Keep a matched schedule experiment outside the pricing and rollback archives.

Capture after the calendar audit, before replacing current/. Desk reads only
the matching release's comparison. No research result can promote a price.
"""
import csv
import gzip
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

K = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path[:0] = [str(K), str(K.parents[1])]
FILES = {"sf": "dynasty_title.csv", "1qb": "dynasty_title_1qb.csv"}
FIELDS = ("live", "schedule", "games", "schedule_games", "par", "schedule_par")
FAMILY = "games-available-v1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def filename(stamp):
    datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return stamp.replace(":", "-") + ".json.gz"


def read(path):
    with gzip.open(path, "rt") as source:
        return json.load(source)


def paired(directory, inputs, key, week):
    """Check every anchor, then give both sides the same subsequent QB job cut."""
    import pandas as pd
    from fit.ktc import next_starters as qb

    doc = json.loads((inputs / f"schedule-{key}.json").read_text())
    years = [int(c[1:]) for c in qb.YEARS]
    if (doc["schema"], doc["league"], doc["week"], doc["season"], doc["years"]) != (
        1, key, week, qb.NOW, years
    ):
        raise ValueError("Wrong schedule inputs")
    with (directory / FILES[key]).open() as source:
        rows = [r for r in csv.DictReader(source) if r["method"] == "one"]
    players = doc["players"]
    if not players or len(rows) != len(players) or {r["player_id"] for r in rows} != set(players):
        raise ValueError("Unmatched schedule players")
    for row in rows:
        obs = players[row["player_id"]]
        if set(obs) != set(FIELDS) or any(
            len(obs[k]) != 5 or not all(math.isfinite(v) and v >= 0 for v in obs[k]) for k in FIELDS
        ):
            raise ValueError("Invalid paired forecasts")
        if max(*obs["games"], *obs["schedule_games"]) > 17.000001:
            raise ValueError("Invalid game counts")
        for h, col in enumerate(qb.YEARS):
            full = 37 * float(row.get("before_" + col, row[col]))
            if not math.isclose(obs["live"][h], full, abs_tol=1e-6):
                raise ValueError(f"Stale live forecast for {row['player_id']}")
    for h in range(5):
        gap = sum(v["schedule"][h] - v["live"][h] for v in players.values())
        if abs(gap) > 1e-4:
            raise ValueError("Schedule price pool drift")
    if "before_" + qb.YEARS[0] in rows[0]:
        jobs = qb.read()
        if jobs is None:
            raise ValueError("No QB list for adjusted prices")
        qb.check(pd.DataFrame(rows), jobs)
        off = set(jobs.player_id[jobs.week1 == "no"])
        first, later = qb.KEEP[key]
        for pid in off & players.keys():
            for k in ("live", "schedule"):
                players[pid][k] = [v * (later if h else first) for h, v in enumerate(players[pid][k])]
    for row in rows:
        obs = players[row["player_id"]]
        if any(not math.isclose(37 * float(row[c]), v, abs_tol=1e-6) for c, v in zip(qb.YEARS, obs["live"])):
            raise ValueError("Unmatched final price")
    return {pid: {k: [round(v, 5) for v in obs[k]] for k in FIELDS} for pid, obs in players.items()}


def capture(directory, inputs, root, *, reconstructed=False):
    from fit.ktc import asof
    from fit.ktc.one_method import NOW

    pointer = json.loads((directory / "calendar.json").read_text())
    week = json.loads((directory / "roster_titles.json").read_text())["week"]
    path = root / filename(pointer["as_of"])
    stamp = read(path)["captured"] if path.exists() else datetime.now(timezone.utc).isoformat()
    doc = dict(schema=1, family=FAMILY, season=NOW, week=week, captured=stamp,
               as_of=pointer["as_of"], model_hash=pointer["model_hash"],
               reconstructed=reconstructed, units="nominal USD before 8% annual discount",
               code=digest(K / "schedule_shadow.py"),
               inputs={key: digest(directory / name) for key, name in FILES.items()},
               players={key: paired(directory, inputs, key, week) for key in FILES})
    path = asof.write_once(root, doc)
    print("Schedule comparison", path.name, {k: len(p) for k, p in doc["players"].items()})
    return doc


def for_desk(current, week, season):
    """A different release must never display the previous run's comparison."""
    pointer = json.loads((current / "calendar.json").read_text())
    path = current / "schedule" / filename(pointer["as_of"])
    if not path.is_file():
        return {}
    doc = read(path)
    if (doc["family"] != FAMILY or doc["schema"] != 1 or doc["as_of"] != pointer["as_of"]
            or doc["season"] != season or doc["week"] != week or doc["model_hash"] != pointer["model_hash"]
            or doc["inputs"] != {k: digest(current / name) for k, name in FILES.items()}):
        raise ValueError("Schedule comparison does not match these prices")
    return doc["players"]


def preview(row):
    """First-year expected statistical games and career dollar change only."""
    delta = sum((b - a) / 1.08**h for h, (a, b) in enumerate(zip(row["live"], row["schedule"])))
    return [round(row["games"][0], 2), round(row["schedule_games"][0], 2), round(delta, 2)]


def grade(history, key, payouts, through):
    """One result per distinct forecast week. Repeated weeks share the same season."""
    weeks = {}
    for doc in history:
        if doc["family"] == FAMILY:
            index = (doc["season"], doc["week"])
            if index not in weeks or doc["as_of"] > weeks[index]["as_of"]:
                weeks[index] = doc
    rows = []
    for (year, week), doc in sorted(weeks.items()):
        target = year + 1
        players = doc["players"][key]
        if target > through or target not in payouts or len(players) < 100:
            continue
        errors = []
        for arm in ("live", "schedule"):
            e = [p[arm][0] - payouts[target].get(pid, 0.) for pid, p in players.items()]
            errors.append(math.sqrt(sum(v*v for v in e) / len(e)))
        rows.append(f"{year} W{week} ({len(players)} players) {errors[0]:.2f} vs {errors[1]:.2f}")
    return f"{key} · {len(weeks)-len(rows)} pending. " + " | ".join(rows[-8:])


def report(root, season):
    records = [read(p) for p in sorted(root.glob("*.json.gz"))]
    result = ["Schedule trial · next-season prize RMSE in dollars, live vs trial. No change to pricing."]
    for key in FILES:
        payouts = {}
        with (K / f"replay_payout_{key}.csv").open() as f:
            for r in csv.DictReader(f):
                year = payouts.setdefault(int(r["season"]), {})
                if r["pid"] in year or not math.isfinite(float(r["cash"])):
                    raise ValueError("Invalid schedule settlement")
                year[r["pid"]] = float(r["cash"])
        result.append(grade(records, key, payouts, season - 1))
    return "\n".join(result)


if __name__ == "__main__":
    run, source, folder = map(Path, sys.argv[1:4])
    record = capture(run, source, folder, reconstructed="--reconstruct" in sys.argv[4:])
    print(report(folder, record["season"]))
