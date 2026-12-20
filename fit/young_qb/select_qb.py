"""Freeze early finalists. All comparisons give classes and both formats equal weight."""

import json
from itertools import product

import numpy as np
import pandas as pd

from pricing import FORMATS, HERE, JOBS, LEVEL, Panel, W, Y, book


def mass(d, keep, classes):
    q = d[keep]
    n = q.groupby("player_id").entry.transform("size")
    m = q.groupby("entry").player_id.transform("nunique")
    mat = np.zeros((len(d), len(classes)))
    mat[q.index, np.searchsorted(classes, q.entry)] = 1 / (m * n)
    return mat


def life(panel, truth="cash", mark=True, veterans=False):
    """Lifetime outcome in points. Quotes always use the original five discounted contributions."""
    p = panel.peers
    if veterans:
        p = p[p.kind.eq("vet")]

    def target(d):
        return d["paid" + truth].values + (d.balance.values if mark else 0)

    d = panel.d
    return target(d), target(p), p


class Grid:
    def __init__(self, lg):
        self.panel = panel = Panel("early", lg, JOBS)
        self.base = panel.base @ W
        self.truth, paid, p = life(panel)
        d = panel.d
        pb = book.arr(p, "base") @ W
        link = pd.MultiIndex.from_frame(d[book.KEY]).get_indexer(
            pd.MultiIndex.from_frame(p[book.KEY])
        )
        i, j = np.nonzero(
            (d.t.to_numpy()[:, None] == p.t.to_numpy())
            & (abs(self.base[:, None] - pb) <= np.maximum(1, 0.25 * self.base[:, None]))
            & (np.arange(len(d))[:, None] != link)
        )
        count = np.bincount(i, minlength=len(d))
        self.i = i
        self.dynamic = link[j] >= 0
        self.j = link[j][self.dynamic]
        self.pb = pb[j]
        self.call = np.sign(self.base[i] - self.pb)
        self.cash = 37 * (self.truth[i] - paid[j]) / 2
        c = np.arange(2009, 2015)
        self.weights = mass(d, d.entry >= 2009, c)
        self.trade = mass(d, (d.entry >= 2009) & (count > 0), c)[i] / count[i, None]
        np.testing.assert_allclose(self.trade.sum(0), 1)
        self.sq = ((37 * (self.base - self.truth)) ** 2) @ self.weights
        print(lg, "early pairs", len(i), "classes", self.sq.round(0), flush=True)

    def scores(self, rules):
        pred = np.array([self.panel.predict(*r)[0] for r in rules])
        z = pred @ W
        other = np.tile(self.pb, (len(z), 1))
        other[:, self.dynamic] = z[:, self.j]
        gain = ((np.sign(z[:, self.i] - other) - self.call) * self.cash) @ self.trade
        mse = ((37 * (z - self.truth)) ** 2) @ self.weights - self.sq
        delta = abs(z - self.base) @ self.weights
        return np.stack([gain, mse, delta], axis=2)


def candidates():
    return [
        (a, JOBS[0])
        for a in product(
            ["starts", "unit15", "unit35", "15", "35"],
            ["precision", "exp"],
            [0.5, 1, 2, 4, 8, 16, 32, 64],
            [0, 0.25, 0.5],
            [False, True],
            LEVEL,
        )
    ]


def order(s):
    g, m, d = s.T
    return np.lexsort((np.arange(len(s)), d, m, np.where(m <= 0, -g, 0), m > 0))


def evaluate(grids, family, rules):
    print("early scan", family, len(rules), flush=True)
    if family == "AB":
        rules = list(dict.fromkeys(rules))
    scores = np.stack(
        [
            np.concatenate(
                [grid.scores(rules[i : i + 64]) for i in range(0, len(rules), 64)]
            )
            for grid in grids
        ]
    )
    combined = scores.mean(0)
    full = combined.mean(1)
    ranking = order(full)
    best = ranking[0]
    data = pd.DataFrame(full, columns=["gain", "delta_mse", "move"])
    data["rule"] = [json.dumps(r) for r in rules]
    for lg, score in zip(FORMATS, scores, strict=True):
        data[lg] = score[:, :, 0].mean(1)
    data.to_csv(Y / f"{family}-grid.csv", index=False)
    results = []
    for omit in range(-1, 6):
        s = combined[:, np.arange(6) != omit].mean(1)
        win = order(s)[0]
        results.append(
            {
                "family": family,
                "without": 2009 + omit if omit >= 0 else "none",
                "choice": json.dumps(rules[win]),
                "gain": s[win, 0],
                "delta_mse": s[win, 1],
                "fixed": s[best, 0],
                "omitted_gain": combined[win, omit, 0] if omit >= 0 else None,
            }
        )
    print(family, data.iloc[best].to_dict(), flush=True)
    return rules[best], full[best], results, [rules[i] for i in ranking]


def main():
    grids = [Grid(lg) for lg in FORMATS]
    a = evaluate(grids, "A", candidates())
    b = evaluate(grids, "B", [(None, j) for j in JOBS[1:]])
    # Cross the best shape in each exposure x link x relief group with both
    # kinds of starter model at all regularizations, re-tuning both strengths.
    shapes = {}
    for r, _ in a[-1]:
        shapes.setdefault((r[0], r[1], r[4]), r[:-1])
    ab = evaluate(
        grids,
        "AB",
        [
            (r + (strength,), job)
            for r in shapes.values()
            for strength in LEVEL
            for job in JOBS[1:]
        ],
    )
    tested = {"A": a, "B": b, "AB": ab}
    choice = list(tested)[order(np.array([r[1] for r in tested.values()]))[0]]
    if tested[choice][1][0] < 0 or tested[choice][1][1] > 0:
        choice = "live"
    freeze = {
        "choice": choice,
        "rules": {k: t[0] for k, t in tested.items()},
        "early": {k: t[1].tolist() for k, t in tested.items()},
    }
    print(freeze)
    pd.DataFrame([x for t in tested.values() for x in t[2]]).to_csv(
        HERE / "early.csv", index=False, float_format="%.5f"
    )
    (HERE / "frozen.json").write_text(json.dumps(freeze, indent=2) + "\n")


if __name__ == "__main__":
    main()
