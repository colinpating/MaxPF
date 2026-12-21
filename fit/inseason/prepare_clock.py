"""Dated evidence with frozen current-method priors. External caches only."""

import json
import os
from pathlib import Path

import pandas as pd

from fit.inseason.calendar_fit import ROOT
from fit.ktc.reprice import jobs_at, om, roles


def main():
    people = pd.read_parquet(Path(om.RAW) / "players.parquet").drop_duplicates(
        "gsis_id"
    )
    rows = []
    for pos in om.POS:
        source = json.loads(
            (
                Path(os.environ["PROSPECTS"])
                / "outputs"
                / f"{pos.lower()}_players.json"
            ).read_text()
        )
        assert source["price_basis"] == "career-adjacent-2025"
        for r in source["rows"]:
            if (
                not str(r["draft_class"]).isdigit()
                or not 2012 <= int(r["draft_class"]) <= 2022
                or r.get("title_superflex") is None
            ):
                continue
            ids = people[
                (people.draft_year == int(r["draft_class"]))
                & (people.draft_pick == r.get("pick"))
            ]
            if len(ids) != 1:
                print(
                    "unlinked", r["player"], r["draft_class"], r.get("pick"), flush=True
                )
                continue
            rows.append(
                dict(
                    player_id=ids.gsis_id.iat[0],
                    pos=pos,
                    draft_class=int(r["draft_class"]),
                    pick=r["pick"],
                    title_sf=100
                    * float(
                        r["title_tep_superflex" if pos == "TE" else "title_superflex"]
                    ),
                    title_1qb=100 * float(r["title_1qb"]),
                    **{k: v for k, v in r.items() if k.startswith("title_points_")},
                )
            )
    pd.DataFrame(rows).to_csv(ROOT / "historical.csv", index=False)
    observed = roles.features(2026, 14, om.RAW, live=True)[0]
    for clock in range(14, 18):
        print("jobs", clock, flush=True)
        tr = roles.features(2025, clock, om.RAW, live=False)
        for t in range(2015, 2027):
            if t < 2026:
                obs = (
                    roles.features(t, 14, om.RAW, live=True)[0]
                    if clock == 14
                    else pd.read_parquet(ROOT / f"obs{t}.parquet")
                )
                if clock == 14:
                    obs[obs.t == t].to_parquet(ROOT / f"obs{t}.parquet", index=False)
            else:
                obs = observed
            jobs_at(t, 14, clock, obs, tr).reset_index().to_parquet(
                ROOT / f"job{t}_{clock}.parquet"
            )


def late_jobs():
    for w in range(14, 18):
        tr = roles.features(2025, w, om.RAW, live=False)
        for cut in (w, w + 1):
            if cut not in (15, 16, 17):
                continue
            obs = (
                tr[0] if cut == w else roles.features(2025, cut, om.RAW, live=False)[0]
            )
            for t in range(2015, 2026):
                jobs_at(t, cut, w, obs, tr).reset_index().to_parquet(
                    ROOT / f"job{t}_{cut}_{w}.parquet"
                )


if __name__ == "__main__":
    main()
    late_jobs()
