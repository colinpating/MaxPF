"""Replace one-week QB rentals with persistent, roster-neutral exclusive claims."""

import json
from itertools import product

import numpy as np
import pandas as pd
from sf_gap import Format, tune
from sim import solve

from realism import D, convert, deal, future, initial, metrics, replay


def sticky(p, seed, prob, move, need):
    owners = p.deal(seed, 0.2)
    x = Format.claims(p, owners.copy(), seed, tune["bids"]["sf"])
    qb = np.where(p.p == 0)[0]
    rng = np.random.default_rng(seed + 724)
    for w in range(p.W):
        free = qb[(owners[qb] < 0) & (p.exp[w, qb] >= 10)]
        for i in free[np.argsort(-p.exp[w, free])]:
            if rng.random() >= prob:
                continue
            reserves = qb[(owners[qb] >= 0) & (p.exp[w, qb] < 10)]
            if not len(reserves):
                break
            starts = qb[(owners[qb] >= 0) & (p.exp[w, qb] >= 10)]
            counts = np.bincount(owners[starts], minlength=12)
            priority = (
                counts[owners[reserves]] * need
                + p.pre[reserves] * 0.05
                + rng.random(len(reserves))
            )
            j = reserves[np.argmin(priority)]
            owners[i], owners[j] = owners[j], -1
        x[w, qb] = owners[qb]
    # Rebalance persistent rosters, including any new claims. Apply swaps
    # only until one participant hits a later waiver transaction.
    if move:
        for w in range(p.W):
            candidates = qb[x[w, qb] >= 0]
            n = np.bincount(
                x[w, candidates], weights=(p.exp[w, candidates] >= 10), minlength=12
            )
            for t in np.argsort(n + rng.random(12)):
                if n[t] >= 2 or rng.random() >= move:
                    continue
                owner = x[w, candidates]
                spare = candidates[(n[owner] > 2) & (p.exp[w, candidates] >= 10)]
                backups = candidates[(owner == t) & (p.exp[w, candidates] < 10)]
                if len(spare) and len(backups):
                    i = spare[np.argmin(p.exp[w, spare])]
                    j = backups[np.argmax(p.pre[backups])]
                    u = x[w, i]
                    n[t] += 1
                    n[u] -= 1
                    for h in range(w, p.W):
                        if x[h, i] != u or x[h, j] != t:
                            break
                        x[h, i], x[h, j] = t, u
    return x


def select():
    rows = []
    scales = {
        "free": 0.5,
        "add": 0.25,
        "mid": 0.04,
        "double": 0.3,
        "zero": 0.1,
        "weak": 0.3,
        "new": 0.3,
        "depth": 0.4,
    }

    def collect(test, run):
        for fn in [initial, future] if test else [initial]:
            for _, _, held, p in fn():
                if test != bool(held):
                    continue
                q = convert(p)
                for label in ["target", "base"] + run:
                    for j in range(1 if label == "target" else (6 if test else 3)):
                        seed = 81017 + p.y * 200 + j
                        own = (
                            q.own
                            if label == "target"
                            else (
                                deal(q, seed, "move:0.2:0.4")
                                if label == "base"
                                else sticky(q, seed, *label)
                            )
                        )
                        s = q.play(own)[1]
                        rows.append(
                            dict(
                                test=test,
                                method=str(label),
                                **metrics(q, own, s, (own >= 0) & (own[0] < 0)),
                            )
                        )

    options = list(product([0.6, 0.85, 1.0], [0.0, 0.2, 0.4], [0.0, 0.6]))
    collect(False, options)
    df = pd.DataFrame(rows).groupby("method").mean()
    loss = (
        (df[list(scales)] - df.loc["target", list(scales)]) / pd.Series(scales)
    ) ** 2
    winner = min(options, key=lambda k: loss.loc[str(k)].sum())
    print(
        "train",
        winner,
        df.loc[["target", "base", str(winner)]].round(3).to_string(),
        flush=True,
    )
    (D / "sticky.json").write_text(json.dumps(winner))
    collect(True, [winner])
    df = pd.DataFrame(rows)
    df.to_csv(D / "scarcity.csv", index=False)
    print("hold", df[df.test].groupby("method").mean().round(3).to_string(), flush=True)


def run():
    config = json.loads((D / "sticky.json").read_text())

    class New(Format):
        def claims(self, own, seed, bids):
            return sticky(self, seed, *config)

    data = []
    for year in range(2015, 2026):
        z = solve(
            New("sf", year),
            D / f"scarcity{year}.csv",
            50173 + year * 251,
            0.1,
            0.2,
            150,
        )
        data.append(z)
        print(year, flush=True)
    z = pd.concat(data, ignore_index=True)
    z.to_csv(D / "sf_base.csv", index=False)
    k = replay.fit(z, "payout")
    print(k)
    (D / "sf.json").write_text(json.dumps(k))


if __name__ == "__main__":
    select()
    run()
