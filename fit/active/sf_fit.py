"""Select a correction on the 21 SF training histories alone."""

import json

import pandas as pd
from sf_gap import F, convert, evaluate, screen

grid = [
    "clean",
    "bare",
    "qb",
    "align0.25",
    "align0.5",
    "stock-1",
    "stock1",
    "bench-3",
    "bench3",
    "rho0",
    "rho0.2",
    "rho0.3",
    "rho0.4",
]
grid += [f"move:{r}:{x}" for r in [0.1, 0.2, 0.3] for x in [0.15, 0.4, 1.0]]


def fit():
    train = []
    valid = []
    for _, family, test, p in screen():
        if not p.sf:
            continue
        (valid if test else train).append((family, convert(p)))
    cols = ["rate", "qb", "sd", "gap", "share", "pf"]

    def measure(panel, choices, draws):
        out = []
        for j, (h, q) in enumerate(panel):
            for k in ["real", *choices]:
                a = (
                    evaluate(q, own=q.own)
                    if k == "real"
                    else evaluate(q, draws=draws, kind=k)
                )
                out.append(
                    dict(
                        method=k,
                        family=next(i for i, (f, _) in enumerate(panel) if f == h),
                        **a,
                    )
                )
            print("completed", j, flush=True)
        return (
            pd.DataFrame(out)
            .groupby(["family", "method"])
            .mean()
            .groupby("method")
            .mean()
        )

    a = measure(train, grid, 48)
    # Match relative errors on the dollar slope and five structural metrics.
    a["score"] = ((a[cols] / a.loc["real", cols] - 1) ** 2).sum(axis=1)
    a.to_csv(F / "train.csv")
    best = a.drop("real").score.idxmin()
    (F / "best.json").write_text(json.dumps(best))
    b = measure(valid, grid, 48)
    b.to_csv(F / "validation.csv")
    print(best, flush=True)


if __name__ == "__main__":
    fit()
