"""Confirm the frozen prices with the shared broad-book inference."""

import json
import sys
import warnings

import numpy as np
import pandas as pd

from pricing import FORMATS, HERE, JOBS, Panel, W, Y, book
from select_qb import life

LOCK = json.loads((HERE / "frozen.json").read_text())
RULES = LOCK["rules"]
USE = list(dict.fromkeys([JOBS[0]] + [tuple(b) for a, b in RULES.values()]))
NAMED = [
    "Fernando Mendoza",
    "Cam Ward",
    "Jaxson Dart",
    "Shedeur Sanders",
    "J.J. McCarthy",
    "Drake Maye",
    "Caleb Williams",
    "Bo Nix",
    "Ty Simpson",
]
PAST = [
    "C.J. Stroud",
    "Brock Purdy",
    "Trevor Lawrence",
    "Justin Fields",
    "Zach Wilson",
    "Kenny Pickett",
    "Russell Wilson",
]


def frame(panel):
    d = panel.d.copy()
    rows = {}
    for name, (a, b) in {"live": (None, JOBS[0]), **RULES}.items():
        v, w, g = panel.predict(a, b)
        d[name] = v @ W * 37
        d["first_" + name] = v[:, 0] * 37
        d["last_" + name] = v[:, 4] * 37
        d["prior_" + name] = w
        d["g1_" + name] = g[:, 0]
        d["g5_" + name] = g[:, 4]
        if panel.stage == "now":
            d["desk_" + name] = np.rint(np.round(v * W, 2).sum(1) * 37).astype(int)
        rows[name] = v
    d["lg"] = panel.lg
    if panel.stage != "now":
        d["realized"] = d.paidcash * 37
        d["remaining"] = d.balance * 37
        d["total"] = d.realized + d.remaining
    return d, np.stack(list(rows.values()))


def outcomes(panel, pred, mode):
    d = panel.d.copy()
    p = panel.peers.copy()
    if mode in ["short", "five"]:
        if mode == "five":
            ix = d.t <= 2020
            d = d[ix].reset_index(drop=True)
            pred = pred[:, ix]
            n = 5
        else:
            n = np.clip(3 - d.year, 1, 2025 - d.t)
        r = book.book4(d, p, pred, n, validate=True)
    else:
        y, paid, p = life(
            panel, "other" if mode == "redraw" else "cash", mark=mode != "realized"
        )
        p = p.copy()
        for a, v in [(d, y), (p, paid)]:
            a["target0"] = v
            for j in range(1, 5):
                a[f"target{j}"] = 0.0
        r = book.book4(d, p, pred, 5, truth="target", validate=True)
    return d, r


def stats(panel, pred):
    lg = panel.lg
    for mode in ["lifetime", "redraw", "realized", "short", "five"]:
        d, r = outcomes(panel, pred, mode)
        main = d.entry.between(2016, 2022)
        groups = {mode: main}
        if mode == "lifetime":
            groups.update(
                {
                    "first_two": d.entry.between(2016, 2023) & d.year.le(2),
                    "third": main & d.year.eq(3),
                    "newest": d.entry.ge(2023),
                    "R1": main & d.tier.eq(1),
                    "R2_3": main & d.tier.eq(2),
                    "late": main & d.tier.eq(4),
                    "top10": main & d.tier.eq(1) & d.pick.le(10),
                    "rest_R1": main & d.tier.eq(1) & d.pick.gt(10),
                    "incumbent": main & d.recent.ge(0.75),
                    "takeover": main & d.recent.ge(0.75) & d.g.le(8),
                    "reserve": main & d.recent.eq(0),
                    "priced": main & (panel.base @ W >= 1),
                    **{k: main for k in ["vet", "young", "pick"]},
                    **{str(y): d.entry.eq(y) for y in range(2016, 2023)},
                }
            )
        if mode == "short":
            groups[mode] = d.entry.between(2016, 2023) & d.year.le(2)
        for label, mask in groups.items():
            kind = [label] if label in ["vet", "young", "pick"] else None
            vals = book.combine(r, kind)
            assert not vals[2][:, 0].any()
            z = d[mask].reset_index(drop=True)
            if not len(z):
                continue
            args = [a[mask, 1:] if a.ndim == 2 else a[mask] for a in vals]
            if label == "lifetime":
                for i, k in enumerate(RULES):
                    panel.d[k + "_gain"] = vals[0][:, i + 1]
            test = (
                "primary"
                if label
                in ["lifetime", "short", "five", "newest", "first_two", "third"]
                else "year_only"
                if kind or label.isdigit() or label in ("redraw", "realized")
                else "tier"
            )
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Mean of empty slice")
                for row in book.summary(
                    z, lg, test, "p", mode, *args, np.zeros(4), rules=list(RULES)
                ):
                    if row["metric"] in ["coverage", "width", "coverage_error"]:
                        continue
                    row["sample"] = label
                    yield row


