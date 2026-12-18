"""Evaluate snake rates trained before each real season on actual rosters."""

import pandas as pd
from compare import OUT, SETS, compare, names, om


def main():
    rows = []
    for lg in ["sf", "1qb"]:
        train = pd.read_csv(OUT / f"{lg}_base.csv")
        for mode in ["exact", "mix"] + ([] if lg == "sf" else ["league", "mixleague"]):
            d = pd.read_csv(OUT / f"{lg}_{mode}.csv")
            d["v"] = d.payout * 100
            for n in names:
                L = SETS[n][om.RULE[lg][0]]
                x = (train.pts - train.g * train.pos.map(L)).clip(lower=0)
                z = (d.pts - d.g * d.pos.map(L)).clip(lower=0)
                for year in d.season.unique():
                    past = train.season < year
                    k = 100 * (x[past] @ train.payout[past]) / (x[past] @ x[past])
                    d.loc[d.season == year, n] = z[d.season == year] * k
            for label, a in [("all", d), *d.groupby("season")]:
                rows.append(compare(a, lg, mode + " " + str(label)))
    pd.DataFrame(rows).to_csv(OUT / "real_scores.csv", index=False)


if __name__ == "__main__":
    main()
