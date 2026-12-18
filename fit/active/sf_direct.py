"""Transfer simulation prices to actual held-out SF histories."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sf_gap import MONEY, F, O, convert, replay
from sf_mechanism import future, initial

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "level_check"))
from thresholds import SETS


def exposure(p):
    tar = np.tile(np.arange(12, dtype="i"), len(p.test))
    _, _, a, b = p.play(p.own, np.repeat(p.test, 12), tar)
    return (
        replay.impact(a.round(4), b.round(4), tar, p.fx, p.div)
        .reshape(-1, 12, 6)
        .mean(1)
        @ MONEY
    )


def run(extra):
    levels = {"live": SETS["live"]["100"]}
    for key, path in [
        ("clean", O),
        ("correct", F),
        ("movement", F / "movement"),
        ("choice", F / "choice"),
    ]:
        levels[key] = json.loads((path / "sf.json").read_text())
    rows = []
    simulated = pd.read_csv(F / "sf_base.csv")
    families = {}
    for i, h, test, p in (future if extra else initial)():
        if not test:
            continue
        q = convert(p)
        y = exposure(q)
        z = simulated
        past = z[z.season < q.y]
        obs = z[z.season == q.y]
        np.testing.assert_array_equal(obs.pid, q.source.pid[q.source.test])
        np.testing.assert_allclose(
            obs.pts, q.pts.clip(min=0).sum(0)[q.test], atol=1.0e-4
        )
        for k, tab in levels.items():
            x = (past.pts - past.g * past.pos.map(tab)).clip(lower=0).values
            v = (obs.pts - obs.g * obs.pos.map(tab)).clip(lower=0).values
            rate = x @ past.cash.values / (x @ x)
            error = rate * v - y
            rows.append(
                {
                    "history": families.setdefault(h, len(families)),
                    "year": q.y,
                    "name": k,
                    "slope": v @ y / (v @ v),
                    "rate": rate,
                    "bias": error.mean(),
                    "mse": error @ error / len(error),
                }
            )
    pd.DataFrame(rows).to_csv(
        F / ("direct_extra.csv" if extra else "direct.csv"), index=False
    )


if __name__ == "__main__":
    run(len(sys.argv) > 1)
