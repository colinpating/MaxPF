"""Aggregate weekly moves without releasing private priors or raw panels."""

import json
import os
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.calendar_fit import ROOT, K
from fit.ktc.pick_values import pick_rows

OUT = Path(__file__).parent
KEY = ["t", "lg", "player_id"]


def transitions(adjacent):
    q = pd.read_parquet(ROOT / ("adjacent.parquet" if adjacent else "sweep.parquet"))
    if adjacent:
        keys = KEY + ["through"]
        a = q[q.w == q.through]
        b = q[q.w == q.through - 1][keys + ["price"]]
        assert len(a) == len(b)
        out = a.merge(b.rename(columns={"price": "old"}), on=keys, validate="1:1")
        assert len(out) == len(a)
    else:
        q = q.sort_values("w")
        q["old"] = q.groupby(KEY).price.shift()
        out = q[q.w > 0].copy()
    assert out.old.notna().all() and np.isfinite(out.price).all()
    return out


def metrics(d, name, a="old", b="price"):
    start, end = d[a], d[b]
    delta = (end - start).abs()
    rel = 100 * delta[start > 100] / start[start > 100]
    worst = delta.idxmax()

    def label(i):
        r = d.loc[i]
        return f"{r['name']} {r.t} W{r.w}"

    limit = np.maximum(25, start.abs() * 0.1)
    return {
        "test": name,
        "n": len(d),
        "p95": delta.quantile(0.95),
        "maximum": delta.max(),
        "worst": label(worst),
        "before": start[worst],
        "after": end[worst],
        "percent": rel.max(),
        "relative": label(rel.idxmax()) if len(rel) else "",
        "blocked": (delta > limit + 1e-8).sum(),
        "excess": (delta - limit).max(),
    }


def cases(d):
    yield metrics(d, "all steps")
    for w, g in d.groupby("w"):
        yield metrics(g, f"W{w:02}")
    yield metrics(d, "NFL fit and exposure", "old", "before_job")
    yield metrics(
        d[(d.pos == "QB") & (d.exp < 3) & (d.w == 14)],
        "QB gate",
        "before_job",
        "before_blend",
    )
    rookie = d[(d.exp == 0) & d.draft_pick.notna()]
    yield metrics(rookie, "rookie blend", "before_blend", "before_te")
    for w in (1, 4, 8, 14):
        yield metrics(
            rookie[rookie.w == w], f"blend W{w:02}", "before_blend", "before_te"
        )
    yield metrics(
        d[(d.exp > 0) & d.draft_pick.notna()],
        "later blend",
        "before_blend",
        "before_te",
    )
    yield metrics(d[d.units.notna()], "TE ramp", "before_te", "price")
    yield metrics(d[(d.exp == 0) & (d.pos == "RB") & (d.w >= 14)], "RB total W14+")
    yield metrics(d[(d.exp == 0) & (d.pos == "TE")], "TE rookie total")


def rights():
    doc = json.loads((K / "current/pick_values.json").read_text())
    for L in json.loads(Path(os.environ["LATEST"]).read_text())["leagues"]:
        lg = "sf" if "superflex" in L["slots"] else "1qb"
        c = doc[lg]
        curves = [np.array(c["spots_" + str(s)]) for s in [2027, 2028]]
        # Re-read exported curves (3 decimals), do not mistake rounding for movement.
        one = pick_rows(L, *curves)
        assert len(one) == len(c["picks"]) == 180
        for a, b in zip(one, c["picks"]):
            assert (a["season"], a["round"], a["frm"]) == (
                b["season"],
                b["round"],
                b["frm"],
            )
            np.testing.assert_allclose(a["t"], b["t"], rtol=0, atol=0.010001)
        for w in range(1, 19):
            assert one == pick_rows(L, *curves)
        # Vary historical board shapes where the real-trades cache exists.
        # Current roster slots are a fixed test fixture, not historical ownership.
        if "CLOCK_PICKS" in os.environ:
            for year in range(2020, 2026):
                historic = pd.read_parquet(
                    Path(os.environ["CLOCK_PICKS"]) / f"pick-{lg}-{year}.parquet"
                ).sort_values("slot")
                assert list(historic.slot) == list(range(1, 61))
                past = historic[[f"v{i}" for i in range(5)]].values
                frozen = pick_rows(L, past, past)
                for _ in range(18):
                    assert frozen == pick_rows(L, past, past)
        yield lg, len(one)


def snapshots(a):
    # Rounded old boards predate the manifest and cannot identify the old-method effect.
    frames = []
    for rev, w in [("610a09a", 12), ("13e63ec", 13), ("ffe064b", 14)]:
        doc = json.loads(
            subprocess.check_output(
                ["git", "show", rev + ":fit/ktc/current/roster_titles.json"]
            )
        )
        assert doc["week"] == w
        for L in doc["leagues"]:
            for p in L["players"]:
                if p.get("t") and p["p"] in ("QB", "RB", "WR", "TE"):
                    frames.append(
                        [
                            w,
                            L["key"],
                            p["n"],
                            p["p"],
                            sum(v * 37 / 1.08**j for j, v in enumerate(p["t"])),
                        ]
                    )
    f = pd.DataFrame(frames, columns=["w", "lg", "name", "pos", "displayed"])
    keys = ["w", "lg", "name", "pos"]
    f = f.drop_duplicates(keys, keep=False)
    join = f.merge(
        f.assign(w=f.w + 1).rename(columns={"displayed": "prior"}),
        on=keys,
        validate="1:1",
    )
    delta = (join.displayed - join.prior).abs()
    for k, z in join.groupby(["w", "lg"]):
        i = delta[z.index].idxmax()
        print(
            "printed",
            k,
            len(z),
            z.loc[i, "name"],
            z.loc[i, "prior"],
            z.loc[i, "displayed"],
        )
    subset = a[a.t.eq(2026)]
    for (w, lg), z in subset[subset.w.between(12, 14)].groupby(["w", "lg"]):
        prior = (
            subset[(subset.w == w - 1) & (subset.lg == lg)].set_index("player_id").price
        )
        d = z.assign(earlier=z.player_id.map(prior))
        d = d.assign(news=d.old - d.earlier, clock=d.price - d.old)
        print("reconstruct", w, lg, len(d), d.news.notna().sum(), d.news.abs().max())
        for r in d[
            (d.clock.abs() > np.maximum(25, d.old * 0.1))
            | (d.clock.abs() == d.clock.abs().max())
        ].itertuples():
            print(r.name, round(r.earlier, 2), round(r.old, 2), round(r.price, 2))


def table():
    rows = []
    for mode in ("fixed", "adjacent"):
        q = transitions(mode == "adjacent")

        for (lg, now), d in q.groupby(["lg", q.t == 2026]):
            for r in cases(d):
                rows.append(
                    dict(mode=mode, lg=lg, years="2026" if now else "2015-25", **r)
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("fixed pick rights", list(rights()))
    snapshots(transitions(True))
    table().to_csv(OUT / "clock_guard.csv", index=False, float_format="%.6f")
