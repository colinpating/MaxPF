"""Run only the pre-recorded fallback and the original B on the paired QB archive."""

import numpy as np
import pandas as pd
from medical import unavailable
from pricing import FORMATS, HERE, Panel
from roles import RAW
from score import RULES, USE, frame, stats


def run():
    output = []
    exclusions = {}
    for t in range(2016, 2025):
        r, i = unavailable(RAW, t, 14)
        exclusions[t] = r | set(i)
    for lg in FORMATS:
        panel = Panel("later", lg, USE)
        d, pred = frame(panel)
        held = np.array([v.player_id in exclusions[v.t] for v in d.itertuples()])
        print(lg, "held", sum(held & d.entry.between(2016, 2022)))
        # Keep original inference code and its four-arm shape. Reuse A's column.
        pred[1] = pred[1 + list(RULES).index("B")]
        pred[1, held] = pred[0, held]
        panel.d = panel.d.copy()
        for row in stats(panel, pred):
            if row["rule"] not in ("A", "B"):
                continue
            if row["rule"] == "A":
                row["rule"] = "protected"
            output.append(row)
    df = pd.DataFrame(output)
    orig = pd.read_csv(HERE / "checks.csv").query("rule=='B'")
    for col in ["change", "class_lo", "class_hi", "player_lo", "player_hi"]:
        np.testing.assert_allclose(
            orig[col], df[df.rule == "B"][col], atol=0.000006, equal_nan=True
        )
    guards = df[
        (
            df.metric.eq("decision")
            & df["sample"].isin(
                ["lifetime", "vet", "redraw", "newest", "short", "five"]
            )
        )
        | (
            df["sample"].eq("lifetime")
            & df.metric.isin(["rmse", "spearman", "slope_error", "abs_bias", "slope"])
        )
        | (
            df["sample"].isin(["R1", "late", "R2_3", "top10", "rest_R1"])
            & df.metric.eq("abs_bias")
        )
    ].copy()
    guards.to_csv(HERE / "guard_review.csv", index=False, float_format="%.5f")
    for (lg, rule), a in guards.groupby(["lg", "rule"]):
        print(lg, rule)
        for row in a.itertuples():
            ok = (
                row.class_hi >= 0
                if row.metric in ["decision", "spearman"]
                else row.class_lo <= 0
            )
            if not ok or row.sample in ["lifetime", "newest"]:
                print(row.sample, row.metric, round(row.change, 3), ok)


if __name__ == "__main__":
    run()
