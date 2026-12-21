"""Paired annual losses, reliability, clustered decisions and calendar checks."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

from fit.inseason.baseline import LEAGUES, WORK, K
from fit.inseason.folds import logloss
from fit.inseason.model import weight
from fit.inseason.prices import D, book

OUT = Path(__file__).resolve().parent
if os.environ.get("SCHEDULE_ONLY") == "1":
    OUT = OUT / "schedule"
elif os.environ.get("INSEASON_RETURNS") == "1":
    OUT = OUT / "returns"
    OUT.mkdir(exist_ok=True)
elif os.environ.get("INSEASON_LOCAL") == "1":
    OUT = OUT / "narrow"
    OUT.mkdir(exist_ok=True)
elif os.environ.get("INSEASON_SHAPE") == "1":
    OUT = OUT / "constrained"
    OUT.mkdir(exist_ok=True)
V = [f"v{i}" for i in range(5)]


def save(rows, path):
    pd.DataFrame(rows).to_csv(OUT / path, index=False, float_format="%.6f")


def losses(d):
    stationary = (
        d.sort_values("week").groupby(["player_id", "t", "h"]).team_games.diff().eq(0)
    )
    subsets = {
        "primary": d.young,
        "extended_only": ~d.young & ((d.g + d.prev) >= 4),
        "rookie": d.exp.eq(0),
        "early": d.week.between(0, 4),
        "mid": d.week.between(5, 13),
        "late": d.week.ge(14),
        "med": d.medical,
        "recent": d.recent.ge(0.75),
        "sitting": d.starts.eq(0),
        "next": d.h.eq(1),
        "first_round": d.pick.le(32),
        "age_25+": d.age.ge(25),
        "no_new_team_game": stationary.reindex(d.index),
        "native_opener": d.h.eq(1) & d.week.ge(14) & d.opener2.notna(),
        "preseason": d.week.eq(0),
        "stage1": d.week.eq(1),
        "stage4": d.week.eq(4),
        "stage8": d.week.eq(8),
        "stage14": d.week.eq(14),
    }
    reliability = []
    rows = []
    for name, mask in subsets.items():
        a = d[mask & (d.young if name != "extended_only" else True)].copy()
        w = weight(a)
        w /= w.sum()
        for side in ["old", "new", "bridge"]:
            g = a[side + "_games"]
            row = {
                "group": name,
                "side": side,
                "ids": a.player_id.nunique(),
                "outcomes": a.groupby(["player_id", "finish"]).ngroups,
                "mae": w @ abs(g - a.games_y),
                "bias": w @ (g - a.games_y),
            }
            for lg in LEAGUES:
                err = g * a["rate_" + lg] - a["truth_" + lg]
                row[lg + "_rmse"] = np.sqrt(w @ (err**2))
                row[lg + "_bias"] = w @ err
            rows.append(row)
            if side == "bridge":
                continue
            for key, y in [
                ("first", a.opener),
                ("share", a.starts_y),
                ("surv", a.games_y.gt(0).astype(float)),
            ]:
                p = a[side + "_" + key]
                row[key + "_log"] = w @ logloss(y, p)
                # Bernoulli score for a random scheduled team game.
                row[key + "_bs"] = w @ (p**2 + (1 - 2 * p) * y)
                if name not in ["primary", "next", "native_opener"]:
                    continue
                for lower in np.arange(5) / 5:
                    i = (p >= lower) & (p < lower + 0.2)
                    if not i.any():
                        continue
                    reliability.append(
                        {
                            "group": name,
                            "side": side,
                            "event": key,
                            "from_p": lower,
                            "weight": w[i].sum(),
                            "people": a.player_id[i].nunique(),
                            "forecast": np.average(p[i], weights=w[i]),
                            "actual": np.average(y[i], weights=w[i]),
                        }
                    )
            act = a.games_y.gt(0)
            row["cond_mae"] = np.average(
                abs(a[side + "_cond"][act] - a.games_y[act]), weights=w[act]
            )
    save(rows, "losses.csv")
    save(reliability, "reliability.csv")


def load_week(lg, w):
    return pd.read_parquet(
        Path(os.environ["T"]) / f"week-{w}.parquet",
        filters=[("lg", "=", lg), ("t", "<=", 2025)],
    )


def decisions(lg, z):
    payout = pd.read_csv(K / f"replay_payout_{lg}.csv")
    assert payout.season.max() == 2025
    mark = load_week(lg, 17)
    mark = mark[mark.t == 2025].set_index("player_id")
    assert mark.closed.all() and mark.index.is_unique
    residual = mark[V].dot(D) * 37
    books = book(lg)
    money = payout.pivot(index="pid", columns="season", values="cash").fillna(0)
    snapshots = {w: load_week(lg, w) for w in range(1, 17)}
    rows = []
    for t, cohort in z[z.t <= 2024].groupby("t"):
        earn = money.loc[:, t + 1 : 2025].dot(D[: 2025 - t])
        future = residual * 1.08 ** (t - 2025)
        for w, q in cohort.groupby("week"):
            if not 1 <= w < (16 if t <= 2020 else 17):
                continue
            panel = snapshots[w]
            peers = panel[(panel.t == t) & panel.pos.ne("QB")].copy()
            assert not peers.closed.any() and len(peers) > 200
            peers["old"] = peers[V].dot(D) * 37
            peers["new"] = peers.old
            q = q[(q.g + q.prev >= 4) | q.linked].copy()
            if w == 14:
                slots = books[(books.kind == "pick") & (books.t == t)].copy()
                # Never use the eventual name to price a slot. Its player enters settlement only.
                slots["old"] = slots[[f"base{i}" for i in range(5)]].dot(D) * 37
                slots["new"] = slots.old
            for group in ["primary", "extended_only", "week14_picks"]:
                if group == "week14_picks" and w != 14:
                    continue
                use = q.young if group != "extended_only" else ~q.young
                active = q.copy()
                active.loc[~use, "new"] = active.loc[~use, "old"]
                pool = pd.concat(
                    [peers, active] + ([slots] if group == "week14_picks" else []),
                    ignore_index=True,
                )
                assert pool.player_id.is_unique
                ids = pool.player_id.where(
                    ~pool.player_id.str.startswith("slot-"),
                    pool.get("id", pool.player_id),
                )
                a = pool.old.to_numpy()
                b = pool.new.to_numpy()
                earned = ids.map(earn).fillna(0).to_numpy()
                y = earned + ids.map(future).fillna(0).to_numpy()
                for i in np.flatnonzero(pool.player_id.isin(active.player_id[use])):
                    mask = (np.abs(a - a[i]) <= max(37, 0.25 * a[i])) & (
                        np.arange(len(a)) != i
                    )
                    if not mask.any():
                        continue
                    x = pool.iloc[i]
                    old = np.sign(a[i] - a[mask])
                    new = np.sign(b[i] - b[mask])
                    paid = y[i] - y[mask]
                    regret = lambda call, paid=paid: np.mean(
                        (abs(paid) - call * paid) / 2
                    )
                    rows.append(
                        {
                            "lg": lg,
                            "t": t,
                            "week": w,
                            "player_id": x.player_id,
                            "group": group,
                            "entry": int(x.group),
                            "pairs": mask.sum(),
                            "flips": (new != old).sum(),
                            "old": regret(old),
                            "new": regret(new),
                            "earned": np.mean(
                                (new - old) * (earned[i] - earned[mask]) / 2
                            ),
                            "margin": np.mean((new - old) * paid / 2),
                            "truth": y[i],
                            "quote": a[i],
                            "shadow": b[i],
                        }
                    )
    return pd.DataFrame(rows)


def decisions_report(df):
    rows = []
    for (lg, group), d in df.groupby(["lg", "group"]):
        # Equal player within cut, cut within origin and origin across history.
        n = d.groupby(["t", "week"]).player_id.transform("size")
        m = d.groupby("t").week.transform("nunique")
        w = 1 / (n * m * d.t.nunique())
        z = d.assign(margin=d.margin * w, size=w)

        def boot(k, z=z):
            a = z.groupby(k)[["margin", "size"]].sum().values
            b = a[np.random.default_rng(312).integers(len(a), size=(5000, len(a)))].sum(
                axis=1
            )
            return np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975])

        l, u = boot("t")
        p, q = boot("entry")
        row = {
            "lg": lg,
            "group": group,
            "players": d.player_id.nunique(),
            "pairs": d.pairs.sum(),
            "flips": d.flips.sum(),
            "old_regret": w @ d.old,
            "new_regret": w @ d.new,
            "gain": w @ d.margin,
            "season_low": l,
            "season_high": u,
            "class_low": p,
            "class_high": q,
            "earned": w @ d.earned,
        }
        for side in ["quote", "shadow"]:
            err = d[side] - d.truth
            row[side + "_rmse"] = np.sqrt(w @ (err**2))
            row[side + "_bias"] = w @ err
        for t, a in d.groupby("t"):
            row[f"y{t}"] = a.groupby("week").margin.mean().mean()
        rows.append(row)
    save(rows, "decisions.csv")


if __name__ == "__main__":
    (OUT / "choices.json").write_bytes((WORK / "choices.json").read_bytes())
    all_rows = pd.read_parquet(WORK / "forecasts.parquet")
    losses(all_rows[all_rows.finish <= 2025])
    frame = pd.concat(
        [decisions(lg, pd.read_parquet(WORK / f"{lg}.parquet")) for lg in LEAGUES],
        ignore_index=True,
    )
    frame.to_parquet(WORK / "decisions.parquet")
    decisions_report(frame)
