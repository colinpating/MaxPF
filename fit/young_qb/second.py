"""Second review. Run 'early' first, commit the rule, then 'later'. Same paths as pricing.py."""

import json
import pickle
import sys
from itertools import product
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

from medical import unavailable
from pricing import FORMATS, HERE, Panel, W, Y, book, reprice
from roles import RAW, features

LOCK = HERE / "second.json"
GROUPS = ["A", "C", "RB", "TE"]
BASE = ["base" + str(i) for i in range(5)]


def history(stage):
    end = 2015 if stage == "early" else 2025
    f, l = features(end)
    l = l.join(f, on="ix")
    # Same absolute weekly cut as the archived roles. No future result in the kernel.
    candidates = l[l.recent_n.ge(3)]
    meta = pd.read_parquet(RAW / "players.parquet").dropna(subset=["gsis_id", "pfr_id"])
    mapping = meta.drop_duplicates("pfr_id", keep=False).set_index("pfr_id").gsis_id
    usage = {}
    for t in range(2007 if stage == "early" else 2014, end):
        a = pd.read_parquet(
            RAW / f"stats_player_week_{t}.parquet",
            filters=[("season_type", "=", "REG")],
        )
        a["touch"] = a.carries.fillna(0) + a.targets.fillna(0)
        s = None
        if t >= 2013:
            s = pd.read_parquet(
                RAW / f"snap_counts_{t}.parquet", filters=[("game_type", "=", "REG")]
            )
            s["player_id"] = s.pfr_player_id.map(mapping)
        for w in [14, 16 if t <= 2020 else 17]:
            usage[t, w] = (
                a[a.week <= w].groupby("player_id").touch.sum().to_dict(),
                (
                    s[s.week <= w].groupby("player_id").offense_snaps.sum().to_dict()
                    if s is not None
                    else {}
                ),
            )
    return candidates, usage


def baseline(stage, lg):
    m = Panel(stage, lg, [("live", 0), ("direct2", 1.0)])
    v = m.peers
    roles = pd.read_parquet(Y / f"roles-{stage}.parquet")
    roles = roles[roles.h.eq(1)][
        book.KEY
        + [
            "startcount",
            "recent_n",
            "starts",
            "score",
            "draft",
            "age0",
            "fraction",
            "recent",
        ]
    ]
    v = v.merge(roles, on=book.KEY, how="left", validate="1:1")
    v["medical"] = False
    for t, a in v.groupby("t"):
        reserve, out = unavailable(RAW, t, 14)
        v.loc[a.index, "medical"] = a.player_id.isin(reserve | set(out))
    idx = v.set_index(book.KEY).index.get_indexer(
        pd.MultiIndex.from_frame(m.d[book.KEY])
    )
    assert min(idx) >= 0
    use = m.ok & ~v.medical.values[idx]
    v.loc[idx[use], BASE] = m.predict(None, m.jobs[1])[0][use]
    return v


def cohort(v, group):
    if group == "C":
        d = v[(v.kind == "vet") & (v.pos == "QB") & (v.age >= 30)].copy()
        d["entry"] = d.t
        d["year"] = 1
        d["tier"] = np.where(d.age < 34, 1, 2)
    else:
        d = v[(v.kind == "young") & (v.pos == ("QB" if group == "A" else group))].copy()
    return d.astype({"tier": int, "entry": int, "year": int}).reset_index(drop=True)


def usage_units(d, usage, pos):
    unit = 180 if pos == "RB" else 80
    rows = []
    for x in d.itertuples():
        touch = snap = found = 0
        for t in range(x.entry, x.t + 1):
            u, s = usage[t, 14 if t == x.t else 16 if t <= 2020 else 17]
            touch += u.get(x.player_id, 0) / unit
            found += x.player_id in s
            snap += s.get(x.player_id, 700 * u.get(x.player_id, 0) / unit) / 700
        rows.append((touch, snap, found))
    return np.array(rows).T


def usage_rules():
    return list(
        product(
            [0, 0.5, 1],
            ["exp", "precision"],
            [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256],
            [-0.25, 0, 0.25],
            [0.125, 0.25, 0.5, 1],
        )
    )


