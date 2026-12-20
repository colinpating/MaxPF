"""Recheck each affected cohort with both sides repriced by both provisional rules."""

import json
import pandas as pd
import numpy as np

from direction import forecast
from second import LOCK, HERE, FORMATS, book, history, baseline, make, target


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
