"""Build matched forecast and training panels in private scratch only."""

import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

D = Path(__file__).resolve().parent
K = D.parent / "ktc"
sys.path[:0] = [
    str(D.parents[1]),
    str(D.parent),
    str(K),
    str(Path(os.environ["PROS"]) / "tools"),
]
import one_method as om
import trade_par as draft
from gains.redux import discount

from fit.young_qb.starter import forecast

W = 1.08 ** -np.arange(5)
OUT = Path(os.environ["OUT"])
BLEND = Path(os.environ["BLEND"])
RAW = Path(os.environ["RAW"])
LG = ("sf", "1qb")
H = [f"q{i}" for i in range(5)]
POS = om.POS
NAMES = ["live", "shared", "separate", "flat", "half"]
assert all([om.LV[key][p] for p in POS] == draft.LEVEL[key] for key in ["100", "50"])


def mark(values, ids, years):
    assert set(np.unique(years)) <= set(values.index.get_level_values(1))
    return values.reindex(pd.MultiIndex.from_arrays([ids, years])).fillna(0).to_numpy()


def annual(q, k, b):
    z = q * k
    return z * (1 + b * np.maximum(0, 1 - z / 2))


def target(lg):
    y = om.replay_points(lg)
    assert y.index.get_level_values(1).max() == 2025
    return y


@lru_cache(None)
def school(lg, dated):
    """Use the original private work files for exact archive reproduction."""
    root = Path(os.environ["PROS" if dated else "ARCH"])
    s = draft.seasons()
    inputs = []
    for p in POS:
        d = draft.read(p, root / "work", root / "outputs")
        d = d[
            d.cap_source.eq("held out")
            | (dated & d.pick.notna() & d.draft_class.between(2022, 2025))
        ].reset_index(drop=True)
        assert d.gsis_id.is_unique and d.gsis_id.notna().all()
        x = d[draft.COLS[p]].to_numpy(float)
        y = draft.targets(d, s, lg)
        a = d[["gsis_id", "pos", "draft_class", "draft_round", "pick"]].rename(
            columns={"gsis_id": "player_id", "draft_class": "start"}
        )
        a["age"] = draft.entry_age(d)
        inputs.append((a, x, y))
    return inputs


@lru_cache(None)
def entrant(lg, t, omit=0, end=0):
    # Dated arm only uses finished labels up to end, even in the inner fit.
    pieces = []
    for d, x, y in school(lg, bool(end)):
        test = d.start.eq(t).values
        fit = ~d.start.isin([t, omit]).values
        a = d.loc[test].copy()
        for j, k in enumerate(H):
            ok = fit & ((d.start.values + j <= end) if end else True)
            assert not (test & ok).any() and ok.sum() > x.shape[1]
            q = x[test]
            if end:
                q = q.clip(x[ok].min(0), x[ok].max(0))
            a[k] = draft.frozen_fit(x[ok], y[ok, j], q)
        pieces.append(a)
    return pd.concat(pieces, ignore_index=True)


def training_rookies(lg, t, dated, y):
    end = t - 2 if dated else 2025
    ref = pd.concat(
        [
            entrant(lg, u, t, end if dated else 0)
            for u in range(2015, (end if dated else 2021) + 1)
            if u != t
        ],
        ignore_index=True,
    )
    a = ref.melt(
        id_vars=["start", "player_id", "pos"],
        value_vars=H,
        var_name="j",
        value_name="par",
    )
    a["h"] = a.j.str[1:].astype(int) + 1
    a["season"] = a.start + a.h - 1
    a = a[a.season <= end].copy()
    assert not a.start.eq(t).any()
    a["v"] = mark(y, a.player_id, a.season)
    return a


def live_rate(ref, b):
    w = W[ref.h - 1]
    return brentq(
        lambda k: w @ (annual(ref.par.values, k, ref.pos.map(b).values) - ref.v.values),
        0,
        5,
    )


