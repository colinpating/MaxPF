"""Estimate pass-play opportunities from public weekly data. No PFF or route totals."""

from pathlib import Path
import numpy as np
import pandas as pd
from fit.rb_efficiency.panel import RAW, EXTRA, PBP, ID, weekly

CACHE = EXTRA / "routes"
OUT = Path(__file__).with_name("routes")
GAME = ["game_id", "team"]
KEY = [ID, "t", "week"]


def season(t, mapping, raw=None, cut=None):
    """Keep offensive snaps even on days with no touches."""
    cut = cut if cut is not None else 17 if t == 2025 else 15 if t == 2026 else 14
    snap = pd.read_parquet((raw or (CACHE if t == 2026 else RAW)) / f"snap_counts_{t}.parquet")
    snap = snap[
        (snap.game_type == "REG") & snap.week.le(cut) & (snap.offense_snaps > 0)
    ].copy()
    snap["team"] = snap.team.replace({"OAK": "LV", "SD": "LAC", "STL": "LA"})
    snap[ID] = snap.pfr_player_id.map(mapping)
    stats = weekly(t, raw, cut)
    backs = stats[stats.position == "RB"]
    snap = snap[snap.player_id.isin(backs.player_id) | snap.position.eq("RB")].dropna(
        subset=[ID]
    )
    # Join on team and week rather than game timestamp labels.
    keys = [ID, "week", "team"]
    q = (
        snap[keys + ["game_id", "offense_snaps"]]
        .merge(
            backs[keys + ["targets", "receiving_yards", "carries"]],
            on=keys,
            how="left",
            validate="1:1",
        )
        .fillna(0)
    )
    plays = pd.read_parquet(
        (raw or (EXTRA if t == 2026 else PBP)) / f"play_by_play_{t}.parquet",
        columns=[
            "game_id",
            "posteam",
            "play_id",
            "week",
            "season_type",
            "play_type",
            "qb_dropback",
        ],
    )
    plays = plays[
        (plays.season_type == "REG")
        & plays.week.le(cut)
        & plays.play_type.isin(["pass", "run"])
    ].rename(columns={"posteam": "team"})
    plays["drop"] = plays.qb_dropback.eq(1)
    rates = plays.groupby(GAME)["drop"].agg(total="size", passes="sum").reset_index()
    q = q.merge(rates, on=GAME, how="left", validate="m:1")
    assert q.total.notna().all(), q[q.total.isna()][GAME].head()
    if raw is None and 2016 <= t <= 2025:
        # Postseason releases are labels for validating the proxy, never same-year features.
        z = pd.read_parquet(
            CACHE / f"pbp_participation_{t}.parquet",
            columns=["nflverse_game_id", "play_id", "offense_players"],
        ).rename(columns={"nflverse_game_id": "game_id"})
        s = plays.merge(z, on=["game_id", "play_id"], validate="1:1")
        s = s[s.offense_players.str.count(";").eq(10)]
        s[ID] = s.offense_players.str.split(";")
        on = s[GAME + [ID, "drop"]].explode(ID)
        on = on[on.player_id.isin(q.player_id)]
        on = (
            on.groupby(GAME + [ID])["drop"].agg(seen="size", actual="sum").reset_index()
        )
        q = q.merge(on, on=GAME + [ID], how="left", validate="1:1")
    return q.assign(t=t)


def design(a):
    baseline = a.passes / a.total
    share = a.offense_snaps / a.total
    handoffs = a.carries / a.offense_snaps
    # A back cannot run a route while taking a handoff. Share of non-RB
    # carries left off the field and weekly deployment help adjust team rates.
    other = (a.total - a.passes - a.carries) / a.total
    X = np.column_stack(
        [
            np.ones(len(a)),
            baseline - 0.6,
            share - 0.5,
            handoffs - 0.25,
            other - 0.25,
            share * handoffs,
            share * (baseline - 0.6),
            handoffs * (baseline - 0.6),
        ]
    )
    return baseline.to_numpy(), X


