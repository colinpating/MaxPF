"""Check whether weekly replacement and an economic season-level threshold agree."""

import os
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent


def run():
    for lg, directory, bar in [
        ("sf", "SFBASE", 15.30536445),
        ("1qb", "ONEBASE", 17.64428616),
    ]:
        data = pd.read_csv(Path(os.environ[directory]) / f"{lg}_base.csv")
        pay = pd.read_csv(HERE.parent / f"ktc/replay_payout_{lg}.csv")
        a = data.merge(
            pay, on=["pid", "season"], validate="1:1", suffixes=["", "_check"]
        )
        assert len(a) == len(pay) == 6318 and a.season.max() == 2025
        np.testing.assert_allclose(a.cash, a.cash_check, atol=0.00001)

        def estimate(d, separate=False):
            code = pd.Categorical(d.pos, categories=["QB", "RB", "WR", "TE"]).codes
            pts, g, cash = d.pts.values, d.g.values, d.cash.values

            def err(x):
                r = x[1] if separate else x[1:][code]
                return x[0] * np.maximum(pts - r * g, 0) - cash

            return least_squares(
                err, [3.0, bar] if separate else [3.0, 16.0, 9.0, 9.0, 8.0]
            ).x[:2]

        rate, lv = estimate(a)
        q = a[a.pos == "QB"].copy()
        omit = np.array([estimate(a[a.season != t])[1] for t in a.season.unique()])
        print(lg, rate, lv, omit.min(), omit.max(), "QB-only", estimate(q, True))
        assert abs(lv - bar) < 0.01
        q["rank"] = q.groupby("season").pts.rank(ascending=False)
        q["pred"] = rate * (q.pts - q.g * lv).clip(0)
        q["bias"] = q.pred - q.cash
        print(
            q.groupby(pd.cut(q["rank"], [0, 12, 24, 36, 200]), observed=True)[
                ["pred", "cash", "bias"]
            ].mean()
        )
        # Vary the price floor holding the payout rate fixed and use the whole panel for description only.
        for r in (10.95, bar - 1, bar):
            e = rate * (q.pts - q.g * r).clip(0) - q.cash
            print(r, np.sqrt((e**2).mean()), e[q["rank"].between(13, 24)].mean())


if __name__ == "__main__":
    run()
