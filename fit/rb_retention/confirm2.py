"""Apply the frozen rules. No fitting on the later panel."""

import json

import numpy as np
import pandas as pd

from era2 import attach, eras, weekly
from evaluate_retention import summary
from ordered import apply_rule
from study import HOME, LG, W, arr, book, load

LOCK = json.loads((HOME / "winner2.json").read_text())
RULES = list(LOCK["choices"])


def validate(m, p, n, quotes, vals):
    # Reconstruct the primary from selected-side payouts, without sign algebra.
    m = m.assign(i=np.arange(len(m)))
    peer = p.assign(j=np.arange(len(p)))
    left = m[["i", "t"]].assign(
        b=arr(m, "base")[:, :n] @ W[:n], x=arr(m, "cash")[:, :n] @ W[:n]
    )
    right = peer[["j", "t"]].assign(
        v=arr(p, "base")[:, :n] @ W[:n], y=arr(p, "cash")[:, :n] @ W[:n]
    )
    a = left.merge(right, on="t")
    a = a[(a.b - a.v).abs() <= np.maximum(1.0, 0.25 * a.b)]

    def paid(price):
        return np.where(price > a.v, a.x, np.where(price < a.v, a.y, (a.x + a.y) / 2))

    np.testing.assert_array_equal(
        a.groupby("i").size().reindex(m.index, fill_value=0), vals[1]
    )
    for j, q in enumerate(quotes):
        chosen = paid((q[:, :n] @ W[:n])[a.i])
        delta = pd.Series(37 * (chosen - paid(a.b)), index=a.i).groupby(level=0).mean()
        np.testing.assert_allclose(delta, vals[0][delta.index, j], atol=1e-7)


def score(lg, w, prior, d, peers):
    d = attach(d[d.lg == lg].reset_index(drop=True), w)
    peers = peers[peers.lg == lg]
    models = LOCK["models"][lg]
    base = arr(d, "base")
    preds = np.stack([apply_rule(d, models[k]) for k in RULES])
    assert np.isfinite(preds).all() and (preds >= 0).all()
    np.testing.assert_array_equal(preds[:3], np.broadcast_to(base, preds[:3].shape))
    assert (
        preds[:, d.year.values[:, None] + np.arange(1, 6) > 5]
        == base[d.year.values[:, None] + np.arange(1, 6) > 5]
    ).all()
    primary = d.year.eq(1) & d.entry.between(2016, 2023)
    five = d.entry.ge(2016) & d.t.le(2020)
    cases = [
        ("primary", 2, primary),
        ("five", 5, five),
        ("recent", 1, d.t.between(2022, 2024)),
        ("forward", 1, d.entry.between(2023, 2024)),
        ("redraw", 2, primary),
    ]
    for test, n, use in cases:
        if prior == "a" and test not in ["primary", "five"]:
            continue
        m = d[use].reset_index(drop=True)
        assert (m.t + n <= 2025).all()
        if test == "primary":
            assert set(m.entry) == set(range(2016, 2024))
        p = peers[peers.t.isin(m.t)]
        quotes = preds[:, use]
        vals = book(m, p, n, quotes, truth="other" if test == "redraw" else "cash")
        if test == "primary":
            validate(m, p, n, quotes, vals)
        groups = {test: np.ones(len(m), bool)}
        if prior == "p" and test != "redraw":
            if test in ("primary", "five"):
                groups.update({f"{test}_tier{j}": m.tier.eq(j) for j in (1, 2, 4)})
                groups[test + "_eight"] = m.g.ge(8)
            year = m.t + 1 if test == "recent" else m.entry
            groups.update(
                {f"year_{test}_{j}": year.eq(j) for j in sorted(year.unique())}
            )
        for name, mask in groups.items():
            yield from summary(
                m[mask].reset_index(drop=True),
                lg,
                name,
                prior,
                n,
                *[v[mask] for v in vals],
                np.array(LOCK["widths"][lg][str(n)]),
                rules=RULES,
            )
        print(lg, prior, test, len(m), flush=True)


def run():
    w, full = weekly(2025)
    eras(w, full, False)
    out = []
    for prior in ("p", "a"):
        d, peers = load("later", prior)
        for lg in LG:
            out.extend(score(lg, w, prior, d, peers))
    a = pd.DataFrame(out)
    a.to_csv(HOME / "checks2.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    run()
