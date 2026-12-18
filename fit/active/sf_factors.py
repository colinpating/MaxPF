"""Separate the two pieces of the trained correction on unseen histories."""

import pandas as pd
from sf_gap import F, convert, evaluate
from sf_mechanism import future


def run():
    rows = []
    for j, (_, h, _, p) in enumerate(future()):
        q = convert(p)
        for k in ["rho0.2", "move:0.1:0.4", "bench-3", "bench3"]:
            a = evaluate(q, kind=k)
            rows.append({"history": j, "method": k, **a})
    pd.DataFrame(rows).to_csv(F / "factors.csv", index=False)


if __name__ == "__main__":
    run()
