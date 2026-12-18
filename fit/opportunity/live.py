"""Extract both factors of live PAR and verify their product against production."""

import sys
import os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit

FIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT))
from ktc import one_method as om
from build import OUT, POS

K = FIT / "ktc"
ID = ["player_id", "t", "h"]


def live_rate(a, v, r, pos):
    x, z = om.design(a, r, pos), om.design(v, r, pos)
    lv = om.LV[r][pos]
    g, w = a.games.values, a.w.values
    s = a["total" + r].values / np.maximum(1, g)
    hit, margin = (s > lv) * 1.0, np.maximum(0, s - lv)
    cap = max(24.0, margin.max() + 1)
    play = expit(z @ om.fit(x, 1.0 * (g > 0), w, 4))
    games = 1 + 16 * expit(z @ om.fit(x, (g - 1) / 16, w * (g > 0), 3))
    prob = expit(z @ om.fit(x, hit, w * g / 12, 3))
    size = cap * expit(z @ om.fit(x, margin / cap, w * g / 12 * hit, 1))
    return play * games, prob * size


def discount(d, k):
    # one_method.discounts on cached out-of-time predictions
    w = 1 / d.groupby(["player_id", d.t + d.h, "pos"]).h.transform("size")
    f = d.live * k
    fade = (1 - f / 2).clip(lower=0)
    z = (
        d.assign(miss=w * fade * (d.title - f), mass=w * fade**2 * f)
        .groupby(["pos", "player_id"])[["miss", "mass"]]
        .sum()
    )
    out = {}
    for pos, g in z.groupby(level=0):
        den = g.mass.sum()
        if den == 0:
            out[pos] = 0.0
            continue
        raw = g.miss.sum() / den
        var = ((g.miss - raw * g.mass) ** 2).sum() / den**2
        out[pos] = (
            np.clip(raw * (1 - 4 * var / raw**2) * den / (den + 10), -1, 1) if raw**2 > 4 * var else 0.0
        )
    return out


def dated_weights(b, whole, folder):
    """Sensitivity without the all-years MaxPF decay. Refit at each base with enough history."""
    import next_fair as nf

    weights = np.full(len(b), 0.5)
    for cut, coef in [("w12", 1 / 3), ("w15", 2 / 3)]:
        x = nf.prep(pd.read_parquet(folder / f"rows_{cut}.parquet"))
        for t in range(2018, 2026):
            for pos in om.POS:
                prior = x[(x.season < t) & x.design & (x.position == pos)]
                d = np.exp(nf.lev_fit(prior, pos)[0])
                weights[(b.t == t) & (b.pos == pos)] += coef * (d - 0.5)
    weekly = om.weekly()
    cut = om.seasons(weekly[weekly.week <= 14])

    def look(df, j):
        return df.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - j])).fillna(
            {"g": 0, "rec": 0, **dict.fromkeys(om.LV, 0)}
        )

    a, c, d = look(cut, 0), look(whole, 1), look(whole, 2)
    b["n"] = a.g.values + weights * c.g.values + weights**2 * d.g.values
    for k in ["rec", *om.LV]:
        b[k] = (a[k].values + weights * c[k].values + weights**2 * d[k].values) / b.n.clip(lower=0.01)


def prepare(rolling=False):
    b, whole = om.panel(14, pd.read_csv(K / "current/dynasty_title.csv"))
    if rolling:
        dated_weights(b, whole, Path(os.environ["ROWS"]))
    b = b[b.t <= 2024].copy()
    b["w"] = 1 / b.groupby(["player_id", b.t + b.h, "pos"]).h.transform("size")
    if not rolling:
        b.to_parquet(OUT / "panel.parquet")
    for lg, rules in om.RULE.items():
        title = pd.read_csv(K / f"replay_title_odds_{lg}.csv").set_index(["pid", "season"]).d_title * 100
        rows = []
        for t in range(2014, 2025):
            a = b[b.t + b.h < t]
            v = b[b.t == t].copy()
            v["rule"] = v.h.map(lambda h: rules[h - 1])
            v["gamehat"] = v["rate"] = v["truth"] = v["lv"] = 0.0
            for (r, pos), group in v.groupby(["rule", "pos"]):
                lv = om.LV[r][pos]
                g, rate = live_rate(a[a.pos == pos], group, r, pos)
                v.loc[group.index, "gamehat"] = g
                v.loc[group.index, "rate"] = rate
                v.loc[group.index, "lv"] = lv
                v.loc[group.index, "truth"] = (group["total" + r] - group.games * lv).clip(lower=0)
            v["live"] = v.gamehat * v.rate
            check = om.project(b, lg, t)
            np.testing.assert_allclose(
                v.live, check.values[check.index.get_indexer(v.player_id), v.h - 1], atol=1.0e-7
            )
            v["title"] = title.reindex(pd.MultiIndex.from_arrays([v.player_id, v.t + v.h])).fillna(0).values
            k = om.rate(whole[whole.index.get_level_values("season") < t], lg) if t > 2015 else 0.0
            v["slope"] = k
            if t >= 2016:
                past = pd.concat(rows)
                disc = discount(past[past.t + past.h < t], k)
                v["disc"] = v.pos.map(disc)
                if t == 2024:
                    try:
                        om.NOW = t
                        true = om.discounts(b, lg, k)
                    finally:
                        om.NOW = 2026
                    assert all(np.isclose(disc[p], true[p]) for p in om.POS)
            rows.append(v)
        d = pd.concat(rows)
        assert not d.duplicated(ID).any()
        print(lg, len(d), flush=True)
        d.to_parquet(OUT / (lg + ("_rolling" if rolling else "") + ".parquet"))


if __name__ == "__main__":
    prepare("--rolling" in sys.argv)
