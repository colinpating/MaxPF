"""Provisional starter forecast and job retention. Only update exposure, before PAR and career pricing."""

import numpy as np
import pandas as pd
from scipy.special import expit, logit

from .medical import unavailable
from .roles import features, predict


def enabled(week):
    """Release policy shared with the incumbent audit. Shadow jobs run at every cut."""
    return week >= 14


def forecast(raw, season, week):
    if not enabled(week):
        return None
    f, labels = features(season, week, raw, live=True)
    p = predict(f, labels, season, penalties=(2,))
    reserve, out = unavailable(raw, season, week)
    p["medical"] = p.player_id.isin(reserve | set(out))
    # Shape the games curve only. Never multiply the payout by opening odds.
    first = p[p.h.eq(1)].set_index("player_id")
    p["retained"] = retention(
        p.direct2,
        p.player_id.map(first.direct2),
        p.player_id.map(first.opener2),
        p.starts,
        p.recent_n,
    )
    return p.set_index(["player_id", "h"])


def retention(games, first, opener, starts, recent_n):
    """Restore part of the decline only where the starter has held the job."""
    credit = np.minimum(1, starts / 12) * opener**3
    return games + np.where(recent_n >= 3, credit * np.maximum(0, first - games), 0)


def exposure(play, games, target):
    """Use one common change in both logits. Missing targets keep the exact incumbent."""
    i = np.isfinite(target)
    play, games = play.copy(), games.copy()
    p, q = logit(play[i]), logit(games[i])
    lo, hi = np.full_like(p, -30.0), np.full_like(p, 30.0)
    for _ in range(48):
        x = (lo + hi) / 2
        low = expit(p + x) * (1 + 16 * expit(q + x)) < target[i]
        lo = np.where(low, x, lo)
        hi = np.where(low, hi, x)
    play[i], games[i] = expit(p + x), expit(q + x)
    np.testing.assert_allclose(play[i] * (1 + 16 * games[i]), target[i], atol=1e-8)
    return play, games


def apply(te, play, games, jobs, diagnostics):
    j = jobs.reindex(pd.MultiIndex.from_frame(te[["player_id", "h"]])).set_axis(
        te.index
    )
    young = te.exp.between(0, 2)
    target = j.retained.where(young & j.medical.eq(False)).values
    prev = play * (1 + 16 * games)
    play, games = exposure(play, games, target)
    if diagnostics is not None:
        diagnostics.append(
            te[["player_id", "h"]].assign(
                old_games=prev,
                expected_games=play * (1 + 16 * games),
                opener=j.opener2,
                recent=j.recent,
                starts=j.startcount,
                medical=j.medical,
                provisional=np.isfinite(target),
            )[young]
        )
    return play, games
