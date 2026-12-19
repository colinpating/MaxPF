"""Separate weight changes from changes in the NFL forecast on actual weekly inputs."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ktc"))
import one_method as om
from credibility import update


def run():
    cut = om.nflweek.current(om.RAW)
    years = [f"t{y}" for y in cut.years]
    board = pd.read_csv(Path(om.K) / "current/prospect_recent.csv")
    # Hold draft date and positions fixed. All other evidence comes from the weekly panel.
    base = pd.read_csv(Path(om.K) / "current/dynasty_title.csv")[
        ["player_id", "exp", "pos", "pick"]
    ]
    lag = {}
    rows = []
    dt = 1.08 ** -np.arange(5)
    for week in range(1, 15):
        panel, s = om.panel(week, base, expanded=True, prospects=board)
        panel = panel[
            (panel.g + panel.prev >= 4)
            | ((panel.t == cut.season) & panel.player_id.isin(board.player_id))
        ]
        d = (
            panel[
                (panel.t == cut.season)
                & (panel.h == 1)
                & panel.player_id.isin(board.player_id)
            ]
            .copy()
            .sort_values("player_id")
            .reset_index(drop=True)
        )
        d["career_games"] = d.career
        d["method"] = "one"
        for lg in ("sf", "1qb"):
            raw, fifth = om.project(panel, lg, with_fifth=True)
            y = raw.loc[d.player_id].to_numpy()
            k = om.rate(s, lg)
            b = d.pos.map(om.discounts(panel, lg, k))
            pts = y * k
            pts *= 1 + b.to_numpy()[:, None] * np.maximum(1 - pts / 2, 0)
            state = (
                fifth.loc[d.player_id]
                .reset_index()
                .assign(
                    pos=d.pos, age=d.age + 1, k=k, beta=b, par=y[:, -1], live=pts @ dt
                )
            )
            scale, _ = om.extend_prices(lg, state)
            d[years] = scale[:, None] * pts
            now = d.copy()
            update(now, board, years, lg, cut.season, week)
            if lg in lag:
                prev, then = lag[lg]
                # Re-price the current forecasts first at the previous evidence count.
                alt = d.assign(career_games=prev.career)
                update(alt, board, years, lg, cut.season, week - 1)
                game = d.assign(career_games=prev.career)
                update(game, board, years, lg, cut.season, week)
                delta = now[years].to_numpy() @ dt
                pure = abs(delta - game[years].to_numpy() @ dt)
                elapsed = abs(delta - alt[years].to_numpy() @ dt)
                observed = abs(delta - then)
                fourth = (d.career == 4) & (prev.career == 3)
                assert (d.career - prev.career).between(0, 1).all()
                rows.append(
                    dict(
                        lg=lg,
                        week=week,
                        n=len(d),
                        game_max=pure.max(),
                        week_max=elapsed.max(),
                        actual_max=observed.max(),
                        cross=fourth.sum(),
                        fourth_max=np.max(pure[fourth], initial=0.0),
                        actual_fourth_max=np.max(observed[fourth], initial=0.0),
                    )
                )
            lag[lg] = d.copy(), now[years].to_numpy() @ dt
            if week == cut.week and not cut.complete:
                name = "dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv"
                check = pd.read_csv(Path(om.K) / "current" / name).set_index(
                    "player_id"
                )
                np.testing.assert_allclose(
                    check.loc[d.player_id, years], now[years], atol=1e-8
                )
        print(week, flush=True)
    pd.DataFrame(rows).to_csv(HERE / "weekly.csv", index=False, float_format="%.8f")


if __name__ == "__main__":
    run()
