"""Apply the frozen market gate. A positive association cannot substitute for trades."""

import pandas as pd

from panel import HOME, save

KEY = ["market", "lg", "pool", "h"]


def screen(early, late):
    def primary(d, split, source="base"):
        rows = d[d.split.eq(split) & d.source.eq(source) & d.rule.eq("swap")]
        assert not rows.duplicated(KEY).any()
        return rows.set_index(KEY)

    common = [
        "anchors",
        "peers",
        "years",
        "anchor_years",
        "support",
        "usd",
        "usd_lo",
        "usd_hi",
    ]
    a = primary(early, "discover")[common + ["q"]]
    z = primary(late, "confirm")[common]
    assert len(a) == 16 and a.index.equals(z.index)
    r = a.add_prefix("early_").join(z).reset_index()
    captures = primary(late, "confirm", "capture").usd.rename("capture_usd")
    r = r.join(captures, on=KEY)
    eligible = (
        r.early_support
        & r.early_q.le(0.05)
        & r.support
        & (r.market.ne("KTC") | (r.capture_usd * r.usd).gt(0))
    )
    r["pass_format"] = eligible & r.early_usd.gt(0) & r.usd_lo.gt(0)
    r["opposite"] = eligible & r.early_usd.lt(0) & r.usd_hi.lt(0)
    g = r.groupby(["market", "pool", "h"])
    wins = g.pass_format.transform("sum")
    r["grade"] = wins.map({0: "Low", 1: "Medium", 2: "High"})
    if r.opposite.any():
        r["grade"] = "Withdrawn"
    return r


if __name__ == "__main__":
    table = screen(
        pd.read_csv(HOME / "market-discover.csv"),
        pd.read_csv(HOME / "market-confirm.csv"),
    )
    print(table.grade.value_counts())
    save(table, "screen")
