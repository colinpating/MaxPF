"""Split W1/W4 clock moves further. Restrict only the fit's training membership."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fit.inseason.all_clock import attach, endpoints, quote, sources
from fit.inseason.calendar_fit import ROOT, capture, om
from fit.inseason.guard_report import metrics, transitions


def main():
    base = transitions(True)
    cur, names, board = sources()
    stats = om.weekly()
    stats = stats[(stats.season < 2026) | (stats.week <= 14)]
    result = []
    for w in (1, 4):
        with patch.object(om, "weekly", lambda: stats):
            before, _ = om.panel(w - 1, cur, expanded=True)
            b, whole = om.panel(w, cur, expanded=True, prospects=board)
            with patch.object(om, "NOW", 2025):
                extra, _ = om.panel(w, cur.iloc[:0], expanded=True)
        z = pd.concat(
            [b[b.t.ge(2015) & b.h.eq(1)], extra[(extra.t == 2025) & (extra.h == 1)]],
            ignore_index=True,
        )
        z["name"] = z.player_id.map(names)
        for lg in om.RULE:
            panel = attach(z, lg, w)
            # Change exposure and recency only, retaining old calibration and the old NFL fit.
            with np.load(ROOT / f"fit{w - 1}.npz") as frozen:
                feature = quote(panel, endpoints(panel, lg, w, frozen, None), w - 1)
            old = before[before.g + before.prev >= 4]
            common = b.merge(
                old[["t", "player_id", "h"]], on=["t", "player_id", "h"], validate="1:1"
            )
            assert len(common) == len(old)
            with np.load(ROOT / f"fit{w}.npz") as params:
                # Relearn the correction too. Unchanged support makes the cap insensitive
                # to the cut, but recompute it to match this particular sample.
                restricted = dict(params)
                fits, beta = capture(common, lg, om.rate(whole, lg))
                restricted[lg + "beta"] = [beta[p] for p in om.POS]
                for t, co in fits.items():
                    tr = common[common.t + common.h < t]
                    code = om.RULE[lg][0]
                    m = tr["total" + code] / np.maximum(tr.games, 1) - tr.pos.map(
                        om.LV[code]
                    )
                    restricted[lg + str(t) + "cap"] = (
                        (m.groupby(tr.pos).max() + 1).clip(lower=24).loc[om.POS].values
                    )
                    restricted[lg + str(t)] = co
                same = quote(panel, endpoints(panel, lg, w, restricted, None), w - 1)
            x = base[(base.w == w) & (base.lg == lg)]
            q = x.merge(
                panel[["player_id", "t"]].assign(feature=feature, same=same),
                on=["player_id", "t"],
                validate="1:1",
            )
            assert len(q) == len(x) == len(panel)
            for now, d in q.groupby(q.t == 2026):
                for a, k, n in [
                    ("old", "feature", "recency and availability"),
                    ("feature", "same", "same cohort refit"),
                    ("same", "before_job", "training eligibility"),
                ]:
                    result.append(
                        dict(
                            lg=lg,
                            week=w,
                            era="2026" if now else "2015-25",
                            **metrics(d, n, a, k),
                        )
                    )
            x = q[
                q.name.isin(
                    ["Patrick Mahomes", "Le'Veon Bell", "Puka Nacua", "Trey McBride"]
                )
                & q.t.isin([2016, 2021, 2023, 2026])
            ]
            print(
                lg,
                w,
                x[["name", "t", "old", "feature", "same", "before_job", "price"]]
                .round(2)
                .to_string(index=False),
                flush=True,
            )
    pd.DataFrame(result).to_csv(
        Path(__file__).with_name("refit_check.csv"), index=False, float_format="%.6f"
    )


if __name__ == "__main__":
    main()
