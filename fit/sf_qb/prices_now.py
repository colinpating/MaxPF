"""Illustrate the threshold alternative without touching the production tables."""

from unittest.mock import patch
import json
import numpy as np
import pandas as pd
from trial import RAW, B, W, LG, inputs
from threshold import levels, source, om, LOCK
from fit.young_qb.starter import forecast
from credibility import update


def run():
    jobs = forecast(RAW, 2026, 14)
    board = pd.read_csv(om.K + "/current/prospect_recent.csv")
    prior, amount = json.loads(LOCK.read_text())["rule"]
    for lg in LG:
        path = (
            om.K + "/current/dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv"
        )
        quotes = pd.read_csv(path)
        panel, whole = om.panel(14, quotes, expanded=True, prospects=board)
        b = panel[
            (panel.g + panel.prev >= 4)
            | ((panel.t == 2026) & panel.player_id.isin(board.player_id))
        ]
        q = b[b.pos.eq("QB")].copy()
        k = om.rate(whole, lg)
        beta = om.discounts(q, lg, k)["QB"]
        key = om.RULE[lg][0]
        data = source(lg, False)
        assert data.season.max() == 2025
        lv, newk = levels(data, om.LV[key]["QB"], k, prior)
        print(lg, lv, newk * 37)

        def price(bar, rate):
            with patch.dict(om.LV[key], QB=bar):
                par = om.project(q, lg, jobs=jobs)
            y = par * rate
            return y * (1 + beta * (1 - y / 2).clip(lower=0))

        base = price(om.LV[key]["QB"], k)
        alt = price(lv, newk)
        active = base.index.isin(inputs(2026, 14).query("ns>=3").index)
        for name, out in [
            ("reproduction", base),
            ("alternative", base + amount * (alt - base).mul(active, axis=0)),
        ]:
            a = quotes[quotes.pos.eq("QB")].copy().reset_index(drop=True)
            i = a.player_id.isin(base.index)
            a.loc[i, om.YEARS] = (
                out.loc[a.player_id[i]].values
                * a.loc[i, "career_factor"].values[:, None]
            )
            update(a, board[board.pos == "QB"], om.YEARS, lg, 2026, 14, raw=RAW)
            y = 37 * a[om.YEARS].values @ W
            if name == "reproduction":
                old = 37 * quotes.loc[quotes.pos.eq("QB"), om.YEARS].values @ W
                np.testing.assert_allclose(y[i], old[i], atol=0.00001)
            else:
                x = pd.DataFrame(
                    dict(name=a.name, old=old, alternative=y, delta=y - old)
                )
                x.round(2).to_csv(B / f"{lg}-threshold-today.csv", index=False)
                print(
                    x.loc[
                        x.name.str.contains(
                            "Mendoza|Hurts|Josh Allen|Burrow|Maye|Dart|C[a]m Ward|Purdy|Lamar Jackson|Jayd[e]n Daniels|Caleb Williams"
                        )
                    ].round(2)
                )


if __name__ == "__main__":
    run()
