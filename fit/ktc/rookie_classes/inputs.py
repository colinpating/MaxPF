"""Rebuild the two inputs study.py needs from outside this repo.

orders.csv: rookie order by class from 2021, FantasyPros consensus in late May or early June.
summer.csv: every player's place in one-quarterback dynasty start-up mocks, 2015-20, from Fantasy Football Calculator.

usage: python3 inputs.py OUT FPECR.csv.gz IDS.csv
FPECR and IDS are db_fpecr.csv.gz (about 100 MB) and db_playerids.csv from github.com/dynastyprocess/data. RAW holds the
nflverse players.parquet.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

import pandas as pd

RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
LISTS = {"1qb": "drk", "sf": "dsf"}         # dynasty rookies, and everyone in superflex dynasty
OFFENSE = ("QB", "RB", "WR", "TE")
ALIAS = {"gabriel davis": "gabe davis", "mitch trubisky": "mitchell trubisky", "robby anderson": "robbie anderson",
         "hollywood brown": "marquise brown", "joshua palmer": "josh palmer"}


def clean(name):
    name = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", re.sub(r"[^a-z ]", "", str(name).lower().replace("-", " ")))
    name = re.sub(r"\s+", " ", name).strip()
    return ALIAS.get(name, name)


def main():
    out = Path(sys.argv[1])
    people = pd.read_parquet(RAW / "players.parquet").dropna(subset=["gsis_id"]).drop_duplicates("gsis_id").set_index("gsis_id")
    ids = pd.read_csv(sys.argv[3], dtype=str, usecols=["fantasypros_id", "gsis_id"]).dropna().drop_duplicates("fantasypros_id")
    ids = ids.set_index("fantasypros_id").gsis_id
    ecr = pd.read_csv(sys.argv[2], usecols=["player", "id", "pos", "ecr", "ecr_type", "scrape_date"], dtype={"id": str})
    rows = []
    for year in range(2021, 2026):
        unknown = set()             # on the rookie list with no nflverse ID, so he never played. He keeps his place at $0.
        for league, kind in LISTS.items():
            z = ecr[(ecr.ecr_type == kind) & ecr.scrape_date.between(f"{year}-05-14", f"{year}-06-03") & ecr.pos.isin(OFFENSE)]
            z = z[z.scrape_date == z.scrape_date.max()].sort_values("ecr", kind="stable").assign(gsis_id=lambda x: x.id.map(ids))
            if kind == "drk":
                unknown = set(z.id[z.gsis_id.isna()])
            z["gsis_id"] = z.gsis_id.where(~z.id.isin(unknown), "fp-" + z.id)
            z = z[(z.gsis_id.map(people.rookie_season) == year) | z.id.isin(unknown)].drop_duplicates("gsis_id")
            rows += [dict(league=league, cls=year, slot=i, player=p.player, gsis_id=p.gsis_id, pos=p.pos) for i, p in enumerate(z.itertuples(), 1)]
    pd.DataFrame(rows).to_csv(out / "orders.csv", index=False)

    key, board = people.display_name.map(clean), []
    for year in range(2015, 2021):
        url = f"https://fantasyfootballcalculator.com/api/v1/adp/dynasty?teams=12&year={year}&position=all"
        cache = out / f"mocks_{year}.json"
        if not cache.exists():
            cache.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "MaxPF rookie study"}), timeout=30).read())
        rank = 0
        for p in json.loads(cache.read_text())["players"]:
            if p["position"] not in OFFENSE:
                continue
            z = people[(key == clean(p["name"])) & (people.rookie_season <= year) & (people.last_season >= year - 1)]
            z = z[z.position.isin(OFFENSE)]             # the Vikings' Charles Johnson, not the Panthers' defensive end
            z = z[z.position == p["position"]] if len(z) > 1 else z
            rank += 1
            # No match means he never played again. He stays on the board at $0.
            board.append(dict(year=year, rank=rank, player=p["name"], pos=p["position"], gsis_id=z.index[0] if len(z) else f"ffc-{p['player_id']}"))
    pd.DataFrame(board).to_csv(out / "summer.csv", index=False)


if __name__ == "__main__":
    main()
