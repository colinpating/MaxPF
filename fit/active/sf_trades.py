"""Sensitivity to player trades, using training templates from other NFL seasons only."""

import sys
from functools import partial

import numpy as np
import pandas as pd
from panel import cached, raw
from sf_gap import F, convert, deal, evaluate
from sf_mechanism import future, initial


def patterns(i, p):
    # Summarize adjacent-team transfers, matching logged trades around that week.
    # Week one already has owners. Exclude offseason, draft-only and postseason moves.
    ids = raw(p.y)[1]
    offers = []
    for week in range(1, p.reg + 1):
        offers.append(
            {
                (ids[k], t - 1)
                for x in cached(f"league/{i}/transactions/{week}") or []
                if x.get("type") == "trade" and x.get("status") == "complete"
                for k, t in (x.get("adds") or {}).items()
                if k in ids
            }
        )
    path = p.real.cumsum(0)
    recipes = []
    for w in range(1, p.reg):
        rank = path[w - 1].argsort().argsort()
        events = []
        for k, t in sorted(offers[w - 1] | offers[w]):
            u = p.own[w - 1, k]
            if u < 0 or u == t or p.own[w, k] != t:
                continue
            events.append((p.p[k], rank[u], rank[t], p.exp[w, k], p.pre[k]))
        if events:
            recipes.append((w, events))
    return p.y, recipes


def apply(p, seed, kind, templates):
    owners = deal(p, seed, kind)
    rng = np.random.default_rng(seed + 433)
    sample = [moves for year, moves in templates if year != p.y]
    recipe = sample[rng.integers(len(sample))]
    # Swap for a reserve at the same position to preserve depth and exclusivity.
    # Relative team ranks are based only on completed weeks of this simulation.
    draft = owners[0] >= 0
    for w, events in recipe:
        if w >= p.reg:
            continue
        order = p.play(owners)[0][:w].sum(0).argsort()
        eligible = draft.copy()
        for pos, seller, buyer, forecast, pre in events:
            a, b = order[seller], order[buyer]
            target = eligible & (p.p == pos)
            source = np.flatnonzero(target & (owners[w] == a))
            pool = np.flatnonzero(target & (owners[w] == b))
            if not len(source) or not len(pool):
                continue
            distance = abs(p.exp[w, source] - forecast) + 0.4 * abs(p.pre[source] - pre)
            k = source[distance.argmin()]
            j = pool[(p.exp[w, pool] + 0.4 * p.pre[pool]).argmin()]
            if p.exp[w, k] + 0.4 * p.pre[k] < p.exp[w, j] + 0.4 * p.pre[j]:
                continue
            owners[w:, [k, j]] = owners[w:, [j, k]]
            eligible[[k, j]] = False
    return owners


def run(extra):
    training = [patterns(i, p) for i, _, test, p in initial() if not test]
    print(
        "training",
        len(training),
        np.mean([sum(len(ev) for _, ev in moves) for y, moves in training]),
        flush=True,
    )
    families = {}
    rows = []
    for i, h, test, p in (future if extra else initial)():
        q = convert(p)
        for kind in ["clean", "move:0.2:0.4"]:
            z = evaluate(q, kind=kind, allocator=partial(apply, templates=training))
            rows.append(
                dict(
                    hold=test,
                    history=families.setdefault(h, len(families)),
                    year=p.y,
                    kind=kind,
                    **z,
                )
            )
        print(len(rows) // 2, flush=True)
    pd.DataFrame(rows).to_csv(
        F / ("trades_extra.csv" if extra else "trades.csv"), index=False
    )


if __name__ == "__main__":
    run(len(sys.argv) > 1)
