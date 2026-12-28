"""The annual NFL quotes used by the roster, market comparison and release archive."""

import numpy as np
import pandas as pd

MIN_GAMES = 4


def read(path, years):
    frame = pd.read_csv(path, float_precision="round_trip")
    cols = [f"t{year}" for year in years]
    if len(cols) != 5 or list(frame.filter(regex=r"^t20\d\d$")) != cols:
        raise ValueError("Unexpected price horizon")
    if frame.player_id.isna().any() or not frame.player_id.is_unique:
        raise ValueError("Ambiguous NFL identity")
    games = frame[["g", "g_prev"]].to_numpy()
    if not np.isfinite(games).all() or (games < 0).any():
        raise ValueError("Invalid game count")
    eligible = (frame.g + frame.g_prev >= MIN_GAMES) | frame.prior_weight.notna()
    # 'old' is retained only as the archive's marker for an unpriced identity.
    if not frame.method.eq(np.where(eligible, "one", "old")).all():
        raise ValueError("Unexpected player price eligibility")
    prices = frame.loc[eligible, cols].to_numpy()
    if not np.isfinite(prices).all() or (prices < 0).any():
        raise ValueError("Invalid annual price")
    if frame.loc[~eligible, cols].notna().any().any():
        raise ValueError("Unpriced player has annual amounts")
    for h in (3, 5):
        frame[f"title{h}"] = frame[cols[:h]].sum(axis=1, min_count=h)
    return frame
