"""Post-hoc diagnostic. Average neighboring cut-specific forecasts at observed exposure."""

import json
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.special import expit

from fit.inseason.smooth.choose import (
    CUTS,
    S,
    annual,
    design,
    levels,
    lookup,
    om,
    params,
    priors,
    read,
    with_off,
)

WIDTHS = (1, 2, 4)


def kernel(g, b):
    cut = np.arange(18)
    u = np.exp(-0.5 * ((g[:, None] - cut) / np.asarray(b).reshape(-1, 1)) ** 2)
    return u / u.sum(axis=1, keepdims=True)


@lru_cache
def stack(pos, lg, t, soft):
    key = f"{lg}-{t}-{soft}"
    fits = [params("cut" + str(w), pos) for w in range(18)]
    co = np.stack([p[key] for p in fits])
    return co.reshape(-1, co.shape[-1]), np.array([p[key + "cap"] for p in fits])


def surface(z, lg, spec, selecting=False):
    # Roster evidence counts a negative week only with a documented absence.
    progress = np.minimum(17, z.slates + z.off).to_numpy()
    d = annual(levels(z, progress))
    widths = WIDTHS if selecting else (None,)
    out = np.empty((len(d), len(widths), 4))
    for (t, pos), ix in d.groupby(["t", "pos"]).indices.items():
        args = spec[str(max(2020, t))][pos]
        x = design(d.iloc[ix], pos, om.RULE[lg][0], "cut")
        co, cap = stack(pos, lg, t, int(args["B"][-1]))
        v = expit(x @ co.T).reshape(len(ix), 18, 4)
        v[:, :, 3] *= cap
        for j, b in enumerate(widths):
            w = kernel(progress[ix // 5], b or args["width"])
            out[ix, j] = np.einsum("ik,ikj->ij", w, v)
    return out if selecting else out[:, 0].reshape(-1, 5, 4)


def run():
    spec = json.loads((S / "choices.json").read_text())
    p = pd.concat([read(w) for w in CUTS], ignore_index=True)
    p = p.merge(
        priors("sf")[["player_id", "t", "draft_pick"]],
        on=["player_id", "t"],
        how="left",
    )
    p = with_off(
        p[
            p.t.between(2015, 2024) & ((p.g + p.prev >= 4) | p.draft_pick.notna())
        ].reset_index(drop=True)
    )
    target = annual(p)
    label = lookup(target, target.finish)
    errors = target[["t", "player_id", "pos", "finish"]].copy()
    for lg in om.RULE:
        y = surface(p, lg, spec, True)
        for j, b in enumerate(WIDTHS):
            play, frac, hit, margin = y[:, j].T
            games = play * (1 + 16 * frac)
            r = om.RULE[lg][0]
            truth = (label[r] - label.g * target.pos.map(om.LV[r])).clip(lower=0)
            errors[str(b) + "g" + lg] = abs(games - label.g)
            errors[str(b) + lg] = (games * hit * margin - truth) ** 2
    for t in spec:
        d = errors[errors.finish < int(t)].copy()
        d["wt"] = 1 / d.groupby(["player_id", "finish"]).t.transform("size")
        for pos, g in d.groupby("pos"):
            w = g.wt.values / g.wt.sum()
            scores = {
                b: float(
                    np.mean(
                        [
                            w @ g[str(b) + "g" + lg] / 17
                            + np.sqrt(w @ g[str(b) + lg]) / 100
                            for lg in om.RULE
                        ]
                    )
                )
                for b in WIDTHS
            }
            spec[t][pos]["width"] = min(scores, key=scores.get)
            spec[t][pos]["width_scores"] = scores
    (S / "selection.json").write_text(json.dumps(spec, indent=2) + "\n")


if __name__ == "__main__":
    run()