def trajectory(d):
    # Same QBs at both ends of the observed window, including exits.
    d = d[d.t.between(2016, 2020) & d.entry.ge(2016) & d.actual_5.notna()]
    blocks = {
        "all": d,
        "recent3": d[d.recent >= 0.75],
        "reserves": d[d.recent == 0],
        "R1": d[d.tier == 1],
        "recent3_R1": d[(d.recent >= 0.75) & (d.tier == 1)],
        "late_takeover": d[(d.recent >= 0.75) & (d.g <= 8)],
    }
    for tag, a in blocks.items():
        if not len(a):
            continue
        r = {
            "group": tag,
            "rows": len(a),
            "players": a.player_id.nunique(),
            "open_actual": a.wk1.mean(),
            "open_pred": a.opener2_1.mean(),
        }
        for j in [1, 5]:
            r.update(
                {
                    f"{col}{j}": a[col + str(j)].mean()
                    for col in ["actual_", "actual_starts_"]
                }
            )
            for model in ["live", "AB"]:
                r[f"{model}{j}"] = a[f"g{j}_{model}"].mean()
            r[f"cash{j}"] = a[f"cash{j - 1}"].mean() * 37
            r[f"active{j}"] = a["actual_" + str(j)].gt(0).mean()
            r[f"started{j}"] = a["actual_starts_" + str(j)].gt(0).mean()
        yield r


def job_checks(panel):
    """Observed exposure only, truncated to fantasy weeks and complete seasons."""
    d = panel.d
    keys = ["all", "starter", "R1", "reserve"]
    for h in range(1, 6):
        ok = d.entry.between(2016, 2022) & (d.t + h <= 2025)
        for key, group in zip(
            keys, [ok, d.recent >= 0.75, d.tier == 1, d.recent.eq(0)], strict=True
        ):
            q = d[ok & group].reset_index(drop=True)
            weights = book.weights(q)[0][0]
            y = q[f"actual_{h}"].to_numpy()
            o = q[f"opener2_{h}"].to_numpy()
            actual = q.wk1.to_numpy() if h == 1 else None
            assert np.isfinite(y).all()
            row = {
                "group": key,
                "h": h,
                "players": q.player_id.nunique(),
                "rows": len(q),
                "actual": weights @ y,
                "expected_opener": weights @ o,
            }
            if h == 1:
                row.update(
                    {
                        "actual_opener": weights @ actual,
                        "brier": weights @ (actual - o) ** 2,
                    }
                )
            for k in ["live", "B"]:
                g = panel.games[
                    0 if k == "live" else USE.index(tuple(RULES[k][1])),
                    ok & group,
                    h - 1,
                ]
                row[k] = weights @ g
                row["rmse_" + k] = np.sqrt(weights @ (g - y) ** 2)
            yield row


def main(stage):
    checks, examples, paths = [], [], []
    for lg in FORMATS:
        panel = Panel(stage, lg, USE)
        d, pred = frame(panel)
        if stage == "later":
            if lg == "sf":
                pd.DataFrame(job_checks(panel)).to_csv(
                    HERE / "jobs.csv", float_format="%.4f", index=False
                )
            panel.d = panel.d.copy()
            checks.extend(stats(panel, pred))
            for k in RULES:
                d[k + "_gain"] = panel.d[k + "_gain"]
            paths.extend(dict(lg=lg, **v) for v in trajectory(d))
            d.to_parquet(Y / f"{lg}-diagnostic.parquet")
        names = NAMED if stage == "now" else PAST
        keep = [
            "lg",
            "name",
            "t",
            "year",
            "g",
            "startcount",
            "unit15",
            "recent",
            "opener2_1",
            "live",
            "A",
            "B",
            "AB",
            "prior_live",
            "prior_AB",
            "g1_live",
            "g1_AB",
            "g5_live",
            "g5_AB",
        ]
        if stage == "later":
            keep += ["actual_1", "realized", "remaining", "total"]
        if stage == "now":
            keep += ["desk_live", "desk_A", "desk_B", "desk_AB"]
        examples.append(d[d.name.isin(names)][keep])
    pd.concat(examples).to_csv(HERE / f"{stage}.csv", index=False, float_format="%.4f")
    if checks:
        pd.DataFrame(paths).to_csv(
            HERE / "trajectory.csv", index=False, float_format="%.4f"
        )
        a = pd.DataFrame(checks).drop(columns=["prior", "h"])
        a.to_csv(HERE / "checks.csv", index=False, float_format="%.5f")
        print(
            a[
                (a["sample"] == "lifetime")
                & (a.metric.isin(["decision", "rmse", "bias", "slope", "spearman"]))
            ][
                [
                    "lg",
                    "rule",
                    "metric",
                    "old",
                    "new",
                    "change",
                    "class_lo",
                    "class_hi",
                    "player_lo",
                    "player_hi",
                ]
            ]
            .round(3)
            .to_string(index=False)
        )


if __name__ == "__main__":
    main(sys.argv[1])