def skill(d, usage, group, rules):
    touch, snap, found = usage_units(d, usage, group)
    d["work"] = touch
    d["snaps"] = found
    old = d.weight.values
    weights = []
    for share, form, rate, cap, strength in rules:
        x = (
            rate
            * ((1 - share) * touch + share * snap)
            * (d.pick.fillna(300).clip(1, 300).values / 100) ** cap
        )
        full = np.exp(-x) if form == "exp" else 1 / (1 + x)
        weights.append(
            np.where(d.linked.astype(bool), old + strength * (full - old), 0)
        )
    nfl = book.arr(d, "n")
    return nfl + np.asarray(weights)[:, :, None] * (book.arr(d, "p") - nfl), None


def analogs(a, train, width):
    def fields(f):
        return np.column_stack(
            [
                f.age0 * (12 if width < 0 else 3),
                f.score,
                f.draft * 1.6,
                f.starts.clip(0, 36) / 16,
                f.fraction * 1.6,
                f.recent,
            ]
        )

    w = cdist(fields(a), fields(train), "sqeuclidean")
    w = np.exp(-0.5 * (w - w.min(1, keepdims=True)) / width**2)
    return w @ train.actual / w.sum(1)


def games(a, past, base, rules):
    t = a.t.iloc[0]
    tr = past[(past.t + past.h < t)]
    surface = {
        w: np.column_stack([analogs(a, tr[tr.h == h], w) for h in range(1, 6)])
        for w in set(x[0] for x in rules)
    }
    values = []
    for width, mode, strength, established in rules:
        target = surface[width]
        if mode == "shape":
            target = target / np.maximum(0.5, target[:, :1]) * base[:, :1]
        if established:
            strength = strength * (a.starts.values[:, None] >= 12)
        values.append((1 - strength) * base + strength * target.clip(0.01, 16.99))
    return np.array(values)


def qb(d, past, group, rules, stage, lg):
    with (Y / f"{stage}.pkl").open("rb") as f:
        pars = pickle.load(f)
    z = np.tile(book.arr(d, "base"), (len(rules), 1, 1))
    g = np.full((len(rules) + 1, len(d), 5), np.nan)
    act = g[0].copy()
    d["use"] = d.recent_n.ge(3) & ~d.medical
    for t, a in d[d.use].groupby("t"):
        look = past[past.t.eq(t)].pivot(index="player_id", columns="h", values="actual")
        act[a.index] = look.reindex(index=a.player_id, columns=range(1, 6)).values
        job = "direct2" if group == "A" else "live"
        a = a.copy()
        if job == "direct2":
            r = pd.read_parquet(Y / f"roles-{stage}.parquet", filters=[("t", "=", t)])
            v = r.pivot(index="player_id", columns="h", values="direct2").reindex(
                a.player_id
            )
            for h in range(1, 6):
                a[f"direct2_{h}"] = v[h].values
        original = [(job, 1)]
        _, base = reprice(a, lg, pars[lg, t], original, False)
        arr = games(a, past, base[0], rules)
        jobs = [("x" + str(j), 1) for j in range(len(rules))]
        cols = {f"x{j}_{h+1}": x[:, h] for j, x in enumerate(arr) for h in range(5)}
        a = pd.concat([a, pd.DataFrame(cols, index=a.index)], axis=1)
        v, g[:, a.index] = reprice(a, lg, pars[lg, t], original + jobs, False)
        w = np.zeros_like(v[0])
        if group == "A":
            w[:] = a.weight.values[:, None]
            w[a.year.eq(3), 4] = 0
        # Preserve even tiny differences in the two vintage veteran archives.
        z[:, a.index] += (v[1:] - v[0]) * (1 - w)
    return z.clip(0), (act, g)


def make(v, hist, group, stage, lg, rules):
    d = cohort(v, group)
    pred, work = (
        qb(d, hist[0], group, rules, stage, lg)
        if group in ["A", "C"]
        else skill(d, hist[1], group, rules)
    )
    assert np.isfinite(pred).all()
    return d, pred, work


