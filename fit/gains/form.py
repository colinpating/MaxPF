"""Matched MaxPF form check. Only the non-tree scoring leg gets the trend."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from sklearn.linear_model import LogisticRegression, LinearRegression
import lightgbm as lgb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redux import FIT, trends, HALVES
import fit_next as prod
import next_fair as n

PARAMS = json.loads((FIT.parent / "maxpf/next_params.json").read_text())["by_cut"]
GRID = {f"d{h}r{r}": (h, r) for h in HALVES for r in (0.0, 1.0, 4.0, 16.0)}


def premium(rows, d):
    # As in nextmodel.project, use league scoring for the form, the half-PPR tree ratio for the boost.
    te = d[d.position == "TE"].copy()
    te["pts"] += 0.75 * te.receptions.fillna(0)
    season = n.seasons(te)
    mean = n.pool_means(season)
    played = season.set_index(["player_id", "season"]).ppg
    z = rows[rows.position == "TE"].copy()
    trend = trends(te, 18, "pts").reindex(pd.MultiIndex.from_frame(z[["player_id", "t"]])).fillna(0)
    m = z.t.map({k[0]: v for k, v in mean.items()})
    for j in (1, 2, 3):
        z[f"p{j}"] = (
            played.reindex(pd.MultiIndex.from_arrays([z.player_id, z.season - j])).fillna(0).values / m
        )
        z[f"tdl{j}"] *= z.M / m
    for col in trend:
        z[col] = trend[col].values / m
    z["M"] = m
    return z


def read(root, raw):
    d = n.weekly(raw, 2012, 2025)

    def rows(cut, week):
        z = n.prep(pd.read_parquet(root / f"rows_{cut}.parquet"))
        diff = trends(d, week, "pts")
        z["t"] = z.season - 1
        z = z.join(diff, on=["player_id", "t"])
        for c in diff:
            z[c] = z[c].fillna(0.0) / z.M
        return z

    inputs = {k: rows(k, w) for k, w in [("w12", 12), ("w14", 14), ("w15", 15), ("full", 18)]}
    inputs["premium"] = premium(inputs["full"], d)
    return inputs


def corrected(fit, test, pos, init, half, ridge):
    """Refit all form parameters with an additive trend. Keep the existing age penalty."""
    ok, g = n.level_rows(fit)
    t = fit[ok]
    weight = np.sqrt(g[ok].values / g[ok].mean())
    y = (t.y / t.M).values

    def data(x):
        return (
            x[["g1", "g2", "g3"]].values,
            x[["p1", "p2", "p3"]].values,
            x[["tdl1", "tdl2", "tdl3"]].values,
            n.L.age_basis(x.age.fillna(27), pos),
            x[f"d{half}"].values,
        )

    def pred(th, inputs):
        games, p, td, ages, delta = inputs
        decay, prior = np.exp(th[:2])
        w = games * [1, decay, decay**2]
        level = ((w * (p - th[-2] * td)).sum(1) + prior * th[2]) / (w.sum(1) + prior)
        return level * np.exp(ages @ th[3:-2]) + th[-1] * delta

    x = data(t)
    assert np.allclose(pred(np.r_[init, 0], x), n.lev_pred(t, init, pos, True))

    def residual(th):
        return np.r_[weight * (pred(th, x) - y), n.L.RIDGE * th[4:-2], ridge * th[-1]]

    bounds = np.ones(len(init) - 4) * np.inf
    lo = np.r_[np.log(0.05), np.log(0.5), 0.1, -bounds, 0.0, -np.inf]
    hi = np.r_[np.log(1.5), np.log(40.0), 1.0, bounds, 1.0, np.inf]
    res = least_squares(residual, np.r_[init, 0], bounds=(lo, hi))
    assert res.success
    return np.maximum(0.01, pred(res.x, data(test)))


def availability(train, test, cut):
    # Replicate fit_next for both sides, using only the available earlier years.
    a = train[train.roster].copy()
    for x in (a, test):
        x["tier"] = np.digitize(x.lvl, prod.TIERS)
        x["band"] = pd.cut(x.age.fillna(27), prod.BANDS, labels=False)
    zero = (a.gy == 0).astype(float)
    for pos, t in a.groupby("position"):
        m = test.position == pos
        fill = t.aw.median()
        x = prod.dmat(t, fill)
        z = prod.dmat(test[m], fill).reindex(columns=x.columns, fill_value=0.0)
        lr = LogisticRegression(C=1.0, max_iter=4000).fit(x, zero.loc[t.index])
        played = t.gy > 0
        lm = LinearRegression().fit(x.loc[played], (t.gy / t.tg_y)[played])
        test.loc[m, "p0"] = lr.predict_proba(z)[:, 1]
        test.loc[m, "games"] = (1 - test.loc[m, "p0"]) * np.clip(lm.predict(z), 0.05, 1.0)
    settings = dict(verbose=-1, n_jobs=1, random_state=7, **n.SET)
    gg = lgb.LGBMRegressor(**settings).fit(a[n.FEATS], a.gy / a.tg_y)
    gz = lgb.LGBMClassifier(**{**settings, "objective": "binary"}).fit(a[n.FEATS], zero)
    w, v = PARAMS[cut]["w_games"], PARAMS[cut]["w_zero"]
    test["p0_mix"] = (1 - v) * test.p0 + v * gz.predict_proba(test[n.FEATS])[:, 1]
    test["g_mix2"] = ((1 - w) * test.games + w * np.clip(gg.predict(test[n.FEATS]), 0, 1)) * 17
    test["tg_y"] = 17  # Production share denominator, independent of future team.


def predict(rows, inputs, season, cut, grid, bonus):
    tr = rows[rows.season < season - 1].copy()
    te = inputs[inputs.season == season].copy()
    for pos in n.POS:
        t = tr[(tr.position == pos) & tr.design]
        plain = n.lev_fit(t, pos)
        for d in (tr, te):
            m = d.position == pos
            d.loc[m, "lvl"] = n.lev_pred(d[m], plain, pos)
        theta = n.lev_fit(t, pos, td=True)
        if pos == "TE":
            te_coefficients = plain, theta
        te.loc[m, "live"] = n.lev_pred(te[m], theta, pos, td=True)
        for name, (h, r) in grid.items():
            te.loc[m, name] = corrected(t, te[m], pos, theta, h, r)
    ok, w = n.level_rows(tr)
    model = lgb.LGBMRegressor(verbose=-1, n_jobs=1, random_state=7, **n.SET)
    model.fit(tr.loc[ok, n.FEATS], (tr.y / tr.M)[ok], sample_weight=w[ok])
    te["tree"] = te.lvl * np.clip(model.predict(te[n.FEATS]) / te.lvl, 0.2, 5.0)
    if cut == "full" and season >= 2022:
        availability(tr, te, cut)
        plain, theta = te_coefficients
        plus = bonus[bonus.season == season].copy()
        t = tr[(tr.position == "TE") & tr.design]
        ratio = te.loc[plus.index, "tree"] / te.loc[plus.index, "lvl"]
        plus["tree"] = ratio * n.lev_pred(plus, plain, "TE")
        plus["live"] = n.lev_pred(plus, theta, "TE", td=True)
        for name, (h, r) in grid.items():
            plus[name] = corrected(t, plus, "TE", theta, h, r)
        for c in ["tree", "live", "M", *grid]:
            te.loc[plus.index, c + "_tep"] = plus[c]
    return te


def blend(d, k, w):
    return ((1 - w) * d[k] + w * d.tree) * d.M


def score(d, col):
    e = d[col] - d.y
    return np.sqrt(np.average(e * e, weights=d.gy)), np.average(e, weights=d.gy)


def run(root, raw, out):
    rows = read(root, raw)
    results = {}
    for cut in ("w12", "w15", "full"):
        inputs = rows["w14" if cut != "full" else cut]

        def panel(years, grid):
            return pd.concat([predict(rows[cut], inputs, y, cut, grid, rows["premium"]) for y in years])

        dev = panel(range(2018, 2021), GRID)
        dev = dev[dev.roster & (dev.gy > 0)].copy()

        def select(keys):
            return min(
                (score(dev.assign(pred=blend(dev, k, w)), "pred")[0], k, w)
                for k in keys
                for w in np.linspace(0, 1, 21)
            )

        a, b = select(["live"]), select(GRID)
        print(cut, "development", a, b, flush=True)
        z = panel(range(2022, 2026), {b[1]: GRID[b[1]]})
        for key, (_, k, w) in zip(("mix_td", "trend"), (a, b)):
            z[key] = blend(z, k, w)
            z[key + "_fixed"] = blend(z, k, PARAMS[cut]["w_level"])
            if cut == "full":
                z[key + "_tep"] = ((1 - w) * z[k + "_tep"] + w * z.tree_tep) * z.M_tep
        if cut == "full":
            z.to_parquet(out / "league.parquet")
            # Sensitivity at the published full-season blend, which already saw these seasons.
            fixed = z.copy()
            w = PARAMS[cut]["w_level"]
            for key, (_, k, _) in zip(("mix_td", "trend"), (a, b)):
                fixed[key] = fixed[key + "_fixed"]
                fixed[key + "_tep"] = ((1 - w) * z[k + "_tep"] + w * z.tree_tep) * z.M_tep
            (out / "fixed").mkdir(exist_ok=True)
            fixed.to_parquet(out / "fixed/league.parquet")
        results[cut] = z[z.roster & (z.gy > 0)].copy()
    a, b = results["w12"], results["w15"]
    assert a[["player_id", "season", "gy"]].equals(b[["player_id", "season", "gy"]])
    cols = ["mix_td", "trend", "mix_td_fixed", "trend_fixed"]
    a[cols] = (a[cols] + 2 * b[cols]) / 3
    for label, d in [("w14", a), ("full", results["full"])]:
        print(label, len(d), cols)
        for group, g in [("all", d), *d.groupby("season"), *d.groupby(d.yrs <= 2)]:
            print(group, len(g), np.round([score(g, c) for c in cols], 6).ravel())
        s = (
            pd.DataFrame({c: (d[c] - d.y) ** 2 * d.gy for c in cols[:2]})
            .assign(g=d.gy)
            .groupby(d.season)
            .sum()
            .values
        )
        boot = s[np.random.default_rng(136).integers(4, size=(10000, 4))].sum(1)
        print(
            "season delta 95%",
            np.percentile(np.diff(np.sqrt(boot[:, :2] / boot[:, 2:]), axis=1), [2.5, 97.5]),
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
