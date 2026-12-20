"""Dated QB jobs and qualifying snaps. The frozen study uses Week 14. Live runs use their dated cut."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

Y = Path(os.environ.get("Y", "/tmp/yqb"))
RAW = Path(os.environ.get("RAW", "/tmp/nfl/raw"))
PEN = [2, 12, 64, 256]


def features(end, week=14, raw=RAW, live=False):
    raw = Path(raw)
    current = end if live else 2026
    sched = pd.read_parquet(
        raw / "sched.parquet",
        filters=[("season", "<=", end), ("game_type", "=", "REG")],
    )
    sched = sched[
        sched.week
        <= np.select([sched.season == current, sched.season <= 2020], [week, 16], 17)
    ]
    # A Sunday refresh can include a scheduled Monday QB who has not played.
    if live:
        sched = sched[(sched.season != end) | sched.home_score.notna()]
    starts = pd.concat(
        [
            sched[["season", "week", side + "_team", side + "_qb_id"]].rename(
                columns={side + "_team": "team", side + "_qb_id": "id"}
            )
            for side in ["away", "home"]
        ]
    ).sort_values(["season", "week"])
    meta = (
        pd.read_parquet(raw / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    keys = (
        meta.reset_index()
        .dropna(subset=["pfr_id"])
        .drop_duplicates("pfr_id", keep=False)
        .set_index("pfr_id")
        .gsis_id
    )
    stats = []
    for t in range(1999, end + 1):
        q = pd.read_parquet(
            raw / f"stats_player_week_{t}.parquet",
            filters=[
                ("position", "=", "QB"),
                ("season_type", "=", "REG"),
                ("week", "<=", week if t == current else 16 if t <= 2020 else 17),
            ],
        )
        z = q[
            [
                "player_id",
                "team",
                "season",
                "week",
                "attempts",
                "sacks_suffered",
                "fantasy_points_ppr",
                "receptions",
                "carries",
            ]
        ].copy()
        z["share"] = np.nan
        if t >= 2013 and (raw / f"snap_counts_{t}.parquet").exists():
            s = pd.read_parquet(raw / f"snap_counts_{t}.parquet")
            s = s[
                (s.game_type == "REG")
                & (s.position == "QB")
                & (s.week <= (week if t == current else 16 if t <= 2020 else 17))
            ].copy()
            s["player_id"] = s.pfr_player_id.map(keys)
            s = s.dropna(subset=["player_id"]).drop_duplicates(
                ["player_id", "week"], keep=False
            )
            z = z.drop(columns="share").merge(
                s[["player_id", "week", "offense_pct"]].rename(
                    columns={"offense_pct": "share"}
                ),
                on=["player_id", "week"],
                how="left",
                validate="1:1",
            )
        stats.append(z)
    d = pd.concat(stats, ignore_index=True).sort_values(["season", "week"])
    d["db"] = d.attempts.fillna(0) + d.sacks_suffered.fillna(0)
    d["pts"] = (d.fantasy_points_ppr.fillna(0) - d.receptions.fillna(0) * 0.5).clip(
        lower=0
    )
    kl = ["player_id", "season", "week"]
    ix = (
        starts.dropna(subset=["id"])
        .rename(columns={"id": "player_id"})
        .set_index(kl)
        .index
    )
    d["start"] = pd.MultiIndex.from_frame(d[kl]).isin(ix)
    d["exposure"] = d.share.fillna(np.maximum(d.start, (d.db / 30).clip(0, 1)))
    assert d.exposure.between(0, 1).all()
    for j in [15, 35]:
        d["unit" + str(j)] = ((d.exposure - j / 100) / (0.85 - j / 100)).clip(0, 1)
    # Start status and the final four games use team games, including after his last appearance.
    team = {
        (p, t): v.iloc[-1]
        for (p, t), v in d[d.week <= week].groupby(["player_id", "season"]).team
    }
    positions = {
        (t, k): list(g.id)
        for (t, k), g in starts[starts.week.le(week)].groupby(["season", "team"])
    }
    entry = meta.draft_year.fillna(meta.rookie_season)
    qbs = meta[meta.position.eq("QB")]
    active = set(zip(d.player_id, d.season))
    candidates = (
        active
        | {(i, t + 1) for i, t in active}
        | {
            (i, int(y) + h)
            for i, y in qbs.draft_year.dropna().items()
            for h in range(3)
        }
    )
    data = {}
    for (i, t), g in d.groupby(["player_id", "season"]):
        for cut in sorted({week, 17}):
            f = g[g.week <= cut]
            data[i, t, cut] = np.array(
                [
                    len(f),
                    f.pts.sum(),
                    f.db.sum(),
                    f.start.sum(),
                    f.unit15.sum(),
                    f.unit35.sum(),
                    f.unit15 @ f.pts,
                    f.share.notna().sum(),
                ]
            )
    zero = np.zeros(8)
    nstarts = starts.groupby(["id", "season"]).size().to_dict()
    first = set(zip(starts.id[starts.week == 1], starts.season[starts.week == 1]))
    rows = []
    for i, t in sorted(candidates):
        if t < 2001 or t > end or i not in meta.index:
            continue
        cur = data.get((i, t, week), zero)
        prev = data.get((i, t - 1, 17), zero)
        e = entry.at[i]
        exp = t - e if np.isfinite(e) else 5
        pick = meta.at[i, "draft_pick"]
        pick = pick if pd.notna(pick) and pick >= 1 else 300
        if not (cur[0] + prev[0] >= 4 or (pick < 300 and 0 <= exp <= 2)):
            continue
        born = meta.at[i, "birth_date"]
        age = (
            (pd.Timestamp(t, 9, 1) - pd.Timestamp(born)).days / 365.25
            if pd.notna(born)
            else 23 + exp
        )
        st = np.array(
            [float(i == v) for v in positions.get((t, team.get((i, t))), [])]
            + ([] if (i, t) in team else [0])
        )
        if not len(st):
            st = np.zeros(1)
        cum = cur + prev + data.get((i, t - 2, 17), zero)
        rows.append(
            {
                "player_id": i,
                "t": t,
                "starter": st[-1],
                "recent": st[-4:].mean(),
                "fraction": st.mean(),
                "last": prev[3] / 16,
                "recent_n": st[-4:].sum(),
                "opening": float((i, t) in first),
                "e": exp,
                "young": np.exp(-max(0, exp) / 2),
                "age0": (age - 26) / 10,
                "old": max(0, age - 30) / 6,
                "draft": np.log(301 / min(300, pick)) / 5.7,
                "db": cur[2] / 400,
                "game0": cur[0] / week,
                "score": (cur[1] + 0.5 * prev[1] - 12 * (cur[0] + 0.5 * prev[0]))
                / (6 * (4 + cur[0] + 0.5 * prev[0])),
                "starts": cum[3],
                "unit15": cum[4],
                "unit35": cum[5],
                "snaprows": cum[7],
                "stats_n": cum[0],
                # Replace only the current season's statistical weight when pricing relief snaps.
                "relief": cur[0] - cur[4],
                "points_off": cur[1] - cur[6],
                "startcount": cur[3],
                "name": meta.at[i, "display_name"],
            }
        )
    features = pd.DataFrame(rows)
    # Only outcomes before a given fit enter that date's training.
    labels = []
    for h in range(1, 6):
        s = features[(features.t + h <= (end - 1 if live else min(end, 2025)))]
        for x in s.itertuples():
            k = (x.player_id, x.t + h)
            labels.append(
                (
                    x.Index,
                    h,
                    int(k in first),
                    data.get((*k, 17), zero)[0],
                    nstarts.get(k, 0),
                )
            )
    return features, pd.DataFrame(
        labels, columns=["ix", "h", "wk1", "actual", "actual_starts"]
    )


def logistic(x, y, w, pen):
    def loss(b):
        v = x @ b
        return w @ (np.logaddexp(0, v) - v * y) + 0.5 * pen * (b[1:] @ b[1:]), x.T @ (
            w * (expit(v) - y)
        ) + pen * np.r_[0.0, b[1:]]

    res = minimize(
        loss,
        np.zeros(x.shape[1]),
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-11, "maxiter": 1000},
    )
    assert res.success
    return res.x


def predict(f, labels, t, penalties=PEN):
    cols = [
        "starter",
        "recent",
        "fraction",
        "opening",
        "last",
        "draft",
        "score",
        "db",
        "game0",
        "young",
        "age0",
        "old",
    ]
    train = labels[f.t.values[labels.ix] + labels.h.values < t].copy()
    assert train.h.max() == 5
    d = f[f.t == t]
    n = len(d)
    tab = f[cols].to_numpy()
    X = tab[train.ix]
    Z = np.repeat(tab[d.index], 5, axis=0)
    a = np.r_[X, Z]
    h = (np.r_[train.h, np.tile(np.arange(1, 6), n)] - 1) / 4
    raw = np.column_stack(
        [
            a,
            h,
            h * h,
            a * h[:, None],
            a[:, 5] * a[:, 9],
            a[:, 5] * a[:, 0],
            a[:, 1] * a[:, 9],
            a[:, 6] * a[:, 1],
            a[:, 6] * a[:, 9],
            a[:, 5] * a[:, 9] * a[:, 1],
        ]
    )
    tr = raw[: len(train)]
    x = np.column_stack(
        [np.ones(len(a)), (raw - tr.mean(0)) / np.maximum(0.05, tr.std(0))]
    )
    x, z = x[: len(tr)], x[len(tr) :]
    sample = f.loc[train.ix, ["player_id", "t"]].copy().reset_index(drop=True)
    sample["finish"] = sample.t + train.h.values
    w = 1 / sample.groupby(["player_id", "finish"]).t.transform("size").values
    out = d.loc[d.index.repeat(5)].copy()
    out["h"] = np.tile(np.arange(1, 6), n)
    target = train.actual.values / 17
    binary = train.wk1.values
    for pen in penalties:
        prob = expit(z @ logistic(x, binary, w, pen))
        out[f"opener{pen}"] = prob
        out[f"direct{pen}"] = 17 * expit(z @ logistic(x, target, w, pen))
        a, b = [
            17 * expit(z @ logistic(x, target, w * (binary == v), pen)) for v in [0, 1]
        ]
        out[f"job{pen}"] = a * (1 - prob) + b * prob
    return out.join(labels.set_index(["ix", "h"]), on=[out.index, "h"]).reset_index(
        drop=True
    )


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage != "early":
        assert Path("frozen.json").is_file()
    end = {"early": 2015, "later": 2025, "now": 2026}[stage]
    f, l = features(end)
    years = {"early": range(2009, 2015), "later": range(2016, 2025), "now": [2026]}[
        stage
    ]
    pd.concat([predict(f, l, t) for t in years], ignore_index=True).to_parquet(
        Y / f"roles-{stage}.parquet"
    )
