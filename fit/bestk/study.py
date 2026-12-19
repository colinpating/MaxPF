"""Walk-forward replay of Week 14 levels. Run tune, then confirm in a separate process."""

import argparse
import inspect
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from features import K, choices, design, history, om
from gains.redux import discount
from scipy.special import expit

KEY = ["player_id", "t", "h"]


def panel(folder, early):
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    if early:
        # Change only the start of the archive in an isolated copy of the two builders.
        ns = dict(vars(om), RAW=str(folder / "raw"))
        for func in (om.weekly, om.panel):
            exec(  # noqa: S102 - trusted local panel source only
                inspect.getsource(func)
                .replace("range(2008,", "range(1999,")
                .replace("between(2010,", "between(2001,"),
                ns,
            )
        b, whole = ns["panel"](14, cur, base=2026)
        b = b[b.t + b.h <= 2015].copy()
        whole = whole[whole.index.get_level_values("season") <= 2015]
        assert (
            b.t.min() == 2001 and whole.index.get_level_values("season").min() == 1999
        )
    else:
        b, whole = om.panel(14, cur, base=2026)
    # Extend feature history only. Keep production age, experience and conversion unchanged.
    hist = whole
    if not early:
        ns = dict(vars(om), RAW=str(folder / "raw"))
        source = inspect.getsource(om.weekly).replace(
            "range(2008, base + 1)", "range(2006, 2008)"
        )
        exec(source, ns)  # noqa: S102
        extra = om.seasons(ns["weekly"](2026))
        assert set(extra.index.get_level_values("season")) == {2006, 2007}
        hist = pd.concat([extra, whole], verify_integrity=True)
    return history(b.reset_index(drop=True), hist), whole


def truth(folder, lg, early):
    ref = pd.read_csv(K / f"replay_title_odds_{lg}.csv")
    if early:
        yr = [
            pd.read_csv(folder / "vintage" / f"{lg}_{t}.csv") for t in range(2005, 2016)
        ]
        check = ref[ref.season == 2015].set_index("pid").d_title
        assert len(check) == len(yr[-1])
        np.testing.assert_allclose(
            check.reindex(yr[-1].pid), yr[-1].d_title, atol=1e-10
        )
        ref = pd.concat(yr)
    a = ref.set_index(["pid", "season"]).d_title * 100
    assert a.index.is_unique
    return a


def lookup(v, pid, season):
    return v.reindex(pd.MultiIndex.from_arrays([pid, season])).fillna(0.0).values


def rate(whole, v, lg, start, t):
    a = whole.reset_index()
    a = a[a.season.between(start, t - 1)]
    r = om.RULE[lg][0]
    p = np.maximum(0, a[r] - a.g * a.pos.map(om.LV[r])).values
    y = lookup(v, a.player_id, a.season)
    return (p @ y) / (p @ p)


class Fold:
    """Cache the invariant parts of one_method.project for the grid."""

    def __init__(self, d, pos, r, rule, year):
        self.tr = np.where((d.t + d.h < year).values)[0]
        self.te = np.where(
            ((d.t == year) & (d.h.map(lambda h: rule[h - 1]) == r)).values
        )[0]
        self.index = d.index[self.te]
        if not len(self.te):
            return
        t = d.iloc[self.tr]
        u = 1 / t.groupby(["player_id", t.t + t.h]).h.transform("size").values
        g = t.games.values
        lv = om.LV[r][pos]
        s = t["total" + r].values / np.maximum(1, g)
        self.cap = max(24.0, float((s - lv).max()) + 1)
        above = (s > lv) * 1.0
        self.targets = [
            ((g > 0) * 1.0, u, 4),
            ((g - 1) / 16, (g > 0) * u, 3),
            (above, g / 12 * u, 3),
            (np.maximum(0, s - lv) / self.cap, (g / 12 * above) * u, 1.0),
        ]

    def factors(self, X):
        x = X[self.tr]
        c = [om.fit(x, y, w, ridge) for y, w, ridge in self.targets]
        play, games, hit, margin = [expit(X[self.te] @ v) for v in c]
        return play * (1 + 16 * games), hit * margin * self.cap


