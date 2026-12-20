"""Reconstruct the dated prices and state inputs using the private retention archive."""

import inspect
import os
import pickle
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FIT = HERE.parent
Y = Path(os.environ["Y"]).resolve()
assert not any(
    (d / ".git").is_file() or (d / ".git/HEAD").is_file() for d in [Y, *Y.parents]
)
sys.path.insert(0, str(Path(os.environ["P"]) / "explore/payout"))
import retention_data as rd
from chain import om
from scipy.special import expit

# Require the original pricing engine from the paired source checkout.
for file in ("one_method.py", "career_model.py", "credibility.py"):
    assert (FIT / "ktc" / file).read_bytes() == (rd.K / file).read_bytes()


def capture(last, pos):
    coef = {}
    fn = rd.predict
    fit = om.fit

    def run(b, grid, t, *a, **kw):
        co = []

        def keep(*args):
            v = fit(*args)
            co.append(v)
            return v

        with patch.object(om, "fit", keep):
            f = fn(b, grid, t, *a, **kw)
        assert len(co) == 32
        # QB is first in chain.POS. Save the fitted margin cap too.
        for j, lg in enumerate(["sf", "1qb"]):
            c = np.array(co[j * 4 : j * 4 + 4])
            row = b[(b.t == t) & (b.pos == "QB")].iloc[:1].assign(h=1)
            m = f[
                (f.player_id == row.player_id.iloc[0]) & (f.lg == lg) & (f.h == 1)
            ].margin.iloc[0]
            scale = m / expit(om.design(row, om.RULE[lg][0], "QB") @ c[3])[0]
            coef[lg, t] = (c, scale)
        return f

    with patch.object(rd, "predict", run):
        args = rd.inputs(last, pos)
    return args, coef


def prepare(stage):
    if stage == "later":
        assert (HERE / "frozen.json").is_file()
    early = stage == "early"
    last = 2016 if early else 2025
    # Expose calibration parameters at assembly time without touching the producer.
    source = inspect.getsource(rd.assemble)
    source = source.replace("for t in range(first, last):", "for t in dates:")
    source = source.replace(
        "        if slots is not None",
        "        record(lg,t,k,c,cfg)\n        if slots is not None",
    )
    source = source.replace("3 if broad else 2", "4 if broad else 2").replace(
        "first - 2 if broad", "first - 3 if broad"
    )
    source = source.replace(
        "full = np.column_stack([full, nfl[a.index, 4]])",
        "full = np.column_stack([full, nfl[a.index, 4-(t-entry==3):]])",
    )
    pars = {}
    for pos in om.POS if early else ["QB"]:
        print("reconstruction", stage, pos, flush=True)
        args, coef = capture(last, pos)

        def record(lg, t, k, c, cfg, coef=coef, pos=pos):
            if pos == "QB":
                pars[lg, t] = (*coef[lg, t], k, c[pos], cfg)

        ns = dict(vars(rd), dates=[2015] if early else range(2016, 2025), record=record)
        exec(source, ns)  # noqa: S102 - instrument the trusted local historical price builder
        result = []
        for lg in ("sf", "1qb"):
            data = ns["assemble"](lg, last, *args, pos=pos, broad=True)
            if early:
                data = data[data.pos.eq(pos)].copy()
                prices = lambda k, data=data: (
                    data[[k + str(j) for j in range(5)]].values
                )
                data["mark"] = (
                    prices("n")
                    + data.weight.values[:, None] * (prices("p") - prices("n"))
                ) @ rd.W
                result.append(data[["lg", "player_id", "mark"]])
        if early:
            pd.concat(result).to_parquet(Y / f"2015-{pos}.parquet")
    if early:
        args, coef = capture(2015, "QB")

        def record(lg, t, k, c, cfg):
            pars[lg, t] = (*coef[lg, t], k, c["QB"], cfg)

        ns = dict(vars(rd), dates=range(2008, 2015), record=record)
        exec(source, ns)  # noqa: S102 - instrument the trusted local historical price builder
        for lg in ("sf", "1qb"):
            ns["assemble"](lg, 2015, *args, pos="QB", broad=True)
    with (Y / f"{stage}.pkl").open("wb") as f:
        pickle.dump(pars, f)


if __name__ == "__main__":
    prepare(sys.argv[1])
