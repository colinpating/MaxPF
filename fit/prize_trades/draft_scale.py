"""How much of each recent draft estimate is the career adjustment, so a season can be read without it.

The prize simulation (play.py) and Dynasty Desk's resale scenario both split a published price into its NFL and draft parts and take the
career adjustment off each. The prospect model publishes the draft part with the adjustment already in, so this works it back out. It
depends only on prospect_recent.csv and changes whenever that does, so refresh.sh runs it every week.

usage: python3 -I draft_scale.py WORK_DIR PROSPECT_ROOT      Writes WORK_DIR/draft_scale.json for WORK_DIR/prospect_recent.csv.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

LEAGUES = ("sf", "1qb")
KTC = Path(__file__).resolve().parents[1] / "ktc"


def read(path):
    return json.loads(path.read_text())


def build(board, prospects, ktc=KTC):
    """Reconstruct the separate draft multiplier from the prospect export.

    WR and TE have a discounted pre-career PAR total. For the legacy QB/RB
    blend only its allocated years were published. Solve the year-five
    conversion and the career adjustment iteratively, keeping position rules
    already present in those years. These are estimates at export precision.
    """
    import numpy as np
    import pandas as pd

    sys.path.insert(0, str(ktc))
    from career_model import extend

    rules = read(prospects / "boards/trade_par.json")["nfl_blend"]
    tables = read(prospects / "boards/adjacent.json")
    # NFL-prospect-model/tools/trade_par.py, NFL_RATE.
    rates = {"sf": 0.07638186891264563, "1qb": 0.08651532757130254}
    profiles = {}
    for pos in ("WR", "TE"):
        players = read(prospects / f"outputs/{pos.lower()}_players.json")["rows"]
        profiles.update({(p["draft_class"], p.get("pick")): p for p in players if p.get("pick")})
    source = pd.DataFrame(board)
    blend = source[source.pos.isin(rules["positions"])].copy()
    bio = pd.read_csv(prospects / "data/nfl/players.csv", usecols=["gsis_id", "birth_date"])
    birth = pd.to_datetime(blend.player_id.map(bio.drop_duplicates("gsis_id").set_index("gsis_id").birth_date))
    blend["age"] = (pd.to_datetime(blend.draft_class + "-09-01") - birth).dt.days / 365.25
    if blend.age.isna().any():
        raise ValueError("Missing draft age for a QB or RB")
    cache = {}
    for lg in LEAGUES:
        slope, beta = rules[lg]
        blend["k"] = slope
        blend["beta"] = b = blend.pos.map(beta).to_numpy()
        annual = blend[[f"title_points_{lg}_{i}" for i in range(1, 6)]].to_numpy(float)
        scale = np.ones(len(blend))
        for _ in range(20):
            raw = annual / scale[:, None]
            blend["live"] = raw @ (1.08 ** -np.arange(5))
            y = raw[:, -1].copy()
            for _ in range(6):
                y -= (y * (1 + b * np.maximum(0, 1 - y / 2)) - raw[:, -1]) / (1 + b * (y < 2) * (1 - y))
            blend["par"] = y / slope
            updated = extend(blend, tables[lg]["live"])[0]
            if np.allclose(updated, scale, rtol=0, atol=1e-8):
                break
            scale = updated
        else:
            raise ValueError("Draft career adjustment did not converge")
        factors = dict(zip(blend.index, updated, strict=True))
        for i, p in enumerate(board):
            if i in factors:
                continue
            profile = profiles[int(p["draft_class"]), float(p["pick"])]
            par = profile["par_superflex" if lg == "sf" else "par_1qb"]
            factors[i] = float(p["title_" + lg]) / (par * rates[lg])
        cache[lg] = [round(factors[i], 8) for i in range(len(board))]
    return cache


def main():
    folder, prospects = (Path(x).resolve() for x in sys.argv[1:3])
    path = folder / "prospect_recent.csv"
    with path.open(newline="", encoding="utf-8") as f:
        board = list(csv.DictReader(f))
    out = dict(board=hashlib.sha256(path.read_bytes()).hexdigest(), **build(board, prospects))
    (folder / "draft_scale.json").write_text(json.dumps(out, separators=(",", ":"), allow_nan=False) + "\n")
    print("draft scales for", len(board), "recent draft picks")


if __name__ == "__main__":
    main()
