"""Keep marginal payouts on the validation histories locally for the 2021 cross-check."""

import copy

import numpy as np
import pandas as pd
from panel import raw
from sf_direct import F, convert, exposure, future, initial
from sf_gap import core, evaluate


def run():
    labels = []
    checks = []
    families = {}
    for add, sample in [(False, initial), (True, future)]:
        for _, h, test, p in sample():
            if not test:
                continue
            q = convert(p)
            family = families.setdefault(h, len(families))
            labels.append(
                pd.DataFrame(
                    {
                        "history": family,
                        "extra": add,
                        "season": p.y,
                        "pid": q.pid[q.test],
                        "v": exposure(q) / 37,
                    }
                )
            )
            if not add:
                continue
            loc = core(q.lg, q.y)[1]["loc"]
            rec = np.zeros_like(q.pts)
            rec[:, loc] = q.source.rec
            projected = raw(p.y)[3]["rec"]
            for key, inc in [("full", 0.5), ("noTE", -0.50)]:
                m = copy.copy(q)
                bump = inc * (q.p == 3) if key == "noTE" else inc
                m.pts = q.pts + bump * rec
                m.exp = q.exp + bump * projected
                m.prep()
                checks.append(
                    {
                        "history": family,
                        "season": p.y,
                        "method": key,
                        "real": evaluate(m, own=m.own)["rate"],
                        "clean": evaluate(m)["rate"],
                    }
                )
    pd.concat(labels).to_parquet(F / "observed.parquet", index=False)
    pd.DataFrame(checks).to_csv(F / "scoring.csv", index=False)


if __name__ == "__main__":
    run()
