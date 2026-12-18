"""Divide the price gap using matched interventions, with a separate confirmation sample."""

import copy
import sys

import numpy as np
import pandas as pd
from panel import game, root
from sf_gap import F, convert, core, evaluate, fxdraw, notrades, recall, screen


def future():
    d = recall("discovery")
    from collections import Counter

    audit = Counter()
    seen = {root(i, d) for i in recall("panel")}
    for i, s in recall("extra_states").items():
        f = root(i, d)
        assert f not in seen
        seen.add(f)
        if s != "ready":
            audit[s] += 1
            continue
        p = game(i, d[i])
        if isinstance(p, str):
            audit[p] += 1
            continue
        audit["active"] += 1
        yield i, f, True, p
    print(audit, flush=True)


def initial():
    ids = list(recall("states"))
    for j, h, test, p in screen():
        if p.sf:
            yield ids[j], h, test, p


def run(additional):
    records = []
    families = {}
    source = future if additional else initial
    target = "extra" if additional else "mechanism"
    for i, h, test, p in source():
        q = convert(p)
        family = families.setdefault(h, len(families))
        z, count = notrades(q, i)

        def measure(k, model, p=p, test=test, family=family, count=count, **kw):
            a = evaluate(model, **kw)
            records.append(
                dict(
                    hold=test,
                    history=family,
                    year=p.y,
                    method=k,
                    bench=p.params[0],
                    taxi=p.params[2],
                    ir=p.params[3],
                    traded=count,
                    **a,
                )
            )

        fx = fxdraw(q, 64)
        # Randomize ownership conditional on the actual Week 1 skill pool
        # rather than on the players the synthetic draft selects.
        a = copy.copy(q)
        a.draft = q.own[0] >= 0
        a.prep()
        for key, model, kw in [
            ("clean", q, {}),
            ("noAdds", q, {"kind": "bare"}),
            ("realPool", a, {"kind": "bare"}),
            ("freeze", q, {"own": q.own[0]}),
            ("undo", q, {"own": z}),
            ("real", q, {"own": q.own}),
            ("correct", q, {"kind": "move:0.2:0.4"}),
        ]:
            measure(key, model, **kw)
            measure(key + "Mix", model, fx=fx, **kw)
        # Repeat removing the TE bonus on both sides with fixtures reassigned.
        from panel import raw

        m = copy.copy(q)
        loc = core(q.lg, q.y)[1]["loc"]
        rec = np.zeros_like(q.pts)
        rec[:, loc] = q.source.rec
        m.pts = q.pts - 0.50 * (q.p == 3) * rec
        m.exp = q.exp - 0.50 * (q.p == 3) * raw(p.y)[3]["rec"]
        m.prep()
        measure("teRealMix", m, own=m.own, fx=fx)
        measure("teSimMix", m, fx=fx)
        pd.DataFrame(records).to_csv(F / (target + ".csv"), index=False)
        print("seasons", len(records) // 16, flush=True)


if __name__ == "__main__":
    run(len(sys.argv) > 1)
