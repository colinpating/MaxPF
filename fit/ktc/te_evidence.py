"""Provisional partial replacement of calendar evidence. See fit/young_qb/SECOND.md."""

from pathlib import Path

import numpy as np
import pandas as pd


def fade(weight, pick, units, week, exp=0):
    # Turn the correction on gradually. Only Week 14 was validated.
    if not 0 <= week <= 18:
        raise ValueError("Invalid week")
    capital = (np.clip(np.asarray(pick, float), 1, 300) / 100) ** -0.25
    if not np.isfinite(capital + units).all() or np.any(units < 0):
        raise ValueError("Invalid draft capital or opportunities")
    snap_prior = 1 / (1 + 128 * units * capital)
    # Never reward a lack of appearances. Do not restart the rookie ramp in year two.
    progress = np.where(np.asarray(exp) == 0, min(1, week / 14), 1.0)
    return weight + 0.5 * progress * np.minimum(0, snap_prior - weight)


def evidence(raw, ids, entry, season, week):
    root = Path(raw)
    meta = pd.read_parquet(
        root / "players.parquet", columns=["gsis_id", "pfr_id"]
    ).dropna()
    mapping = meta.drop_duplicates("pfr_id", keep=False).set_index("pfr_id").gsis_id
    units = np.zeros(len(ids))
    for t in range(int(entry.min()), season + 1):
        cut = week if t == season else (16 if t <= 2020 else 17)
        stats = pd.read_parquet(
            root / f"stats_player_week_{t}.parquet",
            filters=[("season_type", "=", "REG"), ("week", "<=", cut)],
            columns=["player_id", "carries", "targets"],
        )
        u = (
            (stats.carries.fillna(0) + stats.targets.fillna(0))
            .groupby(stats.player_id)
            .sum()
        )
        proxy = ids.map(u).fillna(0) / 80
        path = root / f"snap_counts_{t}.parquet"
        if path.exists():
            s = pd.read_parquet(
                path,
                filters=[("game_type", "=", "REG"), ("week", "<=", cut)],
                columns=["offense_snaps", "pfr_player_id"],
            )
            snaps = s.offense_snaps.groupby(s.pfr_player_id.map(mapping)).sum()
            proxy = (ids.map(snaps) / 700).fillna(proxy)
        units += np.where(entry <= t, proxy, 0)
    return units
