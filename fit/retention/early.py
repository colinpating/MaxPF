"""Second split of the previously defined added-components search."""

import json, sys, os
import numpy as np
from verify import panel
import pandas as pd
from pathlib import Path
from model import align, calibrate, om
from components import GRID, predict, adaptive
from build import OUT, POS
from live import ID

R = Path(os.environ.get("ROLES", "/tmp/maxpf-retention"))


def select():
    selected = {}
    for pos in POS:
        scores = []
        for lg in om.RULE:
            l, data = align(pos, lg, 2019)
            ix = l.t + l.h <= 2015
            x = l[ix].reset_index(drop=True)
            assert x.t.eq(2014).all() and x.h.eq(1).all() and x.player_id.is_unique
            fold = x.player_id.astype(object).rank().astype(int).values % 5
            groups = []
            g = x.games.to_numpy()
            for k in range(5):
                tr = (g > 0) & (fold != k)
                groups.append((tr, fold == k, g[tr] / g[tr].sum()))
            for name, d in data.items():
                pred = calibrate(x, d[ix].reset_index(drop=True), groups)
                keys = [k for k in pred if not k.startswith("solo")]
                a = np.column_stack([x.rate, *[pred[k] for k in keys]])
                rate = x.truth.values / np.maximum(g, 1)
                s1 = g @ ((a - rate[:, None]) ** 2)
                s2 = ((a * x.gamehat.values[:, None] - x.truth.values[:, None]) ** 2).sum(0)
                loss = (2 * s1 / s1[0] + s2 / s2[0]) / 3
                scores.extend((name, k, lg, v) for k, v in zip(keys, loss[1:]))
        df = pd.DataFrame(scores, columns=["model", "link", "lg", "loss"])
        df.to_csv(R / f"dev_added_{pos}.csv", index=False)
        a = df.groupby(["model", "link"]).loss.mean().sort_values()
        selected[pos] = list(a.index[0])
        print(pos, a.index[0], a.iloc[0], flush=True)
    (R / "early.json").write_text(json.dumps(selected, indent=2) + "\n")


def replay():
    chosen = json.loads((R / "early.json").read_text())
    assert chosen == json.loads(Path(__file__).with_name("early.json").read_text())
    b = panel()
    result = []
    for pos, (name, link) in chosen.items():
        d = predict(
            b[b.pos == pos].reset_index(drop=True), 2020, GRID if name == "adaptive" else {name: GRID[name]}
        )
        if name == "adaptive":
            d = adaptive(d, b)
        for lg in om.RULE:
            l = pd.read_parquet(OUT / f"{lg}.parquet")
            l = l[(l.pos == pos) & (l.t <= 2020)].sort_values(ID).reset_index(drop=True)
            cp = d.set_index(ID).reindex(pd.MultiIndex.from_frame(l[ID])).reset_index()
            assert cp.pos.eq(pos).all()
            l["added"] = calibrate(l, cp)[link] * l.gamehat
            l["league"] = lg
            result.append(l[l.t >= 2016])
    z = pd.concat(result, ignore_index=True)
    assert z.added.notna().all()
    z.to_parquet(R / "early.parquet")


if __name__ == "__main__":
    if "--confirm" in sys.argv:
        replay()
    else:
        select()
