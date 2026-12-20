"""Secondary football check. Who actually drove the realized decision margins?

Treating the same rookie in two different types of purchase as one identity is
intentional. No public trade rows. This never sets a grade or reselects a pair.
"""

import json
from pathlib import Path
import os
import pandas as pd
import numpy as np
from confidence import HERE, purchases, reviewed, metadata
from lifetime_check import delete
from lifetime import yearly


def run(lg):
    records = json.loads((HERE / f"confidence-{lg}.json").read_text())
    holds = reviewed(lg)
    prices = purchases(lg)
    out = []
    for r in records:
        if r["group"] == "trade" or not r["n"]:
            continue
        frames = []
        for code in (["G", "G2"] if r["id"] == "PICK" else [r["id"]]):
            f = Path(os.environ["L"]) / f"{lg}-{code}-1.05.parquet"
            d = pd.read_parquet(
                f,
                columns=["year", "month", "a", "b", "costa", "costb", "paida", "paidb"],
                filters=[("year", "<=", 2021)],
            )
            assert not (d.month == 11).any()
            for side in ["a", "b"]:
                d["opening" + side] = [
                    prices[y, m, x][0] for y, m, x in zip(d.year, d.month, d[side])
                ]
            frames.append(d.dropna())
        g = pd.concat(frames, ignore_index=True)
        assert len(g) == r["pairs"]
        g["net"] = g.paida - g.costa - g.paidb + g.costb
        delta = yearly(g).net.mean()
        assert abs(delta - r["edge"]) < 0.006
        single = delete(g)
        influential = (single - delta).abs().nlargest(3).index
        remain = g[~g.a.isin(influential) & ~g.b.isin(influential)]
        removed = (
            yearly(remain).net.mean()
            if remain.year.nunique() == g.year.nunique()
            else np.nan
        )
        out.append(
            dict(
                league=lg,
                group=r["group"],
                id=r["id"],
                edge=delta,
                minimum=single.min(),
                maximum=single.max(),
                withoutThree=removed,
                players=" / ".join(
                    str(metadata().loc[p].display_name) for p in influential
                ),
                audit=" / ".join(holds.get(p, "not reviewed") for p in influential),
            )
        )
    return out


if __name__ == "__main__":
    pd.DataFrame(run("sf") + run("1qb")).to_csv(
        HERE / "confidence_influence.csv", index=False, float_format="%.2f"
    )
