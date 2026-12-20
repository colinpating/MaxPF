"""Audit opening prices against paid seasons. Never use a closing mark to score.

Inputs are the external archives for DESK-LIFETIME.md. Only aggregates leave
this module. See CONFIDENCE.md for the frozen choices and replication steps.
"""

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
V = [f"v{i}" for i in range(5)]
PV = 37 * 1.08 ** -np.arange(5)
METRICS = [
    "model",
    "price",
    "earned",
    "ours",
    "theirs",
    "gap",
    "edge",
    "scale",
    "otherModel",
    "otherPrice",
    "otherEarned",
]
MECHANISMS = {
    "H1": (0, "A ranking gap alone says nothing about what a manager missed."),
    "H2": (
        1,
        "Offseason disappointment can trigger sales. A lost job can also justify the fall.",
    ),
    "H3": (
        1,
        "Age scares off buyers, but a starter can keep his role. Check the succession plan.",
    ),
    "A": (
        -1,
        "High draft picks keep their appeal. Team investment buys chances, not targets.",
    ),
    "B": (
        1,
        "Managers fear the next contract. A back with goal-line work can still earn now.",
    ),
    "C": (
        1,
        "Impatient buyers can miss a late TE breakout. Blocking snaps alone prove little.",
    ),
    "D": (
        1,
        "Age fear can discount a secure second starter. A backup waiting in the wings matters.",
    ),
    "E": (
        1,
        "Low draft status can hide new routes. Teams can replace a late pick quickly.",
    ),
    "F": (
        1,
        "Contenders may sell future picks cheaply. The rookie still has to earn a role.",
    ),
    "G": (
        -1,
        "Draft buzz can inflate a known slot. It also gives the buyer more information.",
    ),
    "QB": (
        0,
        "A second starter matters in superflex. Real scarcity alone does not imply mispricing.",
    ),
    "RB": (1, "Committee risk scares buyers. Check passing downs and goal-line work."),
    "WR": (
        -1,
        "Managers pay for long careers. That can be sensible for proven target leaders.",
    ),
    "TE": (
        0,
        "Catch bonuses reward routes. A position label cannot tell a blocker from a receiver.",
    ),
    "depth": (
        -1,
        "Managers can pay for a breakout before the targets arrive. Check the route share.",
    ),
    "swap": (
        1,
        "Managers may prefer a longer WR career even when the back owns valuable touches.",
    ),
    "PICK": (
        0,
        "A pick can be traded again. Its value depends on timing and draft class.",
    ),
    "consolidation": (
        -1,
        "Managers like a star in one slot. The open roster spot can be valuable too.",
    ),
    "younger": (
        -1,
        "A long runway attracts buyers. A young player still needs a starting role.",
    ),
    "drop": (
        1,
        "One bad month can scare buyers, though the depth chart can change for good.",
    ),
    "qb": (
        1,
        "A second starting QB is hard to replace during bye weeks. Check job security.",
    ),
    "te": (0, "League premiums vary. Target volume matters more than the TE label."),
    "contender": (
        0,
        "Teams at opposite ends of the standings can rationally buy different seasons.",
    ),
}
for alias, original in {
    "prime": "RB",
    "rb": "swap",
    "picks": "PICK",
    "F2": "F",
    "G2": "G",
    "full_call": "H1",
    "disagree": "H1",
}.items():
    MECHANISMS[alias] = MECHANISMS[original]


def mechanism(key, lg):
    if key == "QB" and lg == "1qb":
        return (
            -1,
            "Big QB names draw attention. Only one starts, so the upgrade over a backup may be small.",
        )
    return MECHANISMS[key]


def verdict(ours, theirs, scale, direction, tolerance=0.10):
    band = scale * tolerance
    if abs(theirs) <= band < abs(ours):
        return "likely model deficiency"
    if abs(ours) <= band and -direction * theirs > band:
        return "likely market inefficiency"
    return "unresolved"


def grade(result, screen, mechanism_ok):
    score = (
        int(result == "likely market inefficiency") + int(screen) + int(mechanism_ok)
    )
    return ("Low", "Low", "Medium", "High")[score]


