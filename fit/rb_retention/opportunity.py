"""Precision updates with dated exposure. No later outcome inputs during selection."""

import itertools
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from ordered import oof, widths
from study import HOME, LG, E, W, arr, load

RAW = Path(os.environ["RAW"])
LIVE = json.loads((HOME.parent / "blend/frozen.json").read_text())["winner"][
    "coefficients"
]
PATH = json.loads((HOME.parent / "blend/dated.json").read_text())
UNIT = {"RB": 250, "TE": 100, "WR": 130}
FORMS = [("A", 0), ("B", 1), ("B", 2), ("C", 1), ("C", 2)]
PEN = [0, 0.0001, 0.001, 0.01, 0.1, 1]
FRAC = [0.25, 0.5, 0.75, 1]
GRID = list(itertools.product(FORMS, PEN, FRAC))


def exposures(last):
    blocks = []
    for y in range(1999, last + 1):
        a = pd.read_parquet(
            RAW / f"stats_player_week_{y}.parquet",
            columns=[
                "player_id",
                "season_type",
                "week",
                "carries",
                "targets",
                "position",
            ],
        )
        a = a[a.season_type.eq("REG") & a.week.le(16 + int(y >= 2021))]
        blocks.append(a.assign(t=y, opp=a.carries.fillna(0) + a.targets.fillna(0)))
    return pd.concat(blocks, ignore_index=True)


def attach(d, w):
    idx = pd.MultiIndex.from_frame(d[["player_id", "t"]])
    full = (
        w.groupby(["player_id", "t"])
        .opp.sum()
        .unstack(fill_value=0)
        .cumsum(axis=1)
        .shift(axis=1, fill_value=0)
    )
    now = w[w.week <= 14].groupby(["player_id", "t"]).opp.sum()
    current = now.reindex(idx, fill_value=0).to_numpy()
    return d.assign(
        opps=current + full.stack().reindex(idx, fill_value=0).to_numpy(),
        current=current,
    )


def panel(stage, prior="p"):
    if stage == "later":
        assert (HOME / "frozen3.json").exists()
    rb, peer = load(stage, prior)
    frames = [rb]
    for pos in ["TE", "WR"]:
        a = pd.read_parquet(E / f"{pos}-{stage}.parquet")
        nfl = arr(a, "n")
        diff = arr(a, prior) - nfl
        for j in range(5):
            a[f"base{j}"] = nfl[:, j] + a.weight * diff[:, j]
            a[f"diff{j}"] = diff[:, j]
        frames.append(a)
    d = attach(
        pd.concat(frames, ignore_index=True),
        exposures(2015 if stage == "early" else 2025),
    )
    assert not d.duplicated(["player_id", "lg", "t"]).any()
    assert np.isfinite(arr(d, "base")).all()
    assert (d.opp == d.current).all()
    return d, peer


def weight(pos, kind, theta, opps, games, exp, pick, week=14):
    a, b, c, d = theta
    u = np.asarray(games) / 16 if kind == "C" else np.asarray(opps) / UNIT[pos]
    x = np.log(np.clip(pick, 1, 300) / 100)
    e = np.asarray(exp) + min(week, 17) / 17
    r = u * np.exp(a + c * x) + np.maximum(14 / 17, e) * np.exp(b + d * x)
    f = np.interp(week, [0, *PATH["weeks"], 14], [0, *PATH["progress"][pos], 1])
    return 1 - np.where(np.asarray(exp) == 0, f, 1) * r / (1 + r)


def predict(q, kind, theta):
    pos = q.pos.iat[0]
    w = weight(
        pos, kind, theta, q.opps.values, q.career.values, q.exp.values, q.pick.values
    )
    assert np.all((w >= 0) & (w <= 1))
    return arr(q, "n") + arr(q, "diff") * np.where(q.linked, w, 0)[:, None]


def fit(d, form):
    kind, k = form
    pos = d.pos.iat[0]
    base = np.array([*LIVE[pos][:2], 0.0, 0.0])
    x = np.log(np.clip(d.pick.values, 1, 300) / 100)
    u = d.career.values / 16 if kind == "C" else d.opps.values / UNIT[pos]
    e = d.exp.values + 14 / 17
    w = W * (np.arange(5) < np.minimum(3 - d.year.values, 2015 - d.t.values)[:, None])
    y = ((np.nan_to_num(arr(d, "cash")) - arr(d, "n")) * w).sum(1)
    span = (arr(d, "diff") * w).sum(1)
    group = d.groupby(["entry", "lg"])
    mass = 1 / (
        d.groupby(["entry", "lg", "player_id"]).entry.transform("size")
        * group.player_id.transform("nunique")
    )
    sw = np.sqrt(mass.values / (mass.values @ (d.weight.values * span - y) ** 2))
    basis = np.eye(4)[:, : 2 + k]
    if k == 1:
        basis[3, 2] = 1
    start = base[: 2 + k]

    def objective(t, ridge):
        a, b, c, h = basis @ t
        gu = u * np.exp(a + c * x)
        te = e * np.exp(b + h * x)
        m = 1 / (1 + gu + te)
        err = (span * m - y) * sw
        jac = (
            -(sw * span * m * m)[:, None]
            * np.column_stack([gu, te, gu * x, te * x])
            @ basis
        )
        return np.r_[err, ridge * (basis @ t - base)], np.vstack([jac, ridge * basis])

    seeds = [
        start,
        np.r_[0.0, 0.0, [0.4] * k],
        np.r_[2.0, -2.0, [1.0] * k],
        np.r_[-4.0, 3.0, [0.1] * k],
    ]
    for lam in PEN:

        def opt(s, lam=lam):
            return least_squares(
                lambda t: objective(t, np.sqrt(lam))[0],
                s,
                jac=lambda t: objective(t, np.sqrt(lam))[1],
                bounds=([-7, -7] + [0] * k, [7, 7] + [2] * k),
                max_nfev=250,
            )

        best = min(map(opt, seeds), key=lambda a: a.cost)
        for frac in FRAC:
            yield base + frac * (basis @ best.x - base)


