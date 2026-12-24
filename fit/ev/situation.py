"""Frozen-cut rush context. Participation is for diagnostics only."""

import os
from fit.rb_efficiency.panel import weekly, EXTRA, PBP, RAW, ID, Path, np, pd

OUT = Path(__file__).parent
TMP = Path(os.environ.get("EV_TMP", "/tmp/ev-run"))

NAMES = ["Ashton Jeanty", "Jonah Coleman", "Woody Marks", "RJ Harvey"]


def plays(t, w, raw=None):
    ids = weekly(t, raw, w).query("position=='RB' and week<=@w")[ID]
    cols = "game_id play_id week rush_attempt two_point_attempt season_type posteam rusher_player_id down ydstogo yardline_100 score_differential game_seconds_remaining shotgun no_huddle yards_gained epa".split()
    p = pd.read_parquet(
        (raw or (EXTRA if t == 2026 else PBP)) / f"play_by_play_{t}.parquet",
        columns=cols,
    )
    p = (
        p[
            (p.season_type == "REG")
            & (p.week <= w)
            & p.rush_attempt.eq(1)
            & p.two_point_attempt.ne(1)
            & p.rusher_player_id.isin(ids)
            & p.epa.notna()
        ]
        .rename(columns={"rusher_player_id": ID, "posteam": "team"})
        .copy()
    )
    p["t"] = t
    return p


def basis(p):
    d = p.down.fillna(1).to_numpy()
    g = p.ydstogo.fillna(10).to_numpy()
    yard = p.yardline_100.fillna(50).to_numpy()
    s = p.score_differential.fillna(0).to_numpy().clip(-24, 24) / 10
    time = p.game_seconds_remaining.fillna(1800).to_numpy()
    late = time < 900
    short = g <= 2
    gun = p.shotgun.fillna(0).to_numpy()
    return np.column_stack(
        [
            np.ones(len(p)),
            gun,
            p.no_huddle.fillna(0),
            d == 2,
            d == 3,
            d == 4,
            short,
            g <= 1,
            short * (d >= 3),
            np.log1p(g.clip(0, 30)),
            g > 10,
            g > 15,
            yard < 3,
            yard <= 5,
            yard < 10,
            yard < 20,
            yard > 90,
            s,
            late,
            s * late,
            late * (s > 0),
            late * (s < -1),
            time < 120,
            (time < 120) * (s > 0),
            gun * short,
            gun * (d == 1),
            gun * (d >= 3),
        ]
    ).astype(float)


def role(p):
    # Recent share entering the game, so a long run cannot raise its own exposure.
    cnt = p.groupby(["team", "week", ID]).size().unstack(fill_value=0)
    prev = (
        cnt.groupby(level=0)
        .transform(lambda g: g.rolling(4, min_periods=1).sum().shift())
        .fillna(0)
    )
    frac = (prev + 5).div(prev.sum(axis=1) + 15, axis=0)
    return (
        frac.stack().reindex(pd.MultiIndex.from_frame(p[["team", "week", ID]])).values
    )


def within(p, key, group):
    x = p[["role", key, *group]].dropna()
    centered = x[["role", key]] - x.groupby(group)[["role", key]].transform("mean")
    a, b = centered.to_numpy().T
    den = a @ a
    if den < 1e-6:
        return 0.0, 0.0
    slope = a @ b / den
    scores = pd.Series(a * (b - slope * a), index=x[ID]).groupby(level=0).sum()
    return slope, np.linalg.norm(scores) / den


