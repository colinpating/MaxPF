"""Freeze calibration inputs in scratch. Run separately per format."""

import json
import os
import runpy
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def make(path, lg):
    root = path / "old"
    config = "1qb" if lg == "1qb" else "superflex"
    cfg = json.loads((root / f"fit/leagues/{config}.json").read_text())
    if lg == "premium":
        cfg["te_bonus"] = 1.0
    file = path / (lg + ".json")
    file.write_text(json.dumps(cfg))
    sys.argv = [
        "calibrate_levels",
        os.environ["RAW"],
        str(path),
        str(file),
        str(path / lg),
    ]
    os.environ["CL_SEASONS"] = ",".join(map(str, range(2015, 2027)))
    a = runpy.run_path(str(root / "fit/calibrate_levels.py"))
    nf = pd.read_parquet(
        Path(os.environ["RAW"]) / "players.parquet",
        columns=[
            "gsis_id",
            "display_name",
            "last_name",
            "birth_date",
            "position",
            "espn_id",
            "draft_pick",
        ],
    )
    nf["espn_id"] = [
        str(int(v)) if pd.notna(v) else ""
        for v in pd.to_numeric(nf.espn_id, errors="coerce")
    ]
    match = a["usage"].Matcher(
        nf.astype(str).replace({"None": "", "nan": "", "NaT": ""})
    )
    sp = pd.read_csv(path / "sleeper_players.csv.gz", dtype=str).fillna("")
    ids = {r.player_id: match(r.player_id, r._asdict()) for r in sp.itertuples()}
    (path / "ids.json").write_text(json.dumps(ids))
    for year in range(2015, 2026 if lg == "premium" else 2027):
        if year in (2024, 2025):
            a["S_IDX"].at[("00-0038590", year), "position"] = "TE"
        pool = a["build_pool"](year)
        reg = 13 if year <= 2020 else 14
        weeks = range(1, (reg if year == 2026 else reg + 3) + 1)
        pts, games, exp = a["week_arrays"](year, pool, list(weeks))
        if lg == '1qb' and year <= 2025:
            ref = pd.read_csv(
                Path(__file__).resolve().parents[1] / f"ktc/replay_title_odds_{lg}.csv"
            )
            ref = ref[ref.season == year]
            ix = games.any(0)
            np.testing.assert_array_equal(pool.pid[ix], ref.pid)
            np.testing.assert_allclose(pts[:, ix].sum(0), ref.pts)
            np.testing.assert_array_equal(games[:, ix].sum(0), ref.g)

        def mat(key, year=year, weeks=weeks, pool=pool):
            d = a["d"][a["d"].season == year]
            return (
                d.pivot(index="week", columns="player_id", values=key)
                .reindex(index=weeks, columns=pool.pid)
                .fillna(0)
                .values
            )

        spj = np.array(
            [[a["SPROJ"].get((pid, year, w), 0) for pid in pool.pid] for w in weeks]
        )
        np.savez(
            path / f"{lg}{year}.npz",
            pid=pool.pid.to_numpy(str),
            pre=pool.pre.values,
            value=pool.value.values,
            pos=pool.pos.to_numpy(str),
            pts=pts,
            games=games,
            exp=exp,
            raw=mat("pts"),
            rec=mat("receptions"),
            spj=spj,
        )
        print(lg, year, len(pool), games.any(0).sum(), flush=True)


if __name__ == "__main__":
    make(Path(sys.argv[1]), sys.argv[2])