def train(d, peers):
    pred = np.full((len(GRID), len(d), 5), np.nan)
    final = []
    for entry in [*sorted(d.entry.unique()), None]:
        use = d.entry.eq(entry)
        tr = d[~use & d.linked]
        test = d[use]
        if entry is not None:
            n = arr(test, "n")
            diff = arr(test, "diff")
        for fi, form in enumerate(FORMS):
            for j, theta in enumerate(fit(tr, form)):
                if entry is None:
                    final.append(theta.tolist())
                else:
                    w = weight(
                        test.pos.iat[0],
                        form[0],
                        theta,
                        test.opps.values,
                        test.career.values,
                        test.exp.values,
                        test.pick.values,
                    )
                    pred[fi * len(PEN) * len(FRAC) + j, use] = (
                        n + np.where(test.linked, w, 0)[:, None] * diff
                    )
    assert np.isfinite(pred).all()
    scores = pd.DataFrame(
        [
            {"kind": f, "gradients": g, "penalty": l, "fraction": s}
            for (f, g), l, s in GRID
        ]
    )
    for lg in LG:
        z = d.lg.eq(lg)
        stats = oof(d[z].reset_index(drop=True), peers[peers.lg == lg], pred[:, z])
        for key in ("gain", "change", "mse"):
            scores[lg + "_" + key] = stats[key]
    for key in ("gain", "change", "mse"):
        scores[key] = scores[[lg + "_" + key for lg in LG]].mean(axis=1)
    scores["safe"] = scores.change <= 1e-10
    scores["pos"] = d.pos.iat[0]
    return scores, final, pred


def select(t):
    selected = {}
    for pos, x in t.groupby("pos"):
        selected[pos] = {}
        for kind, g in x.groupby("kind"):
            ok = g[g.safe]
            i = (
                ok.sort_values(["gain", "mse", "id"], ascending=[False, True, True])
                if len(ok)
                else g.sort_values(["mse", "id"])
            ).id.iloc[0]
            selected[pos][kind] = int(i)
    t["best"] = [i == selected[p][k] for p, k, i in zip(t.pos, t.kind, t.id)]
    a = (
        t[t.best & t.pos.ne("WR")]
        .groupby("kind")
        .agg(gain=("gain", "mean"), mse=("mse", "mean"), eligible=("safe", "all"))
    )
    ok = a[a.eligible]
    win = (
        ok.sort_values(["gain", "mse"], ascending=[False, True])
        if len(ok)
        else a.sort_values("mse")
    )
    print(a, flush=True)
    return selected, win.index[0], bool(len(ok))


def run():
    d, p = panel("early")
    out = {}
    params = {}
    scores = []
    for pos in UNIT:
        q = d[d.pos.eq(pos)].reset_index(drop=True)
        z, params[pos], out[pos] = train(q, p)
        scores.append(z.rename_axis("id").reset_index())
        print(pos, len(q), flush=True)
    t = pd.concat(scores, ignore_index=True)
    chosen, win, ok = select(t)
    lock = {"winner": win, "eligible": ok, "ids": chosen, "theta": {}, "bands": {}}
    # Post-training, pre-confirmation sensitivity. Keep A and apply the same
    # selection on TE's original grid with a first-target bound of 1/7.
    for pos, ids in chosen.items():
        ids["gentle"] = ids["A"]
        if pos == "TE":
            rows = t[(t.pos == "TE") & (t.kind == "A") & t.safe].copy()

            def step(i, pos=pos):
                return weight(pos, "A", params[pos][i], 0, 0, 0, 100) - weight(
                    pos, "A", params[pos][i], 1, 1, 0, 100
                )

            rows = rows[rows.id.map(step) <= 1 / 7]
            ids["gentle"] = int(
                rows.sort_values(
                    ["gain", "mse", "id"], ascending=[False, True, True]
                ).id.iloc[0]
            )
        lock["theta"][pos] = {k: params[pos][i] for k, i in ids.items()}
    for lg in LG:
        lock["bands"][lg] = {}
        for group in [*UNIT, "both"]:
            frames = []
            pred = []
            for pos in ["RB", "TE"] if group == "both" else [group]:
                q = d[d.pos.eq(pos)]
                m = q.lg.eq(lg)
                frames.append(q[m])
                pred.append(out[pos][list(chosen[pos].values())][:, m])
            lock["bands"][lg][group] = widths(
                pd.concat(frames), np.concatenate(pred, axis=1)
            )
    t.to_csv(HOME / "grid3.csv", index=False, float_format="%.10g")
    print(t[t.best][["pos", "kind", "id", "gain", "change", "safe"]], win, ok)
    (HOME / "frozen3.json").write_text(
        json.dumps(lock, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run()
