"""Post-hoc. Run early, commit directional.json, then later. See SECOND_PLAN."""

import sys
import json
import itertools
from unittest.mock import patch
import pandas as pd
import numpy as np
import second as s
from second_check import evaluate
from second import games as similarity_games


def curve(a, past, base, rules):
    if rules[0][0] == "young":
        shapes = []
        opener = a.opener.values[:, None]
        for _, ramp, power, strength in rules:
            evidence = 1 if not ramp else np.minimum(1, a.starts.values[:, None] / ramp)
            share = opener**power * evidence * strength
            shapes.append(base + share * np.maximum(0, base[:, :1] - base))
        return np.asarray(shapes)
    level = similarity_games(
        a, past, base, [(-width, "level", 1, False) for _, width, _ in rules]
    )
    delta = level - base
    delta[:, :, :2] = np.maximum(0, delta[:, :, :2])
    delta[:, :, 2] = 0
    delta[:, :, 3:] = np.minimum(0, delta[:, :, 3:])
    return base + delta * np.array([x[-1] for x in rules])[:, None, None]


def forecast(v, hist, group, stage, lg, rules):
    role = pd.read_parquet(s.Y / f"roles-{stage}.parquet", filters=[("h", "=", 1)])
    v = v.merge(
        role[s.book.KEY + ["opener2"]].rename(columns={"opener2": "opener"}),
        on=s.book.KEY,
        how="left",
        validate="1:1",
    )
    with patch.object(s, "games", curve):
        return s.make(v, hist, group, stage, lg, rules)


def run(stage):
    lock = s.HERE / "directional.json"
    earlier = stage == "early"
    config = {} if earlier else json.loads(lock.read_text())
    hist = s.history(stage)
    vs = {lg: s.baseline(stage, lg) for lg in s.FORMATS}
    strengths = [0.125, 0.25, 0.5, 0.75, 1]
    summary = []
    games = []
    for group in ["A", "C"]:
        rules = list(
            itertools.product(["young"], [0, 12, 24], [0, 1, 3], strengths)
            if group == "A"
            else itertools.product(["older"], [0.4, 0.75, 1, 1.5], strengths)
        )
        scores = []
        if not earlier:
            rules = [config[group]["rule"]]
            if group == "A":
                rules.append(["young", 0, 0, 1])
        for lg, v in vs.items():
            d, z, w = forecast(v, hist, group, stage, lg, rules)
            if earlier:
                scores.append(s.early_score(v, d, z, w))
            else:
                act, g = w
                names = ["rule", "flat"][: len(rules)]
                for label, keep in [
                    ("all", d.use),
                    ("established", d.starts.ge(12)),
                    ("takeover", d.starts.lt(12)),
                    *(
                        ([("age30_33", d.age.lt(34)), ("age34plus", d.age.ge(34))])
                        if group == "C"
                        else []
                    ),
                ]:
                    ok = keep & d.entry.ge(2016) & np.isfinite(act).all(1)
                    for name, x in zip(["actual", "live", *names], [act, *g]):
                        games.append(
                            [lg, group, label, name, int(ok.sum()), *x[ok].mean(0)]
                        )
                summary.extend(evaluate(v, d, z, group, lg, names))
        if earlier:
            g, m, e = np.mean(scores, 0).T
            valid = (m <= 0) & (e < 0)
            j = (
                int(np.argmax(np.where(valid, g, -np.inf)))
                if valid.any()
                else int(np.argmax(g))
            )
            config[group] = dict(
                rule=rules[j],
                eligible=bool(valid.any()),
                sf=float(scores[0][j, 0]),
                one=float(scores[1][j, 0]),
                mse=float(m[j]),
                games=float(e[j]),
            )
    if earlier:
        lock.write_text(json.dumps(config, indent=2) + "\n")
    else:
        pd.DataFrame(summary).to_csv(
            s.HERE / "directional_guards.csv", index=False, float_format="%.6f"
        )
        pd.DataFrame(
            games, columns="lg group sample method n g1 g2 g3 g4 g5".split()
        ).to_csv(s.HERE / "directional_games.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    run(sys.argv[1])
