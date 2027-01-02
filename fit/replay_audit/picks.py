"""Sensitivity only. Run locally with private companion checkout and private scratch."""

import json
import os
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from engine import PATH, ROOT
from score import FIT, data

sys.path.insert(0, str(ROOT.parent))
from tools.prospect_path import source_dir

private = source_dir()
sys.path.insert(0, str(private / "explore/level_check"))
import pick_values as pv
import refit as rr


def pick_model(folder, lg, levels, k, returns):
    # Keep the manager draw stream, order, projected NFL slots and selection model fixed.
    rules = dict(pv.LEAGUES[lg], LV=levels, K=k)
    d = pv.weekly(os.environ["RAW"], 2012, 2026)
    d = d[(d.week <= 17) & d.position.isin(rr.POS)]
    p = pd.read_parquet(Path(os.environ["RAW"]) / "players.parquet").drop_duplicates(
        "gsis_id"
    )
    dp = (
        pd.read_csv(private / "data/nfl/draft_picks.csv", low_memory=False)
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .position
    )
    p["position"] = p.gsis_id.map(dp).fillna(p.position).replace({"FB": "RB"})
    f = pd.read_csv(ROOT / "ktc/rookie_ranks_2021-2025.csv")
    f = f[f.league == lg]
    with patch.object(pv.pd, "read_csv", return_value=returns):
        draft = pv.rebuilt_drafts(d, p, rules, f, lg)
    with (
        patch.object(pv, "DATA", str(folder)),
        patch.object(pv, "PROSPECTS", str(folder)),
    ):
        spots = pv.model_spots(draft, lg, rules, 60, f)[0]
    return spots


def run(mode):
    folder = PATH / "prices" / mode
    folder.mkdir(exist_ok=True, parents=True)
    table = {}
    truths = {}
    for lg, r in [("1qb", "50"), ("sf", "125")]:
        t = (
            pd.read_csv(ROOT / f"ktc/replay_title_odds_{lg}.csv")
            if mode == "base"
            else data(mode, lg, range(2015, 2026))
        )
        truths[lg] = t
        fit = FIT["fit_title"](t, False)
        table[r] = {p: fit[p] for p in rr.POS}
    table["100"] = dict(
        table["125"], TE=(2 * table["125"]["TE"] + table["50"]["TE"]) / 3
    )
    if mode == "base":
        for key, values in table.items():
            np.testing.assert_allclose(
                list(values.values()), list(rr.om.LV[key].values()), atol=1e-6
            )
        table = rr.om.LV
    stats = rr.m.seasons()
    ds = {}
    board = pd.read_csv(ROOT.parent / "data/prospect_model_2027.csv")
    shutil.copy(ROOT.parent / "data/rookies_2027.csv", folder)
    for pos in rr.POS:
        x = rr.m.read(pos, private / "work", private / "outputs")
        ds[pos] = x[x.cap_source == "held out"].reset_index(drop=True)
        shutil.copy(private / f"outputs/{pos.lower()}_players.json", folder)
    draft = pd.read_csv(private / "data/nfl/draft_picks.csv", low_memory=False)
    b, s = rr.om.panel(14, pd.read_csv(ROOT / "ktc/current/dynasty_title.csv"))
    result = {}
    with (
        patch.object(rr.om, "LV", table),
        patch.object(rr.m, "LEVEL", {r: list(a.values()) for r, a in table.items()}),
    ):
        for lg, r in [("1qb", "50"), ("sf", "125")]:
            v = truths[lg].set_index(["pid", "season"]).d_title * 100
            params = {}
            for y in ["live", *rr.YRS]:
                drop = draft.loc[draft.season == y, "gsis_id"].dropna()
                skip = [] if y == "live" else list(range(y, y + 5))
                params[y] = rr.veterans.prices(
                    b[~b.player_id.isin(drop)],
                    s[~s.index.get_level_values(0).isin(drop)],
                    lg,
                    v,
                    skip,
                )[:2]
            rr.SETS[mode] = table
            rr.fit_rooks(stats, lg, ds, v, params, folder, mode)
            rates = json.loads((folder / f"{lg}_{mode}_rates.json").read_text())
            for pos in rr.POS:
                g = rr.m.read(pos, private / "work", private / "outputs")
                fp = folder / f"{pos.lower()}_players.json"
                obj = json.loads(fp.read_text())
                col = (
                    "title_1qb"
                    if lg == "1qb"
                    else ("title_tep_superflex" if pos == "TE" else "title_superflex")
                )
                for idx, _, pts in rr.m.project(g, stats, lg, rates):
                    for i, stream in zip(idx, pts):
                        row = obj["rows"][i]
                        row[col] = round(float(stream @ pv.DISC / 100), 6)
                        if row["draft_class"] == 2027:
                            ix = (board.pos == pos) & (board.player == row["player"])
                            board.loc[
                                ix, "title_tep_sf" if lg == "sf" else "title_1qb"
                            ] = row[col]
                            for j, item in enumerate(stream, 1):
                                board.loc[ix, f"title_points_{lg}_{j}"] = round(
                                    float(item), 7
                                )
                fp.write_text(json.dumps(obj))
            board.to_csv(folder / "prospect_model_2027.csv", index=False)
            k = params["live"][0]
            sim = pick_model(folder, lg, table[r], k, truths[lg])
            if mode == "base":
                old = json.loads((ROOT / "ktc/current/pick_values.json").read_text())[
                    lg
                ]["spots_2027"]
                np.testing.assert_allclose(sim, old, atol=0.000501)
            result[lg] = {
                "levels": table[r],
                "veteran": 100 * k,
                "rookie": 100 * rates["live"][0],
                "spots": (sim @ pv.DISC)[[0, 5, 11, 17]].tolist(),
            }
            print(mode, lg, result[lg], flush=True)
    (PATH / f"{mode}_picks.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run(sys.argv[1])
