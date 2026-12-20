"""Independent checks of the historical price and prize columns used by confidence.py."""

import os
from pathlib import Path
import numpy as np
import pandas as pd

from archetype_panel import panel
from confidence import HERE, PV
from lifetime import discount
from trade_cache import T


def verify(lg):
    base = Path(os.environ["L"])
    panel_data, logs = panel(lg)
    dates = {(r["year"], r["month"]): pd.Timestamp(r["opening"]) for r in logs}
    money = pd.read_csv(HERE.parents[1] / f"ktc/replay_payout_{lg}.csv")
    assert money.season.max() == 2025
    paid = money.pivot(index="pid", columns="season", values="cash")
    costs = pd.read_parquet(
        base / f"{lg}-values.parquet", columns=["cost", "paid"]
    ).reset_index()
    start = panel_data.year.min()
    first = panel_data[
        (panel_data.month == 4) & (panel_data.year == start) & (panel_data.rnd == 0)
    ]
    v = pd.concat(
        pd.read_parquet(Path(os.environ["D"]) / "run" / f"model-{p}.parquet")
        for p in ["QB", "RB", "WR", "TE"]
    )
    joined = first.merge(
        v[(v.lg == lg) & (v.t == start - 1)],
        left_on="id",
        right_on="player_id",
        validate="1:1",
    )
    budget = 37 * joined.total.sum() / joined.q.sum()
    assert (
        abs(budget - {"sf": 46260.25308853012, "1qb": 41250.729460743874}[lg]) < 0.0001
    )
    frames = []
    for (y, m), p in panel_data[panel_data.year <= 2022].groupby(["year", "month"]):
        assert y - 1 <= dates[y, m].year <= y
        z = p.drop(columns="cost").merge(
            costs, on=["year", "month", "id"], validate="1:1"
        )
        assert len(z) == len(p)
        np.testing.assert_allclose(z.q * budget, z.cost)
        payments = paid.reindex(z.id).loc[:, y:2025].fillna(0)
        full = payments.to_numpy() @ np.array(
            [discount(dates[y, m], f"{yr}-12-31") for yr in payments]
        )
        if m == 11:
            late = pd.read_csv(base / f"nov-{lg}-{y-1}.csv").set_index("pid").cash
            full += z.id.map(late).where(z.rnd == 0, 0).fillna(0) * discount(
                dates[y, m], f"{y-1}-12-31"
            )
        valid = z.paid.notna()
        np.testing.assert_allclose(z.paid[valid], full[valid], atol=1e-6)
        frames.append(z)
    whole = pd.concat(frames).set_index(["year", "month", "id"])
    n = 0
    for path in base.glob(f"{lg}-*-1.05.parquet"):
        d = pd.read_parquet(
            path,
            columns=["year", "month", "a", "b", "paida", "paidb", "costa", "costb"],
            filters=[("year", "<=", 2022)],
        )
        for side in "ab":
            comp = whole.reindex(pd.MultiIndex.from_frame(d[["year", "month", side]]))
            for key in ["paid", "cost"]:
                np.testing.assert_allclose(d[key + side], comp[key], equal_nan=True)
        n += len(d)
    trades = pd.read_pickle(T / "ledger.pkl")
    legs = pd.read_pickle(T / "legs.pkl")
    offsets = np.r_[0, trades.identities.str.len().cumsum()]
    settled = pd.read_pickle(T / "settled-private.pkl")
    d = settled[(settled.lg == lg) & (settled.year <= 2022)]
    for t in d.itertuples():
        a = legs.iloc[offsets[t.Index] : offsets[t.Index + 1]]
        end = len(t.kind[0])
        for j, part in enumerate((a.iloc[:end], a.iloc[end:])):
            np.testing.assert_allclose(
                np.stack(part.model).sum(axis=0) @ (PV / 37), getattr(t, f"full{j}")
            )
            weights = [discount(t.date, f"{yr}-12-31") for yr in range(t.year, 2026)]
            np.testing.assert_allclose(
                np.stack(part.cash).sum(axis=0)[:, 0] @ weights,
                getattr(t, f"cash{j}"),
                atol=1e-6,
            )
    print(lg, "boards", len(whole), "pairs", n, "deals", len(d), "verified")


if __name__ == "__main__":
    for league in ("sf", "1qb"):
        verify(league)
