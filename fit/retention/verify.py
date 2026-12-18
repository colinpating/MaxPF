"""Require the unmodified production inputs rather than an alternate-decay scratch panel."""

import numpy as np
import pandas as pd
from build import OUT
from live import ID


def panel():
    b = pd.read_parquet(OUT / "panel.parquet")
    live = pd.read_parquet(OUT / "sf.parquet")
    for k in ("n", "rec", "125", "100", "50"):
        x = b[b.t >= 2014].sort_values(ID)[k].values
        np.testing.assert_allclose(x, live.sort_values(ID)[k].values, atol=1e-10, rtol=1e-10)
    return b.reset_index(drop=True)
