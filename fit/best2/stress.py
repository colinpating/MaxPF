"""Sensitivity checks only. No decisions or tuning based on these forecasts."""

import json
import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import features
import numpy as np
import pandas as pd
from features import choices, design, om, signal
from gains.redux import dated_weights
from report import ERAS, paired
from study import Replay, collapse, panel


def split(replay, cfg):
    # Refit each input in isolation, then recalibrate each product on earlier forecasts.
    par = {
        k: np.full(len(replay.b), np.nan) for k in ["live", "games", "scoring", "both"]
    }
    for d, pos, r, live, folds in replay.data:
        X = design(d, r, pos, cfg, live)
        for f in folds:
            g0, p0 = f.factors(live)
            g1, p1 = f.factors(X)
            for key, values in [
                ("live", g0 * p0),
                ("games", g1 * p0),
                ("scoring", g0 * p1),
                ("both", g1 * p1),
            ]:
                par[key][f.index] = values
    return {k: replay.price(a) for k, a in par.items()}


def floored(cfg, g, p, lv, slots):
    return signal(cfg, g, np.maximum(p, lv), lv, slots)


def run(folder, rows):
    winner = json.loads((folder / "selected.json").read_text())[0]
    cfg = next(c for c in choices() if c.label == winner)
    assert cfg.label == "total_replace_10_raw_1"
    b, s = panel(None, False)
    for dated in (False, True):
        if dated:
            dated_weights(b, s, rows)
        for lg in om.RULE:
            replay = Replay(b, s, lg, None, False)
            if dated:
                scores = {"live": replay.run(None), "dated": replay.run(cfg)}
            else:
                scores = split(replay, cfg)
                for key, filename in [("live", "live"), ("both", winner)]:
                    ref = pd.read_parquet(folder / f"{lg}_{filename}.parquet")
                    np.testing.assert_allclose(
                        scores[key].value, ref.value, rtol=1e-7, atol=1e-7
                    )
                scores["pace"] = replay.run(replace(cfg, style="pace"))
                with patch.object(features, "signal", floored):
                    scores["floor"] = replay.run(cfg)
            z = collapse(scores["live"]).rename(columns={"value": "live"})
            for col, d in scores.items():
                if col == "live":
                    continue
                x = collapse(d)
                assert x[["player_id", "t", "pos", "v"]].equals(
                    z[["player_id", "t", "pos", "v"]]
                )
                z[col] = x.value
                for start, end in ERAS.values():
                    g = z[z.t.between(start, end)]
                    a = paired(g, col, range(start, end + 1))
                    print(
                        lg,
                        col,
                        start,
                        len(g),
                        np.round(
                            [a[k] for k in ["old", "new", "lo", "hi", "b0", "b1"]], 5
                        ),
                        flush=True,
                    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
