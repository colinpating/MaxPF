"""Recover live NFL-only annual PAR at each historical origin, never future games."""

import sys
from pathlib import Path
from unittest.mock import patch
from fit.rb_efficiency.panel import pd, np, EXTRA, ID, PAR

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ktc"))
import one_method as om


def games_at_cut(train, now):
    # First two factors of one_method.project, before the QB-only jobs rule.
    tr = train.copy()
    w = 1 / tr.groupby([ID, tr.t + tr.h]).h.transform("size").values
    g = tr.games.values
    x = om.design(tr, "100", "RB")
    q = om.design(now, "100", "RB")
    alive = om.expit(q @ om.fit(x, (g > 0) * 1.0, w, 4))
    count = om.expit(q @ om.fit(x, (g - 1) / 16, w * (g > 0), 3))
    return (
        now[[ID, "h"]]
        .assign(g=alive * (1 + 16 * count))
        .pivot(index=ID, columns="h", values="g")
    )


def frozen():
    records = []
    # W14 is available from every original stat file, including the dummy
    # current-year panel. No later season in the forecast fit.
    cur = pd.read_csv(Path(om.K) / "current/dynasty_title.csv")
    b, whole = om.panel(14, cur, expanded=True)
    b = b[b.pos.eq("RB")].copy()
    for t in range(2016, 2025):
        train = b[(b.t + b.h < t) & (b.g + b.prev >= 4)]
        z = b[(b.t == t) & (b.h == 1)].copy()
        assert len(z) > 0
        now = pd.concat([z.assign(h=h) for h in (1, 2, 3)])
        now[["games", "total100", "total50"]] = np.nan
        counts = games_at_cut(train, now)
        counts.columns = ["g1", "g2", "g3"]
        for lg in PAR:
            with patch.object(om, "POS", ["RB"]), patch.object(om, "NOW", t):
                pred = om.project(pd.concat([train, now], ignore_index=True), lg, t)
                rate = om.rate(whole[whole.index.get_level_values("season") < t], lg)
                beta = om.discounts(train, lg, rate).get("RB", 0) if t >= 2017 else 0.0
            pred.columns = ["live1", "live2", "live3"]
            records.append(
                pred.join(counts)
                .assign(t=t, lg=lg, rate=rate * 37, beta=beta)
                .reset_index()
            )
    pd.concat(records).to_parquet(EXTRA / "base.parquet", index=False)


if __name__ == "__main__":
    frozen()
