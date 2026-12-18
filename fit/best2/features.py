"""Week 14 peak history inputs to the four one_method regressions."""

import sys
from dataclasses import dataclass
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
    for kind, styles in {
        "rate": ("equal", "games"),
        "total": ("raw", "pace", "rate"),
        "gap": ("half", "full"),
    }.items():
        for minimum in [1, 6, 10] if kind == "total" else [3, 6, 8, 10, 12]:
            for style in styles:
                for mode, weights in [("add", (0.25, 1.0, 3.0)), ("replace", (1.0,))]:
                    for strength in weights:
                        # The gap styles differ in how much of the gap restores the current rate.
                        if mode == "add" and style == "half":
                            continue
                        yield Recipe(kind, mode, minimum, style, strength)


def history(b, whole):
    """Recover only the season two years back. Base and previous rates come from production."""
    old = whole.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - 2])).fillna(
        {"g": 0, **dict.fromkeys(om.LV, 0)}
    )
    b = b.assign(g2=old.g.values)
    for r in om.LV:
        b["older" + r] = (old[r] / old.g.clip(lower=1)).values
    return b


def signal(cfg, games, ppg, replacement, slots):
    """Return positive PAR feature, equivalent PPG level and eligibility, newest season first.

    For a substitution retain signed margins below replacement so weak players remain distinct.
    Missing history falls back to live. A current zero-game season is not a zero PPG observation.
    """
    eligible = games >= cfg.minimum
    rel = ppg - replacement
    if cfg.kind == "gap":
        peak = np.where(eligible[:, 1:], rel[:, 1:], -np.inf).max(axis=1)
        ok = (peak > 0) & (games[:, 0] > 0)
        gap = np.maximum(0, peak - np.maximum(rel[:, 0], 0))
        a = 0.5 if cfg.style == "half" else 1.0
        return gap, ppg[:, 0] + a * gap, ok & (gap > 0)

    total = cfg.kind == "total"
    scale = (
        games / slots
        if total and cfg.style == "pace"
        else games / 16
        if total
        else np.ones_like(games)
    )
    rank = np.where(eligible, rel * scale, -np.inf)
    idx = np.argsort(-rank, axis=1, kind="stable")[:, :2]
    take = lambda a: np.take_along_axis(a, idx, axis=1)
    weight = take(games) if cfg.style == "games" else np.ones_like(idx)
    # "rate" ranks by total but reads out the two selected rates.
    selected = take(rel if cfg.style == "rate" else rel * scale)
    avg = lambda a: (weight * a).sum(1) / weight.sum(1).clip(min=1)
    return (
        avg(np.maximum(0, selected)),
        np.asarray(replacement).reshape(-1) + avg(selected),
        eligible.sum(1) >= 2,
    )


def design(d, r, pos, cfg, live=None):
    if live is None:
        live = om.design(d, r, pos)
    if cfg is None:
        return live
    g = d[["g", "prev", "g2"]].to_numpy()
    p = d[["now" + r, "last" + r, "older" + r]].to_numpy()
    slots = np.column_stack(
        [
            np.full(len(d), 14),
            np.where(d.t - 1 <= 2020, 16, 17),
            np.where(d.t - 2 <= 2020, 16, 17),
        ]
    )
    plus, level, ok = signal(cfg, g, p, om.LV[r][pos], slots)
    scale = 6.0 if pos == "QB" else 5.0
    h = (d.h.to_numpy() - 1) / 4
    if cfg.mode == "add":
        z = np.where(ok, plus / scale, 0.0).clip(0, 2.0) * cfg.strength
        i = -len(om.KNOTS)
        return np.column_stack([live[:, :i], z, h * z, live[:, i:]])
    # Change exactly skill, its hinges and interaction. Preserve effective exposure for the prior.
    X = live.copy()
    delta = (level - om.TYPICAL[pos]) / scale
    skill = np.where(
        ok, (delta * d.n.to_numpy() / (d.n.to_numpy() + 4)).clip(-2.5, 2.0), live[:, 1]
    )
    X[:, [1, 2, 3, 15]] = np.column_stack(
        [skill, skill.clip(min=0), (skill - 1).clip(min=0), h * skill]
    )
    return X
