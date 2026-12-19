"""Public nflverse inputs. Keep all rows in scratch, export aggregates only."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from study import HOME, SEED, B, E

sys.path.insert(0, str(HOME.parent / "market/rb_capital"))
from outcome import second, solve, within

RAW = Path(os.environ["RAW"])


def weekly(last):
    """Replacement at each cutoff is computed only with weeks through that cutoff."""
    rows = []
    for year in range(1999, last + 1):
        a = pd.read_parquet(
            RAW / f"stats_player_week_{year}.parquet",
            columns=[
                "season_type",
                "player_id",
                "team",
                "week",
                "position",
                "carries",
                "receptions",
                "targets",
                "fantasy_points_ppr",
            ],
        )
        a = a[
            a.season_type.eq("REG")
            & a.position.eq("RB")
            & a.week.le(16 + (year >= 2021))
        ].copy()
        assert not a.duplicated(["player_id", "week"]).any()
        a["touch"] = a.carries.fillna(0) + a.receptions.fillna(0)
        a["opp"] = a.carries.fillna(0) + a.targets.fillna(0)
        a["den"] = a.groupby(["week", "team"]).touch.transform("sum")
        a["points"] = (
            a.fantasy_points_ppr.fillna(0) - a.receptions.fillna(0) * 0.5
        ).clip(lower=0)
        for cut, b in [("w", a[a.week <= 14]), ("full", a)]:
            g = b.groupby("player_id")
            d = g[["points", "opp", "touch", "den"]].sum()
            d["games"] = g.size()
            d["share"] = d.touch / d.den.clip(lower=1)
            ppg = d.points / d.games
            ref = ppg[d.games >= 8].nlargest(36)
            assert len(ref) == 36
            d["ref"] = ref.iloc[24:].mean()
            d["par"] = ppg - d.ref
            d["value"] = (d.par * d.games).clip(lower=0)
            rows.append(d.assign(t=year, cut=cut))
    a = pd.concat(rows).reset_index().set_index(["player_id", "t"])
    return [a[a.cut.eq(s)] for s in ("w", "full")]


def attach(d, w):
    a = d.copy()
    idx = pd.MultiIndex.from_frame(d[["player_id", "t"]])
    for col in ["share", "touch", "opp", "games", "points"]:
        a["r" + col] = w[col].reindex(idx).fillna(0).to_numpy()
    a["rpar"] = a.rpoints / a.rgames.clip(lower=1) - a.t.map(
        w.ref.groupby(level=1).first()
    )
    assert a.rpar.notna().all()
    return a


def future(d, full, h, col):
    return (
        full[col]
        .reindex(pd.MultiIndex.from_arrays([d.player_id, d.t + h]))
        .fillna(0)
        .to_numpy()
    )


def panel(w, full, end):
    p = (
        pd.read_parquet(RAW / "players.parquet")
        .dropna(subset="gsis_id")
        .set_index("gsis_id")
    )
    # Pick file defines the historical drafted cohort, including eight
    # unidentified no-stat picks. Their keys can never join to an NFL line.
    a = pd.read_parquet(E / "history/draft.parquet")
    a = a.assign(
        player_id=a.gsis_id.fillna(
            "slot-" + a.season.astype(str) + "-" + a.pick.astype(str)
        ),
        entry=a.season,
        draft_round=a["round"],
    )
    m = p.reset_index().rename(columns={"gsis_id": "player_id", "draft_pick": "pick"})
    m["entry"] = m.draft_year.fillna(m.rookie_season)
    m = m[
        m.entry.between(1999, end)
        & (m.entry.ge(2008) | m.draft_year.isna())
        & ~m.player_id.isin(a.player_id)
        & m.player_id.isin(w.index.get_level_values(0))
    ]
    columns = ["player_id", "entry", "pick", "draft_round"]
    d = pd.concat([a[columns], m[columns]], ignore_index=True)
    assert d.player_id.is_unique
    d["entry"] = d.entry.astype(int)
    d["tier"] = np.select([d.draft_round.eq(1), d.draft_round.isin([2, 3])], [1, 2], 4)
    d["pick"] = d.pick.fillna(300)
    d = pd.concat(
        [d.assign(year=j, t=d.entry + j - 1) for j in [1, 2]], ignore_index=True
    )
    d = d[d.t.le(end)].reset_index(drop=True)
    birth = pd.to_datetime(d.player_id.map(p.birth_date))
    d["age"] = (
        (pd.to_datetime(d.t.astype(str) + "-09-01") - birth).dt.days / 365.25
    ).fillna(21.98 + d.year)
    d = attach(d, w)
    prev = future(d, full, -1, "games") * (d.year == 2)
    return d[(d.rgames + prev >= 4) | (d.pick < 300)].reset_index(drop=True)


def priors(old, full):
    # Historical context only. Each horizon borrows only labels available
    # before that draft, never the player's own rookie statistics.
    a = old[old.year.eq(1)].copy()
    a["source"] = "draft-slot only"
    for j in range(5):
        v = future(a, full, j, "value")
        x = np.log2(a.pick.values)
        ker = np.exp(-0.5 * ((x[:, None] - x) / 0.85) ** 2) * (
            a.entry.values[:, None] > a.entry.values + j
        )
        a[f"par{j + 1}"] = (ker @ v) / np.where(ker.sum(1) > 0, ker.sum(1), np.nan)
    a.to_parquet(E / "history/slot.parquet")
    a.groupby(["entry", "source"]).agg(
        backs=("pick", "size"),
        drafted=("pick", lambda z: (z < 300).sum()),
        available=("par1", "count"),
        mean_par1=("par1", "mean"),
        mean_par2=("par2", "mean"),
    ).to_csv(HOME / "slots2.csv", float_format="%.6g")


def compare(d, full, start, end, last):
    a = d[(d.year == 1) & (d.rgames >= 8) & d.entry.between(start, end)].copy()
    a["high"] = (a.tier <= 2).astype(int)
    a = a[a.groupby("entry").high.transform("nunique") == 2]
    cols = np.column_stack(
        [
            a.rpar,
            a.rpar.clip(lower=0),
            a.rgames,
            a.age,
            a.ropp / a.rgames,
            a.rtouch / a.rgames,
            a.rpar * a.rgames,
            a.rshare,
        ]
    )
    a["par23"] = future(a, full, 1, "value") + future(a, full, 2, "value") / 1.08
    a["retention"] = 100 * (future(a, full, 1, "share") - a.rshare)
    results = []
    trend = []
    by_tier = []
    for metric in ("par23", "retention"):
        keep = a.entry + (2 if metric == "par23" else 1) <= last
        g = a[keep].reset_index(drop=True)
        y = g[[metric]].values
        x = cols[keep]
        x = (x - x.mean(0)) / np.maximum(x.std(0), 1e-6)
        for tiers in [False, True]:
            z = (
                np.column_stack([g.tier == 1, g.tier == 2])
                if tiers
                else g[["high"]].values
            )
            X = np.column_stack([z, x])
            labels = ["R1-Late", "R23-Late", "R1-R23"] if tiers else ["High-Late"]
            C = np.pad(
                np.array([[1, 0], [0, 1], [1, -1]] if tiers else [[1]]),
                [(0, 0), (0, x.shape[1])],
            )
            m = within(X, y, g.entry.values)
            k = len(m)
            rng = np.random.default_rng(SEED)
            draws = rng.multinomial(k, np.ones(k) / k, B)
            cls = solve((draws @ m.reshape(k, -1)).reshape(B, *m.shape[1:]), C)
            ply = second(X, y, g, B, rng, C)
            point = solve(m.sum(0), C)[:, 0]
            for j, label in enumerate(labels):
                results.append(
                    dict(
                        start=start,
                        end=g.entry.max(),
                        classes=k,
                        n=len(g),
                        r1=sum(g.tier == 1),
                        r23=sum(g.tier == 2),
                        metric=metric,
                        contrast=label,
                        gap=point[j],
                        **dict(
                            zip(
                                ["lo", "hi", "plo", "phi"],
                                np.r_[
                                    np.nanpercentile(cls[:, j, 0], [2.5, 97.5]),
                                    np.nanpercentile(ply[:, j, 0], [2.5, 97.5]),
                                ],
                            )
                        ),
                    )
                )
            beta = solve(m.sum(0), np.eye(X.shape[1]))
            g["resid"] = (y - x @ beta[z.shape[1] :]).ravel()
            if tiers:
                for entry, f in g.groupby("entry"):
                    means = f.groupby("tier").resid.mean().reindex([1, 2, 4])
                    by_tier.append(
                        {
                            "entry": entry,
                            "metric": metric,
                            "r1": sum(f.tier == 1),
                            "r23": sum(f.tier == 2),
                            "late": sum(f.tier == 4),
                            "r1_minus_late": means[1] - means[4],
                            "r23_minus_late": means[2] - means[4],
                            "r1_minus_r23": means[1] - means[2],
                        }
                    )
            else:
                for entry, f in g.groupby("entry"):
                    group = f.groupby("high").resid.mean()
                    trend.append(
                        {
                            "entry": entry,
                            "metric": metric,
                            "n": len(f),
                            "high": f.high.sum(),
                            "gap": group[1] - group[0],
                        }
                    )
    return results, trend, by_tier


def eras(w, full, early):
    end = 2014 if early else 2023
    d = panel(w, full, end)
    out = []
    annual = []
    tiers = []
    for lo, hi in (
        [(1999, 2007), (2008, 2014)] if early else [(2008, 2014), (2016, 2023)]
    ):
        res, t, by_tier = compare(d, full, lo, hi, 2015 if early else 2025)
        out += res
        annual += t
        tiers += by_tier
    name = "train" if early else "confirm"
    pd.DataFrame(tiers).to_csv(
        HOME / f"tiers2_{name}.csv", index=False, float_format="%.8g"
    )
    df = pd.DataFrame(out)
    df.to_csv(HOME / f"era2_{name}.csv", index=False, float_format="%.8g")
    pd.DataFrame(annual).to_csv(
        HOME / f"trend2_{name}.csv", index=False, float_format="%.8g"
    )
    print(df[df.contrast == "High-Late"].round(3).to_string(index=False))
    if early:
        old = d[d.entry <= 2007].copy()
        priors(old, full)
        old.to_parquet(E / "history/old.parquet")
    return df


if __name__ == "__main__":
    eras(*weekly(2015), True)
