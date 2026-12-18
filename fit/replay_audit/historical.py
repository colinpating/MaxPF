"""Sensitivity to SF's actual 2025 TE premium including the 2015-24 training labels."""

import pandas as pd
from drafts import simulate
from engine import PATH
from score import data, estimates, evaluate, price

if __name__ == "__main__":
    train = {}
    for m, w in [("base", 0.0), ("fix", float((PATH / "weight").read_text()))]:
        for y in range(2015, 2026):
            simulate("premium", y, 150, w, m)
        train[m] = data(m, "premium", range(2015, 2025))
    cohort = data("base", "premium", [2025])
    pred = price(cohort, train, "sf")
    rows = []
    for truth in ["exact", "mix", "starters", "starters_mix"]:
        obs = data(truth, "premium", [2025])
        pd.testing.assert_frame_equal(obs[cohort.columns[:7]], cohort.iloc[:, :7])
        rows.extend(evaluate("premium", truth, obs, pred))
    pd.DataFrame(rows).to_csv(PATH / "historical.csv", index=False)
    print([estimates(t, "sf")["k"] for t in train.values()])
