"""Opportunity and snap diagnostics. No model selection here."""

import numpy as np
import pandas as pd

from era2 import second, solve, within
from opportunity import RAW, UNIT, panel
from study import HOME, SEED, B, W, arr


def snaps():
    registry = (
        pd.read_parquet(RAW / "players.parquet", columns=["pfr_id", "gsis_id"])
        .dropna()
        .drop_duplicates("pfr_id", keep=False)
        .set_index("pfr_id")
    )
    weeks = []
    for y in range(2012, 2024):
        a = pd.read_parquet(RAW / f"snap_counts_{y}.parquet")
        a = a[a.game_type.eq("REG") & a.week.le(14)].copy()
        if a.week.nunique() != 14:
            continue
        a["player_id"] = a.pfr_player_id.map(registry.gsis_id)
        weeks.append(a.assign(entry=y))
    return pd.concat(weeks).groupby(["player_id", "entry"]).offense_pct.sum() / 16


def contrasts(a, exposure):
    g = a[a[exposure] < 0.25].copy()
    g["high"] = g.tier.ne(4)
    g = g[g.groupby("entry").high.transform("nunique") == 2].reset_index(drop=True)
    y = arr(g, "cash")[:, :2] @ W[:2] * 37
    b = arr(g, "base")[:, :2] @ W[:2] * 37
    labels = np.column_stack([y, b - y])
    assert np.isfinite(labels).all()
    for controls in [False, True]:
        x = g[["high"]].to_numpy(float)
        if controls:
            c = g[["units", "g", "age"]].values
            x = np.column_stack([x, (c - c.mean(0)) / np.maximum(1e-8, c.std(0))])
        l = np.eye(x.shape[1])[:1]
        blocks = within(x, labels, g.entry.values)
        k = len(blocks)
        point = solve(blocks.sum(0), l)[0]
        rng = np.random.default_rng(SEED)
        count = rng.multinomial(k, np.ones(k) / k, B)
        cls = solve((count @ blocks.reshape(k, -1)).reshape(B, *blocks.shape[1:]), l)[
            :, 0
        ]
        player = second(x, labels, g, B, rng, l)[:, 0]
        for j, label in enumerate(["paid", "bias"]):
            lo, hi, plo, phi = np.r_[
                np.nanpercentile(cls[:, j], [2.5, 97.5]),
                np.nanpercentile(player[:, j], [2.5, 97.5]),
            ]
            yield {
                "exposure": exposure,
                "controlled": controls,
                "metric": label,
                "classes": k,
                "eligible": a[exposure].notna().sum(),
                "low": sum(a[exposure] < 0.25),
                "high_cap": g.high.sum(),
                "late": sum(~g.high),
                "gap": point[j],
                "lo": lo,
                "hi": hi,
                "plo": plo,
                "phi": phi,
            }


def run():
    rows = []
    sc = snaps()
    for stage, end in [("early", 2013), ("later", 2023)]:
        d, _ = panel(stage)
        d = d[d.year.eq(1) & d.entry.le(end)].copy()
        d["units"] = d.current / d.pos.map(UNIT)
        d = d.join(sc.rename("snaps"), on=["player_id", "entry"])
        for (lg, pos), a in d.groupby(["lg", "pos"]):
            for field in ["units", "snaps"] if stage == "later" else ["units"]:
                rows.extend(
                    {"stage": stage, "lg": lg, "pos": pos, **r}
                    for r in contrasts(a, field)
                )
    out = pd.DataFrame(rows)
    out.to_csv(HOME / "mechanism3.csv", index=False, float_format="%.8g")
    print(
        out.query("controlled & stage=='later' & metric=='paid'")
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run()
