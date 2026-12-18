"""Tune on completed early seasons. Lock both models before scoring later years."""

import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from build import POS, OUT
from live import om, ID


def align(pos, league, end, rolling=False):
    suffix = "_rolling" if rolling else ""
    l = pd.read_parquet(OUT / f"{league}{suffix}.parquet")
    l = l[(l.pos == pos) & (l.t <= end) & (l.t + l.h <= (2020 if end == 2019 else 2025))].copy()
    l = l.sort_values(ID).reset_index(drop=True)
    d = pd.read_parquet(OUT / f"components_{pos}_{end}.parquet")
    data = {}
    for name, g in d.groupby("model"):
        v = g.set_index(ID).reindex(pd.MultiIndex.from_frame(l[ID])).reset_index()
        assert v.pos.eq(pos).all()
        data[name] = v
    return l, data


def reception_points(l):
    return (l.rule.astype(float) / 100).where(l.pos.eq("TE"), 0.5)


def shape(l, d):
    rec = d.via_pass + d.rec * (reception_points(l) - 0.5)
    points = rec + d.via_run
    return points.to_numpy(), rec.to_numpy(), d.via_run.to_numpy()


def calibrate(l, d, folds=None):
    """Direct PAR expectation on prior walk-forward forecasts. Fit weighted residuals around a smooth prior."""
    p, rec, rush = shape(l, d)
    h = l.h.to_numpy()
    g = l.games.to_numpy()
    v = l.rate.to_numpy()
    o = l.truth.to_numpy() / np.maximum(g, 1)
    lv = l.lv.to_numpy()
    y = l.t.to_numpy()
    cap = np.log(301 / l.pick.clip(1, 300).values) / 4
    age = (l.age.values + h - 26) / 6
    years = []
    for t in range(2016, int(l.t.max()) + 1):
        tr = (y + h < t) & (g > 0)
        te = y == t
        wt = g[tr] * l.w.values[tr]
        wt = wt / wt.sum()
        years.append((tr, te, wt))
    if folds is not None:
        years = folds
    solo = {}
    added = {}
    for scale in (0.35, 0.85, 1.4, 2.4, 3.6):
        raw = scale * np.logaddexp(0, (p - lv) / scale)
        basic = [np.ones(len(p)), p / 8, raw / 3, (p - lv).clip(min=0) / 3]
        extra = [
            age,
            cap,
            np.exp(-l.exp.values / 2),
            (h - 1) / 3,
            rush / 5,
            rec / 6,
            age * raw / 3,
            raw * (h - 1) / 6,
            d.targets.to_numpy() / 5,
            d.carries.to_numpy() / 10,
        ]
        for typ in ("solo", "added"):
            for rich in [0, 1]:
                around = raw if typ == "solo" else v
                cols = basic + (extra if rich else [])
                if typ == "added":
                    cols = (
                        cols + [v / 3, (raw - v), v * age / 3] if rich else [np.ones(len(p)), v / 3, raw - v]
                    )
                x = np.column_stack(cols)
                grid = [0.0002, 0.002, 0.02, 0.2, 2.0, 20.0]
                names = [f"{typ}_{scale}_{rich}_{r}" for r in grid]
                values = np.full((len(v), len(grid)), np.nan)
                for tr, te, wt in years:
                    a = x[tr]
                    gram = (a.T * wt) @ a
                    rhs = a.T @ (wt * (o - around)[tr])
                    coef = np.array([np.linalg.solve(gram + r * np.eye(len(cols)), rhs) for r in grid])
                    values[te] = (around[te, None] + x[te] @ coef.T).clip(0)
                for j, n in enumerate(names):
                    if typ == "solo":
                        solo[n] = values[:, j]
                        for mix in (0.1, 0.25, 0.5, 0.75, 0.9):
                            added[f"mix_{mix}_{n}"] = (1 - mix) * v + mix * values[:, j]
                    else:
                        added[n] = values[:, j]
    return {**solo, **added}


def values(l, raw):
    f = l.slope.to_numpy()[:, None] * raw
    return f * (1 + l.disc.to_numpy()[:, None] * (1 - f / 2).clip(min=0))


def losses(l, rates):
    use = (l.t >= 2016).to_numpy()
    z = l[use]
    x = rates[use]
    g = z.games.values[:, None]
    raw = x * z.gamehat.values[:, None]
    h = z.h.values
    pergame = (x - z.truth.values[:, None] / np.maximum(g, 1)) ** 2 * g
    par = (raw - z.truth.values[:, None]) ** 2
    title = (values(z, raw) - z.title.values[:, None]) * 1.08 ** (1 - h[:, None])
    group = z.groupby(["player_id", "t"]).ngroup().values
    tot = np.zeros((group.max() + 1, x.shape[1]))
    np.add.at(tot, group, title)
    e = np.stack([pergame[h == 1].sum(0), par[h == 1].sum(0), (tot**2).sum(0)])
    return np.array([0.5, 0.25, 0.25]) @ (e / e[:, [0]])


def tune(rolling=False):
    suffix = "_dated" if rolling else ""
    choices = {}
    for pos in POS:
        trials = []
        for lg in om.RULE:
            l, data = align(pos, lg, 2019, rolling)
            assert (l.t + l.h).max() <= 2020
            for name, d in data.items():
                preds = calibrate(l, d)
                scores = losses(l, np.column_stack([l.rate.values, *preds.values()]))
                assert np.isfinite(scores).all()
                trials.extend((name, n, lg, s) for n, s in zip(preds, scores[1:]))
        table = pd.DataFrame(trials, columns=["model", "link", "league", "loss"])
        table.to_csv(OUT / f"tuning_{pos}{suffix}.csv", index=False)
        best = table.groupby(["model", "link"]).loss.mean().sort_values()
        choices[pos] = {}
        for arm in ["solo", "added"]:
            m, k = next((m, k) for m, k in best.index if k.startswith("solo") == (arm == "solo"))
            print(pos, arm, m, k, best[m, k], flush=True)
            choices[pos].setdefault(m, []).append(k)
    (OUT / f"selected{suffix}.json").write_text(json.dumps(choices, indent=2) + "\n")


def confirm(rolling=False, reselected=False):
    suffix = "_dated" if reselected else ""
    choices = json.loads((OUT / f"selected{suffix}.json").read_text())
    assert choices == json.loads((Path(__file__).with_name(f"selection{suffix}.json")).read_text())
    groups = []
    for pos in POS:
        for lg in om.RULE:
            l, data = align(pos, lg, 2024, rolling)
            for m, links in choices[pos].items():
                pred = calibrate(l, data[m])
                for k in links:
                    arm = "solo" if k.startswith("solo") else "added"
                    l[arm] = pred[k] * l.gamehat
                    if arm == "solo":
                        l["rebuilt"] = shape(l, data[m])[0]
            l["league"] = lg
            groups.append(l[l.t >= 2016])
    z = pd.concat(groups, ignore_index=True)
    assert np.isfinite(z[["solo", "added", "live", "gamehat", "truth", "title", "disc", "slope"]]).all().all()
    filename = "pred_rolling.parquet" if rolling else "pred.parquet"
    z.to_parquet(OUT / ("pred_dated.parquet" if reselected else filename))


if __name__ == "__main__":
    if "--confirm" in sys.argv:
        confirm()
        confirm(True)
        confirm(True, True)
    elif "--dated" in sys.argv:
        tune(True)
    else:
        tune()