def opportunities(q):
    base, X = design(q)
    estimate = base.copy()
    valid = q.seen.notna() & (
        (q.seen - q.offense_snaps).abs() <= np.maximum(2, 0.12 * q.offense_snaps)
    )
    for t in sorted(q.t.unique()):
        prior = valid & (q.t < t) & (q.week <= 14)
        if not prior.any():
            continue
        u = X[prior]
        lhs = u.T * q.loc[prior, "offense_snaps"].values
        y = q.loc[prior, "actual"] / q.loc[prior, "offense_snaps"] - base[prior]
        coef = np.linalg.solve(lhs @ u + 200 * np.eye(X.shape[1]), lhs @ y)
        now = q.t.eq(t)
        estimate[now] += X[now] @ coef
    upper = (1 - q.carries / q.offense_snaps).clip(lower=0)
    v = q.assign(
        simple=q.offense_snaps * base,
        routes=np.maximum(q.targets, q.offense_snaps * np.clip(estimate, 0, upper)),
        valid=valid,
    )
    return v


def collect(q, w):
    cols = ["offense_snaps", "simple", "routes", "targets", "receiving_yards"]
    a = (
        q[q.week <= w]
        .groupby([ID, "t"])[cols]
        .sum()
        .rename(columns={"targets": "paired", "receiving_yards": "yards"})
    )
    return a.assign(week=w).reset_index()


def validate(q, panel):
    valid = q[q.valid & (q.week <= 14)]
    actual = (
        valid.groupby([ID, "t"])[["actual", "routes", "simple"]].sum().reset_index()
    )
    a = actual.merge(panel[panel.week.eq(14)][[ID, "t"]], on=[ID, "t"], validate="1:1")
    rows = []
    for label, g in [
        ("all", a),
        ("2017-22", a[a.t.between(2017, 2022)]),
        ("2023-25", a[a.t >= 2023]),
        *a.groupby("t"),
    ]:
        for key in ["simple", "routes"]:
            err = g[key] - g.actual
            rows.append(
                [
                    label,
                    key,
                    len(g),
                    g.actual.mean(),
                    err.mean(),
                    err.abs().mean(),
                    np.sqrt((err**2).mean()),
                    g[key].corr(g.actual),
                ]
            )
    pd.DataFrame(
        rows, columns="years version n observed bias mae rmse correlation".split()
    ).to_csv(OUT / "validation.csv", index=False, float_format="%.5f")


def build():
    OUT.mkdir(exist_ok=True)
    players = (
        pd.read_parquet(RAW / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
    )
    mapping = players.dropna(subset=["pfr_id"]).set_index("pfr_id").gsis_id
    q = opportunities(
        pd.concat([season(t, mapping) for t in range(2013, 2027)], ignore_index=True)
    )
    q.to_parquet(CACHE / "snaps.parquet", index=False)
    panel = pd.read_parquet(EXTRA / "panel.parquet")
    validate(q, panel)
    v = pd.concat([collect(q, w) for w in (14, 15, 17)])
    d = panel.merge(v, how="left", on=KEY, validate="1:1")
    assert len(d) == len(panel)
    d["routes"] = d.routes.fillna(0)
    d["yprr"] = d.yards / d.routes.replace(0, np.nan)
    d["tprr"] = d.paired / d.routes.replace(0, np.nan)
    d.to_parquet(CACHE / "inputs.parquet", index=False)
    print(
        d[d.week != 17]
        .groupby("t")
        .agg({"player_id": "size", "yprr": "count", "targets": "sum", "paired": "sum"})
    )
    print(
        d.loc[
            (d.t == 2026) & d.pick.isin([6, 60, 108, 116]),
            ["name", "offense_snaps", "simple", "routes", "tprr", "yprr"],
        ]
    )


if __name__ == "__main__":
    build()
