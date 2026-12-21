"""Nested validation, predictors and the Week 14 control, with no price tuning."""

import json

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.baseline import KEY, LEAGUES, WORK, om
from fit.inseason.model import GRID, PARTS, code, weight
from fit.young_qb import starter
from fit.young_qb.roles import logistic


def load(today=False):
    b = (
        pd.read_parquet(WORK / "today.parquet")
        if today
        else pd.concat([pd.read_parquet(WORK / f"b{w}.parquet") for w in range(19)])
    )
    f = pd.concat(
        [
            pd.read_parquet(WORK / f"pred{t}.parquet")
            for t in ([2026] if today else range(2015, 2025))
        ]
    )
    # Before 2021 regular schedules ended in week 17.
    b = b[(b.week <= 17) | (b.t >= 2021)]
    m = b.merge(f, on=KEY, how="left", validate="1:1")
    if not today:
        missing = m[m.finish.isna()]
        if len(missing):
            print("no linked job", missing[KEY].head())
        assert not len(missing)
    else:
        # Unresolved position changes get no speculative override.
        m = m[m.finish.notna()].copy()
    m["young"] = m.exp.between(0, 2)
    m["group"] = m.t - m.exp
    m["medical"] = m.medical.astype(bool)
    m["old_flag"] = m.young & ~m.medical & m.retained.notna() & (m.week >= 14)
    m["raw_games"] = m.play * (1 + 16 * m.frac)
    target = m.retained.where(m.old_flag).to_numpy(float)
    m["old_surv"], q = starter.exposure(m.play.to_numpy(), m.frac.to_numpy(), target)
    m["old_cond"] = 1 + 16 * q
    m["old_games"] = m.old_surv * m.old_cond
    for lg in LEAGUES:
        m["truth_" + lg] = (m.points_y - m.games_y * om.LV[om.RULE[lg][0]]["QB"]).clip(
            lower=0
        )
        m["rate_" + lg] = m["hit" + lg] * m["margin" + lg]
    return m.reset_index(drop=True)


def logloss(y, p):
    y = np.asarray(y, float)
    p = np.clip(p, 1e-8, 1 - 1e-8)
    return -y * np.log(p) - (1 - y) * np.log1p(-p)


def base_calibration(tr, d):
    # There is no native start share. Map incumbent exposure to these events
    # using only earlier out-of-origin results. Use the native opener when issued.
    def x(q):
        p = q.old_games.to_numpy() / 17
        return np.column_stack([np.ones(len(q)), p, p * p, q.h / 5])

    w = weight(tr)
    share, op = [
        expit(x(d) @ logistic(x(tr), tr[k].to_numpy(), w, 2))
        for k in ("starts_y", "opener")
    ]
    return (
        share,
        np.where((d.week >= 14) & d.opener2.notna() & d.young, d.opener2, op),
        op,
    )


def trust(d, a):
    if a == "adaptive":
        return (d.count_evidence / (d.count_evidence + 4)).to_numpy()
    return np.full(len(d), float(a))


def signal(d, key, mix):
    p, f = [d[key + k].to_numpy() for k in PARTS[2:]]
    a = np.where(d.medical, 0.0, trust(d, mix))
    # Convex mixture of distributions. Blend the numerator of conditional games.
    surv = (1 - a) * d.play.to_numpy() + a * p
    games = (1 - a) * d.raw_games.to_numpy() + a * p * (1 + 16 * f)
    return surv, games / surv


def select(d, origin):
    tr = d[(d.finish < origin) & d.young].copy()
    assert tr.finish.max() < origin
    w = weight(tr)
    w = w / w.sum()
    g = tr.games_y.to_numpy()

    def score(key):
        s, o, p, f = [tr[key + k].to_numpy() for k in PARTS]
        err = (logloss(tr.starts_y, s) + logloss(tr.opener, o) + logloss(g > 0, p)) / 3
        return float(w @ (err + abs(p * (1 + 16 * f) - g) / 17))

    scores = {code(*pair): score(code(*pair)) for pair in GRID}
    best = min(scores, key=scores.get)

    def exposure_error(a):
        u, v = signal(tr, best, a)
        h = u * v
        return float(
            w @ abs(h - g) / 17
            + np.mean(
                [
                    np.sqrt(w @ ((h * tr["rate_" + k] - tr["truth_" + k]) ** 2))
                    for k in LEAGUES
                ]
            )
            / 100
        )

    costs = {a: exposure_error(a) for a in [0.25, 0.5, 0.75, 1.0, "adaptive"]}
    return {
        "origin": origin,
        "latest": int(tr.finish.max()),
        "rule": best,
        "trust": min(costs, key=costs.get),
        "scores": scores,
        "costs": costs,
    }


def apply(d, choice):
    best = choice["rule"]
    d = d.copy()
    d["new_surv"], d["new_cond"] = signal(d, best, choice["trust"])
    d["new_games"] = d.new_surv * d.new_cond
    d["new_share"] = d[best + PARTS[0]]
    d["new_first"] = d[best + PARTS[1]]
    return d


def exposure(d):
    # Total opportunity measured by actual NFL usage, not calendar weeks.
    return d.assign(count_evidence=d.starts + d.prior + 0.25 * d.appear + d.db * 3)


def run():
    hist = exposure(load())
    collection = []
    choices = []
    for t in [2020, 2021, 2022, 2023, 2024, 2026]:
        choice = select(hist, t)
        choices.append(choice)
        print(t, choice["rule"], choice["trust"])
        now = exposure(load(True)) if t == 2026 else hist[hist.t == t]
        z = apply(now, choice)
        z["old_share"], z["old_first"], z["proxy_first"] = base_calibration(
            hist[hist.finish < t], z
        )
        # Time-only control uses provisional games at this actual cut, phased in.
        z["bridge_games"] = z.raw_games + (
            z.retained.fillna(z.raw_games) - z.raw_games
        ) * np.minimum(1, z.week / 14) * (~z.medical)
        collection.append(z)
    (WORK / "choices.json").write_text(json.dumps(choices, indent=2))
    pd.concat(collection, ignore_index=True).to_parquet(
        WORK / "forecasts.parquet", index=False
    )


if __name__ == "__main__":
    run()
