"""After-season box-count audit only. Never part of the in-season feed."""

from fit.ev.situation import pd, np, ID, OUT, EXTRA, plays, basis, role, within


def run():
    xx = xy = 0
    frames = []
    for t in range(2016, 2026):
        b = pd.read_parquet(
            EXTRA / f"routes/pbp_participation_{t}.parquet",
            columns=["nflverse_game_id", "play_id", "defenders_in_box"],
        ).rename(columns={"nflverse_game_id": "game_id", "defenders_in_box": "box"})
        a = plays(t, 14)
        a["role"] = role(a)
        x = (
            a.merge(b, on=["game_id", "play_id"], validate="m:1")
            .query("1<=box<=11")
            .copy()
        )
        stacked = x.box.ge(8).astype(float)
        # Box count and its interactions with shotgun and short yardage.
        design = np.c_[
            basis(x),
            x.box - 7,
            stacked,
            stacked * x.shotgun.fillna(0),
            stacked * x.ydstogo.le(2),
        ]
        if t > 2016:
            x["expected_box"] = design @ np.linalg.solve(
                xx + 50 * np.eye(design.shape[1]), xy
            )
            x["above_box"] = x.yards_gained - x.expected_box
            frames.append(x)
        xx = xx + design.T @ design
        xy = xy + design.T @ x.yards_gained.to_numpy()
    d = pd.concat(frames, ignore_index=True)
    rows = []
    for key in ["box", "expected_box", "above_box", "yards_gained"]:
        coef, se = within(d, key, [ID, "team", "t"])
        rows.append(
            dict(
                outcome=key,
                runs=len(d),
                players=d.player_id.nunique(),
                slope=coef,
                lo=coef - 1.96 * se,
                hi=coef + 1.96 * se,
            )
        )
    pd.DataFrame(rows).to_csv(OUT / "box.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    run()
