"""Evaluate the frozen challengers with paired season and recurring-player ranges."""

import sys, json
import pandas as pd
import numpy as np
from trial import (
    HERE,
    B,
    LG,
    FAMS,
    RULE,
    panel,
    prices,
    book,
    decisions,
    features,
    W,
    mask,
    credit,
)

sys.path.insert(0, str(HERE.parent / "young_qb"))
from second_check import estimator


def evaluate(lg, v, family, names, rules, custom=None):
    d, p = prices(v, family, rules) if custom is None else custom
    d = d.assign(entry=d.t, year=1)
    out = []
    for mode in ["cash", "other", "five", "earned"]:
        a = d.t.le(2020) if mode in ("five", "earned") else d.t.ge(2016)
        focus = d[a].reset_index(drop=True)
        peers = v[v.t.isin(focus.t)].reset_index(drop=True)
        if mode == "earned":
            focus["balance"] = peers["balance"] = 0
        r = decisions(
            focus,
            peers,
            p[:, a],
            target="cash" if mode == "earned" else mode,
            check=True,
        )
        cuts = {mode: np.ones(len(focus), bool)}
        if mode == "cash":
            cuts.update(
                vet=cuts["cash"], newest=focus.t.ge(2023), mature=focus.t.le(2020)
            )
            if family == "starter":
                cuts.update(
                    young=focus.age.lt(27),
                    older=focus.age.ge(27),
                    rushing=focus.ground.ge(4),
                    takeover=focus.ns.lt(8),
                    medical=focus.absence,
                )
            else:
                cuts.update(long=focus.lost.ge(3))
                for pos in ["QB", "RB", "WR", "TE"]:
                    cuts[pos] = focus.pos.eq(pos)
        for name, ix in cuts.items():
            x = book.combine(r, ["vet"] if name == "vet" else None)
            args = [q[ix] for q in x]
            g = focus[ix].reset_index(drop=True)
            if name == "cash":
                pd.DataFrame(args[0], columns=names).groupby(g.t).mean().to_csv(
                    B / f"annual-{lg}-{names[0]}.csv"
                )
                print(
                    lg,
                    family,
                    "mark",
                    g.balance.mean() * 37,
                    "paid",
                    g.paidcash.mean() * 37,
                    flush=True,
                )
            how = (
                "primary"
                if name == "cash"
                else "year_only" if name == "vet" else "tier"
            )
            with estimator("C"):
                for row in book.summary(g, lg, how, name, 5, *args, 1, rules=names):
                    if row["metric"] in ("width", "coverage", "coverage_error"):
                        continue
                    out.append(row)
    return out


def current(lg, lock):
    f = (
        HERE.parent
        / "ktc/current"
        / ("dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
    )
    a = pd.read_csv(f).rename(columns={"g_prev": "prev"})
    a = features(a.assign(t=2026, kind="now"), 14)
    a["old"] = a[[f"t{y}" for y in range(2027, 2032)]].values @ W * 37
    for label, cfg in lock.items():
        x = mask(a, "return" if label in ("return", "general") else "starter")
        a[label] = a.old
        a.loc[x, label] += credit(a[x], a.old.values[x], [cfg["rule"]])[0]
    a[
        [
            "name",
            "pos",
            "ns",
            "rate",
            "latest",
            "ground",
            "absence",
            "lost",
            "old",
            *lock,
        ]
    ].round(2).to_csv(B / f"{lg}-today.csv", index=False)


if __name__ == "__main__":
    lock = json.loads(RULE.read_text())
    out = []
    for lg in LG:
        v = panel("later", lg)
        for group in FAMS:
            names = (
                ["starter", "targeted", "run", "cameo", "fullCameo"]
                if group == "starter"
                else ["return", "general"]
            )
            r = [
                lock[n]["rule"] if n != "fullCameo" else ["cameo", 27, 3, 1]
                for n in names
            ]
            out.extend(evaluate(lg, v, group, names, r))
        current(lg, lock)
    z = pd.DataFrame(out).rename(
        columns={"class_lo": "base_lo", "class_hi": "base_hi", "classes": "bases"}
    )
    z.drop(columns=["sample", "h"]).round(6).to_csv(HERE / "checks.csv", index=False)
