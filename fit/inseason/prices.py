"""Matched prices using the existing, dated young-QB study inputs and career extension."""

import json
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.baseline import LEAGUES, WORK, K, om, release_cut
from fit.ktc.career_model import extend
from fit.ktc.credibility import weekly_weight
from fit.ktc.prospect_years import future
from fit.young_qb.starter import exposure

D = 1.08 ** -np.arange(5)
SPEC = json.loads((K.parent / "blend/frozen.json").read_text())["winner"]


def book(lg):
    return pd.read_pickle(Path(os.environ["SFQB"]) / f"{lg}-later.pkl")


def pricing(lg, t):
    if t == 2026:
        # Use only completed seasons, as in one_method.main, for the current illustration.
        board = pd.read_csv(K / "current/prospect_recent.csv")
        d = pd.read_csv(K / "current/dynasty_title.csv")
        b, whole = om.panel(release_cut(), d, expanded=True, prospects=board)
        b = b[(b.g + b.prev >= 4) | ((b.t == 2026) & b.player_id.isin(board.player_id))]
        k = om.rate(whole, lg)
        beta = om.discounts(b[b.pos == "QB"], lg, k)["QB"]
        cfg = json.loads((K / "adjacent.json").read_text())[lg]
        sh = json.loads((K / f"rookie_shares_{lg}.json").read_text())["shares"]["QB"][
            "share"
        ]
        prior = board[board.pos == "QB"].copy()
        for j in range(5):
            prior[f"p{j}"] = [future(r, lg, 2027 + j, sh) for _, r in prior.iterrows()]
            prior.loc[(2027 + j - prior.draft_class) >= len(sh), f"p{j}"] = np.nan
    else:
        with (Path(os.environ["Y"]) / "later.pkl").open("rb") as f:
            _, _, k, beta, cfg = pickle.load(f)[lg, t]
        b = book(lg)
        prior = b[(b.t == t) & (b.pos == "QB") & b.linked.eq(True)].copy()
        # Uncovered legs in the historical book are filled with the
        # checkpoint's NFL quote. Restore missingness before repricing.
        for j in range(5):
            prior.loc[prior.exp + 1 + j >= 7, f"p{j}"] = np.nan
    return k, beta, cfg, prior.set_index("player_id")[[f"p{i}" for i in range(5)]]


def price(d, lg, pars, side, clock=None):
    k, beta, cfg, pri = pars
    d = d.sort_values(["t", "week", "player_id", "h"]).reset_index(drop=True)
    f = d[d.h.eq(1)].copy().reset_index(drop=True)
    assert np.array_equal(d.h, np.tile(np.arange(1, 6), len(f)))
    if side in ["old", "new"]:
        surv, cond = d[side + "_surv"].values, d[side + "_cond"].values
    elif side == "plain":
        surv, cond = d.play.values, 1 + 16 * d.frac.values
    else:
        target = d[side + "_games"].to_numpy()
        surv, q = exposure(d.play.to_numpy(), d.frac.to_numpy(), target)
        cond = 1 + 16 * q
    par = surv * cond * d["rate_" + lg].values
    v = (par * k).reshape(-1, 5)
    v *= 1 + beta * np.maximum(0, 1 - v / 2)
    last = slice(4, None, 5)
    u = f[["player_id", "age"]].assign(
        pos="QB",
        age=f.age + 1,
        par=par[last],
        k=k,
        beta=beta,
        survival=surv[last],
        games_if_active=cond[last],
        hit=d["hit" + lg].values[last],
        margin=d["margin" + lg].values[last],
        live=v @ D,
    )
    if "excluded" in cfg:
        u["excess"] = u.player_id.map(cfg["excluded"]).fillna(cfg["excess"])
    scale, _ = extend(u, cfg)
    nfl = v * scale[:, None]
    prior = pri.reindex(f.player_id).to_numpy()
    weight = np.zeros(len(f))
    for week, group in f.groupby("week"):
        weight[group.index] = weekly_weight(
            ["QB"] * len(group),
            group.career,
            group.exp,
            int(week if clock is None else clock),
            SPEC,
        )
    price = np.where(np.isfinite(prior), nfl + weight[:, None] * (prior - nfl), nfl)
    return f, price


def quotes(d, lg):
    out = []
    for t, g in d.groupby("t"):
        pars = pricing(lg, t)
        f, v = price(g, lg, pars, "old")
        f["old"] = v @ D * 37
        f["new"] = price(g, lg, pars, "new")[1] @ D * 37
        f["plain"] = price(g, lg, pars, "plain")[1] @ D * 37
        f["linked"] = f.player_id.isin(pars[-1].index)
        if t == 2026:
            ref = pd.read_csv(
                K
                / "current"
                / ("dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
            ).set_index("player_id")
            np.testing.assert_allclose(v, ref.loc[f.player_id, om.YEARS], atol=1e-6)
        out.append(f)
    a = pd.concat(out, ignore_index=True)
    a["lg"] = lg
    return a


if __name__ == "__main__":
    d = pd.read_parquet(WORK / "forecasts.parquet")
    for lg in LEAGUES:
        z = quotes(d, lg)
        z.to_parquet(WORK / f"{lg}.parquet", index=False)
        print(lg, len(z))
