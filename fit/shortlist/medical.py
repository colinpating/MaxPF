"""Evaluate the absence adjustment in the same broad decision book as sf_qb."""

import os, sys, itertools
from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "sf_qb"))
import trial as T


def doses(d, base, specs):
    prior = np.clip(d.prev.values / 13, 0, 1)
    recent = np.clip(d.g.values / 8, 0, 1)
    lost = np.minimum(d.lost.values, np.maximum(0, 14 - d.g.values))
    out = []
    for mode, age, k, step in specs:
        if mode == "long":
            credit = T.credit(d, base, [(mode, age, k, step)])[0]
        else:
            cred = prior * lost / (k + lost + d.g.values)
            if mode == "role":
                cred *= recent
            if age:
                cred *= np.clip((29 - d.age.values) / 5, 0, 1)
            credit = step * cred * (base + 37)
        out.append(np.where(d.pos.eq("RB"), credit, 0))
    return np.array(out)


def calc(v, specs):
    d = v[T.mask(v, "return")].copy().reset_index(drop=True)
    x = T.book.arr(d, "base")
    base = x @ T.W
    plus = doses(d, base * 37, specs)
    assert (plus >= 0).all() and (plus <= base[None, :] * 18.5 + 75).all()
    share = np.divide(x, base[:, None], out=np.zeros_like(x), where=base[:, None] > 0)
    share[base == 0, 0] = 1
    quotes = x[None, :, :] + plus[:, :, None] * share / 37
    return d, quotes


def panel(stage, l):
    v = pd.read_pickle(Path(os.environ["BOOK"]) / f"{l}-{stage}.pkl")
    assert v.t.max() == (2014 if stage == "early" else 2024)
    return T.features(v, 14)


def select():
    specs = list(
        itertools.product(
            ["smooth", "role"], [0, 1], [2, 4, 8], [0.03125, 0.0625, 0.125, 0.25, 0.5]
        )
    )
    errors = []
    cash = []
    for l in T.LG:
        v = panel("early", l)
        d, z = calc(v, specs)
        gain, n, _, base, q, y = T.book.combine(T.decisions(d, v, z))
        i = d.pos.eq("RB").values
        assert (n[i] > 0).all()
        mean = (
            lambda a: pd.DataFrame(a[i]).groupby(d.t.values[i]).mean().mean().to_numpy()
        )
        errors.append(mean((q - y[:, None]) ** 2) / mean((base - y) ** 2))
        cash.append(mean(gain))
    order = np.lexsort(([o[-1] for o in specs], -np.mean(cash, 0), np.mean(errors, 0)))
    return specs[order[0]]


def weights(d):
    # Match young_qb.second_check.veteran_weights, including repeated checkpoints.
    rng = np.random.default_rng(T.book.SEED)
    people, ix = np.unique(d.player_id, return_inverse=True)
    yrs, it = np.unique(d.t, return_inverse=True)

    def mult(n):
        return rng.multinomial(n, np.ones(n) / n, T.book.B)

    a = mult(len(yrs))[:, it] / np.bincount(it)[it] / len(yrs)
    b = mult(len(people))[:, ix].astype(float)
    for _, g in d.groupby("t"):
        b[:, g.index] /= np.maximum(1, b[:, g.index].sum(1, keepdims=True))
    return a, b / b.sum(1, keepdims=True)


def score(d, results, model, ix):
    gain, n, flip, b, z, y = results
    g = d.loc[ix].reset_index(drop=True)
    assert (n[ix] > 0).all()
    gain = gain[ix, model]
    q = z[ix, model]
    b, y = b[ix], y[ix]
    x = np.column_stack(
        [gain, b, q, y, b * b, q * q, b * y, q * y, (b - y) ** 2, (q - y) ** 2]
    )

    def stats(m):
        money, old, new, obs, bb, qq, by, qy, e, f = m.T
        return np.column_stack(
            [
                money,
                np.sqrt(e),
                np.sqrt(f),
                old - obs,
                new - obs,
                (by - old * obs) / (bb - old**2),
                (qy - new * obs) / (qq - new**2),
                np.sqrt(f) - np.sqrt(e),
            ]
        )

    pt = stats(pd.DataFrame(x).groupby(g.t).mean().mean().to_numpy()[None, :])[0]
    out = dict(
        zip("gain old_rmse rmse old_bias bias old_slope slope d_rmse".split(), pt)
    )
    for prefix, w in zip(["base", "player"], weights(g)):
        s = stats(w @ x)
        for k, j in [("gain", 0), ("rmse", 7)]:
            out[prefix + "_" + k + "_lo"], out[prefix + "_" + k + "_hi"] = np.quantile(
                s[:, j], [0.025, 0.975]
            )
    return dict(
        n=len(g),
        players=g.player_id.nunique(),
        pairs=n[ix].sum(),
        flips=flip[ix, model].sum(),
        **out,
    )


def main():
    spec = select()
    print("development", spec, flush=True)
    specs = [spec, ("long", 1, 4, 0.0625)]
    log = []
    for l in T.LG:
        v = panel("later", l)
        d, z = calc(v, specs)
        for arm in ["lifetime", "earned", "redraw"]:
            h = d.copy()
            p = v.copy()
            if arm == "earned":
                h["balance"] = p["balance"] = 0
            res = T.book.combine(
                T.decisions(
                    h, p, z, target="other" if arm == "redraw" else "cash", check=True
                )
            )
            for i in range(2):
                for scope, ix in [("RB", d.pos.eq("RB")), ("all", d.pos.notna())]:
                    log.append(
                        dict(
                            lg=l,
                            test=arm,
                            scope=scope,
                            rule=str(specs[i]),
                            **score(d, res, i, ix.to_numpy()),
                        )
                    )
        suf = "_1qb" if l == "1qb" else ""
        a = pd.read_csv(D.parent / f"ktc/current/dynasty_title{suf}.csv").rename(
            columns={"g_prev": "prev"}
        )
        a = T.features(a.assign(t=2026, kind="now"), 14)
        a = a[T.mask(a, "return") & a.pos.eq("RB")].copy()
        a["old"] = a[[f"t{i}" for i in range(2027, 2032)]].values @ T.W * 37
        a["new"] = a.old + doses(a, a.old.to_numpy(), specs)[0]
        a[["name", "age", "lost", "g", "prev", "old", "new"]].to_csv(
            D / f"medical-{l}.csv", index=False, float_format="%.3f"
        )
    pd.DataFrame(log).to_csv(D / "medical.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
