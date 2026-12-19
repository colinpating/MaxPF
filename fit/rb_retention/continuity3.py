"""Isolate changes in weight at fixed, career-adjusted endpoints."""

import json
import sys

import numpy as np
import pandas as pd

from confirm3 import LOCK, RULES
from opportunity import LIVE, attach, exposures, panel, weight
from study import HOME, LG, W, arr

K = HOME.parent / "ktc"
sys.path.insert(0, str(K))
from credibility import weekly_weight
from prospect_years import future


def current(lg, w):
    board = pd.read_csv(K / "current/prospect_recent.csv").set_index("player_id")
    a = pd.read_csv(
        K / "current" / ("dynasty_title.csv" if lg == "sf" else "dynasty_title_1qb.csv")
    )
    a = a[a.prior_weight.notna() & a.pos.isin(["RB", "TE"])].reset_index(drop=True)
    a = attach(a.assign(t=2026, career=a.career_games), w)
    shares = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]
    total = a[[f"t{y}" for y in range(2027, 2032)]].values
    prior = total.copy()
    for i, r in a.iterrows():
        p = board.loc[r.player_id]
        sh = shares[p.pos]["share"]
        for j in range(5):
            if 2027 + j - p.draft_class < len(sh):
                prior[i, j] = future(p, lg, 2027 + j, sh)
    # Recover prior minus NFL without fitting or modifying the published page.
    a["span"] = ((prior - total) @ W) / (1 - a.prior_weight)
    return a.rename(columns={"prior_weight": "weight"})


def steps(d, w):
    idx = pd.MultiIndex.from_frame(d[["player_id", "t"]])

    def cumulative(field):
        return (
            w.groupby(["player_id", "t", "week"])[field]
            .sum()
            .unstack(fill_value=0)
            .reindex(index=idx, columns=range(1, 15), fill_value=0)
            .values.cumsum(axis=1)
        )

    def paths(field, end):
        cum = cumulative(field)
        return np.column_stack([np.zeros(len(d)), cum]) + end[:, None] - cum[:, [-1]]

    opp = paths("opp", d.opps.values)
    games = paths("stat", d.career.values)
    assert games.min() >= 0 and opp.min() >= 0
    pos = d.pos.iat[0]
    for rule in ["live", *RULES]:
        pars = (
            LIVE[pos][:2] + [0.0, 0.0] if rule == "live" else LOCK["theta"][pos][rule]
        )

        def calc(o, g, t, pars=pars, rule=rule):
            return weight(
                pos,
                "C" if rule == "live" else rule,
                pars,
                o,
                g,
                d.exp.values,
                d.pick.values,
                t,
            )

        actual = np.column_stack([calc(opp[:, t], games[:, t], t) for t in range(15)])
        fixed = np.column_stack([calc(opp[:, -1], games[:, -1], t) for t in range(19)])
        if rule == "live":
            np.testing.assert_allclose(actual[:, -1], d.weight, atol=1e-7)
            for t in range(15):
                ref = weekly_weight(
                    d.pos,
                    games[:, t],
                    d.exp,
                    t,
                    json.loads((HOME.parent / "blend/frozen.json").read_text())[
                        "winner"
                    ],
                )
                np.testing.assert_allclose(actual[:, t], ref, atol=1e-10)
        for z in [actual, fixed]:
            assert z.min() >= 0 and z.max() <= 1 and np.max(np.diff(z, axis=1)) < 1e-10
            assert np.all(z[d.exp == 0, 0] == 1)
        step = np.abs(np.diff(actual, axis=1))
        first = calc(0, 0, 14) - calc(1, 1, 14)
        yield {
            "rule": rule,
            "n": len(d),
            "first": first.max(),
            "max_weight_step": step.max(),
            "max_points": (step * np.abs(d.span.values[:, None])).max(),
            "max_fixed_points": (
                np.abs(np.diff(fixed, axis=1)) * np.abs(d.span.values[:, None])
            ).max(),
            "max_unit_points": (first * np.abs(d.span.values)).max(),
            "p95_points": np.quantile(
                (step * np.abs(d.span.values[:, None])).max(axis=1), 0.95
            ),
        }


def run():
    d, _ = panel("later")
    d = d[d.linked & d.pos.isin(["RB", "TE"]) & d.entry.le(2023)].copy()
    d["span"] = arr(d, "diff") @ W
    w = exposures(2026)
    w = w[(w.t < 2026) | (w.week <= 14)].copy()
    w["stat"] = w.position.isin(["QB", "RB", "TE", "WR"]).astype(int)
    rows = []
    for lg in LG:
        for name, a in [("held", d[d.lg == lg]), ("current", current(lg, w))]:
            for pos, q in a.groupby("pos"):
                rows.extend(
                    {"group": name, "lg": lg, "pos": pos, **r} for r in steps(q, w)
                )
    out = pd.DataFrame(rows)
    out.to_csv(HOME / "continuity3.csv", index=False, float_format="%.8g")
    print(
        out.query("group=='current' and rule in ['live','A','gentle']")
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run()