def measures(a, b, trade):
    # For a purchase the question is calibration of the asset being bought.
    # For a swap the assertion is about the spread between the packages.
    model, price, earned = a
    mb, pb, eb = b
    x, y, z = (model - mb, price - pb, earned - eb) if trade else a
    return dict(
        zip(
            METRICS,
            [
                model,
                price,
                earned,
                x - z,
                y - z,
                x - y,
                earned - eb if trade else earned - eb - price + pb,
                (price + pb) / 2 if trade else price,
                mb,
                pb,
                eb,
            ],
        )
    )


@lru_cache(None)
def metadata():
    rows = pd.read_parquet(Path(os.environ["RAW"]) / "players.parquet")
    return rows.drop_duplicates("gsis_id").set_index("gsis_id")


@lru_cache(None)
def activity(t, w):
    assert t <= 2022 and w <= 17
    root = Path(os.environ["RAW"])
    d = pd.read_parquet(
        root / f"stats_player_week_{t}.parquet",
        columns=[
            "season_type",
            "week",
            "player_id",
            "position",
            "attempts",
            "carries",
            "targets",
        ],
    )
    d = d[(d.season_type == "REG") & d.week.le(w)].copy()
    d["op"] = d[["attempts", "carries", "targets"]].fillna(0).sum(axis=1)
    d["meaningful"] = d.op.ge(np.where(d.position.eq("QB"), 10, 1))
    count = d.groupby("player_id").meaningful.sum()
    q = d.pivot_table(
        index="player_id", columns="week", values="op", aggfunc="sum", fill_value=0
    )
    now = q.loc[:, q.columns > w - 4].sum(axis=1)
    prior = q.loc[:, (q.columns > w - 8) & (q.columns <= w - 4)].sum(axis=1)
    lost = q.index[(prior >= 8) & (now <= 0.5 * prior)] if w >= 8 else []
    inj = pd.read_parquet(
        root / f"injuries_{t}.parquet",
        columns=["gsis_id", "week", "game_type", "report_status"],
    )
    ro = pd.read_parquet(
        root / f"roster_weekly_{t}.parquet",
        columns=["gsis_id", "week", "game_type", "status"],
    )
    hurt = inj.loc[
        inj.week.between(w - 1, w)
        & inj.game_type.eq("REG")
        & inj.report_status.isin(["Out", "Doubtful"]),
        "gsis_id",
    ]
    ir = ro.loc[
        ro.week.eq(w) & ro.game_type.eq("REG") & ro.status.isin(["RES", "PUP", "RSR"]),
        "gsis_id",
    ]
    return count.to_dict(), set(lost), set(hurt) | set(ir)


@lru_cache(None)
def weekly(t, w):
    # Supplemental screen using the same two-season usage and job-change rules
    # as the Desk. No current status and no inference from later starts.
    import sys

    sys.path.insert(0, str(HERE.parents[2]))
    from fit.ktc.disagreement import evidence

    active, _, _, reserve, out = evidence(Path(os.environ["RAW"]), t, w)
    return (
        {
            pid
            for pid, r in active.items()
            if r["meaningful"] >= 4 and not r.get("handoff")
        }
        - reserve
        - set(out)
    )


def risks(pid, t, w, prior=None):
    if isinstance(pid, tuple):
        return ()
    if pid not in metadata().index:
        return ("sparse", "weekly")
    p = metadata().loc[pid]
    born = pd.to_datetime(p.birth_date)
    games, lost, hurt = activity(t, w)
    out = []
    if pid not in weekly(t, w):
        out.append("weekly")
    if games.get(pid, 0) < 8:
        out.append("sparse")
    if pid in lost:
        out.append("role")
    if pid in hurt:
        out.append("absence")
    if p.position == "QB" and (
        pd.isna(born) or pd.Timestamp(t + 1, 9, 1) < born + pd.DateOffset(years=27)
    ):
        out.append("youngQB")
    if p.position in ("TE", "RB") and (
        prior > 0 if prior is not None else t - p.rookie_season < 3
    ):
        out.append("pedigree")
    return tuple(out)


def root(lg):
    return Path(os.environ["POSDIR"]) / ("100" if lg == "sf" else "50")