def nfl_history(B, s, lg, y, omit, skip):
    a = s.reset_index()
    a = a[a.season.between(2015, 2025) & ~a.season.isin(skip) & ~a.player_id.isin(omit)]
    r = om.RULE[lg][0]
    a["par"] = (a[r] - a.g * a.pos.map(om.LV[r])).clip(0)
    a["v"] = mark(y, a.player_id, a.season)
    b = B[~B.player_id.isin(omit)]
    parts = []
    for t in range(2014, 2025):
        f = om.project(b, lg, t)
        z = b.loc[b.t.eq(t), ["player_id", "pos", "t", "h"]].copy()
        z["season"] = z.t + z.h
        z = z[~z.season.isin(skip)]
        z["par"] = f.values[f.index.get_indexer(z.player_id), z.h.values - 1]
        z["v"] = mark(y, z.player_id, z.season)
        parts.append(z)
    return a, pd.concat(parts, ignore_index=True)


@lru_cache(None)
def jobs(t):
    return forecast(RAW, t, 14)


def dated_peers(B, lg, t):
    # Forecast all five horizons even when only the first has an outcome.
    info = B[B.t.eq(t) & B.h.eq(1)].copy()
    b = pd.concat(
        [B[B.t < t], *[info.assign(h=h) for h in range(1, 6)]], ignore_index=True
    )
    f, state = om.project(b, lg, t, True, jobs=jobs(t))
    g = (
        info.set_index("player_id")
        .loc[f.index, ["exp", "age", "pos", "pick", "career"]]
        .join(state[["survival", "games_if_active", "hit", "margin"]])
    )
    g[H] = f.values
    g["start"] = t + 1
    g["age"] += 1
    return g.reset_index()


def archive(lg, t, test):
    a, c = [
        pd.read_parquet(BLEND / f"{lg}-{n}.parquet")
        .query("start==@t")
        .reset_index(drop=True)
        for n in ["a", "c"]
    ]
    a[H] = test.set_index("player_id").loc[a.player_id, H].values
    f = pd.read_parquet(BLEND / "cash_panel.parquet")
    f = f[(f.lg == lg) & (f.t == t - 1)]
    c[H] = f.pivot(index="player_id", columns="h", values="par").loc[c.player_id].values
    for g in [a, c]:
        np.testing.assert_allclose(g[H[-1]], g.par, atol=1e-6)
        full = annual(g[H].values, g.k.values[:, None], g.beta.values[:, None]) @ W
        np.testing.assert_allclose(g.live, full, atol=1e-6)
    return a, c


def main():
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    B, s = om.panel(14, cur, expanded=True)
    B = B[B.t.lt(2026) & (B.g + B.prev >= 4)].copy()
    s = s[s.index.get_level_values("season") < 2026]
    assert (B.t + B.h).max() == 2025
    picks = pd.read_csv(
        Path(os.environ["PROS"]) / "data/nfl/draft_picks.csv", low_memory=False
    )
    for lg in LG:
        y = target(lg)
        raw, all_h = nfl_history(B, s, lg, y, [], [])
        for mode, years in [
            ("archive", range(2015, 2022)),
            ("dated", range(2019, 2026)),
        ]:
            for t in years:
                dest = OUT / f"{lg}-{mode}-{t}.pkl"
                if dest.exists():
                    continue
                dated = mode == "dated"
                test = entrant(lg, t, 0, t - 2 if dated else 0)
                r = training_rookies(lg, t, dated, y)
                if dated:
                    a = raw[raw.season <= t - 2]
                    v = all_h[all_h.season <= t - 2]
                    rook, vet = test, dated_peers(B, lg, t - 1)
                    assert max(v.season.max(), r.season.max()) <= t - 2
                else:
                    rook, vet = archive(lg, t, test)
                    skip = range(t, t + 5)
                    omit = picks.loc[picks.season.eq(t), "gsis_id"].dropna()
                    a, v = nfl_history(B, s, lg, y, omit, skip)
                    assert (
                        not v.season.isin(skip).any()
                        and not v.player_id.isin(rook.player_id).any()
                    )
                assert not vet.player_id.isin(rook.player_id).any()
                k = a.par @ a.v / (a.par @ a.par)
                b = discount(v, "par", k)
                kr = live_rate(r, b)
                if not dated:
                    for g, rate in [(rook, kr), (vet, k)]:
                        np.testing.assert_allclose(g.k, rate, atol=1e-7)
                        np.testing.assert_allclose(g.beta, g.pos.map(b), atol=1e-6)
                pd.to_pickle((k, kr, b, r, v, rook, vet), dest)
                print(
                    lg,
                    mode,
                    t,
                    len(rook),
                    len(vet),
                    round(37 * k, 3),
                    round(37 * kr, 3),
                    flush=True,
                )


if __name__ == "__main__":
    main()
