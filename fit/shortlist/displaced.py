"""Refit the displacement model. Reproduce both the early selector and corrected baseline."""

from pathlib import Path
import sys
import pandas as pd
import numpy as np
import json

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "par_floor"))
import pricing as p
import common as c


def soften(f, k):
    return f / (f + k) if k else np.ones(len(f))


def fit(lg, v, d, t, opts, soft, stop):
    a = p.annual(v[v.t.lt(stop) | v.t.eq(t)], lg, d)
    labels = d[d.season < stop]
    rates = p.measurement(labels, "cash")
    x, m = p.adjust(a, labels, t, rates, opts, True)
    return x, m * np.column_stack([soften(x.nfl.values, k) for k in soft])


def select():
    grid = [
        (o, k)
        for o in p.grid()
        if o[:2] == ("marginal", "all")
        for k in [0, 10, 30, 75]
    ]
    opts, soft = zip(*grid)
    scores = []
    for lg in p.LG:
        v = p.panel(lg, 2019)
        d = p.data(lg, 2020)
        for t in [2018, 2019]:
            a, m = fit(lg, v, d, t, opts, soft, t)
            keep = a.season.le(2020).values
            y = (
                d.set_index(p.KEY)
                .cash.reindex(pd.MultiIndex.from_arrays([a.player_id, a.season]))
                .fillna(0)
                .values
            )
            q = np.choose(a.h - 1, [a["base" + str(j)] for j in range(5)]) * 37
            err = (q - y)[keep, None]
            scores.append(((err + m[keep]) ** 2).mean(0) / (err**2).mean())
    s = np.mean(scores, 0)
    orig = min((i for i, k in enumerate(soft) if not k), key=s.__getitem__)
    assert (
        list(opts[orig])
        in json.loads((p.D / "direct-rules.json").read_text())["options"]
    )
    return [grid[np.argmin(s)], grid[orig]]


def main():
    rules = select()
    print(rules, flush=True)
    cols = ["old", "test", "original"]
    tabs = []
    for lg in p.LG:
        v = p.panel(lg, 2024, True)
        d = p.data(lg, 2025)
        z = v[v.t.ge(2021)].copy()
        opts, soft = zip(*rules)
        for t, g in z.groupby("t"):
            a, m = fit(lg, v, d, t, opts, soft, 2021 if t < 2026 else 2026)
            assert np.allclose(m[a.nfl.eq(0)], 0)
            change = (
                pd.DataFrame(m * p.W[a.h.values - 1, None], index=a.row)
                .groupby(level=0)
                .sum()
            )
            z.loc[g.index, cols[1:]] = (
                g.old.values[:, None] + change.reindex(g.index, fill_value=0).values
            )
        assert z[cols].min().min() > -1e-5
        now = z[z.t.eq(2026)].copy()
        now["delta"] = now.test - now.old
        now.iloc[now.delta.abs().argsort()[::-1]][
            ["name", "pos", "played", "avg", "dev", "old", "test", "delta"]
        ].head(20).to_csv(D / f"displaced-{lg}.csv", index=False, float_format="%.3f")
        x = z[z.t.le(2024)].reset_index(drop=True)
        x.loc[x.kind.eq("pick"), "pos"] = "PICK"
        for lab, y in [
            ("lifetime", x.truth),
            ("earned", x.paidcash * 37),
            ("redraw", (x.paidother + x.balance) * 37),
        ]:
            data = x.assign(truth=y)
            pairs = c.trades(data, cols)
            for group in ["all", *p.om.POS]:
                ix = data.kind.ne("pick") if group == "all" else data.pos.eq(group)
                a = c.check(data[ix], cols)
                b = (
                    c.gains(pairs[ix], cols[1:])
                    .rename(
                        columns={k: "gain_" + k for k in ["lo", "hi", "plo", "phi"]}
                    )
                    .drop(columns="n")
                )
                tabs.append(
                    a.merge(b, on="model").assign(lg=lg, group=group, target=lab)
                )
    r = pd.concat(tabs)
    orig = r.query(
        "group=='all' and target=='lifetime' and metric=='RMSE' and model=='original'"
    )
    ref = pd.read_csv(p.D / "decisions.csv").query(
        "group=='all' and label=='lifetime' and model=='fit_marginal'"
    )
    np.testing.assert_allclose(orig.gain, ref.gain, atol=1e-6)
    r.to_csv(D / "displaced.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
