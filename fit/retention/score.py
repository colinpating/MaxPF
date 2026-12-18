"""Paired held-out skill, availability, annual contribution and Redux trade tables."""

import numpy as np
import pandas as pd
from live import ID, om
from build import OUT
from light import R
from evaluate import scores
from model import values

KEY = ID + ["league"]


def assemble():
    w = pd.concat(
        [pd.read_parquet(OUT / f"{lg}.parquet").assign(league=lg) for lg in om.RULE], ignore_index=True
    )
    w = w[w.t >= 2016].copy()
    role = pd.read_parquet(R / "roles.parquet")
    aug = role[role["mode"] == "aug"].drop(columns=["mode", "games", "pos"])
    b = w.merge(aug, on=KEY, validate="1:1")
    assert len(w) == len(b)
    q = role[role["mode"] == "week"].copy()
    q = q.rename(
        columns={
            "role": "week_role",
            "rolehat": "week_rolehat",
            "role_g": "week_role_g",
            "role_games_only": "week_only",
            "load": "week_load",
        }
    )
    b = b.merge(
        q[
            KEY
            + [
                "season_end",
                "season_end_g",
                "week_role",
                "week_role_g",
                "week_only",
                "week_rolehat",
                "week_load",
            ]
        ],
        on=KEY,
        how="left",
        suffixes=("", "_week"),
        validate="1:1",
    )
    focus = b.pos.isin(["RB", "QB"])
    for k, base in [("season_end_week", "live"), ("season_end_g_week", "gamehat")]:
        np.testing.assert_allclose(b.loc[focus, k], b.loc[focus, base], atol=1e-6)
    b["update"] = b.role.where(focus, b.news)
    b["update_g"] = b.role_g.where(focus, b.news_g)
    b["matched_news"] = b.matched.where(focus, b.news)
    b["matched_news_g"] = b.matched_g.where(focus, b.news_g)
    b["week_update"] = b.week_role.where(focus, b.live)
    b["week_update_g"] = b.week_role_g.where(focus, b.gamehat)
    b["live_g"] = b.gamehat
    ld = pd.read_parquet(R / "light.parquet")
    early = pd.read_parquet(R / "early.parquet")
    late = pd.read_parquet(OUT / "pred.parquet")
    ad = pd.concat([early, late[late.t >= 2021]], ignore_index=True)
    b = b.merge(ld, on=KEY, how="left", validate="1:1").merge(
        ad[KEY + ["added"]], on=KEY, how="left", validate="1:1"
    )
    assert b.light.notna().equals(b.pos.ne("QB")) and b.added.notna().equals(b.pos.ne("QB"))
    b["light_g"] = b["added_g"] = b.gamehat
    b["week_only_g"] = b.week_role_g
    b["role_games_only_g"] = b.role_g
    b["aug_games"] = b.update_g * b.rate
    b["aug_rate"] = b["update"] / b.update_g * b.gamehat
    b["aug_games_g"] = b.update_g
    b["aug_rate_g"] = b.gamehat
    np.testing.assert_allclose(b.live, b.gamehat * b.rate)
    # TE premium also affects the historical skill inputs to availability.
    for name in ["live_g", "week_update_g", "update_g", "actual_role"]:
        w = b[b.pos.ne("TE")].pivot(index=ID, columns="league", values=name)
        np.testing.assert_allclose(w.sf, w["1qb"])
    return b


def trade(z, arms):
    v = z.copy()
    v[arms] = values(v, v[arms].values)
    vals = arms + ["truth"]
    v["truth"] = v.title
    v[vals] = v[vals].mul(1.08 ** (1 - v.h), axis=0)
    return v.groupby(["league", "pos", "t", "player_id"], as_index=False)[vals].sum().assign(weight=1.0)


def metrics(b, arms, kind):
    assert b[arms].notna().all().all()
    for early in [True, False]:
        s = b[(b.t <= 2020) == early]
        one = s[s.h == 1].copy().assign(weight=1.0)

        def stats(q, label, interval=True):
            return scores(q, arms, interval).assign(
                metric=label, era="early" if early else "late", study=kind
            )

        yield stats(one, "PAR")
        yield stats(trade(s, arms), "trade")
        if early:
            yield stats(trade(s[s.t + s.h <= 2021], arms), "short")
        g = one.copy()
        for arm in arms:
            g[arm] = g[arm + "_g"]
        yield stats(g.assign(truth=g.games), "games", kind == "role")
        p = one[one.games > 0].copy()
        for arm in arms:
            p[arm] = p[arm] / p[arm + "_g"]
        yield stats(p.assign(truth=p.truth / p.games, weight=p.games), "rate", False)


def run():
    b = assemble()
    b.to_parquet(R / "paired.parquet")
    selected = b[b.pos.isin(["RB", "QB"])]
    for kind, data, arms in [
        ("light", b[b.pos.ne("QB")], ["live", "added", "light"]),
        (
            "role",
            selected,
            ["live", "week_only", "week_role", "season_end", "news", "matched", "role_games_only", "role"],
        ),
        (
            "refresh",
            b,
            ["live", "week_update", "season_end", "news", "matched_news", "aug_games", "aug_rate", "update"],
        ),
    ]:
        t = pd.concat(metrics(data, arms, kind), ignore_index=True)
        t.to_csv(R / f"{kind}.csv", index=False)
        print(kind, flush=True)
        print(
            t[(t.base == 0) & (t.pos == "all") & t.metric.isin(["trade", "PAR"])][
                ["era", "league", "metric", *arms]
            ]
            .round(4)
            .to_string(index=False),
            flush=True,
        )
    r = selected[(selected.h == 1) & (selected.league == "sf")].assign(
        truth=lambda x: x.actual_role, weight=1.0
    )
    t = pd.concat(
        [
            scores(x, ["week_load", "week_rolehat", "load", "rolehat"], False).assign(era=era)
            for era, x in [("early", r[r.t <= 2020]), ("late", r[r.t >= 2021])]
        ]
    )
    t.to_csv(R / "workload.csv", index=False)


if __name__ == "__main__":
    run()
