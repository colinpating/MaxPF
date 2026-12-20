"""Non-selection diagnostics. Scratch input to aggregate reports only."""

import numpy as np
import pandas as pd

from archetype_panel import RUN, select
from lifetime import CLOSE, HERE, LABELS, OUT, actual, discount, prep, yearly
from panels import board, last_board


def delete(d):
    # Re-match over remaining eligible alternatives within each candidate price band.
    codes, ids = pd.factorize(pd.concat([d.a, d.b]))
    a, b = np.split(codes, 2)
    arr = np.arange(len(ids))
    g = d.groupby(["year", "a"]).ngroup().values
    y = np.repeat(d.year.values[0], g.max() + 1)
    y[g] = d.year.values
    deleted = np.zeros((len(ids), len(np.unique(y))))
    for i, t in enumerate(np.unique(y)):
        j = np.flatnonzero(d.year.values == t)
        sub = g[j]
        active = (a[j, None] != arr) & (b[j, None] != arr)
        den = np.zeros((g.max() + 1, len(ids)))
        num = den.copy()
        np.add.at(den, sub, active)
        np.add.at(num, sub, active * d.net.to_numpy()[j, None])
        deleted[:, i] = (num / np.maximum(den, 1)).sum(axis=0) / np.maximum(
            (den > 0).sum(axis=0), 1
        )
    return pd.Series(deleted.mean(axis=1), index=ids)


def audit(directory=HERE):
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    names = ids.drop_duplicates("gsis_id").set_index("gsis_id").name
    rows = []
    for lg in ["sf", "1qb"]:
        for h in LABELS:
            if h == "D" and lg == "1qb":
                continue
            d = prep(pd.read_parquet(OUT / f"{lg}-{h}-1.05.parquet"))
            y = yearly(d)
            mu = y.net.mean()
            influence = delete(d)
            # Trim the three strongest contributors to the observed direction at once.
            strongest = (influence * np.sign(mu)).nsmallest(3).index
            sub = d[~(d.a.isin(strongest) | d.b.isin(strongest))]
            trim = yearly(sub).net.mean()
            t = y.terminal.mean()
            rows.append(
                [
                    lg,
                    h,
                    mu - 0.25 * t,
                    mu + 0.25 * t,
                    influence.min(),
                    influence.max(),
                    trim,
                    sub.year.nunique(),
                    y.net.iloc[-2:].mean(),
                    y.real.iloc[-2:].mean(),
                ]
            )
            print(lg, h, round(mu), round(trim), names.reindex(strongest).to_list())
    pd.DataFrame(
        rows,
        columns=[
            "lg",
            "h",
            "lowerExit",
            "higherExit",
            "minDelete",
            "maxDelete",
            "trim3",
            "trimYears",
            "recent",
            "recentPaid",
        ],
    ).to_csv(directory / "lifetime_checks.csv", float_format="%.6g", index=False)


def mark_only(lg, budget):
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    d = pd.read_parquet(RUN / f"published-{lg}.parquet")
    op = select(d, 2025, 11)
    stamp = op.date.max()
    p = op[op.ok & ~op.pick & op.price.gt(0)].nlargest(180, "price").set_index("id")
    end = board(last_board(RUN, ids, lg), 2026, 8)[0].q
    slots = actual(lg, ids).query("year==2026").dropna(subset=["id"])
    slots["q"] = slots.id.map(end).fillna(0)
    m = slots.groupby("slot").q.mean()
    for rd in (1, 2):
        rows = []
        for slot in range(1, 13):
            name = (
                "2026 "
                + ["Early", "Mid", "Late"][(slot - 1) // 4]
                + (" 1st" if rd == 1 else " 2nd")
            )
            price = op.loc[op.name.eq(name), "price"].item()
            b = p[p.price.between(price / 1.05, price * 1.05)]
            if len(b) and slot + 12 * (rd - 1) in m:
                rows.append(
                    budget
                    * (
                        (
                            m[slot + 12 * (rd - 1)]
                            - end.reindex(b.index, fill_value=0.0).mean()
                        )
                        * discount(stamp, CLOSE)
                        - (price - b.price.mean()) / p.price.sum()
                    )
                )
        print(lg, "Nov 2025", rd, len(rows), len(slots), np.mean(rows))


if __name__ == "__main__":
    audit()
    for lg in ["sf", "1qb"]:
        v = pd.read_parquet(OUT / f"{lg}-values.parquet")
        mark_only(lg, v.xs((2021 if lg == "sf" else 2019, 8)).cost.sum())
