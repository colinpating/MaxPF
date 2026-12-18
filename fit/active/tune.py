"""Fit draft allocation and one-week waiver rentals on the training histories only."""

import json

import numpy as np
from panel import game, key, recall, root
from pre import O

RHO = [
    -11.0,
    -10.0,
    -9.0,
    -8.0,
    -7.0,
    -6.0,
    -5.0,
    -4.0,
    -3.0,
    -2.0,
    -1.0,
    0.0,
    0.10,
    0.20,
    0.30,
    0.40,
    0.50,
]
BIDS = [0.025, 0.05, 0.10, 0.15, 0.20, 0.30, 0.45, 0.65]


def observed(p):
    return p.metrics(p.own, p.real, p.human, p.fx, p.adds)


def grid(p, draws):
    out = np.zeros((len(RHO), len(BIDS), 4))
    for k in range(draws):
        seed = 3170 + p.y + 37 * k
        for j, rho in enumerate(RHO):
            draft = p.deal(seed, rho)
            for b, bids in enumerate(BIDS):
                own = p.claims(draft, seed, bids)
                a, x, _, _ = p.play(own)
                out[j, b] += p.metrics(own, a, x, p.fx)[:4]
    return out / draws


def choose(states, draws=12):
    d = recall("discovery")
    seen = set()
    rows = []
    for i, state in states.items():
        family = root(i, d)
        if family in seen:
            continue
        seen.add(family)
        if state != "ready" or int(key(family), 16) % 3 == 0:
            continue
        p = game(i, d[i])
        if isinstance(p, str):
            continue
        values = grid(p, draws)
        rows.append((p.lg, observed(p)[:4], values))
    assert rows
    search = []
    for j, rho in enumerate(RHO):
        pred = []
        actual = []
        bids = {}
        error = 0
        for lg in ["sf", "1qb"]:
            a = np.array([x for k, x, _ in rows if k == lg])
            f = np.array([x[j] for k, _, x in rows if k == lg])
            b = np.argmin(abs(f[:, :, 3].mean(0) - a[:, 3].mean()))
            bids[lg] = BIDS[b]
            error += (f[:, b, 3].mean() / a[:, 3].mean() - 1) ** 2 / 2
            actual.extend(a)
            pred.extend(f[:, b])
        avg = np.mean(actual, axis=0)
        fit = np.mean(pred, axis=0)
        error += np.sum((fit[:3] / avg[:3] - 1) ** 2)
        print(
            len(rows),
            rho,
            bids,
            avg.round(4),
            fit.round(4),
            round(error, 5),
            flush=True,
        )
        search.append((float(error), rho, bids))
    _, rho, bids = min(search)
    return {"rho": rho, "bids": bids, "n": len(rows)}


if __name__ == "__main__":
    d = recall("discovery")
    states = recall("states")
    assert {i for i in recall("panel") if int(key(root(i, d)), 16) % 3} <= states.keys()
    out = choose(states)
    (O / "tune.json").write_text(json.dumps(out))
