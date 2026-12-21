"""Calendar stress at a fixed W14 evidence set. Keep raw panels outside Git."""

import json
from functools import lru_cache
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.calendar_fit import ROOT, K
from fit.ktc.credibility import mix, weekly_weight
from fit.ktc.prospect_years import future
from fit.ktc.reprice import om, starter
from fit.ktc.te_evidence import evidence, fade

D = 37 * 1.08 ** -np.arange(5)
SPEC = json.loads((K.parent / "blend/frozen.json").read_text())["winner"]


@lru_cache
def priors(lg):
    board = pd.concat(
        [
            pd.read_csv(ROOT / "historical.csv"),
            pd.read_csv(K / "current/prospect_recent.csv"),
        ]
    )
    shares = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]
    prior = []
    for _, r in board.iterrows():
        for exp in range(4):
            t = int(r.draft_class) + exp
            if 2015 <= t <= 2026:
                sh = shares[r.pos]["share"]
                p = [
                    future(r, lg, t + j, sh) if exp + j < len(sh) else np.nan
                    for j in range(1, 6)
                ]
                prior.append([t, r.player_id, r.pick, *p])
    return pd.DataFrame(
        prior, columns=["t", "player_id", "draft_pick", "p1", "p2", "p3", "p4", "p5"]
    )


