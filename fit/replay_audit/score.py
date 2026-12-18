import json
import sys

import numpy as np
import pandas as pd
from engine import PATH, POS, ROOT

sys.path.insert(0, str(ROOT / "level_check"))
from origin import estimators
from thresholds import SETS, league_levels

FIT = estimators()
SETS["own"] = league_levels()


def data(mode, lg, years):
    return pd.concat(
        [pd.read_csv(PATH / f"{mode}_{lg}{t}.csv") for t in years], ignore_index=True
    )


def par(a, levels):
    return (a.pts - a.g * a.pos.map(levels)).clip(lower=0).values


def rate(a, x):
    y = a.d_title.values * 100
    return x @ y / (x @ x)


def estimates(a, lg):
    d = FIT["fit_title"](a, False)
    result = {p: d[p] for p in POS}
    result["k"] = 100 * d["k_per_100"]
    for k, lv in SETS.items():
        x = par(a, lv["50" if lg == "1qb" else "125"])
        result[k] = 100 * rate(a, x)
        result[k + "error"] = np.mean((a.d_title * 100 - x * rate(a, x)) ** 2) ** 0.5
    for k, col in [("started", "d_started"), ("maxpf", "d_maxpf")]:
        if col not in a:
            continue
        fit = FIT["fit_points"](a, col, reg=k == "maxpf")
        result.update({k + p: fit[p] for p in POS})
    if "d_started" in a:
        result["started_rate"] = 100 * rate(a, a.d_started.to_numpy())
    return result


def price(a, train, lg):
    pred = {}
    for mode, b in train.items():
        levels = FIT["fit_title"](b, False)
        pred[mode] = levels["k_per_100"] * par(a, levels)
        for tag, s in SETS.items():
            lv = s["50" if lg == "1qb" else "125"]
            pred[mode + "_" + tag] = rate(b, par(b, lv)) * par(a, lv)
    return pred


def evaluate(lg, mode, a, pred):
    y = a.d_title.to_numpy() * 100
    for model, v in pred.items():
        err = v - y
        ref = pred[model.replace("fix", "base").replace("dedup", "base")] - y
        # Conditional on the single league-season. Reuse the players in each draw.
        sample = np.random.default_rng(17).integers(0, len(a), (3000, len(a)))
        change = np.sqrt(np.mean(err[sample] ** 2, 1)) - np.sqrt(
            np.mean(ref[sample] ** 2, 1)
        )
        yield {
            "lg": lg,
            "truth": mode,
            "model": model,
            "rmse": np.sqrt(np.mean(err**2)),
            "bias": err.mean(),
            "lo": np.quantile(change, 0.025),
            "hi": np.quantile(change, 0.975),
        }


def run(modes):
    fits = []
    scores = []
    for lg in ["sf", "1qb"]:
        years = [2025] if lg == "sf" else [2023, 2024, 2025]
        train = {}
        for m in modes:
            a = data(m, lg, range(2015, 2026))
            assert len(a) == 6318
            if m == "base":
                x = pd.read_csv(ROOT / f"ktc/replay_title_odds_{lg}.csv")
                x = x.drop(columns="name")
                pd.testing.assert_frame_equal(
                    x, a[x.columns], check_dtype=False, atol=1e-10, rtol=0
                )
                name = "superflex" if lg == "sf" else lg
                ref = json.loads((ROOT / f"leagues/{name}_levels.json").read_text())
                levels = estimates(a, lg)
                for measure in ("started", "maxpf"):
                    np.testing.assert_allclose(
                        [levels[measure + pos] for pos in POS],
                        [ref[measure][pos]["est"] for pos in POS],
                        atol=1e-7,
                        rtol=0,
                    )
            train[m] = a[a.season < 2025]
            fits.append(dict(lg=lg, mode=m, period="all", **estimates(a, lg)))
        check = data("base", lg, [2025])
        preds = price(check, train, lg)
        for m in [
            *modes,
            "exact",
            "mix",
            "league",
            "mixleague",
            "starters",
            "starters_mix",
        ]:
            if m != "dedup":
                periods = [(str(y), [y]) for y in years] + [("overlap", years)]
                for period, ys in periods:
                    a = data(m, lg, ys)
                    fits.append(dict(lg=lg, mode=m, period=period, **estimates(a, lg)))
                    if period == "2025" and m not in modes:
                        pd.testing.assert_frame_equal(
                            a[check.columns[:7]], check.iloc[:, :7]
                        )
                        scores.extend(evaluate(lg, m, a, preds))
        if lg == "sf":
            for m in ["base", "exact", "mix", "starters", "starters_mix"]:
                fits.append(
                    dict(
                        lg="premium",
                        mode=m,
                        period="2025",
                        **estimates(data(m, "premium", [2025]), lg),
                    )
                )
    pd.DataFrame(fits).to_csv(PATH / "fits.csv", index=False)
    pd.DataFrame(scores).to_csv(PATH / "errors.csv", index=False)


if __name__ == "__main__":
    run(sys.argv[1:] or ["base", "fix", "dedup"])
