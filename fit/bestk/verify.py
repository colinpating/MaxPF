"""Repeat selected fits inside the production one_method chain. Write only to scratch."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from features import K, choices, design, om
from study import panel


def check(archive, folder):
    winner = json.loads((folder / "selected.json").read_text())[0]
    cfg = next(c for c in choices() if c.label == winner)
    old = om.design

    def selected(d, r, pos):
        return design(d, r, pos, cfg, old(d, r, pos))

    for suffix, lg in [("", "sf"), ("_1qb", "1qb")]:
        name = "dynasty_title" + suffix + ".csv"
        O = pd.read_csv(K / "current" / name)
        b, s = panel(archive, False)
        original, _ = om.panel(14, O, base=2026)
        pd.testing.assert_frame_equal(b[original.columns], original)
        snapshots = {}
        for key, fn in [("live", old), (winner, selected)]:
            z = pd.read_parquet(folder / f"{lg}_{key}.parquet")
            # Check complete and truncated windows plus today's production calibration.
            with patch.object(om, "design", fn):
                for t in (2016, 2021, 2024, 2026):
                    p = om.project(b, lg, t)
                    rows = z[z.t == t]
                    pred = rows.pivot(index="player_id", columns="h", values="par")
                    assert pred.index.equals(p.index)
                    np.testing.assert_allclose(
                        p.to_numpy(), pred.to_numpy(), rtol=1e-7, atol=1e-7
                    )
                k = om.rate(s, lg, base=2026)
                coeff = om.discounts(b, lg, k)
            v = p.reindex(O.player_id).values * k
            v *= 1 + O.pos.map(coeff).values[:, None] * np.maximum(0, 1 - v / 2)
            mask = O.method == "one"
            assert np.array_equal(mask, np.isfinite(v).all(axis=1))
            v = v[mask]
            prices = rows.pivot(index="player_id", columns="h", values="value")
            np.testing.assert_allclose(v, prices.reindex(O.player_id[mask]), atol=1e-7)
            if key == "live":
                np.testing.assert_allclose(v, O.loc[mask, p.columns], atol=1e-7)
            else:
                assert folder.resolve() != (K / "current").resolve()
                out = O.copy()
                out.loc[mask, p.columns] = v
                for h in (3, 5):
                    out[f"title{h}"] = out[p.columns[:h]].sum(axis=1).round(1)
                out.sort_values("title5", ascending=False).to_csv(
                    folder / name, index=False
                )
            snapshots[key] = v @ (1.08 ** -np.arange(5, dtype=float))
        report = O.loc[mask, ["name", "pos", "age", "g"]].assign(**snapshots)
        report["delta"] = report[winner] - report.live
        print(lg, len(report), "matched live and candidate")
        print(report[report.name.str.contains("Achane")].to_string(index=False))
        print(report.loc[report.delta.abs().nlargest(6).index].to_string(index=False))


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
