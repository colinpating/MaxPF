"""Measure the second QB on real weekly rosters. Only aggregates leave scratch."""

from pathlib import Path
import sys, os, itertools
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "active"))
from sf_mechanism import initial, future, convert


def check():
    records = []
    for _, family, _, p in itertools.chain(initial(), future()):
        if not p.sf or p.y > 2025:
            continue
        q = convert(p)
        scored, starters, *_ = q.play(q.own)
        own = q.own.copy()
        second = []
        for w in range(q.reg):
            for j, h in enumerate(p.human[w]):
                actual = sum((i >= 0 and q.p[i] == 0) for i in h)
                ids = starters[w, j]
                played = [i for i in ids if i >= 0 and q.p[i] == 0]
                played.sort(key=lambda i: q.exp[w, i], reverse=True)
                second.append((w, j, actual, played))
                if len(played) == 2:
                    own[w, played[1]] = -1
        altered, swap, *_ = q.play(own)
        for w, j, actual, played in second:
            change = alt = pts = backup = np.nan
            if len(played) == 2:
                change = scored[w, j] - altered[w, j]
                pts = q.pts[w, played[1]]
                alt = pts - change
                backup = int(sum((i >= 0 and q.p[i] == 0) for i in swap[w, j]) == 2)
            records.append(
                (
                    family,
                    p.y,
                    int(actual == 2),
                    int(len(played) == 2),
                    change,
                    alt,
                    pts,
                    backup,
                )
            )
    d = pd.DataFrame(
        records,
        columns=[
            "history",
            "year",
            "actual",
            "forecast",
            "lost",
            "replacement",
            "qb",
            "thirdQB",
        ],
    )
    print(
        "histories",
        d.history.nunique(),
        "seasons",
        d.groupby(["year", "history"]).ngroups,
        "weeks",
        len(d),
    )
    print(d.groupby("year").mean(numeric_only=True).round(3))
    print(d.groupby("history").mean(numeric_only=True).mean().round(3))
    print(d.groupby("thirdQB").mean(numeric_only=True).round(3))


if __name__ == "__main__":
    check()
