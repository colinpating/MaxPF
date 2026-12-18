"""Week 14 alternatives for one_method. No edits to production or the snapshot."""

import json
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

FIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT))
from ktc import one_method as om

K = FIT / "ktc"


@dataclass(frozen=True)
class Recipe:
    kind: str
    mode: str
    minimum: int
    style: str
    strength: float

    @property
    def label(self):
        return f"{self.kind}_{self.mode}_{self.minimum}_{self.style}_{self.strength:g}"


def choices():
    for k in (3, 4):
        for kind, mins, styles in [
            ("rate", [3, 6, 8, 10, 12], ["equal", "games"]),
            ("total", [1, 6, 10], ["raw", "pace", "rate"]),
        ]:
            for minimum in mins:
                for style in styles:
                    for mode, weights in [
                        ("add", [0.25, 1.0, 3.0]),
                        ("replace", [1.0]),
                    ]:
                        for w in weights:
                            yield Recipe(kind + str(k), mode, minimum, style, w)
    for n in (4, 5):
        for strength in [0.5, 1.0]:
            for style in ["rate", "total"]:
                yield Recipe("drop" + str(n), "replace", 1, style, strength)
            for cutoff in [3, 5, 7, 9, 11]:
                for style in ["fewest", "all", "current"]:
                    yield Recipe("short" + str(n), "replace", cutoff, style, strength)


@cache
def decay(pos):
    """Same interpolation as one_method.panel at Week 14."""
    p = json.loads((FIT.parent / "maxpf/next_params.json").read_text())
    cuts = sorted(p["cuts"].items(), key=lambda x: x[1])
    return float(
        np.interp(
            14,
            [v for _, v in cuts],
            [p["by_cut"][k]["level"][pos]["plain"]["d"] for k, _ in cuts],
        )
    )


def history(b, whole):
    d = b.copy()
    for i in range(2, 5):
        prev = whole.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - i])).fillna(
            {"g": 0, **dict.fromkeys(om.LV, 0)}
        )
        d[f"g{i}"] = prev.g.values
        for r in om.LV:
            d[f"old{i}_{r}"] = (prev[r] / prev.g.clip(lower=1)).values
    return d


def signal(cfg, games, ppg, replacement, slots, w):
    """Return feature, substitute and eligibility. Seasons run newest to oldest."""
    n = int(cfg.kind[-1])
    rel = ppg - replacement
    if cfg.kind.startswith(("drop", "short")):
        g = games[:, :n]
        played = g > 0
        if cfg.kind.startswith("drop"):
            score = rel[:, :n] * (g if cfg.style == "total" else 1.0)
            # In a tie keep the more recent performance.
            rev = np.where(played, score, np.inf)[:, ::-1]
            idx = n - 1 - rev.argmin(axis=1)
            remove = (np.arange(n) == idx[:, None]) & played
        else:
            remove = played & (g < cfg.minimum)
            if cfg.style == "fewest":
                idx = np.where(remove, g, np.inf).argmin(axis=1)
                remove &= np.arange(n) == idx[:, None]
            elif cfg.style == "current":
                remove[:, 1:] = False
        weight = (~remove) * g * w ** np.arange(n)
        exposure = weight.sum(1)
        ok = remove.any(1) & (exposure > 0)
        level = (weight * ppg[:, :n]).sum(1) / np.maximum(exposure, 1e-12)
        return np.maximum(level - replacement, 0), level, ok

    eligible = games >= cfg.minimum
    if cfg.kind.startswith("total"):
        margin = rel * games / (slots if cfg.style == "pace" else 16)
    else:
        margin = rel
    idx = np.argsort(-np.where(eligible, margin, -np.inf), axis=1, kind="stable")[:, :n]
    selected = np.take_along_axis(rel if cfg.style == "rate" else margin, idx, axis=1)
    weight = (
        np.take_along_axis(games, idx, axis=1)
        if cfg.style == "games"
        else np.ones_like(idx)
    )

    def avg(a):
        return (weight * a).sum(1) / weight.sum(1).clip(min=1)

    return (
        avg(np.maximum(selected, 0)),
        replacement + avg(selected),
        eligible.sum(1) >= n,
    )


def inputs(d, r, pos, cfg):
    g = d[["g", "prev", "g2", "g3", "g4"]].to_numpy()
    p = d[["now" + r, "last" + r, *[f"old{i}_{r}" for i in range(2, 5)]]].to_numpy()
    slots = np.column_stack(
        [np.full(len(d), 14), *[np.where(d.t - i <= 2020, 16, 17) for i in range(1, 5)]]
    )
    w = d["dated_decay"].to_numpy()[:, None] if "dated_decay" in d else decay(pos)
    return signal(cfg, g, p, om.LV[r][pos], slots, w)


def design(d, r, pos, cfg, live=None):
    if live is None:
        live = om.design(d, r, pos)
    if cfg is None:
        return live
    plus, level, ok = inputs(d, r, pos, cfg)
    scale = 6.0 if pos == "QB" else 5.0
    h = (d.h.to_numpy() - 1) / 4
    if cfg.mode == "add":
        z = np.where(ok, plus / scale, 0.0).clip(0, 2.0) * cfg.strength
        i = -len(om.KNOTS)
        return np.column_stack([live[:, :i], z, h * z, live[:, i:]])
    X = live.copy()
    # Preserve live exposure for the four-game prior, recency, availability and age terms.
    blended = d[r].to_numpy() + cfg.strength * (level - d[r].to_numpy())
    delta = (blended - om.TYPICAL[pos]) / scale
    skill = np.where(
        ok, (delta * d.n.to_numpy() / (d.n.to_numpy() + 4)).clip(-2.5, 2.0), live[:, 1]
    )
    X[:, [1, 2, 3, 15]] = np.column_stack(
        [skill, skill.clip(min=0), (skill - 1).clip(min=0), h * skill]
    )
    return X
