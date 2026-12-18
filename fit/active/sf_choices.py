"""Timing-safe perturbations of quarterback access and starter selection."""

import copy

import numpy as np


def rebalance(p, owners, seed, chance):
    """Swap spare projected quarterbacks for reserve QBs where a start is open."""
    rng = np.random.default_rng(seed + 1917)
    # Persistent swaps until the next bye/injury imbalance. Retain exclusive
    # weekly pickups, never transfer them after their one-week contract.
    draft = owners[0].copy()
    ix = np.where((p.p == 0) & (draft >= 0))[0]
    for w in range(p.W):
        owners[w, ix] = draft[ix]
        count = np.bincount(draft[ix], weights=(p.exp[w, ix] >= 10), minlength=12)
        for t in np.argsort(count + rng.random(12)):
            if count[t] >= 2 or rng.random() >= chance:
                continue
            spare = ix[(count[draft[ix]] > 2) & (p.exp[w, ix] >= 10)]
            backups = ix[(draft[ix] == t) & (p.exp[w, ix] < 10)]
            if not len(spare) or not len(backups):
                continue
            give = spare[np.argmin(p.exp[w, spare])]
            send = backups[np.argmax(p.pre[backups])]
            u = draft[give]
            count[t] += 1
            count[u] -= 1
            draft[send], draft[give] = u, t
        owners[w, ix] = draft[ix]
    return owners


def perturb(p, seed, sigma):
    q = copy.copy(p)
    error = np.random.default_rng(seed + 671).normal(size=p.exp.shape)
    q.exp = np.where(p.exp > 0, np.maximum(0.0001, p.exp + sigma * error), 0.0)
    return q
