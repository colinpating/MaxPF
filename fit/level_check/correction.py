"""Hold raw season prices fixed while switching the fitted small-season adjustment off/on."""

import sys
from pathlib import Path

import pandas as pd
from score_levels import NAMES, metric
from thresholds import om


def scores(out):
    for lg in om.RULE:
        d = pd.read_parquet(out / f"ablation_{lg}.parquet")
        for t, end in [(2016, 2020), (2021, 2024)]:
            a = d[d.t.between(t, end)]
            for k in NAMES:
                for pos, g in [("all", a), *a.groupby("pos")]:
                    z = g.rename(columns={k + "_before": "off", k: "on"})
                    yield dict(
                        lg=lg, start=t, pos=pos, table=k, **metric(z, ["off", "on"])
                    )


if __name__ == "__main__":
    path = Path(sys.argv[1])
    pd.DataFrame(scores(path)).to_csv(path / "correction.csv", index=False)
