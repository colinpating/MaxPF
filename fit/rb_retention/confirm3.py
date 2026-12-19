"""Third study. Use the unchanged peer, payout, bootstrap and decision code."""

import json

import numpy as np
import pandas as pd

from confirm2 import validate
from evaluate_retention import summary
from opportunity import UNIT, panel, predict
from study import HOME, LG, arr, book

LOCK = json.loads((HOME / "frozen3.json").read_text())
RULES = ["A", "B", "C", "gentle"]


def quotes(q):
    result = np.full((len(RULES), len(q), 5), np.nan)
    for pos, g in q.groupby("pos"):
        for j, k in enumerate(RULES):
            result[j, g.index] = predict(g, k, LOCK["theta"][pos][k])
    assert np.isfinite(result).all() and result.min() >= 0
    np.testing.assert_allclose(
        result[:, ~q.linked],
        np.broadcast_to(arr(q[~q.linked], "base"), result[:, ~q.linked].shape),
    )
    return result


def score(lg, prior, d, peers, group):
    d = d[
        d.lg.eq(lg) & d.pos.isin(["RB", "TE"] if group == "both" else [group])
    ].reset_index(drop=True)
    peers = peers[peers.lg.eq(lg)]
    pred = quotes(d)
    primary = d.year.eq(1) & d.entry.between(2016, 2023)
    tests = [
        ("primary", 2, primary),
        ("five", 5, d.entry.ge(2016) & d.t.le(2020)),
        ("recent", 1, d.t.between(2022, 2024)),
        ("forward", 1, d.entry.between(2023, 2024)),
        ("redraw", 2, primary),
    ]
    for name, n, use in tests:
        if (prior == "a" or group == "WR") and name not in ("primary", "five"):
            continue
        m = d[use].reset_index(drop=True)
        assert (m.t + n <= 2025).all()
        p = peers[peers.t.isin(m.t)]
        preds = pred[:, use]
        vals = book(m, p, n, preds, truth="other" if name == "redraw" else "cash")
        if name == "primary":
            validate(m, p, n, preds, vals)
        groups = {name: np.ones(len(m), bool)}
        if prior == "p" and name != "redraw":
            if name in ("primary", "five"):
                groups.update({f"{name}_tier{j}": m.tier.eq(j) for j in (1, 2, 4)})
            year = m.t + 1 if name == "recent" else m.entry
            groups.update(
                {f"year_{name}_{j}": year.eq(j) for j in sorted(year.unique())}
            )
        for label, mask in groups.items():
            if not mask.any():
                continue
            for r in summary(
                m[mask].reset_index(drop=True),
                lg,
                label,
                prior,
                n,
                *[v[mask] for v in vals],
                np.array(LOCK["bands"][lg][group][str(n)]),
                rules=RULES,
            ):
                yield {"group": group, **r}
        print(lg, group, prior, name, len(m), flush=True)


def run():
    out = []
    for prior in ["p", "a"]:
        d, p = panel("later", prior)
        for group in ["both", *UNIT] if prior == "p" else ["both"]:
            for lg in LG:
                out.extend(score(lg, prior, d, p, group))
            pd.DataFrame(out).to_csv(
                HOME / "checks3.csv", index=False, float_format="%.9g"
            )


if __name__ == "__main__":
    run()
