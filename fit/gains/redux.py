"""Week 14 scoring trend. Research only. See README.md for cutoffs and estimands."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

FIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT))
from ktc import one_method as om

HALVES = (1, 3, 6, 12)
KEY = ["player_id", "t"]
K = FIT / "ktc"


def trends(weekly, week, col):
    """Recent minus all games, reduced in small samples. Missing season = no evidence."""
    g = weekly.loc[weekly.week <= week, ["player_id", "season", "week", col]].copy()
    g = g.rename(columns={"season": "t"})
    for h in HALVES:
        g[f"w{h}"] = np.exp2((g.week - week) / h)
        g[f"x{h}"] = g[col] * g[f"w{h}"]
    agg = g.groupby(KEY)
    s, n = agg.sum(), agg.size()
    return pd.DataFrame({f"d{h}": (s[f"x{h}"] / s[f"w{h}"] - s[col] / n) * n / (n + 4) for h in HALVES})


def panel():
    # Request the end-of-2025 base as an additional *prediction* row, never a training label.
    cur = pd.read_csv(K / "current/dynasty_title.csv")
    b, whole = om.panel(14, cur)
    saved = om.NOW
    try:
        om.NOW = 2025
        last, _ = om.panel(14, cur.iloc[:0])
    finally:
        om.NOW = saved
    b = pd.concat([b[b.t < 2026], last[(last.t == 2025) & (last.h == 1)]], ignore_index=True)
    w = om.weekly()
    for r in om.LV:
        b = b.join(trends(w, 14, r).add_suffix("_" + r), on=KEY)
    cols = [c for c in b if c.startswith("d")]
    b[cols] = b[cols].fillna(0.0)
    return b, whole


def augment(x, d, r, half, strength):
    # Put the extra column before the age coefficients, which retain their sign bounds.
    z = d[f"d{half}_{r}"].values * strength
    return np.insert(x, x.shape[1] - len(om.KNOTS), z, axis=1)


def forecast(b, year, r, options):
    a = b[b.t + b.h < year].copy()
    a["w"] = 1 / a.groupby(["player_id", a.t + a.h, "pos"]).h.transform("size")
    test = b[b.t == year]
    if r != "50":
        test = test[(test.h == 1) == (r == "125")]
    for pos, v in test.groupby("pos"):
        t = a[a.pos == pos]
        x, z = om.design(t, r, pos), om.design(v, r, pos)
        lv = om.LV[r][pos]
        g, w = t.games.values, t.w.values
        s = t["total" + r].values / np.maximum(1, g)
        hit, margin = (s > lv) * 1.0, np.maximum(0, s - lv)
        cap = max(24.0, margin.max() + 1)
        play = expit(z @ om.fit(x, (g > 0) * 1.0, w, 4))
        games = 1 + 16 * expit(z @ om.fit(x, (g - 1) / 16, w * (g > 0), 3))
        out = v[KEY + ["pos", "exp", "h", "age", "g", "prev", "pick"]].copy()
        out["games_hat"] = play * games
        for key, choice in options.items():
            xx, zz = (x, z) if not choice else (augment(x, t, r, *choice), augment(z, v, r, *choice))
            prob = expit(zz @ om.fit(xx, hit, w * (g / 12), 3))
            size = cap * expit(zz @ om.fit(xx, margin / cap, w * (g / 12) * hit, 1))
            out[key] = out.games_hat * prob * size
        if year >= 2021 and r != "100":
            # Diagnostic comparator only. Same features at h=1, no sign bounds.
            m = (t.h == 1).values
            out["direct"] = np.where(
                v.h == 1, np.maximum(0, z @ np.linalg.lstsq(x[m], (margin * g)[m], rcond=1e-9)[0]), np.nan
            )
        yield out


def discount(h, name, k):
    """one_method.discounts with cached past predictions, restricted to finished outcomes."""
    h = h.copy()
    w = 1 / h.groupby(["player_id", h.t + h.h]).h.transform("size")
    f = h[name] * k
    fade = (1 - f / 2).clip(lower=0)
    h["miss"], h["mass"] = w * fade * (h.v - f), w * fade**2 * f
    out = {}
    for pos, g in h.groupby("pos"):
        g = g.groupby("player_id")[["miss", "mass"]].sum()
        d = g.mass.sum()
        raw = g.miss.sum() / d
        var = ((g.miss - raw * g.mass) ** 2).sum() / d**2
        out[pos] = np.clip(raw * (1 - 4 * var / raw**2) * d / (d + 10), -1, 1) if raw**2 > 4 * var else 0.0
    return out


def scores(h, whole, league, opts, start, stop, end, fixed=False):
    rows = []
    for year in range(start, stop):
        past = h[h.t + h.h < year]
        now = h[(h.t == year) & (h.t + h.h <= end)].copy()
        k = om.rate(whole if fixed else whole[whole.index.get_level_values("season") < year], league)
        for name in opts:
            b = discount(past, name, k)
            f = now[name] * k
            now[name] = f * (1 + now.pos.map(b) * (1 - f / 2).clip(lower=0))
        rows.append(now)
    z = pd.concat(rows)
    cols = [*opts, "v"]
    z[cols] = z[cols].mul(1.08 ** (1 - z.h), axis=0)
    return z.groupby(KEY + ["age", "pos", "exp"], as_index=False)[cols].sum()


def stat(x):
    return np.sqrt(np.mean(x**2)), np.mean(x)


def report(z):
    for label, d in [("all", z), *z.groupby("t"), *z.groupby("pos"), *z.groupby(z.exp < 2)]:
        a, b = d.live - d.v, d.new - d.v
        print(
            label,
            len(d),
            np.round([*stat(a), *stat(b), a @ a, 100 * (a @ a) / ((z.live - z.v) ** 2).sum()], 5),
        )
    age = pd.cut(z.age, [-np.inf, 24, 27, 30, 33, 36, np.inf], right=False)
    error = z.live - z.v
    before = error.groupby(z.pos).transform("mean")
    after = error.groupby([z.pos, age], observed=True).transform("mean")
    print(
        "extra in-sample SSE explained by age bands within position",
        sum((after - before) ** 2) / sum(error**2),
    )
    # Dependence across repeated forecasts: sample whole careers; also show shorter evaluation windows separately.
    e = pd.DataFrame({k: (z[k] - z.v) ** 2 for k in ("live", "new")})
    s = e.assign(n=1).groupby(z.player_id).sum().values
    rng = np.random.default_rng(17)
    draws = np.vstack([s[rng.integers(len(s), size=(100, len(s)))].sum(1) for _ in range(50)])
    print(
        "career delta 95%", np.percentile(np.diff(np.sqrt(draws[:, :2] / draws[:, 2:]), axis=1), [2.5, 97.5])
    )


def gap(h, league):
    wk = om.weekly()
    cutoff = om.seasons(wk[wk.week <= 14])
    history = []
    for year in range(2021, 2026):
        d = h[(h.t == year) & (h.h == 1)]
        actual = cutoff.xs(year + 1, level="season").reindex(d.player_id)
        rule = om.RULE[league][0]
        actual_par = np.maximum(
            0, actual[rule].fillna(0).values - actual.g.fillna(0).values * d.pos.map(om.LV[rule]).values
        )
        print("through W14", year + 1, [stat(d[k] * 13 / 16 - actual_par) for k in ("live", "direct")])
        history.append(d[["pos"]].assign(year=year + 1, f=d.live * 13 / 16, truth=actual_par))
    # Hindsight diagnostics only. Compare to scales estimated on prior W14 outcomes.
    rows = pd.concat(history, ignore_index=True)
    rows["cross"] = rows.f * rows.truth
    rows["square"] = rows.f**2
    now = rows[rows.year == 2026]
    for label, pool in (("historical", rows[rows.year < 2026]), ("hindsight", now)):
        scale = pool.groupby("pos").cross.sum() / pool.groupby("pos").square.sum()
        print(label, "position multipliers", scale.to_dict(), stat(now.f * now.pos.map(scale) - now.truth))
        print(label, "common multiplier", pool.cross.sum() / pool.square.sum())
    reported, comparator = {"sf": (20.83, 20.08), "1qb": (17.55, 16.77)}[league]
    print("minimum absolute bias for additive shift alone", np.sqrt(reported**2 - comparator**2))
    d = h[h.t == 2025].copy()
    y = cutoff.xs(2026, level="season").reindex(d.player_id)
    g = y.g.fillna(0).values
    lv = d.pos.map(om.LV[om.RULE[league][0]]).values
    target = np.maximum(0, y[om.RULE[league][0]].fillna(0).values - lv * g)
    d["real"] = target
    # Through W14 most clubs have played 13 of the 16 counted games.
    for fraction in (1, 13 / 16):
        a, b = d.live * fraction - target, d.direct * fraction - target
        print(
            "2026 direct proxy, fraction",
            fraction,
            len(d),
            "live/direct",
            stat(a),
            stat(b),
            "MSE difference, bias part",
            np.mean(a * a - b * b),
            a.mean() ** 2 - b.mean() ** 2,
        )
        print(d.assign(gain=a * a - b * b, e=a, direct_e=b).groupby("pos")[["gain", "e", "direct_e"]].mean())
    # Exact symmetric split of live PAR miss into games and PAR per appearance.
    # For 0 games there is no observed rate, charge the entire miss to availability.
    f = d.live * 13 / 16
    gm = d.games_hat * 13 / 16
    rate = d.live / d.games_hat
    observed = np.where(g > 0, target / np.maximum(g, 1), rate)
    vol = (gm - g) * (rate + observed) / 2
    level = (rate - observed) * (gm + g) / 2
    assert np.allclose(vol + level, f - target)
    e = f - target
    print("2026 perfect position offsets RMSE", stat(e - e.groupby(d.pos).transform("mean"))[0])
    print(
        "2026 perfect offset, perfect scale RMSE",
        stat(e - e.mean())[0],
        stat(f * (f @ target) / (f @ f) - target)[0],
    )
    print("2026 SSE, volume and level errors by position")
    print(
        d.assign(sse=e**2, volume=vol, level=level)
        .groupby("pos")
        .agg({"sse": "sum", "volume": "mean", "level": "mean"})
    )
    print(
        "2026 games / level mean errors, SSE shares",
        vol.mean(),
        level.mean(),
        vol @ (f - target) / sum((f - target) ** 2),
        level @ (f - target) / sum((f - target) ** 2),
    )


def dated_weights(b, whole, folder):
    """Sensitivity without the all-years MaxPF decay. Refit at each base with enough history."""
    import next_fair as nf

    weights = np.full(len(b), 0.5)
    for cut, coef in [("w12", 1 / 3), ("w15", 2 / 3)]:
        x = nf.prep(pd.read_parquet(folder / f"rows_{cut}.parquet"))
        for t in range(2018, 2026):
            for pos in om.POS:
                prior = x[(x.season < t) & x.design & (x.position == pos)]
                d = np.exp(nf.lev_fit(prior, pos)[0])
                weights[(b.t == t) & (b.pos == pos)] += coef * (d - 0.5)
    weekly = om.weekly()
    cut = om.seasons(weekly[weekly.week <= 14])

    def look(df, j):
        return df.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - j])).fillna(
            {"g": 0, "rec": 0, **dict.fromkeys(om.LV, 0)}
        )

    a, c, d = look(cut, 0), look(whole, 1), look(whole, 2)
    b["n"] = a.g.values + weights * c.g.values + weights**2 * d.g.values
    for k in ["rec", *om.LV]:
        b[k] = (a[k].values + weights * c[k].values + weights**2 * d[k].values) / b.n.clip(lower=0.01)


def components(h, whole, lg):
    """Allocate value SSE by splitting interactions equally, holding the forecast haircut fixed."""
    rows = []
    for t in range(2021, 2025):
        d = h[h.t == t].copy()
        k = om.rate(whole[whole.index.get_level_values("season") < t], lg)
        b = discount(h[h.t + h.h < t], "live", k)
        f = k * d.live
        estimate = f * (1 + d.pos.map(b) * (1 - f / 2).clip(lower=0))
        y = whole.reindex(pd.MultiIndex.from_arrays([d.player_id, d.t + d.h]))
        g = y.g.fillna(0).values
        g0 = d.games_hat.values
        rate = d.live.values / g0
        actual = np.zeros(len(g))
        for rule in set(om.RULE[lg]):
            m = d.h.map(lambda j: om.RULE[lg][j - 1] == rule).values
            actual[m] = np.maximum(0, y[rule].fillna(0).values - g * d.pos.map(om.LV[rule]).values)[m]
        realized_rate = np.where(g > 0, actual / np.maximum(1, g), rate)
        w = 1.08 ** (1 - d.h)
        rows.append(
            d[KEY].assign(
                games=w * k * (g0 - g) * (rate + realized_rate) / 2,
                level=w * k * (rate - realized_rate) * (g0 + g) / 2,
                valuation=w * (actual * k - d.v + estimate - f),
                error=w * (estimate - d.v),
            )
        )
    e = pd.concat(rows).groupby(KEY).sum()
    assert np.allclose(e.games + e.level + e.valuation, e.error)
    print("value error contributions", e.T @ e.error / (e.error @ e.error))


def run():
    b, whole = panel()
    assert om.NOW == 2026, "This experiment uses the 2025 outcome cutoff"
    if len(sys.argv) > 2:
        dated_weights(b, whole, Path(sys.argv[2]))
    opts = {"live": None, **{f"h{h}s{s}": (h, s) for h in HALVES for s in (0.04, 0.2, 1.0, 3.0, 10.0)}}
    tables, dev = {}, {}

    def produce(lg, r, year, options):
        h = pd.concat([f for rule in sorted(set(om.RULE[lg])) for f in forecast(b, year, rule, options)])
        h["v"] = r.reindex(pd.MultiIndex.from_arrays([h.player_id, h.t + h.h])).fillna(0).values
        direct = om.project(b, lg, year)
        assert np.allclose(h.live, direct.values[direct.index.get_indexer(h.player_id), h.h - 1])
        return h

    for lg in om.RULE:
        r = pd.read_csv(K / f"replay_title_odds_{lg}.csv").set_index(["pid", "season"]).d_title * 100
        tables[lg] = pd.concat([produce(lg, r, y, opts) for y in range(2014, 2020)])
        dev[lg] = scores(tables[lg], whole, lg, opts, 2016, 2020, 2020)
    loss = {name: np.mean([stat(d[name] - d.v)[0] for d in dev.values()]) for name in opts}
    winner = min([k for k in opts if k != "live"], key=loss.get)
    print("Development", loss, "selected", winner, flush=True)
    for lg in om.RULE:
        options = {"live": None, "new": opts[winner]}
        # Historical low-value discounts need 2020 too. Selection did not see outcomes after 2020.
        early = tables[lg].rename(columns={winner: "new"})
        r = pd.read_csv(K / f"replay_title_odds_{lg}.csv").set_index(["pid", "season"]).d_title * 100
        late = pd.concat([produce(lg, r, y, options) for y in range(2020, 2026)])
        h = pd.concat([early[late.columns.intersection(early.columns)], late], ignore_index=True)
        print(lg)
        # Confirm the incremental discount cache against the original complete refit.
        k = om.rate(whole[whole.index.get_level_values("season") < 2024], lg)
        cached = discount(h[h.t + h.h < 2024], "live", k)
        try:
            om.NOW = 2024
            full = om.discounts(b, lg, k)
        finally:
            om.NOW = 2026
        assert all(np.isclose(cached[p], full[p]) for p in om.POS)
        z = scores(h, whole, lg, options, 2021, 2025, 2025)
        report(z)
        components(h, whole, lg)
        for end in range(2022, 2026):
            print("truncated through", end)
            q = scores(h, whole, lg, options, 2021, end, end)
            print([stat(q[k] - q.v) for k in options])
        q = scores(h, whole, lg, options, 2021, 2025, 2025, True)
        print("full rate", [stat(q[k] - q.v) for k in options])
        gap(h, lg)
        z.to_parquet(Path(sys.argv[1]) / f"vets_{lg}.parquet")


if __name__ == "__main__":
    run()
