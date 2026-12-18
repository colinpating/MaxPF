"""SF score through 2027. Training normalizes seasons 2–10 to the new TE premium."""

from chain import panel, predict
from pathlib import Path
import sys
import pandas as pd


def run(folder):
    b, grid, _ = panel(folder, True)
    predict(b, grid, 2011, 10, True, historical=True).to_parquet(folder / "end2011.parquet", index=False)
    info = pd.read_parquet(folder / "raw/players.parquet").drop_duplicates("gsis_id")
    predict(b, grid, 2025, 10, True, premium=2).to_parquet(folder / "calendar.parquet", index=False)
    for label, i, j in [
        ("early", 2008, 2016),
        ("confirm", 2012, 2016),
        ("late", 2017, 2021),
        ("latest", 2022, 2025),
        ("board", 2026, 2026),
    ]:
        ids = info[info.draft_year.between(i, j)].gsis_id.dropna()
        d = predict(b, grid, 2025, 10, True, ids, premium=0)
        d[~d.player_id.isin(ids)].to_parquet(folder / f"{label}_par.parquet", index=False)
    for t in range(2011, 2016):
        predict(b, grid, t, 10, True, premium=0).to_parquet(folder / f"dated{t}.parquet", index=False)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
