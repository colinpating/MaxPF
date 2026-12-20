"""Compare the frozen update and the single precaution specified in SECOND_PLAN."""

import pandas as pd
import numpy as np
import json
import second as s
from second_check import evaluate
from direction import forecast


def main():
    rows = []
    hist = s.history("later")
    for lg in s.FORMATS:
        v = s.baseline("later", lg)
        a, z, _ = forecast(
            v,
            hist,
            "A",
            "later",
            lg,
            [json.loads((s.HERE / "directional.json").read_text())["A"]["rule"]],
        )
        d, prices, _ = s.make(
            v, hist, "TE", "later", lg, [json.loads(s.LOCK.read_text())["TE"]["rule"]]
        )
        base = s.book.arr(d, "base")
        _, units, _ = s.usage_units(d, hist[1], "TE")
        w = 1 / (
            1 + 128 * units * (d.pick.fillna(300).clip(1, 300).values / 100) ** (-0.25)
        )
        cap = np.where((w > d.weight.values)[:, None], base, prices[0])
        pair = np.stack([prices[0], cap])
        rows.extend(evaluate(v, d, pair, "TE", lg, ["selected", "capped"]))
        for tag, check in [("zero", units == 0), ("rare", units <= 30 / 700)]:
            mask = d.entry.between(2016, 2022) & d.linked.astype(bool) & check
            y = s.target(d, "cash")[mask] * 37
            count = np.ones(len(y))
            vals = np.zeros((len(y), 2))
            rows.extend(
                s.book.summary(
                    d[mask].reset_index(drop=True),
                    lg,
                    "tier",
                    "TE",
                    tag,
                    vals,
                    count,
                    vals,
                    base[mask] @ s.W * 37,
                    (pair[:, mask] @ s.W * 37).T,
                    y,
                    np.zeros(3),
                    rules=["selected", "capped"],
                )
            )
        # Both sides of each lifetime decision.
        x = pd.concat([a, d], ignore_index=True)
        q = np.concatenate([z, cap[None]], axis=1)
        for data in [x, v]:
            data["total0"] = s.target(data, "cash")
            for j in range(1, 5):
                data["total" + str(j)] = 0.0
        r = s.book.book4(x, v, q, 5, truth="total", validate=True)
        for g in ["QB", "TE", "both"]:
            m = x.entry.between(2016, 2022) & (x.pos.eq(g) | (g == "both"))
            args = [value[m] for value in s.book.combine(r)]
            rows.extend(
                s.book.summary(
                    x[m].reset_index(drop=True),
                    lg,
                    "year_only",
                    g,
                    "joint",
                    *args,
                    np.zeros(2),
                    rules=["capped"]
                )
            )
    d = pd.DataFrame(rows)
    d = d[
        ~d.metric.str.startswith(("cover", "width"))
        & ~(d.h.isin(["rare", "zero"]) & d.metric.eq("decision"))
    ]
    d.to_csv(s.HERE / "te_zero.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
