"""Choose the fixed, position-specific strength before the later sample is opened."""

import itertools
import json

import numpy as np
import pandas as pd
from book import book4, combine, widths
from reasons import HOME, LEAGUES, POS, panel, prediction

GRID = [(0.0, 0.0, False, False)] + [
    (inj, block, cap, time)
    for inj, block in itertools.product([0.0, 0.25, 0.5, 0.75, 1.0], repeat=2)
    for cap, time in itertools.product([False, True], repeat=2)
    if inj + block > 0
]


def by_class(d, values):
    return (
        pd.DataFrame(values)
        .groupby([d.entry.values, d.player_id.values])
        .mean()
        .groupby(level=0)
        .mean()
    )


def score(d, peers, pred):
    n = np.minimum(3 - d.year, 2015 - d.t)
    gain, count, _, b, z, y = combine(book4(d, peers, pred, n))
    assert np.all(count >= 0)
    return by_class(d, gain), by_class(
        d, (z - y[:, None]) ** 2 - ((b - y) ** 2)[:, None]
    )


def choose(gain, error):
    return max(
        (i for i in range(len(GRID)) if error[i] <= 1e-9),
        key=lambda i: (gain[i], -error[i], -sum(GRID[i][:2])),
    )


def run():
    assert (HOME / "mechanism-early.csv").exists()
    panels = {lg: panel("early", lg) for lg in LEAGUES}
    settings = {}
    shadow = {}
    medical = {}
    cash = {}
    grid = []
    rows = []
    for pos in POS:
        results = []
        for d, peers in panels.values():
            q = d[d.pos.eq(pos)].reset_index(drop=True)
            pred = np.array([prediction(q, {pos: rule}) for rule in GRID])
            results.append(score(q, peers, pred))
        g, e = [(a + b) / 2 for a, b in zip(*results, strict=True)]
        np.testing.assert_allclose(g[0], 0)
        np.testing.assert_allclose(e[0], 0)
        for drop in [None, *g.index]:
            gain = g.drop(index=[] if drop is None else [drop]).mean().values
            error = e.drop(index=[] if drop is None else [drop]).mean().values
            win = choose(gain, error)
            if drop is None:
                if win:
                    settings[pos] = GRID[win]
                best = min(range(1, len(GRID)), key=lambda i: (error[i], -gain[i]))
                shadow[pos] = GRID[best]
                medical[pos] = GRID[
                    min(
                        (i for i, p in enumerate(GRID) if p[0] > 0 and p[1] == 0),
                        key=lambda i: (error[i], -gain[i]),
                    )
                ]
                cash[pos] = GRID[
                    max(range(1, len(GRID)), key=lambda i: (gain[i], -error[i]))
                ]
                for index, (inj, blk, cap, time) in enumerate(GRID):
                    grid.append(
                        {
                            "pos": pos,
                            "rule": index,
                            "inj": inj,
                            "block": blk,
                            "capital": cap,
                            "time_only": time,
                            "gain": gain[index],
                            "mse_delta": error[index],
                            "shadow": best == index,
                        }
                    )
                print(pos, win, GRID[win], gain[win], error[win], flush=True)
            rows.append(
                {
                    "pos": pos,
                    "omit": drop or 0,
                    "rule": win,
                    "inj": GRID[win][0],
                    "block": GRID[win][1],
                    "capital": GRID[win][2],
                    "time_only": GRID[win][3],
                    "gain": gain[win],
                    "mse_delta": error[win],
                }
            )
    pd.DataFrame(grid).to_csv(HOME / "early-grid.csv", index=False, float_format="%.7f")
    eligible = bool(settings)
    if not eligible:
        settings = shadow
    saved = {
        "rule": settings,
        "diagnostics": {
            "medical": medical,
            "cash": cash,
            "full": {pos: [1.0, 1.0, False, False] for pos in POS},
        },
        "widths": {},
        "training": {},
    }
    for lg, (d, peers) in panels.items():
        pred = prediction(d, settings)[None]
        g, e = score(d, peers, pred)
        saved["widths"][lg] = {k: v.tolist() for k, v in widths(d, pred).items()}
        saved["training"][lg] = {"gain": g[0].mean(), "mse_delta": e[0].mean()}
    print(saved["training"])
    saved["eligible"] = (
        eligible
        and sum(a["mse_delta"] for a in saved["training"].values()) <= 0
        and sum(a["gain"] for a in saved["training"].values()) >= 0
    )
    pd.DataFrame(rows).to_csv(HOME / "selection.csv", index=False, float_format="%.7f")
    (HOME / "frozen.json").write_text(json.dumps(saved, indent=2) + "\n")


if __name__ == "__main__":
    run()