@lru_cache
def units(t, cut):
    b = priors("sf")
    ids = b[b.t == t].player_id
    people = (
        pd.read_parquet(om.RAW + "/players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    ids = ids[ids.map(people.draft_year).ge(t - 2)]
    return pd.Series(
        evidence(om.RAW, ids, ids.map(people.draft_year).values, t, cut), index=ids
    )


def attach(z, lg, info):
    z = z.merge(priors(lg), on=["t", "player_id"], how="left", validate="1:1")
    z = z[(z.g + z.prev >= 4) | z.draft_pick.notna()].copy()
    z["units"] = np.nan
    for t, g in z.groupby("t"):
        z.loc[g.index, "units"] = g.player_id.map(units(t, info))
    z.loc[z.pos.ne("TE"), "units"] = np.nan
    return z.reset_index(drop=True)


def endpoints(z, lg, w, params, jobs):
    # Replicate one_method.project with one set of chronological fits per origin.
    d = z.loc[z.index.repeat(5)].reset_index(drop=True)
    d["h"] = np.tile(np.arange(1, 6), len(z))
    x = np.zeros((len(d), 4))
    for i, pos in enumerate(om.POS):
        q = d[d.pos == pos]
        basis = om.design(q, om.RULE[lg][0], pos)
        for t, ix in q.groupby("t").indices.items():
            k = lg + str(t)
            u = expit(basis[ix] @ params[k][i].T)
            u[:, 3] *= params[k + "cap"][i]
            x[q.index[ix]] = u
    play, frac, hit, margin = x.T
    if jobs is not None:
        ix = d.pos.eq("QB") & d.exp.between(0, 2)
        j = jobs.reindex(pd.MultiIndex.from_frame(d.loc[ix, ["t", "player_id", "h"]]))
        target = j.retained.where(j.medical.eq(False)).values
        play[ix], frac[ix] = starter.exposure(play[ix], frac[ix], target)
    par = (play * (1 + 16 * frac) * hit * margin).reshape((-1, 5))
    beta = z.pos.map(dict(zip(om.POS, params[lg + "beta"])))
    k = float(params[lg + "k"])
    v = par * k
    v *= 1 + beta.values[:, None] * np.maximum(0, 1 - v / 2)
    rows = z[["player_id", "pos"]].assign(
        age=z.age + 1,
        k=k,
        beta=beta,
        live=v @ (D / 37),
        survival=play[4::5],
        games_if_active=1 + 16 * frac[4::5],
        hit=hit[4::5],
        margin=margin[4::5],
        par=par[:, -1],
    )
    # Extreme synthetic exposures can fall outside the career grid. Match
    # the existing tail grid limits for the initial state only.
    outside = ~rows.margin.between(0.25, 24)
    if outside.any():
        print(
            "tail grid",
            lg,
            w,
            len(rows[outside]),
            z.loc[outside, "name"].tolist(),
            flush=True,
        )
        rows.loc[outside, "par"] *= (
            rows.margin[outside].clip(0.25, 24) / rows.margin[outside]
        )
    scale, _ = om.extend_prices(lg, rows)
    return v * scale[:, None]


def quote(z, v, w, te_week=None):
    weight = weekly_weight(z.pos, z.career, z.exp, w, SPEC)
    ix = z.units.notna()
    te = w if te_week is None else te_week
    if te:
        weight[ix] = fade(
            weight[ix],
            z.loc[ix, "draft_pick"],
            z.loc[ix, "units"],
            te,
            z.loc[ix, "exp"],
        )
    return mix(z[["p1", "p2", "p3", "p4", "p5"]].values, v, weight, np.ones(len(z))) @ D


def sources():
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    names = (
        pd.read_parquet(om.RAW + "/players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .display_name
    )
    board = pd.read_csv(K / "current/prospect_recent.csv")
    return cur, names, board


def run(adjacent=False):
    cur, names, board = sources()
    weekly = om.weekly()
    weekly = weekly[(weekly.season < 2026) | (weekly.week <= 14)]
    if adjacent:
        weekly = pd.concat(
            [weekly, weekly.iloc[:1].assign(player_id="sentinel", season=2026, week=18)]
        )
    frames = []
    for through, w in (
        [(i, j) for i in range(1, 18) for j in (i - 1, i)]
        if adjacent
        else [(14, j) for j in range(18)]
    ):
        print("sweep", w, flush=True)
        with patch.object(om, "weekly", lambda: weekly):
            b, _ = om.panel(through, cur, expanded=True, prospects=board, clock=w)
        z = b[b.t.ge(2015) & b.h.eq(1)].copy()
        # panel removes historical rows with no mature h1 at 2025.
        with patch.object(om, "weekly", lambda: weekly), patch.object(om, "NOW", 2025):
            y, _ = om.panel(through, cur.iloc[:0], expanded=True, clock=w)
        z = pd.concat([z, y[(y.t == 2025) & (y.h == 1)]], ignore_index=True)
        z["avail"] = z.avail.fillna(0)
        z["name"] = z.player_id.map(names)
        jobs = None
        if w >= 14:
            if through == 14:
                jobs = pd.concat(
                    [
                        pd.read_parquet(ROOT / f"job{t}_{w}.parquet")
                        for t in range(2015, 2027)
                    ]
                ).set_index(["t", "player_id", "h"])
            else:
                jobs = pd.concat(
                    [
                        pd.read_parquet(ROOT / f"job{t}_{through}_{w}.parquet")
                        for t in range(2015, 2026)
                    ]
                ).set_index(["t", "player_id", "h"])
        if through > 14:
            z = z[z.t < 2026]
        for lg in om.RULE:
            q = attach(z, lg, through)
            with np.load(ROOT / f"fit{w}.npz") as params:
                v = endpoints(q, lg, w, params, jobs)
                plain = endpoints(q, lg, w, params, None) if w == 14 else v
            val = quote(q, v, w)
            if w == through == 14:
                s = "" if lg == "sf" else "_1qb"
                live = (
                    pd.read_csv(K / f"current/dynasty_title{s}.csv")
                    .query("method=='one'")
                    .set_index("player_id")
                )
                now = pd.Series(val[q.t == 2026], index=q[q.t == 2026].player_id)
                assert set(now.index) == set(live.index)
                np.testing.assert_allclose(
                    now.loc[live.index], live[om.YEARS].values @ D, atol=0.01, rtol=0
                )
            frame = q[
                [
                    "t",
                    "name",
                    "player_id",
                    "pos",
                    "exp",
                    "g",
                    "prev",
                    "draft_pick",
                    "units",
                ]
            ].assign(
                lg=lg,
                w=w,
                through=through,
                price=val,
                before_te=quote(q, v, w, max(w - 1, 0)),
                before_blend=quote(q, v, max(w - 1, 0)),
                before_job=quote(q, plain, max(w - 1, 0)),
            )
            frames.append(frame)
        pd.concat(frames).to_parquet(
            ROOT / ("adjacent.parquet" if adjacent else "sweep.parquet"), index=False
        )


if __name__ == "__main__":
    import sys

    run("--adjacent" in sys.argv)
