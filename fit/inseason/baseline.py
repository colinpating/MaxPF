"""Reconstruct the published NFL method by calendar cut, independent of job training."""

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.ktc import one_method as om
from fit.young_qb import roles, starter

RAW = Path(om.RAW)
K = Path(om.K)
WORK = Path(os.environ.get("WORK", "/tmp/inseason"))
KEY = ["player_id", "t", "week", "h"]
LEAGUES = ["sf", "1qb"]


def release_cut():
    return int(json.loads((K / "current/roster_titles.json").read_text())["week"])


def weekly():
    # Never open a 2026 weekly outcome file for backtesting.
    with patch.object(om, "NOW", 2025):
        history = om.weekly()
    # Satisfy panel's current-coverage assertion without including an observation.
    sentinel = history.iloc[:1].assign(player_id="sentinel", season=2026, week=18)
    return pd.concat([history, sentinel], ignore_index=True)


def provisional(week):
    f, y = roles.features(2025, week, RAW, live=True)
    out = []
    for t in range(2015, 2025):
        p = roles.predict(f, y, t, penalties=(2,))
        top = p[p.h.eq(1)].set_index("player_id")
        p["retained"] = starter.retention(
            p.direct2,
            p.player_id.map(top.direct2),
            p.player_id.map(top.opener2),
            p.starts,
            p.recent_n,
        )
        out.append(p[["player_id", "t", "h", "direct2", "opener2", "retained"]])
    return pd.concat(out)


def original(b, t, lg):
    # This is project()'s four fitted coefficients, reused for all test rows.
    tr = b[(b.t + b.h < t) & (b.g + b.prev >= 4)]
    rule = om.RULE[lg][0]
    w = 1 / tr.groupby(["player_id", tr.t + tr.h]).h.transform("size").values
    x = om.design(tr, rule, "QB")
    g = tr.games.values
    margin = tr["total" + rule].values / np.maximum(1, g) - om.LV[rule]["QB"]
    cap = max(24.0, margin.max() + 1)
    return (
        np.stack(
            [
                om.fit(x, y, v * w, q)
                for y, v, q in (
                    ((g > 0) * 1.0, 1, 4),
                    ((g - 1) / 16, g > 0, 3),
                    ((margin > 0) * 1.0, g / 12, 3),
                    (np.maximum(0, margin) / cap, g / 12 * (margin > 0), 1),
                )
            ]
        ),
        cap,
    )


def generate(today=False):
    if today:
        board = pd.read_csv(K / "current/prospect_recent.csv")
        cur = pd.read_csv(K / "current/dynasty_title.csv")
        history = om.weekly()
    else:
        board = None
        cur = pd.DataFrame(columns=["player_id", "pos", "exp", "pick"])
        history = weekly()
    for week in [release_cut()] if today else range(19):
        print("baseline", week, flush=True)
        with patch.object(om, "weekly", lambda: history):
            b, _ = om.panel(week, cur, expanded=True, prospects=board)
        b = b[b.pos.eq("QB")].copy()
        b["avail"] = b.avail.fillna(0.0)
        z = []
        for t in [2026] if today else range(2015, 2025):
            d = b[b.t.eq(t) & b.h.eq(1)].copy()
            if today:
                d = d[(d.g + d.prev >= 4) | d.player_id.isin(board.player_id)]
            d = d.loc[d.index.repeat(5)].reset_index(drop=True)
            d["h"] = np.tile(np.arange(1, 6), len(d) // 5)
            d["week"] = week
            for lg in LEAGUES:
                coef, cap = original(b, t, lg)
                v = expit(om.design(d, om.RULE[lg][0], "QB") @ coef.T)
                d[["play", "frac", "hit" + lg, "margin" + lg]] = v
                d["margin" + lg] *= cap
            z.append(
                d[
                    KEY
                    + [
                        "age",
                        "pick",
                        "exp",
                        "g",
                        "prev",
                        "career",
                        "play",
                        "frac",
                        "hitsf",
                        "marginsf",
                        "hit1qb",
                        "margin1qb",
                    ]
                ]
            )
        q = pd.concat(z, ignore_index=True)
        if today:
            p = starter.forecast(RAW, 2026, week)
            if p is not None:
                p = p.reset_index()
        else:
            # Used only for the comparator and the elapsed bridge.
            p = provisional(week) if week else None
        if p is not None:
            q = q.merge(
                p[["player_id", "t", "h", "direct2", "retained", "opener2"]],
                how="left",
                on=["player_id", "t", "h"],
                validate="1:1",
            )
        else:
            q = q.assign(direct2=np.nan, retained=np.nan, opener2=np.nan)
        q.to_parquet(
            WORK / ("today.parquet" if today else f"b{week}.parquet"), index=False
        )


if __name__ == "__main__":
    generate("--today" in sys.argv)
