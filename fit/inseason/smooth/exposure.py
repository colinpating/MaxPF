"""Change only the mass assigned to historical contributors, with the cut fixed."""

import pandas as pd

from fit.inseason.guard_report import metrics
from fit.inseason.smooth.clocks import blended, path
from fit.inseason.smooth.forecast import CHOICE, OUT, S, om, price, selected
from fit.inseason.smooth.train import read, train


def check(w):
    earlier = read(w - 1)
    later = read(w)
    index = ["player_id", "t"]
    a = later.merge(
        earlier[index + ["g", "prev"]].assign(old_count=earlier.g + earlier.prev)[
            index + ["old_count"]
        ],
        on=index,
        validate="1:1",
    )
    assert len(a) == len(earlier)
    train(a, "cut", [2], "cut99")
    from fit.inseason.smooth.choose import params

    params.cache_clear()
    rows = []
    for lg in om.RULE:
        z = pd.read_parquet(S / f"z-{lg}-{w}.parquet")
        assert all(p["B"] == "cut2" for c in CHOICE.values() for p in c.values())
        weight = path(z, w - 1, False)
        z["old"] = blended(
            z, price(z, selected(z.assign(w=99), lg, "B"), lg, w), weight
        )
        z["new"] = blended(z, price(z, selected(z, lg, "B"), lg, w), weight)
        for label, g in [("2015-25", z[z.t <= 2025]), ("today", z[z.t == 2026])]:
            row = metrics(g, "B training exposure", "old", "new")
            case = g[(g.name == "Patrick Mahomes") & (g.t == 2021)]
            if len(case):
                row.update(
                    mahomes_before=case.old.iat[0], mahomes_after=case.new.iat[0]
                )
            rows.append(dict(lg=lg, w=w, era=label, **row))
    return rows


if __name__ == "__main__":
    pd.DataFrame(check(1) + check(4)).to_csv(
        OUT / "weight.csv", index=False, float_format="%.6f"
    )
