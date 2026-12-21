"""Reprice every adjacent pair, including the incumbent role and blend switches."""

import numpy as np
import pandas as pd

from fit.inseason.guard_report import metrics, transitions
from fit.inseason.smooth.forecast import (
    BASES,
    OUT,
    PLUS,
    PRIOR,
    ROLES,
    D,
    S,
    intervene,
    om,
    path,
    price,
    state,
)
from fit.ktc.credibility import mix


def blended(z, v, w):
    return mix(z[PRIOR].values, v, w, np.ones(len(z))) @ D


def compute(lg, w):
    z = pd.read_parquet(S / f"z-{lg}-{w}.parquet")
    raw = dict(np.load(S / f"x-{lg}-{w}.npz"))
    d = z[["player_id", "t", "name", "pos", "exp", "w"]].assign(lg=lg)
    evidence = path(z, w, True)
    previous = path(z, w - 1, False)
    for c, side in [(w, "end"), (w - 1, "start")]:
        if c < w:
            raw["live"] = state(z, lg, "live", True)
            raw["B"] = np.load(S / f"b-{lg}-{w}.npy")
        old = path(z, c, False)
        for mode in BASES:
            fitted = intervene(z, raw[mode], mode, c, w)
            p = 14 if mode in ("A", "AB", "K") else c
            v = price(z, fitted, lg, p)
            d[mode + side] = blended(z, v, old)
            if c == 14 and w == 14:
                constant = price(z, raw[mode], lg, p)
            else:
                constant = v
            d[mode + "isolated" + side] = blended(z, constant, previous)
            if mode in ("A", "AB", "K") and w > 14 and c == w:
                # The ongoing W15+ job formula itself uses the cut number.
                d[mode + "isolated" + side] = blended(
                    z,
                    price(z, intervene(z, raw[mode], mode, w - 1, w), lg, p),
                    previous,
                )
            if mode == "live" and c == w:
                reference = constant
                d["priorstart"] = blended(z, reference, previous)
                d["priorend"] = blended(z, reference, old)
                d["slatestart"] = blended(z, reference, path(z, c - 1, True))
                d["slateend"] = blended(z, reference, evidence)
            if mode in PLUS:
                tag = PLUS[mode]
                d[tag + side] = blended(z, v, evidence)
                if mode in ("AB", "K"):
                    jobs = intervene(z, raw[mode], ROLES[mode], c, w)
                    d[ROLES[mode] + side] = blended(
                        z, price(z, jobs, lg, p), path(z, c, True)
                    )
    return d


def summary(d):
    ref = transitions(True)
    j = d.merge(
        ref[["t", "player_id", "w", "lg", "price", "old", "before_job"]],
        on=["t", "player_id", "w", "lg"],
        validate="1:1",
    )
    assert len(j) == len(d) == len(ref)
    for a, b in [
        ("liveend", "price"),
        ("livestart", "old"),
        ("liveisolatedend", "before_job"),
    ]:
        np.testing.assert_allclose(j[a], j[b], atol=0.005)
    rows = []
    for (lg, nowday), g in d.groupby(["lg", d.t.eq(2026)]):
        for name, y in [("all", g), ("rookies", g[g.exp == 0])] + [
            (f"W{w}", u) for w, u in g.groupby("w")
        ]:
            for key in [a[:-3] for a in g.columns if a.endswith("end")]:
                rows.append(
                    {
                        "era": "today" if nowday else "2015-25",
                        "lg": lg,
                        "case": name,
                        **metrics(y, key, key + "start", key + "end"),
                    }
                )
    pd.DataFrame(rows).to_csv(OUT / "clock.csv", index=False, float_format="%.5f")
    fixed = transitions(False)
    stress = []
    for (lg, nowday), g in fixed.groupby(["lg", fixed.t.eq(2026)]):
        stress.append(
            dict(
                lg=lg,
                era="today" if nowday else "2015-25",
                **metrics(g, "live, W14 evidence"),
            )
        )
    pd.DataFrame(stress).to_csv(OUT / "stress.csv", index=False, float_format="%.4f")
    named = {
        ("Le'Veon Bell", 2016, 1),
        ("Patrick Mahomes", 2021, 4),
        ("Puka Nacua", 2023, 4),
        ("Gardner Minshew", 2020, 14),
        ("Brock Bowers", 2025, 1),
    }
    show = d[pd.MultiIndex.from_frame(d[["name", "t", "w"]]).isin(named)]
    now = d[(d.t == 2026) & (d.w == 14)].copy()
    now["diff"] = now.fullend - now.liveend
    top = now.groupby("player_id")["diff"].apply(lambda a: a.abs().max()).nlargest(10)
    movers = []
    for key in ["A", "B", "AB", "K", "C", "stack", "full"]:
        for lg, q in now.groupby("lg"):
            q = q.assign(change=q[key + "end"] - q.liveend)
            q = q.loc[q.change.abs().nlargest(10).index]
            movers.append(
                q[["lg", "name", "pos", "liveend", key + "end", "change"]]
                .rename(columns={key + "end": "new", "liveend": "old"})
                .assign(method=key)
            )
    pd.concat(movers).to_csv(OUT / "movers.csv", index=False, float_format="%.2f")
    pd.concat([show, now[now.player_id.isin(top.index)]]).drop(
        columns=["player_id"]
    ).to_csv(OUT / "examples.csv", index=False, float_format="%.2f")


if __name__ == "__main__":
    for w in range(1, 18):
        print(w, flush=True)
        for lg in om.RULE:
            compute(lg, w).to_parquet(S / f"move-{lg}-{w}.parquet")
    summary(
        pd.concat(
            [pd.read_parquet(f) for f in sorted(S.glob("move-*.parquet"))],
            ignore_index=True,
        )
    )
