from pathlib import Path
import os, pandas as pd, numpy as np

O = Path(os.environ["O"])


def timing(c):
    n = int(c[1:])
    return (
        "aug"
        if 70 <= n <= 83
        else "entry" if n in [1, 4, 5, 57, *range(43, 56), *range(62, 69)] else "nfl"
    )


def lookup(lg):
    d = pd.read_pickle(O / f"mark-{lg}.pkl").set_index("pid")
    live = pd.read_parquet(
        os.environ["MARK"], filters=[("lg", "=", lg), ("t", "=", 2025)]
    )
    idx = live.player_id
    d.loc[idx, "inc"] = (
        live[[f"v{i}" for i in range(5)]].values @ (1.08 ** -np.arange(5)) * 37
    )
    a = pd.read_parquet(Path(os.environ["DP"]) / f"published-{lg}.parquet")
    a = a[
        a.kind.eq("published") & a.use & ~a.pick & a.price.gt(0) & a.date.dt.month.eq(8)
    ]
    stamps = a.groupby(a.date.dt.year).date.max()
    v = pd.read_pickle(Path(os.environ["BOOK"]) / f"{lg}-later.pkl")
    ids = {(r.t, r.player_id): r.pid for r in v[v.kind.eq("pick")].itertuples()}
    return d, stamps, ids


def load(c, lg, context):
    d, stamps, ids = context
    z = pd.read_pickle(O / f"{c}-{lg}.pkl").reset_index(drop=True)
    mode = timing(c)
    if mode == "aug":
        z["df"] = 1.08 ** (
            -(pd.Timestamp("2026-08-28") - z.t.map(stamps)).dt.days / 365.25
        )
    else:
        z["df"] = 1.08 ** (z.t - (2026 if mode == "entry" else 2025))
    z["start"] = z.t + int(mode == "nfl")
    m = z.peer.str.startswith("slot-", na=False)
    if m.any():
        z.loc[m, "peer"] = [ids[k] for k in zip(z.t[m], z.peer[m])]
    for field, life, cash in [("player_id", "truth", "earned"), ("peer", "y", "e")]:
        diff = abs(z[life] - z[cash] - z[field].map(d.inc).fillna(0) * z.df)
        if (diff > 0.0001).any():
            raise ValueError((c, lg, field, diff.max(), int((diff > 0.0001).sum())))
    return z


if __name__ == "__main__":
    for lg in ["sf", "1qb"]:
        ctx = lookup(lg)
        for f in sorted(O.glob(f"[AR]??-{lg}.pkl")):
            load(f.name[:3], lg, ctx)
