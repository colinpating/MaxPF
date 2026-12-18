"""Check public league configuration fields without recording identifiers or raw responses."""

import csv
import json
import os
import re
from pathlib import Path

import requests


def settings(row):
    for host in ("api.sleeper.app", "api.sleeper.com"):
        try:
            r = requests.get(
                "https://" + host + "/v1/league/" + row["league_id"], timeout=12
            )
            if r.ok and r.json():
                return r.json()
        except (ValueError, requests.RequestException):
            continue
    raise RuntimeError("League settings unavailable")


def check(root):
    with (root / "league/leagues.csv").open() as inputs:
        for row in csv.DictReader(inputs):
            key = ("sf" if row["name"].startswith("Super") else "1qb") + row["season"]
            meta = settings(row)
            s = meta["settings"]
            b = json.loads((root / "api" / (key + "_winners_bracket.json")).read_text())
            assert s["playoff_teams"] == 6 and s["playoff_week_start"] == 15
            assert sum(g["r"] == 1 for g in b) == 2
            assert {g.get("p") for g in b if g["r"] == 3} >= {1, 3}
            keys = [
                k
                for db in (meta, s, meta.get("metadata") or {})
                for k in db
                if re.search(
                    r"prize|cash|money|pay|high|dues|weekly|fee|pool|award",
                    k,
                    re.IGNORECASE,
                )
            ]
            match = re.search(
                r"3,?700|1,?250|payout|high score",
                str(meta.get("metadata")),
                re.IGNORECASE,
            )
            print(
                key,
                s["playoff_teams"],
                s["playoff_week_start"],
                s.get("divisions", 0),
                len(keys),
                bool(match),
            )


if __name__ == "__main__":
    check(Path(os.environ["S"]))
