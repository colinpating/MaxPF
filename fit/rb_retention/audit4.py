"""Check the unchanged annual endpoints, continuity and small sample support."""

import numpy as np
import pandas as pd

from confirm4 import HOME, LG, RULES, SPECS, prepare, weekly, weights
from continuous import apply, arr, change, fitted, training
from era2 import RAW
from study import W


def seasonal(lg, d):
    """Same entry classes on each side. Keep the two late subgroups distinct."""
    a = d[d.year.eq(1) & d.entry.between(2016, 2023)].reset_index(drop=True)
    a["bias"] = 37 * ((arr(a, "base") - arr(a, "cash"))[:, :2] @ W[:2])
    strong = (a.games1 >= 8) & (a["prod"] > 0)
    late = a.tier.eq(4)
    for name, other in [
        ("other_late", late & ~strong),
        ("r13", ~late),
        ("strong_r13", ~late & strong),
    ]:
        i = late & strong
        classes = np.intersect1d(a.entry[i], a.entry[other])
        x = a[a.entry.isin(classes) & (i | other)].copy()
        x["group"] = i[x.index].astype(int)
        x = x.reset_index(drop=True)
        # Stratify the secondary bootstrap by reported group and round jointly.
        x["tier"] = x.tier + 10 * x.group
        size = x.groupby("entry").entry.transform("size")
        cells = x.groupby(["entry", "group"]).entry.transform("size")
        col = x.bias * (2 * x.group - 1) * size / cells
        tc, tp = [q @ col.to_numpy() for q in weights(x)]
        contrast = x.assign(contrast=col).groupby("entry").contrast.mean()
        np.testing.assert_allclose([tc[0], tp[0]], contrast.mean())
        omit = (contrast.sum() - contrast) / (len(contrast) - 1)
        yield {
            "lg": lg,
            "vs": name,
            "classes": len(contrast),
            "high_production_late": x.group.sum(),
            "other": len(x) - x.group.sum(),
            "delta": tc[0],
            "class_lo": np.quantile(tc[1:], 0.025),
            "class_hi": np.quantile(tc[1:], 0.975),
            "player_lo": np.quantile(tp[1:], 0.025),
            "player_hi": np.quantile(tp[1:], 0.975),
            "omit_min": omit.min(),
            "omit_max": omit.max(),
        }


def continuity(lg, train, d):
    f = (
        HOME.parent
        / "ktc/current"
        / ("dynasty_title.csv" if lg == "sf" else "dynasty_title_1qb.csv")
    )
    a = pd.read_csv(f)
    a = (
        a[a.pos.eq("RB") & a.exp.isin([0, 1]) & a.method.eq("one")]
        .copy()
        .reset_index(drop=True)
    )
    a["t"] = 2026
    a["year"] = a.exp + 1
    a["entry"] = a.t - a.exp
    for j in range(5):
        a[f"base{j}"] = a[f"t{2027 + j}"]
    d = pd.concat([d[d.entry.between(2016, 2023)], a], ignore_index=True)
    panels = []
    for t in sorted(d.entry.unique()):
        s = pd.read_parquet(
            RAW / f"stats_player_week_{int(t)}.parquet",
            columns=[
                "player_id",
                "position",
                "season_type",
                "week",
                "fantasy_points_ppr",
                "receptions",
            ],
        )
        s = s[s.season_type.eq("REG") & s.week.le(14) & s.position.eq("RB")].copy()
        s["par"] = (s.fantasy_points_ppr.fillna(0) - 0.5 * s.receptions.fillna(0)).clip(
            lower=0
        ) - train.level.iat[0]
        panels.append(s.assign(entry=t))
    path = (
        pd.concat(panels)
        .groupby(["player_id", "entry", "week"])
        .par.sum()
        .unstack(fill_value=0)
        .reindex(columns=range(1, 15), fill_value=0)
        .cumsum(axis=1)
    )
    # Refit each path using the same strictly dated algorithm. The current
    # cohort is checked only for continuity, never for outcomes.
    for t, g in d.groupby("t"):
        tr = training(train, t, lg)
        base = arr(g, "base")
        prod = path.reindex(
            pd.MultiIndex.from_frame(g[["player_id", "entry"]]), fill_value=0
        ).values
        prod = np.column_stack([np.zeros(len(prod)), prod])
        prod[g.year.eq(2)] = prod[g.year.eq(2), -1, None]
        if t < 2026:
            np.testing.assert_allclose(prod[:, -1], g["prod"], atol=1e-6)
        for name, spec in zip(RULES, SPECS):
            model = fitted(tr, spec)
            for par in [-100, 0, 25, 100, 200]:
                pick = np.linspace(1, 300, 29901)
                delta = change(pick, np.full(len(pick), par), model)
                assert (np.diff(delta, axis=0) <= 1.0e-12).all()
            actual = []
            fixed = []
            final = g.assign(prod=prod[:, -1])
            for week in range(15):
                actual.append(
                    (apply(g.assign(prod=prod[:, week]), model, week) - base) @ W
                )
                fixed.append((apply(final, model, week) - base) @ W)
            np.testing.assert_allclose(np.array(fixed)[0, g.year.eq(1)], 0, atol=1e-10)
            np.testing.assert_allclose(
                np.array(fixed)[:, g.year.eq(2)],
                np.tile(fixed[-1][g.year.eq(2)], (15, 1)),
                atol=1e-10,
            )
            for week, amt in [(1, 1 / 7), (4, 4 / 7), (8, 1), (14, 1)]:
                np.testing.assert_allclose(
                    fixed[week][g.year.eq(1)], fixed[-1][g.year.eq(1)] * amt, atol=1e-10
                )
            yield {
                "lg": lg,
                "rule": name,
                "base": t,
                "players": len(g),
                "max_fixed": np.abs(np.diff(fixed, axis=0)).max(),
                "max_through_week": np.abs(np.diff(actual, axis=0)).max(),
                "max_change": np.abs(fixed[-1]).max(),
            }


def run():
    w, _ = weekly(2025)
    rows = []
    gap = []
    for lg in LG:
        train, d, _ = prepare("later", lg, w)
        gap.extend(seasonal(lg, d))
        rows.extend(continuity(lg, train, d))
    pd.DataFrame(gap).to_csv(HOME / "contrast4.csv", index=False, float_format="%.9g")
    pd.DataFrame(rows).to_csv(
        HOME / "continuity4.csv", index=False, float_format="%.9g"
    )


if __name__ == "__main__":
    run()
