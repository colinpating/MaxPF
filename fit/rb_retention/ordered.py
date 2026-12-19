"""Ordered young-RB adjustment. Selection reads only 1999–2015 inputs."""

import itertools
import json

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from era2 import attach, future, weekly
from study import HOME, LG, E, W, aggregate, arr, book, load, scope, slot

BORROW = [0.0, 0.1, 0.25, 0.5, 1.0]
FORM = list(itertools.product(["tiers", "log"], ["constant", "fade", "volume"]))
LAM = [1, 10, 50, 200]
STRENGTH = [0.25, 0.5, 0.75, 1.0]
GRID = list(itertools.product(FORM, BORROW, LAM, STRENGTH))


def annual(d, full=None):
    i, h = np.where(d.year.values[:, None] + np.arange(1, 6) <= 5)
    if full is not None:
        use = d.t.values[i] + h + 1 <= 2015
        i, h = i[use], h[use]
    q = d.iloc[i].copy().reset_index(drop=True)
    q["h"] = h + 1
    q["i"] = i
    q["volume"] = q.rtouch / q.rgames.clip(lower=1)
    if full is not None:
        q["target"] = q.t + q.h
        q["par"] = future(q, full, q.h, "value")
        q["mass"] = 1 / q.groupby(["player_id", "target"]).target.transform("size")
        if "base0" in d:
            q["price"] = arr(d, "base")[i, h]
            q["paid"] = arr(d, "cash")[i, h]
            assert np.isfinite(q.paid).all()
    return q


def design(q, form):
    shape, path = form
    # Intercept and the same public controls for each vintage. Center each era
    # separately so the historical mix of slots cannot set today's reference.
    x = np.column_stack(
        [
            np.ones(len(q)),
            q.rshare,
            q.volume,
            q.ropp / q.rgames.clip(lower=1),
            q.rgames,
            q.rpar,
            q.rpar.clip(lower=0),
            q.rgames * q.rpar,
            q.age,
            q.year,
            q.h,
            q.h * q.rpar,
            q.h * q.rshare,
        ]
    )
    c = (
        np.column_stack([q.tier <= 2, q.tier == 1]).astype(float)
        if shape == "tiers"
        else slot(q.pick.to_numpy())[:, None]
    )
    f = {
        "constant": np.ones(len(q)),
        "fade": 1 / np.sqrt(q.h.values),
        "volume": np.minimum(2, np.sqrt((1 + q.volume.values) / 10)),
    }[path]
    assert np.isfinite(x).all() and np.isfinite(c).all()
    return x, c, f[:, None]


def moments(q, form):
    x, c, f = design(q, form)
    sw = np.sqrt(q.mass.values[:, None])
    proj = np.linalg.pinv(sw * x)
    ref = proj @ (sw * c)
    z = sw * f * (c - x @ ref)
    y = sw * q[["par"] + (["price"] if "price" in q else [])].values
    # Partial out controls after modulation. Only the capital increments are penalized.
    z -= sw * x @ (proj @ z)
    y -= sw * x @ (proj @ y)
    return z, y, ref, q.mass.sum()


def fit(q, older, form):
    modern, targets, ref, mass = moments(q, form)
    old, labels, _, old_mass = older
    rate = (q.mass * q.par) @ q.paid / ((q.mass * q.par) @ q.par)
    implied = np.linalg.lstsq(modern, targets[:, 1], rcond=None)[0]
    for weight in BORROW:
        z = np.vstack([modern, np.sqrt(weight) * old])
        y = np.r_[targets[:, 0], np.sqrt(weight) * labels[:, 0]] * rate - z @ implied
        # Unit weighted RMS after projecting out the controls.
        sd = np.maximum(np.sqrt((z * z).sum(0) / (mass + weight * old_mass)), 1e-9)
        for lam in LAM:
            beta = (
                nnls(
                    np.vstack([z / sd, np.eye(len(sd)) * np.sqrt(lam)]),
                    np.r_[y, np.zeros(len(sd))],
                )[0]
                / sd
            )
            yield {
                "form": form,
                "old": weight,
                "penalty": lam,
                "rate": rate,
                "implied": implied.tolist(),
                "ref": ref.tolist(),
                "beta": beta.tolist(),
            }


def apply_rule(d, model, week=14):
    q = annual(d)
    x, c, f = design(q, model["form"])
    delta = np.zeros((len(d), 5))
    delta[q.i, q.h - 1] = (f * (c - x @ model["ref"])) @ model["beta"]
    return bounded(d, delta * model["strength"], week)


def bounded(d, delta, week=14):
    base = arr(d, "base")
    bound = 0.5 * base + 0.25
    new = np.maximum(0, base + np.clip(delta, -bound, bound))
    return scope(base, new, d.pos, d.year.values, week)


def train(d, full, old):
    targets = annual(d, full)
    folds = sorted(d.entry.unique())
    result = np.empty((len(GRID), len(d), 5))
    locked = []
    for k, form in enumerate(FORM):
        for omit in [*folds, None]:
            q = targets if omit is None else targets[targets.entry != omit]
            if omit is not None:
                use = d.entry.eq(omit)
                test = d[use].reset_index(drop=True)
                a = annual(test)
                x, c, f = design(a, form)
            for j, model in enumerate(fit(q, old[form], form)):
                if omit is not None:
                    delta = np.zeros((len(test), 5))
                    delta[a.i, a.h - 1] = (f * (c - x @ model["ref"])) @ model["beta"]
                for strength in STRENGTH:
                    if omit is None:
                        locked.append(dict(**model, strength=strength))
                    else:
                        ix = (k * len(BORROW) * len(LAM) + j) * len(
                            STRENGTH
                        ) + STRENGTH.index(strength)
                        assert GRID[ix] == (
                            form,
                            model["old"],
                            model["penalty"],
                            strength,
                        )
                        result[ix, use] = bounded(test, delta * strength)
    assert np.isfinite(result).all() and (result >= 0).all()
    assert [(m["form"], m["old"], m["penalty"], m["strength"]) for m in locked] == GRID
    return result, locked