class Replay:
    def __init__(self, b, whole, lg, folder, early):
        self.b = b
        self.lg = lg
        self.early = early
        start = 2005 if early else 2015
        years = range(2009, 2015) if early else [*range(2016, 2025), 2026]
        self.data = []
        self.years = years
        for pos in om.POS:
            d = b[b.pos == pos]
            for r in sorted(set(om.RULE[lg])):
                folds = [
                    Fold(d, pos, r, om.RULE[lg], y)
                    for y in range(start - 1, max(years) + 1)
                ]
                self.data.append(
                    (d, pos, r, om.design(d, r, pos), [f for f in folds if len(f.te)])
                )
        v = truth(folder, lg, early)
        h = b.loc[b.t >= start - 1, [*KEY, "pos", "age", "exp", "g", "prev"]].copy()
        h["v"] = lookup(v, h.player_id, h.t + h.h)
        h.loc[h.t == 2026, "v"] = np.nan
        self.h = h
        self.k = {t: rate(whole, v, lg, start, t) for t in years}

    def run(self, cfg):
        par = np.full(len(self.b), np.nan)
        for d, pos, r, live, folds in self.data:
            X = design(d, r, pos, cfg, live)
            for f in folds:
                games, scoring = f.factors(X)
                par[f.index] = games * scoring
        return self.price(par)

    def price(self, par):
        h = self.h.assign(par=par[self.h.index])
        assert np.isfinite(h.par).all()
        z = []
        for t, k in self.k.items():
            past = h[h.t + h.h < t]
            now = h[h.t == t].copy()
            coef = discount(past, "par", k)
            raw = now.par * k
            now["value"] = raw * (1 + now.pos.map(coef) * (1 - raw / 2).clip(lower=0))
            z.append(now)
        result = pd.concat(z)
        assert result.value.notna().all()
        return result


def collapse(rows):
    z = rows.copy()
    z[["v", "value"]] = z[["v", "value"]].mul(1.08 ** (1 - z.h), axis=0)
    return z.groupby(["player_id", "t", "pos"], as_index=False)[["v", "value"]].sum(
        min_count=1
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["tune", "confirm"])
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    early = args.action == "tune"
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    candidates = {x.label: x for x in choices()}
    if not early:
        selected = json.loads((out / "selected.json").read_text())
        candidates = {k: candidates[k] for k in selected}
    b, s = panel(args.folder, early)
    replays = [Replay(b, s, lg, args.folder, early) for lg in om.RULE]
    stats = []
    for name, cfg in {"live": None, **candidates}.items():
        tick = time.time()
        row = {"name": name, "cell": cfg.kind + "_" + cfg.mode if cfg else name}
        losses = []
        for replay in replays:
            lg = replay.lg
            z = replay.run(cfg)
            if not early:
                z.to_parquet(out / f"{lg}_{name}.parquet")
            a = collapse(z[z.t != 2026])
            e = (a.value - a.v).values
            row[lg] = np.sqrt(np.mean(e**2))
            row[lg + "_bias"] = e.mean()
            losses.extend(e**2)
        row["rmse"] = np.sqrt(np.mean(losses))
        stats.append(row)
        print(
            name,
            np.round(list(row.values())[2:], 6),
            round(time.time() - tick, 2),
            flush=True,
        )
        scores = pd.DataFrame(stats).sort_values("rmse")
        scores.to_csv(out / f"{args.action}.csv", index=False)
    if early:
        best = scores[scores.name != "live"].drop_duplicates("cell")
        assert len(best) == 12
        (out / "selected.json").write_text(
            json.dumps(best.name.tolist(), indent=2) + "\n"
        )
        print(best.to_string(index=False))


if __name__ == "__main__":
    main()
