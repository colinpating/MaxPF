"""Post-selection role checks. No setting or eligibility depends on these splits."""

import numpy as np
import pandas as pd
from book import W, arr, weights
from confirm import SETTINGS
from reasons import HOME, LEAGUES, panel, prediction, weekly


def report(lg):
    d, _ = panel("later", lg)
    a = d[d.year.eq(1) & d.entry.le(2023)].copy()
    histories = weekly()
    first = histories[(histories.season == histories.entry) & (histories.week <= 14)]
    last = first.sort_values("week").groupby("player_id").tail(4)
    normal = last.reason.eq("normal").groupby(last.player_id).sum()
    a["regular"] = a.player_id.map(normal).ge(3)
    a["live"] = arr(a, "base")[:, :2] @ W[:2] * 37
    a["shadow"] = prediction(a, SETTINGS)[:, :2] @ W[:2] * 37
    a["earned"] = arr(a, "cash")[:, :2] @ W[:2] * 37
    for pos, d in a.groupby("pos"):
        high = d.tier.le(2)
        blocked = d.blocked.ge(4)
        masks = {
            "early_blocked": high & blocked,
            "early_other": high & ~blocked,
            "early_blocked_now_regular": high & blocked & d.regular,
            "early_blocked_not_regular": high & blocked & ~d.regular,
            "early_injured": high & d.injured.ge(4),
            "late_blocked": ~high & blocked,
            "late_played_below": ~high & d.g.ge(8) & d.pg.le(0),
        }
        if pos == "QB":
            masks["first_sitters"] = d.tier.eq(1) & d.g.le(3)
        for name, mask in masks.items():
            g = d[mask].reset_index(drop=True)
            if not len(g):
                continue
            margin = (g.earned - g.live).values
            wc, wp = weights(g)

            def ci(w, m=margin):
                return np.quantile(w[1:] @ m, [0.025, 0.975])

            lo, hi = ci(wc) if g.entry.nunique() > 1 else (np.nan, np.nan)
            plo, phi = ci(wp)
            yield {
                "lg": lg,
                "pos": pos,
                "group": name,
                "n": len(g),
                "classes": g.entry.nunique(),
                "live": g.live.mean(),
                "shadow": g.shadow.mean(),
                "earned": g.earned.mean(),
                "mean": margin.mean(),
                "median": np.median(margin),
                "wins": sum(margin > 0),
                "without_two_largest": np.sort(margin)[:-2].mean()
                if len(g) > 2
                else np.nan,
                "equal_class": wc[0] @ margin,
                "class_lo": lo,
                "class_hi": hi,
                "player_lo": plo,
                "player_hi": phi,
            }


if __name__ == "__main__":
    pd.DataFrame([r for lg in LEAGUES for r in report(lg)]).to_csv(
        HOME / "context.csv", index=False, float_format="%.4f"
    )
