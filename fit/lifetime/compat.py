"""Compare #27 on an archived checkout with master-based study outputs."""

import sys
from pathlib import Path
import pandas as pd
from chain import panel, predict


def check(folder):
    live = pd.read_parquet(folder / "live.parquet")
    for complete in (False, True):
        b, g, _ = panel(folder, complete, complete)
        z = predict(b, g, 2025 if complete else 2026, 10, complete, premium=2 if complete else 1)
        tgt = pd.read_parquet(folder / "calendar.parquet") if complete else live
        if not complete:
            z = pd.concat([predict(b, g, 2026, 5), z[z.h > 5]])
            tgt = tgt[tgt.h <= 10]
        pd.testing.assert_frame_equal(tgt.reset_index(drop=True), z.reset_index(drop=True), atol=1e-8)
        print("matches", complete, len(z))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
