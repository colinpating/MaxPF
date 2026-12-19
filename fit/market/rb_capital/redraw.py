"""Simulation sensitivity. Keep the original outcomes and all price matches fixed."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

from market import choose, date_ranges, opportunities, quotes, summarize
from outcome import fits
from panel import LG, SEED, inputs, outcomes, payouts, production, save


def independent(lg):
    # The published calibration, 54000 and 87100 series use distinct draws.
    p = payouts(lg)
    table = pd.read_csv(
        Path(os.environ["FRESH"])
        / ("correct" if lg == "sf" else "clean")
        / f"{lg}_87100.csv"
    )
    np.testing.assert_allclose(
        table.cash,
        3700 * table["first"]
        + 1250 * table.second
        + 500 * table.third
        + 40 * table.high,
        atol=1.0e-7,
    )
    cash = table.set_index(["pid", "season"]).cash
    assert cash.index.is_unique and set(cash.index) == set(
        p[p.index.get_level_values("season") >= 2015].index
    )
    assert not np.allclose(p.loc[cash.index, "redraw"], cash)
    p.loc[cash.index, "redraw"] = cash
    return p


def run():
    d, _ = production()
    rng = np.random.default_rng(SEED)
    rows = []
    for lg in LG:
        a = outcomes(inputs(lg, d), independent(lg))
        a = a[a.pos == "RB"]
        for year in [1, 2]:
            for h in [2, 4]:
                u = a[
                    a.year.eq(year)
                    & a.entry.between(2016, 2022)
                    & a.games.ge(8)
                    & a["cash" + str(h)].notna()
                ]
                fit = next(fits(u, year, h, "main", rng))
                rows.append(
                    {
                        "lg": lg,
                        "sample": "adjusted",
                        "year": year,
                        "h": h,
                        "n": fit["n"],
                        "published": fit["usd"],
                        "fresh": fit["redraw"],
                        "fresh_lo": fit["redraw_lo"],
                        "fresh_hi": fit["redraw_hi"],
                    }
                )
        for market in ["DP", "KTC"]:
            opp = opportunities(a, quotes(market, lg))
            for pool, z in [("rookies", opp[opp.year_h.eq(1)]), ("expanded", opp)]:
                pairs = choose(z, "swap")
                for mode in ["discover", "confirm"]:
                    for split, h, y0, y1 in date_ranges(mode):
                        if split != mode:
                            continue
                        r = summarize(pairs[pairs.start.between(y0, y1)], h, rng)
                        rows.append(
                            {
                                "lg": lg,
                                "sample": market,
                                "pool": pool,
                                "split": split,
                                "h": h,
                                "n": r["anchors"],
                                "published": r.get("usd"),
                                "fresh": r.get("redraw"),
                            }
                        )
    save(rows, "independent")


if __name__ == "__main__":
    run()
