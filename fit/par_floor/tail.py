"""Adjacent study. Input rows stay private. Run select before confirm."""

import itertools
import sys
from functools import lru_cache

from common import LG, B, D, check, gains, np, os, pd, trades

sys.path[:0] = [str(D.parent / "longrun"), str(D.parent / "ktc")]
from pathlib import Path

from career_model import AGES, bounded, future_par
from transition import Kernel, observations

A = Path(os.environ["ADJ"])
GRID = {
    f"w{w}c{c}": (w / 100, c / 100)
    for w, c in itertools.product([50, 75, 100], [3, 5, 10, 0])
}
LIVE = "w75c5"


def read(l, k):
    return pd.read_parquet(A / f"{l}-{k}.parquet")


@lru_cache(None)
def pairs(l):
    meta = (
        pd.read_parquet(os.environ["META"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    return observations(pd.read_parquet(A / "season.parquet"), meta, l)


@lru_cache(None)
def model(l, y, p):
    k = Kernel(pairs(l), p, l, y - 2, 0.4)
    return k, future_par(k.transitions(0.0, False))


def raw(l, d):
    a = np.zeros((len(d), len(AGES)))
    for (y, p), g in d.groupby(["start", "pos"]):
        k, r = model(l, y, p)
        v = (
            np.einsum("ij,ajh->iah", k.initial(g, "direct"), r)
            * g.k.values[:, None, None]
        )
        v *= 1 + g.beta.values[:, None, None] * np.maximum(0, 1 - v / 2)
        a[g.index] = v @ (1.08 ** -np.arange(5, 10))
    return a


def factors(base, q, age, e):
    # Same quote normalization as production. Only weight and maximum age slope change.
    target = (base[:, None] + q) / (1 + e[:, None])
    for name, (w, c) in GRID.items():
        value = base[:, None] + w * (target - base[:, None])
        rate = np.divide(
            value, base[:, None], out=np.ones_like(value), where=base[:, None] > 0
        )
        yield name, bounded(rate, age, c or 0.999999) * base


def inputs(l, early):
    train = read(l, "train")
    ref = []
    for kind in ["ev", "er"]:
        d = read(l, kind)
        d["chain"] = raw(l, d)[np.arange(len(d)), d.age.astype(int) - 16]
        ref.append(d[["start", "live", "chain"]])
    ref = pd.concat(ref)
    for kind in ["ev", "er"] if early else ["vv", "rr"]:
        d = read(l, kind if early else "primary-checked-" + kind)
        if early and kind == "ev":
            d = d[d.start >= 2010]
        d = d.reset_index(drop=True)
        q = raw(l, d)
        for y, g in d.groupby("start"):
            h = train[train.start < y] if early else train
            r = ref[ref.start < y] if early else ref
            v = h.groupby("player_id")[["y5", "y10"]].sum()
            mass = v.sum().values - v.reindex(g.player_id).fillna(0).values
            e = mass[:, 1] / mass[:, 0] - 1
            d.loc[g.index, "e"] = e
            q[g.index] *= (e * r.live.sum() / r.chain.sum())[:, None]
        for name, x in factors(d.live.values, q, d.age.values, d.e.values):
            d[name] = x
        if not early:
            np.testing.assert_allclose(d[LIVE], d.guard, atol=1e-7)
        d["kind"] = "vet" if kind.endswith("v") else "rook"
        yield d[
            [
                "player_id",
                "pos",
                "age",
                "kind",
                "start",
                "e",
                "live",
                "y5",
                "y10",
                *GRID,
            ]
        ]


def metrics(d):
    d = d.copy()
    for key in GRID:
        d[key + "_tail"] = d[key] * (1 + d.e) - d.live
    for p, age in (
        [("all", "all")]
        + [(p, "all") for p in sorted(d.pos.unique())]
        + [("all", a) for a in ["<25", "25-29", "30+"]]
        + [(p, a) for p in sorted(d.pos.unique()) for a in ["<25", "25-29", "30+"]]
    ):
        g = d if p == "all" else d[d.pos == p]
        if age != "all":
            g = g[
                (
                    (g.age < 25)
                    if age == "<25"
                    else (
                        (g.age >= 30)
                        if age == "30+"
                        else ((g.age >= 25) & (g.age < 30))
                    )
                )
            ]
        if g.empty:
            continue
        y = g.y10 - g.y5
        for key in GRID:
            err = (g[key + "_tail"] - y) * 37
            yield dict(
                pos=p,
                age=age,
                model=key,
                n=len(g),
                tail=np.sqrt((err**2).mean()),
                bias=err.mean(),
                earned=y.mean() * 37,
                full=np.sqrt(((g[key] - g.y10) ** 2).mean()) * 37,
                absolute=np.sqrt(((g[key] * (1 + g.e) - g.y10) ** 2).mean()) * 37,
            )


def run(early):
    tables = []
    tests = []
    money = []
    for l in LG:
        pool = []
        for g in inputs(l, early):
            kind = g.kind.iat[0]
            tables.append(pd.DataFrame(metrics(g)).assign(lg=l, group=kind))
            pool.append(g)
        if early:
            continue
        d = pd.concat(pool, ignore_index=True)
        d.to_pickle(B / f"{l}tail.pkl")
        cols = [LIVE] + [k for k in GRID if k != LIVE]
        d["truth"] = 37 * d.y10
        d[cols] *= 37
        z = trades(d, cols)
        for label, g in [("all", d), *d.groupby("kind")]:
            money.append(gains(z.loc[g.index], cols[1:]).assign(group=label, lg=l))
            for target in ["full", "tail", "absolute"]:
                h = g.copy()
                if target != "full":
                    h[cols] = h[cols].multiply(1 + h.e, axis=0)
                if target == "tail":
                    h[cols] = h[cols].subtract(h.live * 37, axis=0)
                    h.truth -= h.y5 * 37
                tests.append(check(h, cols).assign(group=label, lg=l, target=target))
    a = pd.concat(tables)
    if early:
        v = a[(a.pos == "all") & (a.age == "all")].pivot(
            index="model", columns=["lg", "group"], values=["tail", "full", "absolute"]
        )
        u = (v / v.loc[LIVE]) ** 2
        grid = pd.DataFrame(
            {key: u[key].mean(axis=1) for key in ["tail", "full", "absolute"]}
        )
        print(grid)
        grid.to_csv(D / "tail-selection.csv")
        print("selected", grid[grid.full <= 1]["tail"].idxmin())
    else:
        for name, tab in [
            ("tail-cells", a),
            ("tail-checks", pd.concat(tests)),
            ("tail-trades", pd.concat(money)),
        ]:
            tab.to_csv(D / (name + ".csv"), index=False, float_format="%.6f")


if __name__ == "__main__":
    run({"select": True, "confirm": False}[sys.argv[1]])
