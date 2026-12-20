"""Recover the exact paired trial baseline, including both provisional changes."""

import json, os, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
B = Path(os.environ["B"])
RAW = Path(os.environ["RAW"])
sys.path.insert(0, str(HERE.parent / "young_qb"))
import second as s
from direction import forecast


def recover(stage):
    h = s.history(stage)
    for lg in s.FORMATS:
        v = s.baseline(stage, lg)
        a, z, _ = forecast(
            v,
            h,
            "A",
            stage,
            lg,
            [json.loads((s.HERE / "directional.json").read_text())["A"]["rule"]],
        )
        te, t, _ = s.make(
            v, h, "TE", stage, lg, [json.loads(s.LOCK.read_text())["TE"]["rule"]]
        )
        _, units, _ = s.usage_units(te, h[1], "TE")
        w = 1 / (
            1 + 128 * units * (te.pick.fillna(300).clip(1, 300).values / 100) ** (-0.25)
        )
        ix = v.set_index(s.book.KEY).index
        for d, p in [
            (a, z[0]),
            (
                te,
                np.where((w > te.weight.values)[:, None], s.book.arr(te, "base"), t[0]),
            ),
        ]:
            j = ix.get_indexer(pd.MultiIndex.from_frame(d[s.book.KEY]))
            assert min(j) >= 0
            v.loc[j, s.BASE] = p
        print(lg, stage, v.shape, v.groupby(["kind", "pos"]).size(), flush=True)
        v.to_pickle(B / f"{lg}-{stage}.pkl")


if __name__ == "__main__":
    recover(sys.argv[1])