def dated(lg, y, m, stamp, group):
    """Map slot order before seeing who was drafted. Never quote a late April rookie as a player."""
    from trade_boards import calendar, checkpoint

    t = y - 1
    if m == 11:
        start, t, w, offset = checkpoint(stamp, *calendar())
        assert (start, offset) == (y, 0)
        z = pd.read_parquet(
            Path(os.environ["T"]) / f"week-{w}.parquet",
            filters=[("lg", "=", lg), ("t", "=", t)],
        )
    else:
        w = 16 if t <= 2020 else 17
        z = pd.read_parquet(root(lg) / f"week-{w}.parquet", filters=[("t", "=", t)])
        assert z.closed.all()
    z = z.set_index("player_id")
    assert z.index.is_unique and len(z) > 100 and z.lg.eq(lg).all()
    pred = (z[V] @ PV).to_dict()
    prior = z.weight.to_dict() if "weight" in z else {}
    quotes = {}
    for pid in group.loc[group.rnd.eq(0), "id"]:
        quotes[pid] = (pred.get(pid, np.nan), risks(pid, t, w, prior.get(pid)))
    slots = group[group.rnd > 0]
    if not slots.empty:
        cutoff = t + int(m == 4)
        ladder = (
            pd.read_parquet(root(lg) / f"pick-{lg}-{cutoff}.parquet")
            .set_index("slot")
            .loc[1:24, V]
            @ PV
        )
        assert len(slots) == 24 and list(slots.rnd) == [1] * 12 + [2] * 12
        if m == 11:
            ladder = ladder.groupby((ladder.index - 1) // 4).transform("mean")
        for pid, price in zip(slots.id, ladder, strict=True):
            quotes[pid] = (price, ())
    return quotes


def purchases(lg):
    from archetype_panel import panel
    from lifetime import discount

    base = Path(os.environ["L"])
    panel, logs = panel(lg)
    dates = {(r["year"], r["month"]): pd.Timestamp(r["opening"]) for r in logs}
    lookup = {}
    for (y, m), group in panel[panel.year <= 2022].groupby(["year", "month"]):
        quotes = dated(lg, y, m, dates[y, m], group)
        partial = {}
        if m == 11:
            cash = pd.read_csv(base / f"nov-{lg}-{y-1}.csv").set_index("pid").cash
            partial = (cash * discount(dates[y, m], f"{y-1}-12-31")).to_dict()
        for pid, (pred, flags) in quotes.items():
            lookup[y, m, pid] = pred, flags, partial.get(pid, 0)
    return lookup


def matched(lg, key, lookup):
    rows = []
    for code in (["G", "G2"] if key == "PICK" else [key]):
        d = pd.read_parquet(
            Path(os.environ["L"]) / f"{lg}-{code}-1.05.parquet",
            columns=["a", "b", "year", "month", "paida", "paidb", "costa", "costb"],
            filters=[("year", "<=", 2022)],
        )
        for r in d.itertuples():
            ma, fa, ea = lookup[r.year, r.month, r.a]
            mb, fb, eb = lookup[r.year, r.month, r.b]
            pick = code in ("G", "G2", "F", "F2")
            a = (ma, r.costa, r.paida - (0 if pick else ea))
            b = (mb, r.costb, r.paidb - eb)
            rows.append(
                dict(
                    year=r.year,
                    focus=r.a,
                    block=r.a,
                    flags=set(fa + fb),
                    people=[(r.a, ma - r.costa)] if not pick else [],
                    **measures(a, b, False),
                )
            )
    return pd.DataFrame(rows)


def packages(lg):
    from trade_boards import Market, before
    from trade_cache import T

    market = Market(lg)
    d = pd.read_pickle(T / "settled-private.pkl")
    d = d[d.lg.eq(lg) & d.year.le(2022)].copy()
    legs = pd.read_pickle(T / "legs.pkl")
    raw = pd.read_pickle(T / "ledger.pkl")
    offsets = np.r_[0, raw.identities.str.len().cumsum()]
    assert offsets[-1] == len(legs)
    budget = {"sf": 46260.25308853012, "1qb": 41250.729460743874}[lg]
    records = {}
    for r in d.itertuples():
        assert r.n == 2026 - r.year
        board, top = market.dp[before(market.stamps, r.date)]
        rate = budget / sum(board[k] for k in sorted(top))
        a = legs.iloc[offsets[r.Index] : offsets[r.Index + 1]]
        assert list(a.identity) == list(r.identities)
        flags = set()
        people = []
        for i, z in enumerate(a.itertuples()):
            flags.update(risks(z.asset, *r.when[1:3]))
            if z.pos != "Pick":
                gap = z.model @ (PV / 37) - z.market * rate
                people.append((z.asset, gap * (1 if i < len(r.kind[0]) else -1)))
        records[r.Index] = rate, flags, people
    d["extra"] = [records[k] for k in d.index]
    return d


def trades(d, lg, key):
    from trade_lifetime_stats import calls

    rows = []
    for i, r in enumerate(calls(d, lg, key).itertuples()):
        rate, flags, people = r.extra
        a = (r.full0, r.market0 * rate, r.cash0)
        b = (r.full1, r.market1 * rate, r.cash1)
        if r.sign < 0:
            a, b = b, a
        rows.append(
            dict(
                year=r.year,
                focus=i,
                block=r.root,
                flags=flags,
                people=[(pid, v * r.sign) for pid, v in people],
                **measures(a, b, True),
            )
        )
    return pd.DataFrame(rows)


def balanced(d):
    # Equal alternatives per purchase. For deals, equal trades per league history.
    return d.groupby(["year", "block"])[METRICS].mean()


def average(d):
    return balanced(d).groupby(level=0).mean().mean()


def ranges(d):
    """Whole seasons, then repeat buyers/league histories across seasons.
    Missing seasons in a resample are discarded, never filled with zero.
    """
    a = balanced(d)
    years = a.groupby(level=0).mean()
    rng = np.random.default_rng(191219)
    out = {}
    for block in ("season", "cluster"):
        x = years if block == "season" else a
        i = pd.factorize(x.index if block == "season" else x.index.get_level_values(1))[
            0
        ]
        n = i.max() + 1
        if n == 1:
            out[block] = None
            continue
        counts = rng.multinomial(n, np.ones(n) / n, size=5000)
        cols = ["ours", "theirs", "gap", "edge"]
        if block == "season":
            sims = (counts @ years[cols].to_numpy()) / n
        else:
            sims = np.zeros((len(counts), len(cols)))
            for yr in years.index:
                loc = x.index.get_level_values(0) == yr
                m = counts[:, i[loc]]
                with np.errstate(invalid="ignore"):
                    sims += (
                        (m @ x.loc[loc, cols].to_numpy())
                        / m.sum(axis=1)[:, None]
                        / len(years)
                    )
        valid = sims[np.isfinite(sims).all(axis=1)]
        out[block] = (
            dict(
                zip(
                    cols,
                    np.round(np.percentile(valid, [2.5, 97.5], axis=0).T, 2).tolist(),
                )
            )
            if len(valid)
            else None
        )
    return out


@lru_cache(None)
def reviewed(lg):
    ids = pd.read_csv(Path(os.environ["D"]) / "run/ids.csv", low_memory=False)
    ids = ids.dropna(subset=["sleeper_id", "gsis_id"]).drop_duplicates(
        ["sleeper_id", "gsis_id"]
    )
    ids = ids[~ids.sleeper_id.duplicated(keep=False)]
    link = dict(zip("n" + ids.sleeper_id.astype(int).astype(str), ids.gsis_id))
    report = json.loads(
        (HERE.parents[1] / "ktc/current/desk" / f"flags-{lg}.json").read_text()
    )
    return {link[r["id"]]: r["type"] for r in report["flags"] if r["id"] in link}


def drivers(d, lg):
    # Attribute the mean gap with the same weights as the signed errors.
    from collections import Counter

    totals = Counter()
    for _, s in d.groupby("year"):
        for _, g in s.groupby("block"):
            for people in g.people:
                for pid, val in people:
                    totals[pid] += val / (len(g) * s.block.nunique() * d.year.nunique())
    order = sorted(totals, key=lambda p: -abs(totals[p]))[:3]
    return [
        dict(
            name=metadata().loc[pid].display_name,
            contribution=round(float(totals[pid]), 2),
            review=reviewed(lg).get(pid, "not reviewed"),
        )
        for pid in order
        if pid in metadata().index
    ]


def rounded(row):
    return {k: round(float(x), 2) for k, x in row.items()}


def evaluate(lg, family, key, raw, sign):
    direction, story = mechanism(key, lg)
    story_ok = bool(sign == direction and direction != 0)
    record = dict(
        group=family,
        id=key,
        sign=int(sign),
        mechanism=story_ok,
        why=story,
        grade="Provisional",
        verdict="unresolved",
        n=0,
        screen=False,
        expanded=None,
    )
    if raw.empty:
        return record
    usable = raw.dropna(subset=METRICS)
    if len(usable):
        record["expanded"] = {
            "n": int(usable.groupby(["year", "focus"]).ngroups),
            **rounded(average(usable)),
        }
    d = usable[usable.year <= 2021]
    record["excluded"] = int(raw.year.le(2021).sum() - len(d))
    if d.empty:
        return record
    m = average(d)
    assert m.scale > 0
    n = int(d.groupby(["year", "focus"]).ngroups)
    result = verdict(m.ours, m.theirs, m.scale, sign)
    clean = d[d["flags"].map(lambda x: not x - {"weekly"})]
    alt = d[
        d["flags"].map(lambda x: not x.intersection({"youngQB", "pedigree", "weekly"}))
    ]
    c = average(clean) if len(clean) else None
    kept = len(clean.groupby(["year", "focus"]))
    screen = bool(
        kept >= 2
        and m.gap * sign > 0
        and sign * c.gap >= 0.5 * abs(m.gap)
        and sign * c.edge > 0
    )
    controls = {}
    for flag in ("youngQB", "pedigree", "sparse", "role", "absence"):
        z = d[~d["flags"].map(lambda f: flag in f)]
        controls[flag] = None if z.empty else round(float(average(z).gap), 2)
    record.update(
        n=n,
        pairs=len(d),
        years=sorted(map(int, d.year.unique())),
        verdict=result,
        grade=grade(result, screen, story_ok),
        screen=screen,
        strict=verdict(m.ours, m.theirs, m.scale, sign, 0.05),
        wide=verdict(m.ours, m.theirs, m.scale, sign, 0.15),
        cleanN=kept,
        clean=rounded(c) if kept else None,
        controls=controls,
        drivers=drivers(d, lg) if family != "trade" else [],
        # Do not attach a name to a private trade. Report overlap counts only.
        heldDrivers=sum(
            x["review"] in ("missing_information", "suspected_model_flaw")
            for x in drivers(d, lg)
        ),
        weekly=rounded(average(alt)) if len(alt) else None,
        annual={
            str(year): rounded(x)
            for year, x in balanced(d).groupby(level=0).mean().iterrows()
        },
        **rounded(m),
        **ranges(d),
    )
    return record


def audit(lg):
    study = pd.read_csv(HERE / "model_close/lifetime_results.csv")
    research = json.loads((HERE / f"research-{lg}.json").read_text())
    ledger = json.loads((HERE / f"trades-{lg}.json").read_text())
    book = purchases(lg)
    deals = packages(lg)
    records = []
    for row in study[study.lg.eq(lg)].itertuples():
        sample = matched(lg, row.h, book)
        result = evaluate(lg, "purchase", row.h, sample, np.sign(row.net))
        if row.h == "H1":
            # Fixed paired sample, using exactly the score originally used to rank returnees.
            vintage = pd.concat(
                pd.read_parquet(Path(os.environ["D"]) / "run" / f"model-{role}.parquet")
                for role in ("QB", "RB", "WR", "TE")
            )
            price = vintage[vintage.lg == lg].set_index(["t", "player_id"]).total * 37
            h = sample[sample.year.le(2021)].dropna(subset=METRICS).copy()
            h["model"] = [price.loc[y - 1, p] for y, p in zip(h.year, h.focus)]
            h["gap"] = h.model - h.price
            h["ours"] = h.model - h.earned
            result["rankingVintage"] = rounded(average(h))
        records.append(result)
    for pos, gap in research["positions"]["gaps"].items():
        records.append(
            evaluate(lg, "position", pos, matched(lg, pos, book), np.sign(gap))
        )
    for key, r in ledger["types"].items():
        records.append(
            evaluate(lg, "trade", key, trades(deals, lg, key), np.sign(r["margin"]))
        )
    return records


def main():
    for lg in ("sf", "1qb"):
        rows = audit(lg)
        text = json.dumps(rows, allow_nan=False, ensure_ascii=False, indent=1)
        (HERE / f"confidence-{lg}.json").write_text(text + "\n")
        print(lg, len(rows), flush=True)


if __name__ == "__main__":
    main()
