"""Append-only Redux release record. Run from refresh.sh after the last validation."""

import gzip
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

K = Path(__file__).resolve().parent
ROOT = K.parents[1]
sys.path.insert(0, str(K))
import recal
from one_method import LV, RULE


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def utc(stamp):
    stamp = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Timestamp needs a zone")
    return stamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def write_once(root, record):
    """Publish a complete file atomically. A retry cannot change the same vintage."""
    root.mkdir(parents=True, exist_ok=True)
    legacy = root / (utc(record["as_of"]).replace(":", "-") + ".json")
    data = (
        json.dumps(record, sort_keys=True, allow_nan=False, separators=(",", ":"))
        + "\n"
    )
    path = legacy.with_suffix(".json.gz")
    if legacy.exists():
        if legacy.read_text() != data:
            raise FileExistsError(legacy)
        if not path.exists():
            return legacy
    packed = gzip.compress(data.encode("utf-8"), compresslevel=9, mtime=0)
    if len(packed) > 192 * 1024:
        print("Review archive budget, compressed bytes", len(packed), file=sys.stderr)
    with tempfile.NamedTemporaryFile(mode="wb", dir=root, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(packed)
            f.flush()
            os.fsync(f.fileno())
            os.link(tmp, path)
        except FileExistsError:
            # Compare uncompressed bytes across gzip implementations.
            if gzip.decompress(path.read_bytes()) != data.encode("utf-8"):
                raise
        finally:
            tmp.unlink()
    return path


def amounts(directory, key, years):
    suffix = "" if key == "sf" else "_1qb"
    read = lambda x: pd.read_csv(
        directory / f"dynasty_title{x}{suffix}.csv", float_precision="round_trip"
    )
    # Match roster_titles, including legacy fallback rows. Don't use rounded t5.
    raw = read("")
    frame, _, _ = recal.apply(
        raw,
        read("_check"),
        K / f"replay_title_odds_{key}.csv",
        K / f"season_age_{key}.json",
    )
    if frame.player_id.duplicated().any() or frame.player_id.isna().any():
        raise ValueError("Ambiguous NFL identity")
    cols = [f"t{year}" for year in years]
    return {
        r.player_id: {
            "method": r.method,
            "annual": {
                y: float(getattr(r, c)) for y, c in zip(years, cols, strict=True)
            },
            "prior": None if pd.isna(r.prior_weight) else r.prior_weight,
            "career_factor": r.career_factor,
        }
        for r in frame.itertuples()
    }


def pick_model_hash():
    files = [
        K / "pick_values.py",
        K / "curve.py",
        K / "prospect_years.py",
        K.parent / "history.py",
        *K.glob("rookie_ranks_*.csv"),
    ]
    return fingerprint(
        {**{p.name: digest(p) for p in files}, "levels": LV, "rules": RULE}
    )


def pick_inputs():
    # The slot simulation reads older prospect prices too. Do not store the source rows.
    source = Path(os.environ.get("PROSPECT_ROOT", "/home/claude/nfl-prospect-model"))
    files = [source / "outputs" / f"{p}_players.json" for p in ("qb", "rb", "wr", "te")]
    files.append(source / "data/nfl/draft_picks.csv")
    return fingerprint({p.name: digest(p) for p in files})


def model_hash():
    model = [
        *[
            K / name
            for name in (
                "one_method.py",
                "credibility.py",
                "career_model.py",
                "te_evidence.py",
                "curve.py",
                "prospect_years.py",
                "pick_values.py",
                "recal.py",
                "dynasty_title.py",
                "nflweek.py",
            )
        ],
        K / "adjacent.json",
        *K.glob("rookie_shares_*.json"),
        *K.glob("replay_*.csv"),
        *K.glob("rookie_ranks_*.csv"),
        *([K / "qb_starters.csv", K / "next_starters.py"] if (K / "qb_starters.csv").exists() else []),
        *[K.parent / "young_qb" / f for f in ("starter.py", "roles.py", "medical.py")],
        K.parent / "history.py",
        *[K.parent / "ev" / p for p in ("runtime.py","frozen.json","situation.py","optimize.py")],
        *[K.parent / "rb_efficiency" / p for p in ("routes.py","panel.py","workload.py")],
        K.parent / "blend/dated.json",
        K.parent / "blend/frozen.json",
        ROOT / "maxpf/next_params.json",
    ]
    return fingerprint({str(p.relative_to(ROOT)): digest(p) for p in model})


def snapshot(directory, latest, raw, as_of, nfl_capture=None):
    import moves

    doc = json.loads((directory / "roster_titles.json").read_text())
    teams = json.loads(latest.read_text())
    (season,) = {int(x["season"]) for x in teams["leagues"]}
    week = doc["week"]
    stamp = utc(as_of)
    market = utc(pd.read_csv(directory / "ktc.csv", nrows=1).scraped.iat[0])
    roster = {
        ("sf" if "superflex" in l["slots"] else "1qb"): utc(
            l.get("updated") or teams["generated"]
        )
        for l in teams["leagues"]
    }
    observed = [market, *roster.values(), utc(teams["generated"])]
    if nfl_capture:
        observed.append(utc(nfl_capture))
    if any(pd.Timestamp(t) > pd.Timestamp(stamp) for t in observed):
        raise ValueError("Input newer than as-of")
    sched = pd.read_parquet(
        raw / "sched.parquet",
        filters=[("season", "=", season), ("game_type", "=", "REG")],
    )
    games = {
        r.game_id: [
            r.week,
            str(r.gameday),
            "final" if pd.notna(r.home_score) else "unsettled",
        ]
        for r in sched.itertuples()
        if r.week <= week
    }
    board = [
        directory / "prospect_recent.csv",
        directory / "pick_values.json",
        *ROOT.glob(f"data/*_{season + 1}.csv"),
    ]
    inputs = [raw / "sched.parquet", raw / "players.parquet", raw / "contracts.parquet"]
    for prefix in [
        "stats_player_week",
        "roster_weekly",
        "injuries",
        "snap_counts",
        "ep_weekly",
    ]:
        inputs.extend(raw.glob(prefix + "_*.parquet"))
    assets = {
        x["key"]: amounts(directory, x["key"], x["years"]) for x in doc["leagues"]
    }
    if set(assets) != set(roster) or set(assets) != {"sf", "1qb"}:
        raise ValueError("Missing format")
    return {
        "schema": 3,
        "shadow_family": "rb-opportunity-v1",
        "rb_inputs": {p.name: digest(p) for p in [
            raw / "ngs_rushing.csv.gz", raw / f"advstats_week_rush_{season}.parquet",
            raw / f"play_by_play_{season}.parquet"]},
        "shadow_overrides": {lg: json.loads((directory / f"shadow-{lg}.json").read_text())
                             for lg in assets},
        "as_of": stamp,
        "season": season,
        "week": week,
        "phase": "preseason"
        if not week
        else "regular"
        if week < 17
        else "fantasy-close",
        "scoring_version": "payout37-sf100-1qb50-v1",
        "levels": {k: LV[RULE[k][0]] for k in assets},
        "dollars_per_unit": 37,
        "annual_basis": "career-adjusted units before time discount",
        "discount": {x["key"]: x["disc"] for x in doc["leagues"]},
        "roster_cutoff": roster,
        "transaction_snapshot_cutoff": roster,
        "roster_sha256": digest(latest),
        "market_release": market,
        "market_sha256": digest(directory / "ktc.csv"),
        "board_version": fingerprint(
            {**{p.name: digest(p) for p in board}, "slot_inputs": pick_inputs()}
        ),
        "pick_model_hash": pick_model_hash(),
        "model_hash": model_hash(),
        "provider_observed_utc": {
            "nflverse": utc(nfl_capture) if nfl_capture else None,
            "prospect": stamp,
        },
        "provider_utc": {
            "rosters": utc(teams["generated"]),
            "market": market,
            "nflverse": None,
            "prospect": None,
        },
        "input_sha256": {p.name: digest(p) for p in inputs + board},
        "games": games,
        "players": assets,
        "picks": moves.picks(directory / "pick_values.json", season),
    }


if __name__ == "__main__":
    directory, latest, raw, root = map(Path, sys.argv[1:5])
    import moves
    from reprice import prices

    record = snapshot(directory, latest, raw, *sys.argv[5:])
    moves.audit(record, root, directory, K / "current", prices)
    import rollback
    section = rollback.monitor(record, root, K)
    print(section)
    with (directory / "summary.txt").open("a") as report:
        report.write(section)
    print("Release record", write_once(root, record))