def prepare():
    TMP.mkdir(exist_ok=True)
    ngs = pd.read_csv(EXTRA / "ngs_rushing.csv.gz").rename(
        columns={"player_gsis_id": ID, "season": "t"}
    )
    ngs = ngs[
        (ngs.season_type == "REG")
        & ngs.week.gt(0)
        & ngs.rush_yards_over_expected.notna()
    ]
    pfr = (
        pd.read_parquet(RAW / "players.parquet")
        .dropna(subset=["pfr_id", "gsis_id"])
        .drop_duplicates("pfr_id")
        .set_index("pfr_id")
        .gsis_id
    )
    xx = xy = None
    record = []
    samples = []
    adj = 0
    for t in range(2006, 2027):
        m = 15 if t == 2026 else 17 if t == 2025 else 14
        p = plays(t, m)
        x = basis(p)
        y = p.yards_gained.to_numpy(float)
        p["role"] = role(p)
        if t > 2006:
            p["expected"] = x @ np.linalg.solve(xx + 50 * np.eye(x.shape[1]), xy)
            p["diff"] = y - p.expected
            p["roleDiff"] = p["diff"] - adj * (p.role - 0.5)
            if 2016 <= t <= 2025:
                box = pd.read_parquet(
                    EXTRA / f"routes/pbp_participation_{t}.parquet",
                    columns=["nflverse_game_id", "play_id", "defenders_in_box"],
                ).rename(columns={"nflverse_game_id": "game_id"})
                p = p.merge(box, on=["game_id", "play_id"], how="left", validate="m:1")
                p["box"] = p.defenders_in_box.where(p.defenders_in_box.between(1, 11))
                p["stacked"] = p.box.ge(8).where(p.box.notna()).astype(float)
            # Cut before next season's fit. 2026 never enters the estimation sample.
            if t <= 2025:
                samples.append(p)
                adj = within(pd.concat(samples, ignore_index=True), "diff", [ID, "t"])[
                    0
                ]
            if t >= 2008:
                for w in [14, 17] if t == 2025 else [m]:
                    u = p[p.week <= w].copy()
                    a = (
                        u.groupby([ID, "team", "week"])
                        .agg(
                            n=("week", "size"),
                            ex=("expected", "sum"),
                            dd=("diff", "sum"),
                            rd=("roleDiff", "sum"),
                            yards=("yards_gained", "sum"),
                        )
                        .reset_index()
                    )
                    ng = ngs[(ngs.t == t) & (ngs.week <= w)]
                    a = a.merge(
                        ng[
                            [
                                ID,
                                "week",
                                "rush_yards_over_expected",
                                "rush_attempts",
                                "percent_attempts_gte_eight_defenders",
                            ]
                        ],
                        on=[ID, "week"],
                        how="left",
                        validate="m:1",
                    )
                    a["hybrid"] = (
                        a.rush_yards_over_expected.mul(a.n / a.rush_attempts).fillna(
                            a.dd
                        )
                        + a.rd
                        - a.dd
                    )
                    a["heavy"] = (
                        a.percent_attempts_gte_eight_defenders * a.rush_attempts
                    )
                    if t >= 2018:
                        h = (
                            pd.read_parquet(EXTRA / f"advstats_week_rush_{t}.parquet")
                            .query("game_type=='REG' and week<=@w")
                            .dropna(subset=["rushing_yards_before_contact"])
                        )
                        a = a.merge(
                            h.assign(player_id=h.pfr_player_id.map(pfr))[
                                [ID, "week", "carries", "rushing_yards_before_contact"]
                            ],
                            on=[ID, "week"],
                            how="left",
                        )
                        a["block"] = a.rushing_yards_before_contact - a.carries * 2.3
                    else:
                        a["block"] = a["carries"] = 0
                    g = a.groupby([ID, "team"])[
                        [
                            "n",
                            "dd",
                            "rd",
                            "yards",
                            "ex",
                            "hybrid",
                            "carries",
                            "block",
                            "heavy",
                            "rush_attempts",
                        ]
                    ].sum()
                    team = g.groupby(level=1).transform("sum") - g
                    g["context"] = team.hybrid / (40 + team.n)
                    g["blocking"] = team.block / (40 + team.carries)
                    for key in ["context", "blocking"]:
                        g[key] *= g.n
                    r = g.groupby(level=0).sum()
                    for key in ["dd", "rd", "hybrid", "context", "blocking", "ex"]:
                        r[key] /= r.n
                    r["boxes"] = r.heavy / r.rush_attempts.replace(0, np.nan)
                    record.append(
                        r[["ex", "dd", "rd", "hybrid", "context", "blocking", "boxes"]]
                        .assign(t=t, week=w, role_beta=adj)
                        .reset_index()
                    )
        if t <= 2025:
            xx = x.T @ x + (0 if xx is None else xx)
            xy = x.T @ y + (0 if xy is None else xy)
    hist = pd.concat(samples, ignore_index=True).query("t>=2016")
    rows = []
    for dims in [[ID, "t"], [ID, "t", "team"]]:
        for key in ["box", "stacked", "yards_gained", "expected", "diff"]:
            slope, se = within(hist, key, dims)
            rows.append(
                dict(
                    group="/".join(dims),
                    metric=key,
                    runs=hist[key].count(),
                    slope=slope,
                    lo=slope - 1.96 * se,
                    hi=slope + 1.96 * se,
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "volume.csv", index=False, float_format="%.6f")
    a = pd.read_parquet(EXTRA / "routes/inputs.parquet")
    a = a.merge(pd.concat(record), how="left", on=[ID, "t", "week"], validate="1:1")
    a.to_parquet(TMP / "input.parquet")
    print(
        a[a.name.isin(NAMES) & a.t.eq(2026)][
            [
                "name",
                "carries",
                "ypc",
                "ex",
                "dd",
                "rd",
                "hybrid",
                "context",
                "blocking",
                "boxes",
                "role_beta",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    prepare()