def target(v, mode):
    return v["paid" + mode].values + v.balance.values


def early_score(v, d, z, work):
    # Keep all peers even when the target cohort starts earlier than the selection sample.
    base = book.arr(d, "base") @ W
    pb = book.arr(v, "base") @ W
    jmap = pd.MultiIndex.from_frame(d[book.KEY]).get_indexer(
        pd.MultiIndex.from_frame(v[book.KEY])
    )
    i, j = np.nonzero(
        (d.t.values[:, None] == v.t.values)
        & (abs(base[:, None] - pb) <= np.maximum(1, 0.25 * base[:, None]))
        & (np.arange(len(d))[:, None] != jmap)
    )
    cnt = np.bincount(i, minlength=len(d))

    def mass(ok):
        a = d[ok & d.entry.ge(2009)]
        n = a.groupby(["entry", "player_id"]).t.transform("size")
        m = a.groupby("entry").player_id.transform("nunique")
        return (1 / (m * n * a.entry.nunique())).reindex(d.index, fill_value=0).values

    y = target(d, "cash")
    impact = (y[i] - target(v, "cash")[j]) * 18.5 * mass(cnt > 0)[i] / cnt[i]
    dynamic = jmap[j] >= 0
    quote = z @ W
    scores = []
    for q in np.array_split(quote, max(1, len(z) // 12)):
        other = np.tile(pb[j], (len(q), 1))
        other[:, dynamic] = q[:, jmap[j[dynamic]]]
        scores.extend((np.sign(q[:, i] - other) - np.sign(base[i] - pb[j])) @ impact)
    mse = ((37 * (quote - y)) ** 2 - (37 * (base - y)) ** 2) @ mass(True)
    err = np.zeros(len(z))
    if work is not None:
        actual, g = work
        valid = np.isfinite(actual) & (d.entry.values[:, None] >= 2009)
        e = np.nanmean(np.where(valid, g - actual, np.nan), axis=1)
        loss = np.nanmean(e**2, axis=1)
        err = loss[1:] - loss[0]
    return np.column_stack([scores, mse, err])


def choose():
    history0 = history("early")
    vs = {lg: baseline("early", lg) for lg in FORMATS}
    locked = {}
    report = []
    for group in GROUPS:
        rules = (
            list(
                product(
                    [0.4, 0.75, 1.3, 2.5, -0.75, -1.5],
                    ["level", "shape"],
                    [0.125, 0.25, 0.5, 0.75, 1],
                    [False, True],
                )
            )
            if group in ["A", "C"]
            else usage_rules()
        )
        scores = []
        for lg, v in vs.items():
            d, z, w = make(v, history0, group, "early", lg, rules)
            scores.append(early_score(v, d, z, w))
        g, m, e = np.mean(scores, 0).T
        valid = (m <= 0) & ((e < 0) if w is not None else True)
        best = (
            int(np.argmax(np.where(valid, g, -np.inf)))
            if valid.any()
            else int(np.argmax(g))
        )
        locked[group] = dict(rule=rules[best], eligible=bool(valid.any()))
        if w is not None:
            locked[group]["workload_only"] = rules[int(np.argmin(e))]
            locked[group]["including_takeovers"] = rules[
                min((j for j, r in enumerate(rules) if not r[-1]), key=lambda j: e[j])
            ]
        for j, r in enumerate(rules):
            report.append(
                [
                    group,
                    *[str(r), j == best],
                    scores[0][j, 0],
                    scores[1][j, 0],
                    g[j],
                    m[j],
                    e[j],
                ]
            )
        print(group, locked[group], report[best - len(rules)], flush=True)
    pd.DataFrame(
        report,
        columns="group rule chosen sf one pooled mse_delta games_error_delta".split(),
    ).to_csv(HERE / "second_early.csv", index=False, float_format="%.6f")
    LOCK.write_text(json.dumps(locked, indent=2) + "\n")


if __name__ == "__main__" and sys.argv[1] == "early":
    choose()
