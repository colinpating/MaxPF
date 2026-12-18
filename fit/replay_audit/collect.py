"""Public Sleeper endpoints only. Retain just scoring, fixtures and roster slots in scratch."""

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests


def collect(root):
    def fetch(arg):
        row, key = arg
        year = row["season"]
        lg = "sf" if row["name"].startswith("Super") else "1qb"
        dest = root / "api" / f"{lg}{year}_{key}.json"
        if dest.exists():
            return
        suffix = "/" + key.replace("matchups_", "matchups/") if key != "config" else ""
        for host in ["api.sleeper.app", "api.sleeper.com"] * 2:
            try:
                r = requests.get(
                    "https://" + host + "/v1/league/" + row["league_id"] + suffix,
                    timeout=12,
                )
                if r.ok and r.json():
                    data = r.json()
                    if key == "config":
                        data = {
                            k: data[k]
                            for k in [
                                "settings",
                                "scoring_settings",
                                "roster_positions",
                            ]
                        }
                    elif key == "rosters":
                        data = [
                            {"id": x["roster_id"], "stats": x["settings"]} for x in data
                        ]
                    elif key.startswith("matchups"):
                        data = [
                            {
                                k: x.get(k)
                                for k in [
                                    "roster_id",
                                    "matchup_id",
                                    "points",
                                    "custom_points",
                                    "starters",
                                    "players_points",
                                    "players",
                                ]
                            }
                            for x in data
                        ]
                    dest.write_text(json.dumps(data))
                    return
            except (ValueError, requests.RequestException):
                pass
            time.sleep(0.5)
        print(lg, year, key, "missing", flush=True)

    rows = list(csv.DictReader((root / "league/leagues.csv").open()))
    with ThreadPoolExecutor(5) as pool:
        list(
            pool.map(
                fetch,
                [
                    (r, k)
                    for r in rows
                    for k in [
                        "config",
                        "rosters",
                        "winners_bracket",
                        *(
                            f"matchups_{w}"
                            for w in range(1, 15 if r["season"] == "2026" else 18)
                        ),
                    ]
                ],
            )
        )


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
