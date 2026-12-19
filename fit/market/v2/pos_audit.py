"""Decompose adjacent share moves exactly. Export aggregate rows only."""

import json

import numpy as np
import pandas as pd
from positional import HERE, SIZE, T, V, price_vector, read


def snapshots(lg, rule, board="ktc"):
    books = pd.read_parquet(T / f"books-{lg}.parquet")
    books = books[books.n.eq(SIZE[lg]) & books.board.eq(board)]
    for row in json.loads((T / f"months-{lg}.json").read_text()):
        month = row["month"]
        if month < "2023-12" or row[board] is None:
            continue
        d = books[books.month.eq(month)].set_index("id").copy()
        d[V], cov = price_vector(d, row, rule, lg)
        d["value"] = d[V].sum(axis=1)
        a = read(rule, f"week-{row['week']}")
        trace = a[a.t.eq(row["base"])].set_index("player_id").reindex(d.index)
        d["nfl"] = trace.straight.fillna(0) * 37
        d["low"] = (trace.discounted - trace.straight).fillna(0) * 37
        d["tail"] = (trace.career - trace.discounted).fillna(0) * 37
        d["entrants"] = d.value.where(
            trace.get("entrant", pd.Series(False, index=d.index)).eq(True), 0
        )
        d["blend"] = (d.value - d.nfl - d.low - d["tail"]).where(
            trace.straight.notna(), 0
        )
        np.testing.assert_allclose(
            d.loc[d.pos.ne("PICK"), ["nfl", "low", "tail", "entrants", "blend"]].sum(
                axis=1
            ),
            d.loc[d.pos.ne("PICK"), "value"],
            atol=1e-6,
        )
        yield month, row["first"], row["week"], cov, d


def decompose(a, b, p, roll):
    """Split a ratio difference via midpoint products, with no leftover interaction."""
    old, new = [d[d.pos.eq(p)] for d in (a, b)]
    common = old.index.intersection(new.index)
    revision = new.loc[common, "value"].sum() - old.loc[common, "value"].sum()
    change = new.value.sum() - old.value.sum()
    # Align common contribution years, bringing the previous curve forward by one year.
    price = (
        revision
        if not roll
        else (
            new.loc[common, V[:-1]].sum().sum()
            - 1.08 * old.loc[common, V[1:]].sum().sum()
        )
    )
    s, t = a.value.sum(), b.value.sum()
    x, y = old.value.sum() / s, new.value.sum() / t
    picks = b.value[b.pos.eq("PICK")].sum() - a.value[a.pos.eq("PICK")].sum()
    w = (x + y) / 2
    parts = (
        np.array(
            [
                (1 - w) * price,
                (1 - w) * (revision - price),
                (1 - w) * (change - revision),
                -w * (t - s - change - picks),
                -w * picks,
            ]
        )
        * 200
        / (s + t)
    )
    np.testing.assert_allclose(parts.sum(), 100 * (y - x), atol=1e-8)
    return dict(
        zip(
            ["revision_pp", "roll_pp", "membership_pp", "other_players_pp", "picks_pp"],
            parts,
        )
    )


def audit():
    for lg, r in [("sf", 100), ("sf", 125), ("1qb", 50)]:
        old = first = None
        for m, f, w, c, d in snapshots(lg, r):
            if old is not None:
                for pos in ["WR", "TE"]:
                    z = d[d.pos.eq(pos)]
                    yield dict(
                        month=m,
                        league=lg,
                        rule=r,
                        first=f,
                        week=w,
                        coverage=c,
                        pos=pos,
                        n=len(z),
                        total=d.value.sum(),
                        dollars=z.value.sum(),
                        share=100 * z.value.sum() / d.value.sum(),
                        **decompose(old, d, pos, first != f),
                        **z[["nfl", "low", "tail", "blend", "entrants"]]
                        .sum()
                        .to_dict(),
                    )
            old, first = d, f


if __name__ == "__main__":
    pd.DataFrame(audit()).round(4).to_csv(HERE / "position_audit.csv", index=False)
