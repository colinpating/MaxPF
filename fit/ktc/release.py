"""Archive prices that changed between two weekly refreshes.

refresh.sh compares the published prices with their archive record before it replaces them. When current/ is rebuilt in between
(new rookie prices, say) it needs its own record, or the next refresh stops with "Published prices disagree
with the archive". This writes that record from the rebuilt files. Rosters and NFL weeks have to match the last record, because
its NFL inputs are carried over. Otherwise run refresh.sh.

usage: PROSPECT_ROOT=... python3 -I fit/ktc/release.py LATEST.json      once current/ and the code are final
Adds one file to archive/ and points current/calendar.json at it. Commit both with the prices.
"""
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

K = Path(__file__).resolve().parent
sys.path.insert(0, str(K))
import asof
import moves


def players(current, lg, old, season):
    """Full precision amounts from the published file. A fallback row keeps its archived amounts."""
    suffix = "" if lg == "sf" else "_1qb"
    x = pd.read_csv(current / f"dynasty_title{suffix}.csv", float_precision="round_trip").set_index("player_id")
    if set(x.index) != set(old) or any(x.method[i] != r["method"] for i, r in old.items()):
        raise ValueError("Players changed. Run refresh.sh")
    return {i: r if r["method"] == "old" else {
        "method": "one",
        "annual": {str(y): float(x.at[i, f"t{y}"]) for y in range(season + 1, season + 6)},
        "prior": None if pd.isna(x.prior_weight[i]) else float(x.prior_weight[i]),
        "career_factor": float(x.career_factor[i]),
    } for i, r in old.items()}


def shadow(previous, old, new):
    """The earlier back method shares each player's draft estimate and its weight, so a new estimate moves both prices the same.

    With another weight or career scale the two would drift apart, and only a refit can say by how much."""
    for i in previous:
        if any(abs((old[i][c] or 0) - (new[i][c] or 0)) > 1e-9 for c in ("prior", "career_factor")):
            raise ValueError("The mixing weight of a back in the shadow comparison changed. Run refresh.sh")
    out = {i: {y: v + new[i]["annual"][y] - old[i]["annual"][y] for y, v in row.items()} for i, row in previous.items()}
    if any(v < -1e-9 for row in out.values() for v in row.values()):
        raise ValueError("Negative earlier-method price")
    return {i: {y: max(0.0, v) for y, v in row.items()} for i, row in out.items()}


def refitted_backs(current, lg, old, new):
    """The same NFL cut, with both RB prices freshly computed by one_method.

    A career adjustment changes the value of the RB term. Carrying forward
    the previous spread would mix two different scales. Check the unchanged
    years against the new file so a stale comparison cannot be substituted.
    """
    rows = json.loads((current / f"shadow-{lg}.json").read_text())
    if rows.keys() != old["shadow_overrides"][lg].keys():
        raise ValueError("RB population changed. Run refresh.sh")
    for pid, values in rows.items():
        live = new[pid]["annual"]
        if (values.keys() != live.keys()
                or not all(math.isfinite(v) and v >= 0 for v in values.values())
                or new[pid]["method"] != "one"
                or not any(abs(live[y] - v) > 1e-12 for y, v in values.items())
                or any(abs(live[y] - values[y]) > 1e-9 for y in sorted(live)[3:])):
            raise ValueError("Inconsistent RB refit")
    return rows


