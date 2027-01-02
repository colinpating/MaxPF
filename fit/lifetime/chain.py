"""Isolated historical and current runs of one_method. No forecast files are edited."""

import inspect, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit

K = Path(__file__).resolve().parents[1] / "ktc"
sys.path.insert(0, str(K))
import one_method as om

# one_method prepends fit/ktc, which also has a reprice.py. Prefer this study's modules.
sys.path.insert(0, str(Path(__file__).resolve().parent))

POS = om.POS
W = 1.08 ** -np.arange(15)
LG = ["sf", "1qb"]


def panel(folder, complete=False, extended=True):
    # Use the same feature builder with a longer archive. Build the outcome grid separately.
    ns = dict(vars(om), RAW=str(folder / "raw"), NOW=2025 if complete else 2026)
    for fn in [om.weekly, om.panel]:
        src = inspect.getsource(fn)
        if extended:
            src = src.replace("range(2008,", "range(1999,").replace("between(2010,", "between(2001,")
        if complete and fn is om.panel:
            # The old in-season panel omits the penultimate base. Its outcome is known at year end.
            src = src.replace("z.t + h < NOW", "z.t + h <= NOW")
        exec(src, ns)
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    if complete:
        cur = cur.iloc[:0]
    kw = {"base": ns["NOW"], "complete": complete} if "base" in inspect.signature(om.panel).parameters else {}
    b, s = ns["panel"](17 if complete else 14, cur, **kw)
    b = b[b.h == 1].drop(columns=["games", "h"] + ["total" + k for k in om.LV]).reset_index(drop=True)
    required = set(range(2001 if extended else 2010, 2026 if complete else 2025)) | {ns["NOW"]}
    assert required <= set(b.t.unique())
    rows = []
    for h in range(1, 16):
        t = b[b.t + h <= 2025].assign(h=h)
        y = s.reindex(pd.MultiIndex.from_arrays([t.player_id, t.t + h])).fillna(0)
        t["games"] = y.g.values
        for r in om.LV:
            t["total" + r] = y[r].values
        rows.append(t)
    return b, pd.concat(rows, ignore_index=True), s


def predict(b, grid, base, limit, complete=False, exclude=(), historical=False, premium=1):
    """Common fit across h=1..limit per scoring and position. Full dates can use base outcomes."""
    tr = grid[
        (grid.h <= limit) & (grid.t + grid.h <= base - 1 + complete) & ~grid.player_id.isin(exclude)
    ].copy()
    assert (tr.t < tr.t + tr.h).all() and (tr.t + tr.h).max() <= base - 1 + complete
    tr["w"] = 1 / tr.groupby(["player_id", tr.t + tr.h, "pos"]).h.transform("size")
    te = b[b.t == base].copy()
    out = []
    for pos in POS:
        a = tr[tr.pos == pos]
        z = te[te.pos == pos]
        g, u = a.games.values, a.w.values
        for r in om.LV:
            hs = list(range(1, limit + 1))
            if r == "125" and not historical:
                hs = hs[:premium]
            if r == "100" and historical:
                continue
            if r == "100" and not historical:
                hs = hs[premium:]
            if not hs:
                continue
            d = pd.concat([z.assign(h=h) for h in hs], ignore_index=True)
            s = a["total" + r].values / np.maximum(1, g)
            lv = om.LV[r][pos]
            above, cap, gw = (s > lv) * 1.0, max(24.0, float((s - lv).max()) + 1), g / 12
            X, T = om.design(a, r, pos), om.design(d, r, pos)
            co = [
                om.fit(X, y, w * u, q)
                for y, w, q in (
                    ((g > 0) * 1.0, np.ones(len(g)), 4),
                    ((g - 1) / 16, (g > 0) * 1.0, 3),
                    (above, gw, 3),
                    (np.maximum(0, s - lv) / cap, gw * above, 1.0),
                )
            ]
            play, games, hit, margin = [expit(T @ c) for c in co]
            p = play * (1 + 16 * games) * hit * margin * cap
            out.append(
                d[["player_id", "t", "pos", "age", "exp", "h"]].assign(
                    par=p,
                    survival=play,
                    games_if_active=1 + 16 * games,
                    hit=hit,
                    margin=margin * cap,
                    lg="1qb" if r == "50" else "sf",
                )
            )
    result = pd.concat(out, ignore_index=True)
    assert result.par.notna().all() and len(result) == len(te) * limit * 2
    return result


def build(folder):
    for complete in [False, True]:
        b, grid, s = panel(folder, complete)
        if not complete:
            s.to_parquet(folder / "season.parquet")
            print("extended", grid.groupby(["h", "pos"]).size().unstack())
        for t in range(2006 if not complete else 2012, 2026 if complete else 2027):
            dest = folder / f"{'end' if complete else 'week'}{t}.parquet"

            if complete:
                d = predict(b, grid, t, 10, True, historical=True)
            else:
                d = predict(b, grid, t, 5)
                if t >= 2009:
                    z = predict(b, grid, t, 10)
                    d = pd.concat([d, z[z.h > 5]])
                if t == 2026:
                    z = predict(b, grid, t, 15)
                    d = pd.concat([d, z[z.h > 10]])
            d.to_parquet(dest, index=False)
            print(dest, flush=True)
    b, grid, s = panel(folder, False, False)
    print("production", grid.groupby(["h", "pos"]).size().unstack())
    pro = predict(b, grid, 2026, 5)
    orig, _ = om.panel(14, pd.read_csv(K / "current/dynasty_title.csv"))
    for lg in LG:
        a = pro[pro.lg == lg].pivot(index="player_id", columns="h", values="par")
        old = om.project(orig, lg, 2026)
        assert a.index.equals(old.index)
        np.testing.assert_allclose(a, old, atol=1e-5)
    d = predict(b, grid, 2026, 10)
    more = predict(b, grid, 2026, 15)
    pd.concat([pro, d[d.h > 5], more[more.h > 10]]).to_parquet(folder / "live.parquet", index=False)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
