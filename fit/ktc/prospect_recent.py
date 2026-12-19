"""Public annual draft prices for NFL years 1–4, joined by actual NFL draft slot.

Usage: python3 prospect_recent.py <prospect_model_dir> <out_csv>
"""

import json
import os
import sys

import pandas as pd

import nflweek
from nflweek import RAW
from prospect_years import annual_prices

src, out = sys.argv[1:3]
rows = []
NOW = nflweek.current().season
classes = {str(NOW - j) for j in range(4)}
for pos in ("qb", "rb", "wr", "te"):
    doc = json.load(open(os.path.join(src, "outputs", f"{pos}_players.json")))
    if doc.get("price_basis") != "career-adjacent-2025":
        raise ValueError(
            f"{pos}: refresh the prospect exports with career pricing first"
        )
    if not any(x.get("label") == "Payout value" for x in doc.get("meta", [])):
        raise ValueError(
            f"{pos}: expected payout prices. Refresh the prospect exports first."
        )
    for r in doc["rows"]:
        if (
            str(r.get("draft_class")) in classes
            and r.get("title_superflex") is not None
        ):
            rows.append(
                {
                    "player": r["player"],
                    "pos": pos.upper(),
                    "draft_class": int(r["draft_class"]),
                    "pick": r.get("pick"),
                    "title_sf": 100
                    * float(
                        r["title_tep_superflex"]
                        if pos == "te"
                        else r["title_superflex"]
                    ),
                    "title_1qb": 100 * float(r["title_1qb"]),
                }
            )
            rows[-1].update(
                {k: v for k, v in r.items() if k.startswith("title_points_")}
            )

data = pd.DataFrame(rows)
if data.empty or set(data.draft_class.astype(str)) != classes:
    raise ValueError("Missing a recent draft class in the prospect exports")
for key in ("sf", "1qb"):
    annual_prices(data, key, data["title_" + key])
if data["pick"].isna().any():
    raise ValueError("The new class needs post-draft NFL slots before the Week 1 refresh")
info = pd.read_parquet(
    os.path.join(RAW, "players.parquet"),
    columns=["draft_year", "draft_pick", "gsis_id"],
)
idx = info[info.draft_year.between(NOW - 3, NOW)].dropna().drop_duplicates()
data = data.merge(
    idx.rename(
        columns={
            "gsis_id": "player_id",
            "draft_year": "draft_class",
            "draft_pick": "pick",
        }
    ),
    on=["draft_class", "pick"],
    how="left",
    validate="1:1",
)
if data.empty or data.player_id.isna().any() or data.player_id.duplicated().any():
    raise ValueError(
        "Resolve missing or ambiguous NFL slots before pricing recent classes"
    )
data.to_csv(out, index=False)
print(len(data), "recent prospect forecasts to", out)
