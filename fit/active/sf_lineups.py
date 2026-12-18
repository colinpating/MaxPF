"""Match the observed disagreement with pregame starters on training histories."""

import json
import sys

import numpy as np
import pandas as pd
from sf_choices import perturb
from sf_gap import MONEY, F, convert, deal, par, replay
from sf_mechanism import future, initial


def agree(player, other, end):
    a = player[:end]
    return ((a[:, :, :, None] == other[:end, :, None, :]).any(-1) & (a >= 0)).mean()


def fit():
    rows = []
    for _, _, hold, p in initial():
        if hold:
            continue
        _, s, _, _ = p.play(p.own)
        actual = agree(s, p.human, p.reg)
        for sigma in np.arange(0.0, 4.1, 0.2):
            matches = []
            for j in range(8):
                a = perturb(p, j, sigma)
                matches.append(agree(s, a.play(p.own)[1], p.reg))
            rows.append(
                {"actual": actual, "sigma": sigma, "expected": np.mean(matches)}
            )
    a = pd.DataFrame(rows).groupby("sigma").mean()
    winner = abs(a.actual - a.expected).idxmin()
    print(winner, a.loc[winner].to_dict(), flush=True)
    (F / "noise.json").write_text(json.dumps(winner))
    a.to_csv(F / "noise.csv")


def slopes(p, kind, sigma, n=48):
    v = par(p)
    ix = np.flatnonzero(v > 0)
    v = v[ix]
    amounts = []
    for j in range(n):
        seed = 81017 + p.y * 200 + j
        owners = p.own if kind == "real" else deal(p, seed, kind)
        t = (
            (
                np.random.default_rng(seed - j % 12).integers(
                    0, 12, len(p.test), dtype="i"
                )
                + j
            )
            % 12
        )[ix]
        q = perturb(p, seed, sigma)
        _, _, a, b = q.play(owners, p.test[ix], t)
        d = replay.impact(a.round(4), b.round(4), t, p.fx, p.div)
        amounts.append((v @ d @ MONEY) / (v @ v))
    return np.mean(amounts)


def run(extra):
    sigma = json.loads((F / "noise.json").read_text())
    rows = []
    families = {}
    for _, h, test, p in (future if extra else initial)():
        if not test:
            continue
        q = convert(p)
        # Compare the same signal for incumbents and arrivals in both arms.
        for method in ["clean", "move:0.2:0.4", "real"]:
            rows.append(
                {
                    "history": families.setdefault(h, len(families)),
                    "year": p.y,
                    "method": method,
                    "rate": slopes(q, method, sigma),
                }
            )
        print(len(rows) // 3, flush=True)
    pd.DataFrame(rows).to_csv(
        F / ("lineups_extra.csv" if extra else "lineups.csv"), index=False
    )


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        fit()
    else:
        run(sys.argv[1] == "extra")