def build(current, latest, old, as_of, *, refit=False):
    doc, teams, season = json.loads((current / "roster_titles.json").read_text()), json.loads(latest.read_text()), old["season"]
    if doc["week"] != old["week"] or asof.utc(teams["generated"]) != old["provider_utc"]["rosters"]:
        raise ValueError("New games or rosters. Run refresh.sh")
    stamp, market = asof.utc(as_of), asof.utc(pd.read_csv(current / "ktc.csv", nrows=1).scraped.iat[0])
    if pd.Timestamp(stamp) <= pd.Timestamp(max(old["as_of"], market)):
        raise ValueError("The record must be newer than the last one and its KTC scores")
    board = [current / "prospect_recent.csv", current / "pick_values.json", *asof.ROOT.glob(f"data/*_{season + 1}.csv")]
    new = {lg: players(current, lg, old["players"][lg], season) for lg in moves.FORMATS}
    board_version = asof.fingerprint({**{p.name: asof.digest(p) for p in board}, "slot_inputs": asof.pick_inputs()})
    if refit and (old["board_version"] != board_version or old["roster_sha256"] != asof.digest(latest)
                  or old["market_sha256"] != asof.digest(current / "ktc.csv")
                  or old["model_hash"] == asof.model_hash()):
        raise ValueError("A model refit needs unchanged board, market and rosters, and a new method")
    return {
        **old,
        "as_of": stamp,
        "inputs_from": old["as_of"],
        "players": new,
        "picks": {lg: {i: {str(y): v for y, v in row.items()} for i, row in p.items()}
                  for lg, p in moves.picks(current / "pick_values.json", season).items()},
        "shadow_overrides": {
            lg: refitted_backs(current, lg, old, new[lg]) if refit else
            shadow(old["shadow_overrides"][lg], old["players"][lg], new[lg])
            for lg in moves.FORMATS
        },
        "market_release": market,
        "market_sha256": asof.digest(current / "ktc.csv"),
        "roster_sha256": asof.digest(latest),
        "board_version": board_version,
        "input_sha256": {**old["input_sha256"], **{p.name: asof.digest(p) for p in board}},
        "pick_model_hash": asof.pick_model_hash(),
        "model_hash": asof.model_hash(),
        "provider_utc": {**old["provider_utc"], "market": market},
        "provider_observed_utc": {**old["provider_observed_utc"], "prospect": stamp},
    }


def pointer(old, new):
    """The same summary moves.audit writes. Nothing was played, so every change is new draft evidence or a new method."""
    kind = "news" if old["model_hash"] == new["model_hash"] else "release"
    rows = []
    for lg in moves.FORMATS:
        before, after = moves.totals(old, lg), moves.totals(new, lg)
        if before.keys() != after.keys():
            raise ValueError("Assets changed. Run refresh.sh")
        rows += [{"old": before[i], "price": v, "news": 0.0, "calendar": 0.0, "release": 0.0, kind: v - before[i],
                  "limit": moves.limit(before[i]), "lg": lg, "id": i, "status": "matched"} for i, v in after.items()]
    return {"as_of": new["as_of"], "previous": old["as_of"], "model_hash": new["model_hash"], "prior_model": old["model_hash"], "changes": rows}


def main(latest, current=K / "current", root=None, as_of=None, *, refit=False):
    root = root or Path(os.environ.get("REDUX_ARCHIVE", K / "archive"))
    stamp = json.loads((current / "calendar.json").read_text())["as_of"]
    old = moves.read_record(root / (stamp.replace(":", "-") + ".json.gz"))
    new = json.loads(json.dumps(build(current, latest, old, as_of or datetime.now(timezone.utc).isoformat(), refit=refit), allow_nan=False))
    doc = pointer(old, new)
    path = asof.write_once(root, new)
    (current / "calendar.json").write_text(json.dumps(doc, allow_nan=False, separators=(",", ":")) + "\n")
    # The next refresh starts with this comparison. Run it now, while the release can still be fixed.
    later = {**new, "as_of": asof.utc(pd.Timestamp(new["as_of"]) + pd.Timedelta(seconds=1))}
    if moves.previous(root, current, later) != new:
        raise ValueError("The refresh would not find this record")
    changed = [r for r in doc["changes"] if abs(r["price"] - r["old"]) >= .5]
    print("Release record", path.name, "·", len(changed), "of", len(doc["changes"]), "prices moved $0.50 or more")
    return path


if __name__ == "__main__":
    main(Path(sys.argv[1]))
