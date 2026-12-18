"""Offer each player to actual starting lineups, holding all other decisions fixed."""

import copy
import sys

import numpy as np
import pandas as pd
from sf_gap import MONEY, F, convert, evaluate, par, replay, screen
from sf_mechanism import future


def submitted(p, table):
    v = par(p)
    ix = v > 0
    t = np.tile(np.arange(12, dtype="i"), ix.sum())
    player = np.repeat(p.test[ix], 12)
    w, m, j = np.where(p.human >= 0)
    actual = np.full_like(p.own, -1)
    actual[w, p.human[w, m, j]] = m
    q = copy.copy(p)
    # Restrict the offer to replacing a submitted starter. Do not reshuffle
    # the rest of that team's bench when evaluating this choice.
    q.exp = np.where(actual >= 0, np.maximum(0.0001, p.exp), p.exp)
    _, _, left, right = q.play(actual, player, t)
    d = right - left
    # The donor keeps submitted starters and fills the one vacancy by projection,
    # with the usual bench and waiver option. Rejoin submitted totals as baseline.
    q.exp = np.where(actual >= 0, q.exp + 100, q.exp)
    x, _, a, b = q.play(p.own, player, t)
    a += table - x
    i, w = np.where(p.own[:, player].T == t[:, None])
    d[i, w, t[i]] = b[i, w, t[i]] - x[w, t[i]] + table[w, t[i]] - a[i, w, t[i]]
    z = a + d
    effect = (
        replay.impact(a.round(4), z.round(4), t, p.fx, p.div).reshape(-1, 12, 6).mean(1)
    )
    return v[ix] @ effect @ MONEY / (v @ v)


def run(extra):
    families = {}
    rows = []
    group = future() if extra else screen()
    for _, h, test, p in group:
        if not test:
            continue
        q = convert(p)
        q.slots = p.slots
        q.rules = p.rules
        q.n = p.n
        q.format = p.format
        q.human = p.human
        w = np.arange(q.W)[:, None, None]
        table = q.extra + np.where(q.human >= 0, q.pts[w, q.human], 0).sum(2)
        for key, a, x in [("native", p, p.real), ("rescored", q, table)]:
            _, s, _, _ = a.play(p.own)
            match = (
                (s[: p.reg, :, :, None] == p.human[: p.reg, :, None, :]).any(-1)
                & (s[: p.reg] >= 0)
            ).mean()
            rows.append(
                {
                    "lg": a.lg,
                    "family": families.setdefault(h, len(families)),
                    "year": p.y,
                    "kind": key,
                    "ppr": p.params[-1],
                    "match": match,
                    "actual": submitted(a, x),
                    "project": evaluate(a, own=p.own)["rate"],
                    "simulated": evaluate(a)["rate"],
                    "points": (x[: p.reg].sum(0)).mean(),
                }
            )
    pd.DataFrame(rows).to_csv(
        F / ("human_extra.csv" if extra else "human.csv"), index=False
    )


if __name__ == "__main__":
    run(len(sys.argv) > 1)
