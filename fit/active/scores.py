"""Forward tests on the calibrated clean target and an independent redraw."""

import sys
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "level_check")]
from forward import PAYOUT as O
from forward import K, W, om, values
from score_levels import NAMES, metric
from thresholds import SETS


def row(a, by, lg, tag):
    out = dict(test=tag, lg=lg, **metric(a, NAMES, by))
    for k in ["raw", "pay"]:
        alt = metric(a, [k, "clean"], by)
        for v in ["lo_clean", "hi_clean"]:
            out[v + "_" + k] = alt[v]
    return out


def scores(lg, b):
    d = pd.read_csv(O / f"{lg}_{b}.csv")
    d["v"] = d.payout * 100
    v = d.set_index(["pid", "season"]).v
    key = om.RULE[lg][0]
    for n, levels in SETS.items():
        par = (d.pts - d.g * d.pos.map(levels[key])).clip(lower=0)
        for t in range(2016, 2026):
            ix = d.season < t
            k = par[ix] @ d.v[ix] / (par[ix] @ par[ix])
            d.loc[d.season == t, n] = par[d.season == t] * k
    yield row(d[d.season >= 2016], "season", lg, "direct")
    z = pd.read_parquet(O / f"vet_{lg}.parquet")
    if b != "base":
        panel, _ = om.panel(14, pd.read_csv(K / "current/dynasty_title.csv"))
        a = panel[panel.t >= 2016][["player_id", "pos", "t", "h"]].copy()
        a["actual"] = values(v, a.player_id, a.t + a.h) * W[a.h - 1]
        j = z.merge(
            a.groupby(["t", "player_id", "pos"], as_index=False).actual.sum(),
            on=["t", "player_id", "pos"],
            validate="one_to_one",
        )
        assert len(j) == len(z)
        z = j.assign(v=j.actual)
    for lo, hi in [(2016, 2020), (2021, 2024)]:
        a = z[z.t.between(lo, hi)]
        for k, g in [("all", a), *a.groupby("pos"), *a.groupby("t")]:
            yield row(g, "t", lg, str(lo) + " " + str(k))


if __name__ == "__main__":
    for b in ["base", "8000"]:
        d = pd.DataFrame([r for lg in ["sf", "1qb"] for r in scores(lg, b)])
        d.to_csv(O / f"scores_{b}.csv", index=False)
        print(
            d[d.test.str.endswith("all")][
                ["lg", "test", *NAMES, "lo_clean", "hi_clean"]
            ]
            .round(5)
            .to_string(index=False)
        )
