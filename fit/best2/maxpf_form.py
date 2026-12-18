"""Quick transfer to the scoring leg of the games-weighted MaxPF Week 14 test."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from features import choices, om, signal
from gains import form
from report import paired

n = form.n


def attach(x, week, cfg):
    d = x.copy()
    g = d[["g1", "g2", "g3"]].to_numpy()
    p = d[["p1", "p2", "p3"]].to_numpy() * d.M.to_numpy()[:, None]
    slots = np.column_stack(
        [
            np.full(len(d), week),
            np.where(d.season - 2 <= 2020, 16, 17),
            np.where(d.season - 3 <= 2020, 16, 17),
        ]
    )
    lv = d.position.map(om.LV["50"]).to_numpy()[:, None]
    plus, level, valid = signal(cfg, g, p, lv, slots)
    d["dpeak"] = np.where(valid, plus / d.M, 0.0)
    d["swap"] = np.where(valid, level / d.M, np.nan)
    return d


def substitute(d):
    # Substitute only the raw PPG part. Leave prior exposure and TD-luck weights intact.
    a = d.copy()
    for i in range(1, 4):
        a[f"p{i}"] = a["swap"].fillna(a[f"p{i}"])
    return a


def forecast(train, test, year, cut, cfg):
    grid = (
        {f"peak{r}": ("peak", r) for r in (0.0, 1.0, 4.0, 16.0)}
        if cfg.mode == "add"
        else {}
    )
    z = form.predict(train, test, year, cut, grid, None)
    if cfg.mode == "replace":
        tr = substitute(train[train.season < year - 1])
        te = substitute(z)
        for pos in n.POS:
            theta = n.lev_fit(tr[tr.design & (tr.position == pos)], pos, td=True)
            m = te.position == pos
            z.loc[m, "peak"] = n.lev_pred(te[m], theta, pos, td=True)
    return z[z.roster & (z.gy > 0)].copy()


def run(rows, folder):
    label = json.loads((folder / "selected.json").read_text())[0]
    cfg = next(c for c in choices() if c.label == label)

    def read(week):
        return attach(
            n.prep(pd.read_parquet(rows / f"rows_w{week}.parquet")), week, cfg
        )

    test = read(14)
    predictions = []
    for week in (12, 15):
        cut = f"w{week}"
        train = read(week)

        def collect(years, train=train, cut=cut):
            return pd.concat([forecast(train, test, y, cut, cfg) for y in years])

        early = collect(range(2018, 2021))

        def choose(cols, early=early):
            return min(
                (
                    form.score(early.assign(pred=form.blend(early, k, w)), "pred")[0],
                    k,
                    w,
                )
                for k in cols
                for w in np.linspace(0, 1, 21)
            )

        options = [choose(["live"]), choose([k for k in early if k.startswith("peak")])]
        print(cut, options, flush=True)
        z = collect(range(2022, 2026))
        for col, (_, k, w) in zip(["old", "new"], options):
            z[col] = form.blend(z, k, w)
            z[col + "_fixed"] = form.blend(z, k, form.PARAMS[cut]["w_level"])
        predictions.append(z)
    a, b = predictions
    assert a[["player_id", "season", "gy", "y"]].equals(
        b[["player_id", "season", "gy", "y"]]
    )
    assert len(a) == 1037
    for ext in ("", "_fixed"):
        d = a.assign(
            weight=a.gy,
            t=a.season,
            v=a.y,
            live=(a["old" + ext] + 2 * b["old" + ext]) / 3,
            new=(a["new" + ext] + 2 * b["new" + ext]) / 3,
        )
        for key, g in [("all", d), *d.groupby("position"), *d.groupby("season")]:
            r = paired(g, "new", range(2022, 2026))
            print(ext, key, {k: round(float(v), 6) for k, v in r.items()})
            if key == "all":
                np.testing.assert_allclose(
                    r["old"], 3.216985 if ext else 3.225446, atol=0.000002
                )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
