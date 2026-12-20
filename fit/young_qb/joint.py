"""Recheck each affected cohort with both sides repriced by both provisional rules."""

import json
import pandas as pd
import numpy as np

from direction import forecast
from second import (
    LOCK,
    HERE,
    FORMATS,
    book,
    history,
    baseline,
    make,
    target,
    usage_units,
    RAW,
    W,
)


def main():
    hist = history("later")
    results = []
    for lg in FORMATS:
        v = baseline("later", lg)
        lock = json.loads(LOCK.read_text())
        a, z, _ = forecast(
            v,
            hist,
            "A",
            "later",
            lg,
            [json.loads((HERE / "directional.json").read_text())["A"]["rule"]],
        )
        te, t, _ = make(v, hist, "TE", "later", lg, [lock["TE"]["rule"]])
        _, units, _ = usage_units(te, hist[1], "TE")
        w = 1 / (
            1 + 128 * units * (te.pick.fillna(300).clip(1, 300).values / 100) ** (-0.25)
        )
        base = book.arr(te, "base")
        t[0] = np.where((w > te.weight.values)[:, None], base, t[0])
        new = te.entry.ge(2023)
        meta = (
            pd.read_parquet(RAW / "players.parquet")
            .drop_duplicates("gsis_id")
            .set_index("gsis_id")
        )
        y = 37 * target(te, "cash")
        print(lg, "Largest raw squared-error increases in partial classes")
        delta = (t[0] @ W * 37 - y) ** 2 - (base @ W * 37 - y) ** 2
        print(
            te.assign(
                name=te.player_id.map(meta.display_name),
                delta=delta,
                before=base @ W * 37,
                after=t[0] @ W * 37,
                paid=te.paidcash * 37,
                remaining=te.balance * 37,
            )[new]
            .nlargest(5, "delta")[["name", "t", "before", "after", "paid", "remaining"]]
            .round(1)
            .to_string(index=False)
        )
        d = pd.concat([a, te], ignore_index=True)
        prices = np.concatenate([z, t], axis=1)
        for mode in ["cash", "other", "five"]:
            take = d.t.le(2020) if mode == "five" else d.t.ge(2016)
            x = d[take].reset_index(drop=True)
            p = v[v.t <= x.t.max()].copy()
            if mode != "five":
                for data in [x, p]:
                    data["total0"] = target(data, mode)
                    for j in range(1, 5):
                        data["total" + str(j)] = 0.0
            r = book.book4(
                x,
                p,
                prices[:, take],
                5,
                truth="cash" if mode == "five" else "total",
                validate=True,
            )
            for group in ["QB", "TE", "both"]:
                primary = x.entry.between(2016, 2022)
                for label, keep in (
                    [
                        ("primary", primary),
                        ("vet", primary),
                        ("newest", x.entry.ge(2023)),
                    ]
                    if mode == "cash"
                    else [(mode, primary)]
                ):
                    mask = keep if group == "both" else (keep & x.pos.eq(group))
                    vals = book.combine(r, ["vet"] if label == "vet" else None)
                    args = [q[mask] for q in vals]
                    results.extend(
                        book.summary(
                            x[mask].reset_index(drop=True),
                            lg,
                            "year_only",
                            group,
                            label,
                            *args,
                            np.zeros(2),
                            rules=["joint"]
                        )
                    )
    pd.DataFrame(results).to_csv(HERE / "joint.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
