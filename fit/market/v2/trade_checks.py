"""Additional breakouts for trade_compare. No changes to the fitted decision rule."""

import numpy as np
import pandas as pd

from trade_compare import balance, bounds, side, tune, voter
from trade_logic import OUT, FORMATS


def orient(x, lg, label):
    """Compare what the single earned with the margin it was quoted at."""
    out = []
    for name in ["model", "dp", "cash", "model_net"]:
        g = x[x[name].notna()]
        v = g.fewer * (g[name] - g.price)
        out.append(
            dict(
                label=label,
                format=lg,
                target=name,
                n=len(g),
                raw=v.mean(),
                gap=balance(g, g.fewer * g.price),
                **dict(zip(["error", "ylo", "yhi", "hlo", "hhi", "omit"], bounds(g, v)))
            )
        )
    return out


def run():
    d = pd.read_pickle(OUT / "logic.pkl")
    choice = tune(d)
    extra = []
    for lg in FORMATS:
        real = d[~d.alt & d.lg.eq(lg) & d.flag.eq("verified")].copy()
        real["tuned"] = voter(real, *choice)
        alt = d[d.alt & d.lg.eq(lg) & d.model.notna()]
        print(lg, real.root.nunique(), "league histories")
        print(
            "missing eligible legs",
            real.blanks.sum(),
            "all incl picks",
            real.slots.sum(),
        )
        print("pick lag flips", sum(real.old * real.price < 0))
        print(
            "current lineup vs old time horizon", sum(real.old * real.desk.round(7) < 0)
        )
        print(
            "per team",
            sum(real.price * side(real.desk0) < 0)
            + sum(real.price * side(real.desk1) > 0),
        )
        for name, x in [
            ("original", real[real.consol]),
            ("later", real[real.consol & (real.year >= 2024)]),
            ("players", real[real.pure]),
            ("closest", alt),
        ]:
            extra.extend(orient(x, lg, name))
        late = real[real.year >= 2024]
        for name, g in [
            ("cuts", late[late.cut.abs() > 0.01]),
            ("no cut", late[late.cut.abs() <= 0.01]),
            ("players", late[~late.anypick]),
            ("picks", late[late.anypick]),
            ("fixed", late[late.old * late.price > 0]),
        ]:
            print(
                name,
                len(g),
                [
                    round(balance(g, g[k] * (side(g.tuned) - side(g.price)) / 2), 2)
                    for k in ["model", "dp", "cash"]
                ],
            )
        rev = real[side(real.price) * side(real.desk) < 0]
        for field in ["cash", "model", "dp"]:
            print(
                "price wins",
                field,
                np.round(bounds(rev, (1 + side(rev.price) * side(rev[field])) / 2), 3),
            )
        for k in ["model", "dp", "cash"]:
            changed = late[(side(late.price) != side(late.tuned))]
            print(
                "hit",
                k,
                len(changed),
                int(sum(changed.price * changed[k] > 0)),
                int(sum(changed.tuned * changed[k] > 0)),
            )
    pd.DataFrame(extra).round(4).to_csv(OUT / "consolidation.csv", index=False)


if __name__ == "__main__":
    run()
