"""Small, public Dynasty Desk season reports. Called by the existing hub job."""
import json
import re
from tempfile import TemporaryDirectory
from pathlib import Path

LEAGUES = {"1312929287795400704": "sf", "1312235232723730432": "1qb"}


def validate_config(config):
    ids = config.get("leagues", [])
    if config.get("username") != "cpdodger" or len(ids) != 2 or set(ids) != set(LEAGUES):
        raise ValueError("Desk requires both approved leagues. Review IDs at rollover.")


def check_season(data, expected):
    """Never republish a prior league as the first simulation of a new year."""
    for lg in data["leagues"]:
        if not lg.get("error") and lg["season"] != expected:
            raise ValueError(f"Desk needs the approved {expected} Sleeper leagues. Review rollover.")


def public_run(data, history, directory):
    """The Pages job stages the entire directory even after failure."""
    if data.get("username") != "cpdodger" or not history.keys() <= LEAGUES.keys():
        raise ValueError("Unapproved report")
    # An older team label stays valid only inside an unchanged, already
    # published entry for that same league. Managers can rename teams midweek.
    prior = Path(directory, "history.json")
    archive = json.loads(prior.read_text()) if prior.is_file() else {}
    for league in data["leagues"]:
        # A failed endpoint can include tokens, usernames and URLs in its exception.
        for block in (league, league.get("now", {}), league.get("next", {})):
            for name, value in block.items():
                if value and (name == "error" or name.endswith("_error")):
                    block[name] = "Refresh failed"
        if league.get("teams"):
            names = set(league["teams"])
            for entry in history.get(league["id"], []):
                if any(set(entry.get(k, {})) - names for k in ("now", "next")):
                    if entry not in archive.get(league["id"], []):
                        raise ValueError("Unknown manager in new history entry")
    with TemporaryDirectory(dir=Path(directory).parent) as scratch:
        export(data, scratch)
        for name, obj in (("latest", data), ("history", history)):
            text = json.dumps(obj, allow_nan=False, separators=(",", ":"))
            if (set(re.findall(r'"([0-9]{17,21})"', text)) - LEAGUES.keys()
                    or re.search(r'github_pat_|gh[pousr]_[a-zA-Z0-9]{20}|Bearer |-----BEGIN .*PRIVATE KEY', text)):
                raise ValueError("Unexpected identifier or secret")
            Path(scratch, name + ".json").write_text(text)
        for path in Path(scratch).glob("*.json"):
            path.replace(Path(directory, path.name))


def export(data, directory):
    by_id = {lg["id"]: lg for lg in data["leagues"]}
    if set(by_id) != set(LEAGUES) or len(data["leagues"]) != 2:
        raise ValueError("Unexpected league set")
    for lid, key in LEAGUES.items():
        lg = by_id[lid]
        report = dict(schema=1, league=key, run=lg.get("updated"), attempted=data["generated"],
                      failed=bool(lg.get("error")))
        if not report["failed"]:
            me = lg["me"]
            if (me is None or lg["teams"][me] != "cpdodger" or len(lg["teams"]) != 12
                    or ("superflex" in lg["slots"]) != (key == "sf")):
                raise ValueError("Unexpected team or format")
            report.update(season=lg["season"], week=lg["last_scored"], sims=lg["sims"],
                          deadline=lg.get("trade_deadline"), owner=me,
                          picks=lg["now"]["mine"]["picks"], fifthFirst=lg["fifth_winner_first"])
            if lg.get("next", {}).get("board", "") is None:
                report["noRookieBoard"] = True
            # A rounded average is not ownership of an exact slot. Only mark
            # final non-playoff rights fixed once the regular season is banked.
            report["picks"] = [{k: p[k] for k in ("round", "from", "own", "exp")}
                               for p in report["picks"]]
            rights = [r for r in lg["pick_owners"]
                      if r["season"] == lg["season"] + 1 and r["owner"] == me]
            if len(rights) != len(report["picks"]):
                raise ValueError("Incomplete pick inventory")
            for p in report["picks"]:
                origin, = [r["from"] for r in rights if r["round"] == p["round"]
                           and lg["teams"][r["from"]] == p["from"]]
                p["origin"] = origin
                if not 1 <= p["exp"] <= 12 or p["own"] != (origin == me):
                    raise ValueError("Invalid pick projection")
                p["fixed"] = (lg["last_scored"] >= lg["reg_end"]
                              and lg["now"]["rows"][origin]["playoffs"] == 0
                              and max(lg["now"]["probs"][origin]) == 1)
            if len({(p["round"], p["origin"]) for p in report["picks"]}) != len(rights):
                raise ValueError("Duplicate pick")
            report["picks"].sort(key=lambda p: (p["round"], p["exp"]))
            for period in ("now", "next"):
                part = lg.get(period, {})
                if part.get("error") or not part.get("rows"):
                    report[period] = None
                    continue
                row = next(r for r in part["rows"] if r["i"] == me)
                report[period] = {k: row.get(k) for k in ("record", "playoffs", "title", "proj", "top3")}
        path = Path(directory) / f"desk-{key}.json"
        path.with_suffix(".tmp").write_text(json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n")
        path.with_suffix(".tmp").replace(path)


if __name__ == "__main__":
    import sys
    folder = Path(sys.argv[1])
    export(json.loads((folder / "latest.json").read_text()), folder)
