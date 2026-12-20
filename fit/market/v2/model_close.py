"""Re-run the price-matched comparisons with the PR 45 preseason model close."""

import pandas as pd

import lifetime
import lifetime_check
from trade_lifetime import W, quotes

DEST = lifetime.HERE / "model_close"


def run():
    DEST.mkdir(exist_ok=True)
    model = quotes()
    for lg in ("sf", "1qb"):
        prices = model.values[lg, 2025, 17]
        terminal = pd.Series({pid: 37 * (v @ W) for pid, v in prices.items()})
        lifetime.book(lg, terminal)
    lifetime.report(DEST)
    lifetime_check.audit(DEST)
    before = pd.read_csv(lifetime.HERE / "lifetime_results.csv")
    after = pd.read_csv(DEST / "lifetime_results.csv")
    fixed = ["lg", "h", "buyers", "ids", "n", "costa", "costb", "real", "draftYears"]
    pd.testing.assert_frame_equal(before[fixed], after[fixed])


if __name__ == "__main__":
    run()
