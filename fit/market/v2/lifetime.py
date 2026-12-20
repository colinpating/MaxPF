"""Frozen lifetime study. Keep individual observations in scratch only."""

import os
import pickle
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp

from archetypes import groups
from inference import holm, limits, ordered, whole
from panels import HERE, ROLES, alias, markets, pairs, signals, unique

OUT = Path(os.environ["L"]).resolve() if "L" in os.environ else None
if OUT and any(
    (p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in (OUT, *OUT.parents)
):
    raise ValueError("Use private scratch outside repositories")
CLOSE = pd.Timestamp("2026-08-28")
LABELS = {
    "H3": "Older for position",
    "H1": "Model bargain",
    "H2": "Offseason laggard",
    "A": "WR 21–23 rounds 1–2",
    "B": "RB 25–26",
    "C": "TE years 2–3",
    "D": "QB 30+ SF",
    "E": "Late young WR",
    "G": "April first",
    "F": "November first",
    "G2": "April second",
    "F2": "November second",
    **{p: p for p in ROLES},
    "prime": "RB 23–27",
    "depth": "WR13 and later",
    "swap": "RB over WR",
}


def discount(start, end):
    years = (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25
    assert years >= 0
    return 1.08**-years


def actual(lg, ids):
    # Only rookie-only drafts in the previously cached census. No transactions or public identities exported.
    from trade_cache import T, cached, fmt

    d, _, _, targets = pickle.loads((T / "raw.pkl").read_bytes())
    lookup = unique(ids, "sleeper_id")
    rows = []
    seen = set()
    for i in sorted(set(targets.values())):
        if fmt(d[i]) != lg:
            continue
        for x in cached(f"league/{i}/drafts") or []:
            yr = int(x["season"])
            k = x["draft_id"]
            if (
                yr != int(d[i]["season"])
                or yr > 2026
                or x["status"] != "complete"
                or k in seen
            ):
                continue
            if (
                x["settings"].get("teams") != 12
                or x["settings"].get("player_type") != 1
            ):
                continue
            seen.add(k)
            for p in cached(f"draft/{k}/picks") or []:
                if p["pick_no"] <= 24 and p["player_id"].isdigit():
                    rows.append((yr, p["pick_no"], lookup.get(int(p["player_id"]))))
    return pd.DataFrame(rows, columns=["year", "slot", "id"])


def opening(lg):
    from archetype_panel import RUN, panel

    raw, logs = panel(lg)
    ids = pd.read_csv(RUN / "ids.csv", low_memory=False)
    aug, may, _, _ = markets(RUN, ids, lg)
    model = pd.concat([pd.read_parquet(RUN / f"model-{p}.parquet") for p in ROLES])
    model = model[model.lg.eq(lg)]
    start = int(raw.year.min())
    anchor = raw[
        (raw.month == 4) & (raw.year == start) & (raw.rnd == 0) & (raw.entry < start)
    ]
    common = anchor.merge(
        model[model.t == start - 1], left_on="id", right_on="player_id", validate="1:1"
    )
    budget = 37 * common.total.sum() / common.q.sum()
    assert len(common) > 100
    # Audit unmapped positive exit quotes against purchased names.
    from panels import last_board

    terminal = last_board(RUN, ids, lg)
    unresolved = terminal[~terminal.ok]
    ambiguous = set(
        ids.loc[ids.name.map(alias).isin(unresolved.player.map(alias)), "gsis_id"]
    )
    overlap = ambiguous & set(raw.id)
    assert not overlap, "Resolve conflicting closing identities before release"
    print(lg, "budget", budget, len(common), "unlinked", len(unresolved), flush=True)
    return (
        raw,
        {(x["year"], x["month"]): pd.Timestamp(x["opening"]) for x in logs},
        ids,
        aug,
        may,
        model,
        budget,
    )


def value(index, begin, year, cash, terminal, budget):
    x = pd.DataFrame(index=pd.Index(index, name="id"))
    for col in ["paid", "redraw"]:
        x[col] = 0.0
    if begin.month == 11:
        late = cash[year - 1, "nov"]
        part = late.reindex(index) * discount(begin, f"{year - 1}-12-31")
        for col in ["paid", "redraw"]:
            x[col] += part
    for season in range(year, 2026):
        a, b, active = cash[season]
        for col, s in [("paid", a), ("redraw", b)]:
            v = s.reindex(index)
            x[col] += v.mask(v.isna() & ~v.index.isin(active), 0.0) * discount(
                begin, f"{season}-12-31"
            )
    x["mark"] = (
        terminal.reindex(index, fill_value=0.0) * budget * discount(begin, CLOSE)
    )
    return x


def book(lg, model_dollars=None):
    from archetype_panel import nfl_outcomes

    raw, dates, ids, aug, may, model, budget = opening(lg)
    picks = actual(lg, ids)
    # value() multiplies normalized marks by the fixed opening budget.
    terminal = aug[2026].q if model_dollars is None else model_dollars / budget
    cash = {y: nfl_outcomes(lg, y) for y in sorted(raw.year.unique())}
    for y, m in dates:
        if m == 11:
            late = pd.read_csv(OUT / f"nov-{lg}-{y - 1}.csv").set_index("pid").cash
            cash[y - 1, "nov"] = late
    pool = {}
    plans = defaultdict(list)
    support = []
    for (y, m), g in raw.groupby(["year", "month"]):
        z = g.set_index("id").copy()
        players = z[z.rnd.eq(0)]
        assert len(players) == 180 and z.index.is_unique
        refs = {}
        if m == 8:
            aug[y]["age"] = z.age
            refs = signals(aug[y], may[y], model, y)
            assert players.index.equals(aug[y].index[:180])
            masks = {k: v for k, v in groups(z, lg).items() if k not in ["F", "G"]}
            masks["E"] = groups(z, "1qb")["E"]
            masks.update({p: z.pos.eq(p) for p in ROLES})
            masks.update(
                prime=z.pos.eq("RB") & z.age.between(23, 27),
                depth=z.pos.eq("WR")
                & z.groupby("pos").price.rank(method="first", ascending=False).gt(12),
                swap=z.pos.eq("RB"),
            )
        else:
            k = "G" if m == 4 else "F"
            masks = {k: z.rnd.eq(1), k + "2": z.rnd.eq(2)}
        for ratio in [1.05, 1.025]:
            for h in ("H1", "H2", "H3") if refs else []:
                for pair in pairs(refs[h], ratio):
                    plans[h, ratio].append((y, m, pair["a"], pair["b"]))
            for h, mask in masks.items():
                other = z[(~mask) & (z.pos.eq("WR") if h == "swap" else z.rnd.eq(0))]
                for a, r in z[mask].iterrows():
                    for b in other.index[
                        other.price.between(r.price / ratio, r.price * ratio)
                    ]:
                        plans[h, ratio].append((y, m, a, b))
        stamp = dates[y, m]
        idx = z.index[z.rnd.eq(0)]
        if m == 11:
            # Inactive players with no replay row have zero effective contribution.
            x = cash[y - 1, "nov"]
            cash[y - 1, "nov"] = x.reindex(x.index.union(idx))
            missing = idx.difference(x.index).difference(cash[y - 1][2])
            cash[y - 1, "nov"].loc[missing] = 0.0
        v = value(idx, stamp, y, cash, terminal, budget)
        if m != 8:
            rights = z.index[z.rnd.gt(0)]
            choices = picks[picks.year.eq(y)].copy()
            idx2 = rights.union(pd.Index(choices.id.dropna().unique()), sort=False)
            # The right has no pre-entry games. Do not charge the rookie for the prior November.
            ent = value(
                idx2,
                stamp,
                y,
                {**cash, (y - 1, "nov"): pd.Series(0.0, index=idx2)},
                terminal,
                budget,
            )
            ent["gross"] = ent.paid + ent.mark
            vals = choices.join(ent.gross, on="id")
            actuals = vals.groupby("slot").gross.mean()
            rook = ent.loc[rights].copy()
            rook["actual"] = actuals.reindex(range(1, 25)).to_numpy()
            v = pd.concat([v, rook])
            support.append([y, m, len(vals), int(vals.gross.count())])
        v["cost"] = z.q * budget
        v["gross"] = v.paid + v.mark
        if m == 8:
            v["actual"] = v.gross
        else:
            v.loc[players.index, "actual"] = v.loc[players.index, "gross"]
        assert v.index.is_unique
        pool[y, m] = v
    print("draft coverage", lg, support, flush=True)
    values = pd.concat(pool, names=["year", "month", "id"])
    values.to_parquet(OUT / f"{lg}-values.parquet")
    for (h, ratio), rows in plans.items():
        d = pd.DataFrame(rows, columns=["year", "month", "a", "b"])
        for leg in "ab":
            d = d.join(values.add_suffix(leg), on=["year", "month", leg])
        assert ((d.costa / d.costb).between(1 / ratio - 1e-8, ratio + 1e-8)).all()
        d.to_parquet(OUT / f"{lg}-{h}-{ratio}.parquet")


def prep(d):
    d = d.dropna(subset=["grossa", "grossb"]).copy()
    d["premium"] = d.costa - d.costb
    d["prizes"] = d.paida - d.paidb
    d["terminal"] = d.marka - d.markb
    d["real"] = d.prizes - d.premium
    d["net"] = d.real + d.terminal
    d["redraw"] = d.redrawa - d.redrawb + d.terminal - d.premium
    d["draft"] = d.actuala - d.actualb - d.premium
    for side in "ab":
        d["per" + side] = 100 * d["gross" + side] / d["cost" + side]
    d["rate"] = d.pera - d.perb
    d["root"] = 0
    return ordered(d)


def yearly(d):
    return d.groupby(["year", "a"]).mean(numeric_only=True).groupby(level=0).mean()


def analyze(lg, h):
    def load(r):
        return pd.read_parquet(OUT / f"{lg}-{h}-{r}.parquet")

    raw = load(1.05)
    d = prep(raw)
    y = yearly(d)
    if len(y) < 2:
        raise ValueError((h, len(y)))
    u = yearly(prep(load(1.025)))
    s = y.mean()
    # Fixed pre-outcome alternative weights. Use product multiplicities on both legs.
    mass = 1 / d.groupby(["year", "a"]).b.transform("size").to_numpy()
    boot = player_boot(d, mass)
    lo, hi = whole(y.net)
    plo, phi = limits(boot)
    nids = len(set(d.a) | set(d.b))
    signed = y.net * np.sign(s.net)
    rec = {
        "lg": lg,
        "h": h,
        "n": len(d),
        "buyers": d.groupby(["year", "a"]).ngroups,
        "ids": nids,
        "lost": len(raw) - len(d),
        "start": int(y.index.min()),
        "end": int(y.index.max()),
        "years": len(y),
        "positive": int((y.net > 0).sum()),
        "lo": lo,
        "hi": hi,
        "plo": plo,
        "phi": phi,
        "sparse": np.isnan(boot).mean(),
        "p": ttest_1samp(y.net, 0.0).pvalue,
        "tight": u.net.mean(),
        "minOmit": (signed.sum() - signed.max()) / (len(y) - 1),
        "early": y.net[y.index <= 2023].mean(),
        "late": y.net[y.index > 2023].mean(),
        "zeroA": d.marka.eq(0).mean(),
        "zeroB": d.markb.eq(0).mean(),
    }
    for col in [
        "costa",
        "costb",
        "prizes",
        "premium",
        "terminal",
        "net",
        "real",
        "redraw",
        "draft",
        "pera",
        "perb",
        "rate",
        "grossa",
        "grossb",
        "paida",
        "paidb",
    ]:
        rec[col] = s[col]
    rec["realLo"], rec["realHi"] = whole(y.real)
    rec["tightLo"], rec["tightHi"] = whole(u.net)
    rec["draft"] = rec["draft"] if h in ("G", "G2", "F", "F2") else np.nan
    rec["draftYears"] = int(y.draft.count()) if pd.notna(rec["draft"]) else 0
    if rec["draftYears"]:
        common = y[y.draft.notna()]
        rec["consensusCommon"] = common.net.mean()
        rec["draftLo"], rec["draftHi"] = whole(common.draft)
    for side in "ab":
        rec["share" + side] = s["paid" + side] / s["gross" + side]
    rec["eligible"] = (
        len(y) >= 4
        and nids >= 20
        and (
            lo * hi > 0
            or (
                signed.gt(0).mean() >= 0.75
                and abs(s.net) >= 20
                and min(abs(lo), abs(hi)) <= 10
            )
        )
        and s.real * s.net > 0
        and s.net * s.redraw > 0
        and rec["minOmit"] > 0
    )
    y["h"] = h
    y["lg"] = lg
    return rec, y.reset_index()


def player_boot(d, mass):
    from inference import SEED, B

    rng = np.random.default_rng(SEED)
    ix, names = pd.factorize(pd.concat([d.a, d.b]))
    a, b = np.split(ix, 2)
    start = np.flatnonzero(d.year.ne(d.year.shift()))
    result = []
    for k in range(0, B, 200):
        v = rng.multinomial(
            len(names), np.ones(len(names)) / len(names), size=min(200, B - k)
        )
        w = v[:, a] * v[:, b] * mass
        den = np.add.reduceat(w, start, axis=1)
        num = np.add.reduceat(w * d.net.to_numpy(), start, axis=1)
        result.extend((num / np.where(den, den, np.nan)).mean(1))
    return np.array(result)


def report(directory=HERE):
    out = []
    years = []
    for lg in ["sf", "1qb"]:
        for h in LABELS:
            if h == "D" and lg == "1qb":
                continue
            r, y = analyze(lg, h)
            out.append(r)
            years.append(y)
    df = pd.DataFrame(out)
    df["holm"] = holm(df.p)
    # Every contrast here has already been explored (see HOLDOUTS). This
    # veto applies even when Holm and both unadjusted ranges clear zero.
    assert len(df) == 2 * len(LABELS) - 1
    df["grade"] = "Provisional"
    df["gradeReason"] = "overlap"
    df.loc[df["sparse"].gt(0.01), "gradeReason"] = "overlap+sparse"
    df["awayFromZero"] = (df.lo * df.hi > 0) & (df.plo * df.phi > 0) & (df.holm <= 0.05)
    df.to_csv(directory / "lifetime_results.csv", index=False, float_format="%.7g")
    pd.concat(years).drop(columns=["root"]).to_csv(
        directory / "lifetime_seasons.csv", index=False, float_format="%.7g"
    )
    print(
        df[
            [
                "lg",
                "h",
                "buyers",
                "years",
                "net",
                "lo",
                "hi",
                "plo",
                "phi",
                "sparse",
                "real",
                "terminal",
                "rate",
                "eligible",
            ]
        ]
        .round(2)
        .to_string(index=False)
    )


if __name__ == "__main__":
    import sys

    if "build" in sys.argv:
        for lg in ("sf", "1qb"):
            book(lg)
    report()
