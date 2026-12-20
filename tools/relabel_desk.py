"""Refresh Sleeper display names on a frozen paired run without refitting prices.

Run once with the hub checkout and a private directory containing the two
<league id>-users.json and <league id>-rosters.json Sleeper responses.
Then rebuild Redux HTML, desk.cjs outputs and run tools/copy_redux.py.
Normal weekly runs get the labels directly in maxpf.league.load.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maxpf.desk_names import LEAGUES, labels, rename_history
from tools.desk import public_run


def read(path):
    return json.loads(path.read_text())


def replace(value, names):
    if isinstance(value, list):
        return [replace(v, names) for v in value]
    if isinstance(value, dict):
        return {k: replace(v, names) for k, v in value.items()}
    if isinstance(value, str):
        if value in names:
            return names[value]
        for old, new in names.items():
            if f"({old})" in value:
                return value.replace(f"({old})", f"({new})")
    return value


def main(folder, responses):
    data = read(folder / "latest.json")
    history = read(folder / "history.json")
    path = ROOT / "fit/ktc/current/roster_titles.json"
    redux = read(path)
    for i, league in enumerate(data["leagues"]):
        lid = league["id"]
        key = LEAGUES[lid]
        users = read(responses / f"{lid}-users.json")
        rosters = sorted(read(responses / f"{lid}-rosters.json"), key=lambda r: r["roster_id"])
        owners = {p: r["roster_id"] - 1 for r in rosters for p in r["players"]}
        owner, = [u["user_id"] for u in users if u["display_name"] == "cpdodger"]
        names = labels(lid, rosters, users, owner)
        j, = [j for j, item in enumerate(redux["leagues"]) if item["key"] == key]
        old = league["teams"]
        if (any(owners.get(r["pid"]) != r["owner"] for r in league["rosters"])
                or old != redux["leagues"][j]["teams"] or redux["asof"] != league["updated"][:10]):
            raise ValueError("Rosters changed. Use the regular refresh.")
        rename_history(history[lid], old, names)
        lookup = dict(zip(old, names, strict=True))
        data["leagues"][i] = replace(league, lookup)
        redux["leagues"][j] = replace(redux["leagues"][j], lookup)
    public_run(data, history, folder)
    path.write_text(json.dumps(redux, separators=(",", ":")))


if __name__ == "__main__":
    main(Path(sys.argv[1]) / "maxpf/data", Path(sys.argv[2]))
