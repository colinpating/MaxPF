"""Roll the single-fit and training-weight choices without using any decision labels."""

import json
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.all_clock import priors
from fit.inseason.calendar_fit import ROOT
from fit.inseason.smooth.roster import with_off
from fit.inseason.smooth.train import CUTS, S, annual, design, levels, lookup, om, read

JOBS = (
    "plain0",
    "rich0",
    "roster0",
    "plain2",
    "rich2",
    "rich5",
    "roster2",
    "roster5",
    "cut2",
    "cut5",
)


@lru_cache(maxsize=128)
def params(tag, pos):
    with np.load(S / f"{tag}-{pos}.npz") as f:
        return dict(f)


@lru_cache(maxsize=18)
def live(w):
    with np.load(ROOT / f"fit{w}.npz") as f:
        return dict(f)


def predict(z, lg, tag):
    """Return n players x 5 seasons x four fitted outcomes, before QB intervention."""
    model, soft = ("cut", 0) if tag == "live" else (tag[:-1], int(tag[-1]))
    body = annual(z)
    out = np.empty((len(body), 4))
    for pos, ix in body.groupby("pos").indices.items():
        d = body.iloc[ix]
        x = design(d, pos, om.RULE[lg][0], model)
        for key, j in d.groupby(["t", "w"] if model == "cut" else "t").indices.items():
            if model == "cut":
                t, w = key
            else:
                t = key
            if tag == "live":
                p = live(w)
                i = om.POS.index(pos)
                co, cap = p[lg + str(t)][i], p[lg + str(t) + "cap"][i]
            else:
                p = params(f"cut{w}" if model == "cut" else model, pos)
                k = f"{lg}-{t}-{soft}"
                co, cap = p[k], p[k + "cap"]
            v = expit(x[j] @ co.T)
            v[:, 3] *= cap
            out[ix[j]] = v
    return out.reshape((-1, 5, 4))


def choose(errors, origin):
    d = errors[errors.finish < origin].copy()
    assert d.t.min() == 2015 and d.finish.max() < origin
    d["wt"] = 1 / d.groupby(["player_id", "finish"]).t.transform("size")
    best = {}
    for pos, g in d.groupby("pos"):
        w = g.wt.values / g.wt.sum()
        score = {
            k: float(
                np.mean(
                    [
                        w @ g[k + "g" + lg] / 17 + np.sqrt(w @ g[k + lg]) / 100
                        for lg in om.RULE
                    ]
                )
            )
            for k in JOBS
        }
        best[pos] = {
            a: min(
                [
                    k
                    for k in JOBS
                    if k.endswith("0") == hard and not k.startswith("cut")
                ],
                key=score.get,
            )
            for a, hard in [("A", True), ("AB", False)]
        }
        best[pos]["B"] = min(["cut2", "cut5"], key=score.get)
        best[pos]["scores"] = score
    return best


def run():
    q = pd.concat([read(w) for w in CUTS], ignore_index=True)
    p = q.merge(
        priors("sf")[["player_id", "t", "draft_pick"]],
        on=["player_id", "t"],
        how="left",
    )
    p = p[
        p.t.between(2015, 2024) & ((p.g + p.prev >= 4) | p.draft_pick.notna())
    ].reset_index(drop=True)
    smoothed = with_off(levels(p))
    target = annual(p)
    label = lookup(target, target.finish)
    errors = target[["t", "player_id", "pos", "finish"]].copy()
    for tag in JOBS:
        for lg in om.RULE:
            play, frac, hit, margin = (
                predict(p if tag.startswith("cut") else smoothed, lg, tag)
                .reshape(-1, 4)
                .T
            )
            games = play * (1 + 16 * frac)
            r = om.RULE[lg][0]
            truth = (label[r] - label.g * target.pos.map(om.LV[r])).clip(lower=0)
            errors[tag + "g" + lg] = abs(games - label.g)
            errors[tag + lg] = (games * hit * margin - truth) ** 2
    choices = {t: choose(errors, t) for t in range(2020, 2027)}
    (S / "choices.json").write_text(json.dumps(choices, indent=2))
    for t, selection in choices.items():
        print(t, [(p, a["A"], a["AB"]) for p, a in selection.items()])


if __name__ == "__main__":
    run()
