"""Block excluded draft cohorts from chain fitting for imputation and calibration."""

from chain import panel, predict
from pathlib import Path
import sys
import pandas as pd


def run(folder):
    # Exclude an entire block for development, confirmation, and secondary checks.
    info = pd.read_parquet(folder / "raw/players.parquet").drop_duplicates("gsis_id")
    b, grid, _ = panel(folder)

    for label, i, j in [
        ("early", 2008, 2016),
        ("confirm", 2012, 2016),
        ("late", 2017, 2021),
        ("latest", 2022, 2025),
    ]:
        ids = info[info.draft_year.between(i, j)].gsis_id.dropna()
        # Calibration excludes the test players from forecast fitting as well as scoring.
        d = pd.concat([predict(b, grid, t, 5, False, ids) for t in range(2006, 2025)])
        d[~d.player_id.isin(ids)].to_parquet(folder / f"{label}_0.parquet", index=False)
        print(label, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
