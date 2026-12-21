"""Clock-only ablation. Artificially relabel the same Week 14 evidence at every cut."""

import json
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.baseline import (
    LEAGUES,
    RAW,
    WORK,
    K,
    om,
    original,
    roles,
    starter,
)
from fit.inseason.folds import apply
from fit.inseason.prices import D, price, pricing
from fit.inseason.report import save


def old_signal(d, w):
    if w < 14:
        return d.assign(old_surv=d.play, old_cond=1 + 16 * d.frac)
    # Freeze the current team's observations. Refit past years to the clock.
    read = pd.read_parquet

    def vintage(path, *args, **kw):
        q = read(path, *args, **kw)
        if str(path).endswith("sched.parquet"):
            return q[(q.season < 2026) | (q.week <= 14)]
        if str(path).endswith("_2026.parquet"):
            return q[q.week <= 14]
        return q

    with patch.object(pd, "read_parquet", vintage):
        f, y = roles.features(2026, w, RAW, live=True)
    p = roles.predict(f, y, 2026, penalties=(2,))
    first = p[p.h.eq(1)].set_index("player_id")
    p["target"] = starter.retention(
        p.direct2,
        p.player_id.map(first.direct2),
        p.player_id.map(first.opener2),
        p.starts,
        p.recent_n,
    )
    target = (
        p.set_index(["player_id", "h"])
        .target.reindex(pd.MultiIndex.from_frame(d[["player_id", "h"]]))
        .to_numpy()
    )
    a, b = starter.exposure(
        d.play.to_numpy(), d.frac.to_numpy(), np.where(d.medical, np.nan, target)
    )
    return d.assign(old_surv=a, old_cond=1 + 16 * b)


def sweep():
    d = (
        pd.read_parquet(WORK / "forecasts.parquet")
        .query("t==2026 and young")
        .reset_index(drop=True)
    )
    choice = json.loads((WORK / "choices.json").read_text())[-1]
    board = pd.read_csv(K / "current/prospect_recent.csv")
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    hist = om.weekly()
    hist = hist[(hist.season < 2026) | (hist.week <= 14)].copy()
    # The date sweep can place 13 observed starts at W0, an intentional stress
    # case. Preserve all player totals and keep the synthetic marker off QB.
    hist.loc[hist.season == 2026, "week"] = 0
    hist = pd.concat(
        [
            hist,
            hist[hist.position == "WR"]
            .iloc[:1]
            .assign(player_id="clock", season=2026, week=18),
        ]
    )
    pars = {lg: pricing(lg, 2026) for lg in LEAGUES}
    out = []
    for w in range(19):
        print("clock", w, flush=True)
        with patch.object(om, "weekly", lambda: hist):
            b, _ = om.panel(w, cur, expanded=True, prospects=board)
        b = b[
            (b.pos == "QB")
            & (
                (b.g + b.prev >= 4)
                | ((b.t == 2026) & b.player_id.isin(board.player_id))
            )
        ].copy()
        b["avail"] = b.avail.fillna(0.0).clip(0, 1)
        now = (
            b[b.t == 2026]
            .set_index(["player_id", "h"])
            .loc[pd.MultiIndex.from_frame(d[["player_id", "h"]])]
            .reset_index()
        )
        a = d.copy()
        for lg in LEAGUES:
            coef, cap = original(b, 2026, lg)
            play, frac, hit, margin = expit(
                om.design(now, om.RULE[lg][0], "QB") @ coef.T
            ).T
            a["play"] = play
            a["frac"] = frac
            a["hit" + lg] = hit
            a["margin" + lg] = margin * cap
            a["rate_" + lg] = hit * margin * cap
        a = apply(old_signal(a, w), choice)
        for lg in LEAGUES:
            k, _, cfg, prior = pars[lg]
            beta = om.discounts(b, lg, k)["QB"]
            for mode in ["old", "new"]:
                f, job = price(
                    d, lg, pars[lg], mode if w >= 14 or mode == "new" else "plain"
                )
                _, full = price(a, lg, (k, beta, cfg, prior), mode, clock=w)
                if w == 14:
                    np.testing.assert_allclose(job, full, atol=1e-8)
                out.append(
                    f[["player_id", "name"]].assign(
                        lg=lg, w=w, mode=mode, job=job @ D * 37, full=full @ D * 37
                    )
                )
    return pd.concat(out, ignore_index=True)


def churn(z):
    rows = []
    for (lg, mode), g in z.groupby(["lg", "mode"]):
        for method in ["job", "full"]:
            x = g.pivot(index="name", columns="w", values=method)
            for w in range(1, 19):
                diff = abs(x[w] - x[w - 1])
                rows.append(
                    {
                        "lg": lg,
                        "mode": mode,
                        "scope": method,
                        "week": w,
                        "maximum": diff.max(),
                        "p95": diff.quantile(0.95),
                        "largest": diff.idxmax() if diff.max() > 1e-6 else "",
                        "churn": len(
                            set(x[w].nlargest(10).index)
                            - set(x[w - 1].nlargest(10).index)
                        ),
                        "changed_top10": sum(
                            x[w].nlargest(10).index != x[w - 1].nlargest(10).index
                        ),
                    }
                )
    save(rows, "clock.csv")


if __name__ == "__main__":
    z = sweep()
    z.to_parquet(WORK / "clock.parquet", index=False)
    churn(z)
