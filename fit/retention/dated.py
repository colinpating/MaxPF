"""Repeat the replay without the production all-years history weights."""

import os
from pathlib import Path
import pandas as pd
import numpy as np
from live import dated_weights, om
from build import OUT
import next_fair as nf


def full_decay(b):
    x = nf.prep(pd.read_parquet(Path(os.environ["ROWS"]) / "rows_full.parquet"))
    d = pd.Series(0.5, index=b.index)
    for t in range(2017, 2025):
        for pos in om.POS:
            # August after season t. At least three years of outcomes.
            prior = x[(x.season <= t) & x.design & (x.position == pos)]
            d[(b.t == t) & (b.pos == pos)] = np.exp(nf.lev_fit(prior, pos)[0])
    return d


def prepare():
    folder = OUT / "historical"
    folder.mkdir(exist_ok=True)
    b = pd.read_parquet(OUT / "panel.parquet")
    dated_weights(b, om.seasons(om.weekly()), Path(os.environ["ROWS"]))
    b["full_decay"] = full_decay(b)
    b.to_parquet(folder / "panel.parquet")
    links = {"sf": "sf_rolling", "1qb": "1qb_rolling", "pred": "pred_dated"}
    for src in OUT.glob("*.parquet"):
        if src.stem in ["cut", "full", "recent"] or src.stem.startswith("components_"):
            links[src.stem] = src.stem
    for name, src in links.items():
        dest = folder / (name + ".parquet")
        target = (OUT / (src + ".parquet")).resolve(strict=True)
        if not dest.exists():
            dest.symlink_to(target)
        assert dest.resolve() == target


if __name__ == "__main__":
    prepare()
