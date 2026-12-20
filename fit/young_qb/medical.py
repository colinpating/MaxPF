"""Use only the current weekly roster and the most recent team game through the cut."""

from pathlib import Path

import pandas as pd

# Injury and non-football reserve codes from fit.history. Do not infer a
# medical absence from a healthy scratch, suspension or practice squad stint.
MEDICAL_RESERVE = {"RES", "PUP", "RSR", "RSN"}


def unavailable(raw, season, week):
    root = Path(raw)

    def read(prefix):
        return pd.read_parquet(
            root / f"{prefix}_{season}.parquet", filters=[("week", "<=", week)]
        )

    r = read("roster_weekly")
    r = r[r.week == week]
    reserve = set(r.loc[r.status.isin(MEDICAL_RESERVE), "gsis_id"].dropna())
    if not (root / f"injuries_{season}.parquet").exists():
        return reserve, {}
    games = pd.read_parquet(
        root / "sched.parquet",
        filters=[
            ("season", "=", season),
            ("game_type", "=", "REG"),
            ("week", "<=", week),
        ],
    )
    games = games[games.home_score.notna()]
    latest = (
        games.melt(id_vars=["week"], value_vars=["home_team", "away_team"])
        .groupby("value")
        .week.max()
    )
    inj = read("injuries")
    out = inj[(inj.week == inj.team.map(latest)) & inj.report_status.eq("Out")].dropna(
        subset=["gsis_id"]
    )
    return reserve, dict(zip(out.gsis_id, out.report_primary_injury.fillna("injury")))