def oof(d, peers, pred):
    # The rookie checkpoint buys career years 2–3. Year 2 buys only year 3.
    n = np.minimum(3 - d.year, 2015 - d.t)
    gain = np.full((len(d), len(pred)), np.nan)
    err = np.zeros((len(d), 1 + len(pred)))
    for h in [1, 2]:
        use = n == h
        m = d[use].reset_index(drop=True)
        p = peers[peers.t.isin(m.t)]
        g, _, _, b, z, y = book(m, p, h, pred[:, use])
        gain[use] = g
        err[use] = np.column_stack([b, z]) - y[:, None]
    rookie = d.year.eq(1)
    first = rookie & d.tier.eq(1)

    def by(mask, a):
        return aggregate(d[mask], a[mask])

    mse = aggregate(d, err**2)
    bias = by(first, err)
    return {
        "gain": by(rookie, gain),
        "mse": mse[1:],
        "change": mse[1:] - mse[0],
        "first": bias[1:],
        "abs_delta": abs(bias[1:]) - abs(bias[0]),
    }


def widths(d, pred):
    obs = arr(d, "cash")
    quotes = np.concatenate([arr(d, "base")[None], pred])
    out = {}
    for n in (1, 2, 5):
        w = np.isfinite(obs[:, :n]) * W[:n]
        y = (np.nan_to_num(obs[:, :n]) * w).sum(1)
        p = (quotes[:, :, :n] * w).sum(2)
        out[str(n)] = np.quantile(abs(p - y) / np.sqrt(1 + p), 0.8, axis=1).tolist()
    return out


def gate(table, eras):
    a = eras[eras.contrast.eq("High-Late")]
    assert set(a.start) == {1999, 2008}
    overlap = all(g.lo.max() <= g.hi.min() for _, g in a.groupby("metric"))
    allow_full = overlap and a.gap.min() > 0
    allow_down = a[a.metric == "retention"].gap.min() > 0
    table["mse"] = table[["sf_mse", "1qb_mse"]].mean(axis=1)
    table["gain"] = table[["sf_gain", "1qb_gain"]].mean(axis=1)
    table["harm"] = table[["sf_abs_delta", "1qb_abs_delta"]].clip(lower=0).sum(axis=1)
    table["safe"] = (table.harm <= 1e-10) & (
        table[["sf_change", "1qb_change"]].mean(axis=1) <= 1e-10
    )

    def key(i):
        r = table.loc[i]
        return (0, -r.gain, r.mse, i) if r.safe else (1, r.harm, r.mse, i)

    best = [min(ix, key=key) for ix in table.groupby("old").groups.values()]
    modern = best[0]

    def eligible(i):
        if i == modern:
            return True
        return (allow_full if table.old[i] == 1 else allow_down) and table.mse[
            i
        ] <= table.mse[modern]

    table["weight_winner"] = table.index.isin(best)
    table["eligible"] = table.index.isin([i for i in best if eligible(i)])
    chosen = min(table.index[table.eligible], key=key)
    down = [i for i in best[1:-1] if eligible(i)] or best[1:-1]
    picks = {"modern": modern, "pooled": best[-1], "down": min(down, key=key)}
    return picks, next(label for label, i in picks.items() if i == chosen)


def run():
    w, full = weekly(2015)
    old = annual(pd.read_parquet(E / "history/old.parquet"), full)
    historic = {form: moments(old, form) for form in FORM}
    d, peers = load("early")
    scores = pd.DataFrame(
        [
            {"shape": form[0], "path": form[1], "old": b, "penalty": l, "strength": s}
            for form, b, l, s in GRID
        ]
    )
    models = {}
    results = {}
    for lg in LG:
        q = attach(d[d.lg.eq(lg)].reset_index(drop=True), w)
        p = peers[peers.lg.eq(lg)]
        pred, models[lg] = train(q, full, historic)
        results[lg] = (q, pred)
        for key, v in oof(q, p, pred).items():
            scores[f"{lg}_{key}"] = v
    picks, winner = gate(scores, pd.read_csv(HOME / "era2_train.csv"))
    # No selected variant has a nonzero fit. Freeze diagnostics from the
    # same grid before confirmation. Neither can qualify for adoption.
    scores["active"] = [
        all(sum(models[lg][i]["beta"]) > 0 for lg in LG) for i in scores.index
    ]
    active = scores[scores.active]
    if len(active):
        picks["min_harm"] = int(active.sort_values(["harm", "mse"]).index[0])
        picks["max_gain"] = int(
            active.sort_values(["gain", "mse"], ascending=[False, True]).index[0]
        )
    print(scores[scores.weight_winner].round(4).to_string())
    print(picks, winner)
    scores.to_csv(HOME / "grid2.csv", float_format="%.12g", index_label="id")
    lock = {"winner": winner, "choices": picks, "models": {}, "widths": {}}
    for lg in LG:
        lock["models"][lg] = {label: models[lg][i] for label, i in picks.items()}
        q, pred = results[lg]
        lock["widths"][lg] = widths(q, pred[list(picks.values())])
    (HOME / "winner2.json").write_text(
        json.dumps(lock, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run()
