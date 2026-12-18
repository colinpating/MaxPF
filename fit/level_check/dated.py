"""Secondary direct test with even the levels fit using only earlier seasons."""

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from origin import archived, estimators, replay_rows
from score_levels import metric
from thresholds import om


def run(folder):
    ns = estimators()
    frame = {}
    for k, commit in [("nov", "09c5c2d^"), ("dec", "09c5c2d")]:
        frame[k] = [
            pd.read_csv(io.BytesIO(archived(commit, f"ktc/replay_title_odds_{lg}.csv")))
            for lg in om.RULE
        ]
    parts = [[], []]
    for i, key in enumerate(["now125", "old1qb"]):
        d = replay_rows(folder, key)
        frame["dec"][i] = frame["dec"][i].merge(
            d[["pid", "season", "d_started"]], on=["pid", "season"], validate="1:1"
        )
        assert len(frame["dec"][i]) == 6318
    for t in range(2016, 2026):
        bars = {}
        for key, dfs in frame.items():
            raw = []
            for d in dfs:
                est = ns["fit_title"](d[d.season < t], False)
                raw.append([round(est[p], 3) for p in om.POS])
            a = np.array(raw)
            bars[key + "_raw"] = a.copy()
            avg = a[:, 1:3].mean(0)
            for row in a:
                row[[0, 3]] += (avg - row[1:3]).mean()
                row[1:3] = avg
            bars[key] = a
        for i, d in enumerate(frame["dec"]):
            tr = d[d.season < t]
            test = d[d.season == t].copy()
            started = ns["fit_points"](tr, "d_started")
            for name, lv in [
                ("started", started),
                *[(key, dict(zip(om.POS, r[i]))) for key, r in bars.items()],
            ]:
                p = (d.pts - d.g * d.pos.map(lv)).clip(lower=0)
                x = p[tr.index]
                test[name] = p[test.index] * (x @ (100 * tr.d_title)) / (x @ x)
            parts[i].append(test.assign(v=100 * test.d_title))
    for lg, frames in zip(om.RULE, parts):
        q = pd.concat(frames)
        print(
            lg,
            {
                k: float(x)
                for k, x in metric(
                    q, ["started", "nov", "dec", "nov_raw", "dec_raw"], "season"
                ).items()
            },
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
