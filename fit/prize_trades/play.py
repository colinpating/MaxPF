"""Undiscounted season inputs for the prize simulation, in model units.

The Desk exports a career adjustment inside the five annual prices. Split
each price into the NFL and draft contributions before removing their
separate multipliers. This leaves the original price files unchanged.

draft_scale.json sits beside the prices. refresh.sh writes it with draft_scale.py
whenever it builds the recent prospect board.
"""
import csv
import hashlib
import json
import math
from pathlib import Path


def _rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _unscaled(row, draft, shares, key, year):
    """Mirror ktc/credibility.mix and ktc/prospect_years.future by draft age."""
    price = float(row[f"t{year}"])
    prior, factor = 0.0, 1.0
    if row["prior_weight"]:
        prospect, factor = draft[row["player_id"]]
        age = year - int(prospect["draft_class"])
        # credibility.update uses the original draft position even if it changed.
        curve = shares[prospect["pos"]]["share"]
        if age < 0:
            raise ValueError(f"Invalid draft record for {row['name']}")
        # The prior runs through year seven. Beyond that the NFL price stands alone.
        if age < len(curve):
            annual = (float(prospect[f"title_points_{key}_{age + 1}"]) if age < 5
                      else float(prospect[f"title_{key}"]) * curve[age])
            prior = float(row["prior_weight"]) * annual
            # Both parts carry the cut for a team that has moved on from him and the one for a quarterback who won't start.
            prior *= float(row.get("keep_later" if f"t{year - 1}" in row else "keep_next") or 1)
            before = float(row.get(f"before_t{year}") or price)
            if before:
                prior *= price / before
    value = (price - prior) / float(row["career_factor"]) + prior / factor
    if not math.isfinite(value) or value < -1e-7 or prior > price + 1e-7:
        raise ValueError(f"Invalid season projection for {row['name']} in {year}")
    return round(max(0.0, value), 8)


def play(directory: Path, L: dict, season: dict) -> list[list[float]]:
    """Return one five-season row per roster asset. Picks retain board pricing."""
    key, years = L["key"], L["years"]
    if (key not in ("sf", "1qb") or L["teams"] != season["teams"]
            or years != [season["season"] + i for i in range(1, 6)]):
        raise ValueError("Mismatched league, roster order or forecast years")
    cache = json.loads((directory / "draft_scale.json").read_text())
    board = directory / "prospect_recent.csv"
    if cache["board"] != hashlib.sha256(board.read_bytes()).hexdigest():
        raise ValueError("Run draft_scale.py for the updated prospect board")
    draft = {p["player_id"]: (p, factor)
             for p, factor in zip(_rows(board), cache[key], strict=True)}
    source = Path(__file__).resolve().parents[1] / "ktc" / f"rookie_shares_{key}.json"
    shares = json.loads(source.read_text())["shares"]
    prices = _rows(directory / ("dynasty_title.csv" if key == "sf" else "dynasty_title_1qb.csv"))
    nfl = {p["player_id"]: p for p in prices}
    ids = {(p["name"], p["pos"], p["owner"]): p.get("gsis") for p in season["rosters"]}
    discount = [float(1 + L["disc"]) ** i for i in range(5)]
    out = []
    for asset in L["players"]:
        t = asset.get("t")
        if not t:
            out.append([0.0] * 5)
            continue
        if len(t) != 5 or any(not math.isfinite(x) for x in t):
            raise ValueError(f"Invalid annual prices for {asset['n']}")
        if asset["p"] == "PICK":
            out.append([x * scale for x, scale in zip(t, discount, strict=True)])
            continue
        name, pos = asset["n"], asset["p"]
        pid = ids[name, pos, asset["o"]]
        if pid:
            row = nfl[pid]
        else:
            row, = [p for p in prices if (p["name"], p["pos"]) == (name, pos)]
        if row["pos"] != pos or any(
            abs(float(row[f"t{y}"]) / scale - x) > .005001
            for y, scale, x in zip(years, discount, t, strict=True)
        ):
            raise ValueError(f"Stale NFL prices for {name}")
        out.append([_unscaled(row, draft, shares, key, y) for y in years])
    return out
