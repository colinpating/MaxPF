"""Four one-step aging fits. Integrate over states instead of aging a fractional starter."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.special import expit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ktc"))
import one_method as om

from career_model import (
    Fitted,
    design,
    RULES,
    KNOTS,
    G,
    M,
    N,
    ACTIVE,
    VALUE,
    roll,
    sprinkle,
    state,
)

assert tuple(om.KNOTS) == KNOTS


def observations(seasons, meta, lg):
    """One exposure per active year plus one possible comeback after an absence."""
    key = RULES[lg]
    x = seasons.reset_index().query("season<=2025").copy()
    x["age"] = (
        (
            (
                pd.to_datetime(x.season.astype(str) + "-09-01")
                - pd.to_datetime(x.player_id.map(meta.birth_date), errors="coerce")
            ).dt.days
            / 365.25
        )
        .fillna(x.season - x.player_id.map(meta.rookie_season) + 22.98)
        .fillna(26)
    )
    x["m"] = x[key] / x.g - x.pos.map(om.LV[key])

    def follow(d):
        f = seasons.reindex(
            pd.MultiIndex.from_arrays([d.player_id, d.season + 1])
        ).fillna(0)
        d["nextg"] = f.g.to_numpy()
        d["nextm"] = f[key].to_numpy() / np.maximum(d.nextg, 1) - d.pos.map(om.LV[key])
        return d

    active = follow(x[x.season < 2025].copy())
    away = active[(active.nextg == 0) & (active.season < 2024)].copy()
    away["age"] += 1
    away["season"] += 1
    away["g"] = 0
    return pd.concat([active, follow(away)], ignore_index=True)


class Kernel(Fitted):
    def __init__(self, pairs, pos, lg, end, ridge):
        self.lv = om.LV[RULES[lg]][pos]
        self.typ = om.TYPICAL[pos]
        d = pairs[
            (pairs.pos == pos) & pairs.season.between(max(1999, end - 15), end - 1)
        ]
        assert d.season.max() == end - 1
        self.support = (len(d), d.player_id.nunique(), int((d.g > 0).sum()))
        x = design(d.g.values, d.m.values, d.age.values, self.lv, self.typ)
        g = d.nextg.to_numpy()
        m = d.nextm.to_numpy()
        cap = max(24.0, float(m.max()) + 1)
        self.co = [
            om.fit(x, y, w, q * ridge)
            for y, w, q in [
                ((g > 0) * 1.0, np.ones(len(g)), 4),
                ((g - 1) / 16, (g > 0) * 1.0, 3),
                ((m > 0) * 1.0, g / 12, 3),
                (m.clip(min=0) / cap, (m > 0) * g / 12, 1),
            ]
        ]
        self.cap = cap
        # A rookie has a projected annual PAR but no separate survival fit.
        # Use the distribution of observed positive seasons to split this expectation.
        positive = d[(d.g > 0) & (d.m > 0)]
        self.scale = (positive.m * positive.g).mean()
        self.rgames = positive.g.mean()
        self.base_share = len(positive) / max(1, (d.g > 0).sum())
        self.active_mean = d.loc[d.g > 0, "g"].mean()
