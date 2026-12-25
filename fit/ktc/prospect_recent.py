"""Public annual draft prices for NFL years 1–4, joined by actual NFL draft slot.

Usage: python3 prospect_recent.py <prospect_model_dir> <out_csv>
"""

import json
import os
import sys

import pandas as pd

from one_method import NOW, RAW
from prospect_years import annual_prices

src, out = sys.argv[1:3]
rows = []
# Tight ends only: each college season's yards per team pass attempt, adjusted for defenses, and receiving yards.
college = {}
for s in json.load(open(os.path.join(src, "outputs", "te_seasons.json")))["rows"]:
    if s["games"]:
        college.setdefault((s["player"], s["draft_class"]), []).append((s["yptpa_all_adj"], s["rec_yds"]))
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
            # Players already in the NFL keep the draft prices the mixing weights were fitted on. The prospect model
            # exports them as blend_* and explains why in boards/trade_par.json.
            if r.get("blend_sf") is not None:
                rows[-1].update({f"title_{k}": 100 * float(r[f"blend_{k}"]) for k in ("sf", "1qb")})
                rows[-1].update({"title" + k[5:]: v for k, v in r.items() if k.startswith("blend_points_")})
            seasons = college.get((r["player"], r["draft_class"]), []) if pos == "te" else []
            if len(seasons) > 1:  # one season says little about a convert such as Jimmy Graham
                rows[-1].update(college_share=max(s[0] for s in seasons), college_yards=max(s[1] for s in seasons))

data = pd.DataFrame(rows)
for key in ("sf", "1qb"):
    if len(data):
        annual_prices(data, key, data["title_" + key])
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
