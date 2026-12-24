"""Small, public Dynasty Desk season reports. Called by the existing hub job."""
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from maxpf.desk_names import LEAGUES, validate, rename_history


def validate_config(config):
    ids = config.get("leagues", [])
    if config.get("username") != "cpdodger" or len(ids) != 2 or set(ids) != set(LEAGUES):
        raise ValueError("Desk requires both approved leagues. Review IDs at rollover.")


def public_run(data, history, directory, *, season_values=None):
    """The Pages job stages the entire directory even after failure."""
    if data.get("username") != "cpdodger" or not history.keys() <= LEAGUES.keys():
        raise ValueError("Unapproved report")
    # Check retained data too. The action stages the directory on partial failures.
    for league in data["leagues"]:
        allowed = set(league.get("teams", []))
        for entry in history.get(league["id"], []):
            if any(set(entry.get(k, {})) - allowed for k in ("now", "next")):
                raise ValueError("Unknown manager in public history")
        # A failed endpoint can include tokens, usernames and URLs in its exception.
        for block in (league, league.get("now", {}), league.get("next", {})):
            for name, value in block.items():
                if value and (name == "error" or name.endswith("_error")):
                    block[name] = "Refresh failed"
        if league.get("teams"):
            validate(league["teams"], league.get("me"))
    with TemporaryDirectory(dir=Path(directory).parent) as scratch:
        export(data, scratch)
        if season_values is not None:
            for league in data["leagues"]:
                export_season(league, season_values.get(league["id"]), scratch)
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
            validate(lg["teams"], me)
            if ("superflex" in lg["slots"]) != (key == "sf"):
                raise ValueError("Unexpected team or format")
            report.update(season=lg["season"], week=lg["last_scored"], sims=lg["sims"],
                          deadline=lg.get("trade_deadline"), owner=me,
                          picks=lg["now"]["mine"]["picks"], fifthFirst=lg["fifth_winner_first"])
            # A rounded average is not ownership of an exact slot. Only mark
            # final non-playoff rights fixed once the regular season is banked.
            report["picks"] = [{k: p[k] for k in ("round", "from", "own", "exp")}
                               for p in report["picks"]]
            rights = [r for r in lg["pick_owners"]
                      if r["season"] == lg["season"] + 1 and r["owner"] == me]
            if len(rights) != len(report["picks"]):
                raise ValueError("Incomplete pick inventory")

            def fixed(origin):
                return (lg["last_scored"] >= lg["reg_end"]
                        and lg["now"]["rows"][origin]["playoffs"] == 0
                        and max(lg["now"]["probs"][origin]) == 1)

            report["originalFixed"] = fixed(me)
            for p in report["picks"]:
                origin, = [r["from"] for r in rights if r["round"] == p["round"]
                           and lg["teams"][r["from"]] == p["from"]]
                p["origin"] = origin
                if not 1 <= p["exp"] <= 12 or p["own"] != (origin == me):
                    raise ValueError("Invalid pick projection")
                p["fixed"] = fixed(origin)
            if len({(p["round"], p["origin"]) for p in report["picks"]}) != len(rights):
                raise ValueError("Duplicate pick")
            report["picks"].sort(key=lambda p: (p["round"], p["exp"]))
            for period in ("now", "next"):
                part = lg.get(period, {})
                if part.get("error") or not part.get("rows"):
                    report[period] = None
                    continue
                row = next(r for r in part["rows"] if r["i"] == me)
                fields = ("record", "playoffs", "title", "proj", "top3", "exp_pick", "owner_1st")
                report[period] = {k: row.get(k) for k in fields}
        path = Path(directory) / f"desk-{key}.json"
        path.with_suffix(".tmp").write_text(json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n")
        path.with_suffix(".tmp").replace(path)


if __name__ == "__main__":
    import sys
    folder = Path(sys.argv[1])
    export(json.loads((folder / "latest.json").read_text()), folder)


def export_season(league, replay, directory):
    """Allow-list the chart data. This sidecar is not a research dataset."""
    key = LEAGUES[league["id"]]
    failed = bool(league.get("error") or not replay or league.get("season") != 2026)
    report = dict(schema=2, league=key, season=2026, run=league.get("updated"),
                  displayOnly=True, failed=failed)
    if not failed:
        rows = replay["rows"]
        roster = {"n" + r["pid"] for r in league["rosters"] if r["pos"] in ("QB", "RB", "WR", "TE")}
        if (not roster or set(rows) != roster or replay["through"] != league["last_scored"]
                or replay["live"] != (league["weekly"]["live"] or None)
                or any(not re.fullmatch(r"n[0-9]{1,8}", uid) or len(v) != 2
                       or any(type(amount) not in (float, int) for amount in v) for uid, v in rows.items())):
            raise ValueError("Invalid season chart")
        from datetime import datetime
        from tools.typical import dollars
        points, games = replay["points"], replay["games"]
        if (points.keys() != roster or games.keys() != roster
                or any(type(x) not in (float, int) or x < 0 for x in points.values())
                or any(type(g) is not int or not 0 <= g <= (replay["live"] or replay["through"])
                       for g in games.values())):
            raise ValueError("Invalid production totals")
        for player in league["rosters"]:
            uid = "n" + player["pid"]
            if uid not in roster:
                continue
            cash = dollars(key, player["pos"], player["yexp"] == 0, points[uid], games[uid])
            if rows[uid][0] != round(float(cash), 2) or sum(rows[uid]) < -1e-6:
                raise ValueError("Season dollars disagree with the production log")
        if "ownerSwing" in replay:
            owner = replay["ownerSwing"]
            if not owner.keys() <= roster or any(type(x) not in (float, int) for x in owner.values()):
                raise ValueError("Invalid viewer data")
            report["ownerSwing"] = owner
        stamp = datetime.fromisoformat(replay["asOf"])
        report.update(asOf=stamp.isoformat(), games=games, points=points, through=replay["through"], live=replay["live"], sims=league["sims"], rows=rows)
    Path(directory, f"season-{key}.json").write_text(
        json.dumps(report, allow_nan=False, separators=(",", ":")))
