"""Verify the saved tables and apply the frozen decision rule without private inputs."""

import csv
import json
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def read(file):
    with (HERE / file).open() as f:
        return list(csv.DictReader(f))


def verify():
    pick = json.loads((HERE / "frozen.json").read_text())
    rows = read("checks.csv")
    idx = {(r["lg"], r["rule"], r["sample"], r["metric"]): r for r in rows}
    assert len(idx) == len(rows)
    influence = read("influence.csv")
    table = read("sensitivity.csv")
    for r in rows:
        assert abs(float(r["change"]) - float(r["new"]) + float(r["old"])) < 0.000021
        for c in ["class", "player"]:
            if r[c + "_lo"] != "":
                assert float(r[c + "_lo"]) <= float(r[c + "_hi"])
    failed = []
    for m in pick["rules"]:
        newest = []
        for lg in ["sf", "1qb"]:

            def check(s, k="decision", lg=lg, m=m):
                return idx[lg, m, s, k]

            q = check("lifetime")
            assert (q["classes"], q["players"], q["checkpoints"]) == ("7", "87", "250")
            by = [v for v in influence if v["lg"] == lg and v["rule"] == m]
            assert sorted(int(v["entry"]) for v in by) == list(range(2016, 2023))
            for name, col in [("decision", "gain"), ("spearman", "rank_change")]:
                assert (
                    abs(
                        mean(float(y[col]) for y in by)
                        - float(check("lifetime", name)["change"])
                    )
                    < 0.00002
                )
            for v in table:
                if v["lg"] == lg and v["model"] == m and v["group"] == "full":
                    assert v["pairs"] == q["pairs"] and v["gain"] == q["change"]
            reasons = []
            if float(q["change"]) < 0:
                reasons.append("negative decision estimate")
            for s in ["lifetime", "vet", "short", "five", "redraw"]:
                if float(check(s)["class_hi"]) < 0:
                    reasons.append(s)
            for k in ["rmse", "abs_bias", "slope_error"]:
                if float(check("lifetime", k)["class_lo"]) > 0:
                    reasons.append(k)
            for s in ["R1", "R2_3", "late", "top10", "rest_R1"]:
                if float(check(s, "abs_bias")["class_lo"]) > 0:
                    reasons.append(s)
            if float(check("lifetime", "spearman")["class_hi"]) < 0:
                reasons.append("rank")
            newest.append(float(check("newest")["change"]))
            print(
                lg, m, "eligible" if m == pick["choice"] else "diagnostic only", reasons
            )
            if m == pick["choice"]:
                failed.extend(reasons)
        if m == pick["choice"] and max(newest) < 0:
            failed.append("newest")
    for path in [read("now.csv"), read("later.csv")]:
        for line in path:
            for key in ["live", "A", "B", "AB"]:
                assert float(line[key]) >= 0
                if "desk_" + key in line:
                    assert abs(float(line[key]) - float(line["desk_" + key])) < 1.43
            if "total" in line:
                assert (
                    abs(
                        float(line["total"])
                        - float(line["realized"])
                        - float(line["remaining"])
                    )
                    < 0.0002
                )
    assert not any(int(r["t"]) > 2024 for r in read("later.csv"))
    assert all(int(r["t"]) == 2026 for r in read("now.csv"))
    money = read("coverage.csv")
    assert all(r["missing_cash"] == "0" for r in money if r["group"] == "anchor")
    print("Keep live" if failed else "Qualifies", failed)
    return failed


if __name__ == "__main__":
    verify()
