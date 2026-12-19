"""Apply the December 19 amendment. Preserve original analyses and matched samples."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp

import archetypes
import study

HERE = Path(__file__).resolve().parent
KEY = ["lg", "claim", "h"]


def read(path):
    d = pd.read_csv(path)
    return d[d.claim.isin(["market", "winning"])]


def scored_fees():
    # The original blocks.csv fee column included unscored pairs. Rebuild fees
    # on the same complete payout pairs used by the original estimates.
    cost = {}
    for lg, aug, book, _, _ in study.cohort():
        main = book[book.book == "main"]
        linked = study.combine(main, study.outcomes(aug, lg))
        for h in study.HS:
            d = study.price(linked[linked.h == h], "winning")
            for year, g in d.dropna(subset="net").groupby("year"):
                cost[lg, "winning", h, year] = g.cost.mean()
    return cost


def verify():
    for fname, seasonfile, value, fee, size in [
        ("results.csv", "blocks.csv", "estimate", "cost", 6),
        ("archetype_effects.csv", "archetype_years.csv", "effect", "fee", 12),
    ]:
        old = read(HERE / fname).set_index(KEY).sort_index()
        new = read(HERE / "no_cost" / fname).set_index(KEY).sort_index()
        assert len(new) == len(old) == 2 * size
        pd.testing.assert_frame_equal(
            old[["n", "years", "ids"]], new[["n", "years", "ids"]]
        )
        assert new[fee].eq(0).all()
        np.testing.assert_allclose(new[value], old[value] + old[fee], atol=0.0001)
        old_year = read(HERE / seasonfile).set_index(KEY + ["year"]).sort_index()
        year = (
            read(HERE / "no_cost" / seasonfile).set_index(KEY + ["year"]).sort_index()
        )
        pd.testing.assert_series_equal(old_year.n, year.n)
        assert year.fee.eq(0).all()
        if size == 6:
            corrected = scored_fees()
            for key, cost in corrected.items():
                if old_year.at[key, "n"] == old_year.at[key, "pairs"]:
                    np.testing.assert_allclose(old_year.at[key, "fee"], cost, atol=1e-5)
                old_year.at[key, "fee"] = cost
        np.testing.assert_allclose(
            year[value], old_year[value] + old_year.fee, atol=0.0001
        )
        # Confirm paired draws stayed fixed. Market measurements move exactly 3 pp.
        mark = new.index.get_level_values("claim") == "market"
        for col in ["lo", "hi", "zero"] + (
            ["adverse", "players_lo", "players_hi"]
            if size == 6
            else ["worst", "best", "plo", "phi"]
        ):
            np.testing.assert_allclose(
                new.loc[mark, col], old.loc[mark, col] + 3, atol=0.0001
            )
        for key, g in year.groupby(level=KEY):
            np.testing.assert_allclose(
                new.loc[key, "p"], ttest_1samp(g[value], 0).pvalue, atol=1e-5
            )
        for _, g in new.groupby(level="claim"):
            ordered = g.sort_values("p")
            expected = np.maximum.accumulate(
                ordered.p.to_numpy() * np.arange(size, 0, -1)
            ).clip(max=1)
            np.testing.assert_allclose(ordered.holm, expected, atol=0.00001)
        print(fname, old.grade.compare(new.grade))


if __name__ == "__main__":
    study.run(no_cost=True)
    archetypes.run(no_cost=True)
    verify()
