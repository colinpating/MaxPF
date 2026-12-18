"""Repeat the independent marginal-value check on Colin's skill scoring and slots."""

import json

import pandas as pd
from panel import screen
from sim import Format, O
from validate import SHAPE, SLOPES, UNITS, report, validate


def run():
    rows = []
    groups = {}
    params = json.loads((O / "tune.json").read_text())
    for _, history, test, p in screen():
        if not test:
            continue
        f = groups.setdefault(history, len(groups))
        q = Format(p.lg, p.y)
        # Real starters, game schedule and ownership are not recomputed. Only
        # projected and synthetic lineups enter this sensitivity comparison.
        for attr in [
            "own",
            "fx",
            "counts",
            "div",
            "extra",
            "new",
            "real",
            "adds",
            "human",
        ]:
            setattr(q, attr, getattr(p, attr))
        q.prep()
        results, _, _ = validate(q, params)
        for mode, z in results.items():
            if mode == "managers":
                continue
            rows.append(
                dict(
                    family=f,
                    fmt=q.lg,
                    method=mode,
                    **dict(zip(SHAPE + UNITS + SLOPES, z, strict=True)),
                )
            )
    a = pd.DataFrame(rows)
    base = a[a.method == "projected"].assign(method="managers")
    b = report(pd.concat([a, base], ignore_index=True))
    b = b[b.metric.isin(UNITS + SLOPES)].drop(columns="managers")
    b.to_csv(O / "transfer.csv", index=False)
    print(b[b.metric.isin(SLOPES)].round(4).to_string(index=False))


if __name__ == "__main__":
    run()
