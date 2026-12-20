"""Aggregate the dated price books. Publish no player, draft-row or identifier data."""

import io
import json
import confidence_cards
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from pos_boards import NOW, PICKS, ROLES, SIZE, SUFFIX, T, shares
from pos_context import nfl

HERE = Path(__file__).parent
WEIGHT = 1.08 ** -np.arange(5)
V = [f"v{i}" for i in range(5)]
TODAY = NOW.strftime("%Y-%m")


# This control is dated. The live pick ladder has since been refreshed.
PUBLICATION = "0069d612a0213f502aac25d9f88edf447f6f891b"


def published_file(name):
    return subprocess.check_output(
        ["git", "show", f"{PUBLICATION}:fit/ktc/current/{name}"], cwd=HERE
    )


@lru_cache(None)
def closing(lg):
    a = pd.read_csv(
        io.BytesIO(published_file(f"dynasty_title{SUFFIX[lg]}.csv"))
    ).set_index("player_id")[[f"t{i}" for i in range(2027, 2032)]]
    a.columns = V
    picks = json.loads(published_file("pick_values.json"))[lg]["spots_2027"]
    return pd.concat([a, pd.DataFrame(picks[:48], columns=V, index=PICKS)])


@lru_cache(None)
def read(rule, name):
    return pd.read_parquet(T / str(rule) / f"{name}.parquet")


@lru_cache(None)
def vintage(rule, lg, base, week):
    z = read(rule, f"week-{week}")
    a = z[z.t.eq(base)]
    assert len(a) > 0 and (a.lg == lg).all()
    cutoff = base + int(a.closed.iloc[0])
    p = read(rule, f"pick-{lg}-{cutoff}").head(48)[V].set_axis(PICKS)
    # Upcoming entrants are absent from the trading universe before the NFL draft.
    return pd.concat([a.set_index("player_id")[V], p])


def price_vector(d, row, rule, lg, published=False):
    a = vintage(rule, lg, row["base"], row["week"]).reindex(d.index)
    if published:
        assert row["month"] == TODAY
        exact = closing(lg).reindex(d.index)
        if rule == 125:
            # Anchor the scoring scenario to the published W14 player and pick prices.
            # Refit both sides of the change in the SAME engine. Preserve a zero floor.
            base = vintage(100, lg, 2026, 14).reindex(d.index)
            a = (exact + (a - base).fillna(0)).clip(lower=0)
        else:
            a = exact
    missing = a.isna().any(axis=1)
    assert not missing.loc[PICKS].any()
    lag = row["draft"] - row["first"]
    assert lag in (0, 1)
    annual = a.fillna(0).values * 37 * WEIGHT
    annual[d.pos.eq("PICK").to_numpy()] /= 1.08**lag
    return annual, round(100 * d.loc[~missing, "price"].sum() / d.price.sum(), 2)


@lru_cache(None)
def outcomes(rule):
    cash = read(rule, "paid").set_index(["pid", "season"]).cash
    order = read(rule, "orders")
    assert cash.index.is_unique and cash.index.get_level_values("season").max() == 2025
    return cash, order


@lru_cache(None)
def class_2026(rule, lg):
    # The historical rookie order stops in 2025. As for 2019-20, use the
    # archived August order for this class. DP supplies rank, never dollars.
    from panels import last_board
    from releases import ARCH

    z = read(rule, "week-17")
    entrants = z[z.t.eq(2025) & z.entrant.eq(True)].player_id
    board = last_board(ARCH, pd.read_csv(ARCH / "ids.csv", low_memory=False), lg)
    ranked = board[board.ok & board.id.isin(entrants)]
    ids = ranked.sort_values(["price", "id"], ascending=[False, True]).id.head(48)
    assert len(ids) == 48 and ids.is_unique
    return ids.to_numpy()


def settlement(d, row, rule, lg):
    """Follow each opening asset. Keep the slot's proceeds in PICK forever."""
    from lifetime import CLOSE, discount

    if row["month"] > CLOSE.strftime("%Y-%m"):
        return None  # no backward valuation from a future opening
    when = min(pd.Period(row["month"]).end_time.normalize(), CLOSE)
    start, draft = row["first"], row["draft"]
    assert start <= 2026 and draft in (start, start + 1)
    cash, orders = outcomes(rule)
    ids = d.index.to_series()
    if draft <= 2026:
        if draft == 2026:
            selected = class_2026(rule, lg)
        else:
            order = orders[orders.season == draft].set_index("slot").id
            selected = order.reindex(range(1, 49)).to_numpy()
        assert not pd.isna(selected).any() and not ids.isin(selected).any()
        ids.loc[PICKS] = selected
    earned = np.zeros(len(d))
    picks = d.pos.eq("PICK").to_numpy()
    for year in range(start, 2026):
        keys = pd.MultiIndex.from_arrays([ids, np.full(len(ids), year)])
        payments = cash.reindex(keys, fill_value=0).to_numpy(copy=True)
        if year < draft:
            payments[picks] = 0
        earned += payments * discount(when, f"{year}-12-31")
    # Same position-study refit as the Model curve, including the hybrid once.
    # The August board is the post-draft, closed 2025 vintage.
    aug = vintage(rule, lg, 2025, 17).reindex(ids).fillna(0)
    left = 37 * (aug.to_numpy() @ WEIGHT) * discount(when, CLOSE)
    if draft == 2027:
        left[picks] /= 1.08  # still generic slots, one year until entry
    amounts = (
        d.assign(earned=earned, left=left).groupby("pos")[["earned", "left"]].sum()
    )
    assert amounts.sum().sum() > 0 and np.isfinite(amounts.to_numpy()).all()
    return amounts.round(2).T.to_dict("list")


def implied(d, annual):
    return shares(d.assign(value=annual.sum(axis=1)), "value")


def summarize(d, row, lg):
    ref = 100 if lg == "sf" else 50
    a, cov = price_vector(d, row, ref, lg)
    b = a if lg == "1qb" else price_vector(d, row, 125, lg)[0]
    rule = (150 if row["month"][:4] == "2025" else 125) if lg == "sf" else 50
    known = int(row["month"][:4]) >= (2025 if lg == "sf" else 2023)
    z = price_vector(d, row, rule, lg)[0] if known else None
    result = {
        "live": implied(d, a),
        "current": implied(d, b),
        "then": implied(d, z) if known else None,
        "coverage": cov,
    }
    result["lifetime"] = settlement(d, row, ref, lg)
    if lg == "sf":
        result["premiumLifetime"] = settlement(d, row, 125, lg)
    return result


def gaps(d, annual, interval):
    # Same asset bootstrap for both terms. Roles held at their opening counts.
    # Paired sensitivity to the names owned, NOT a model forecast interval.
    total = annual.sum()
    dollar = annual.sum(axis=1)
    price = d.price.to_numpy()
    ix = [np.where(d.pos.eq(p))[0] for p in ROLES]
    m = np.array([dollar[j].sum() for j in ix])
    k = np.array([price[j].sum() for j in ix])
    delta = (m - k * total / k.sum()) / 12
    assert abs(delta.sum()) < 1e-5
    out = {
        "total": round(total, 1),
        "share": implied(d, annual),
        "perTeam": dict(zip(ROLES, delta.round(1))),
    }
    if interval:
        # Keep the ordering on the board but assign the model's entire price
        # distribution. Identical market quotes get their pooled mean allocation.
        frame = pd.DataFrame(
            {"pos": d.pos.to_numpy(), "p": price, "value": dollar}
        ).sort_values("p", ascending=False)
        frame["alloc"] = np.sort(dollar)[::-1]
        frame["scaled"] = frame.groupby("p").alloc.transform("mean")
        frame["rankGap"] = (frame.value - frame.scaled) / 12
        frame["gap"] = (frame.value - frame.p * total / frame.p.sum()) / 12
        frame["top"] = (
            frame.groupby("pos").p.rank(ascending=False, method="first") <= 12
        )
        out["sameCurve"] = frame.groupby("pos").rankGap.sum().round(1).to_dict()
        out["top12"] = frame[frame.top].groupby("pos").gap.sum().round(1).to_dict()
        out["depth"] = frame[~frame.top].groupby("pos").gap.sum().round(1).to_dict()
        rng = np.random.default_rng(191219)
        samples = []
        for j in ix:
            if d.iloc[j[0]].pos == "PICK":
                # All 48 rights exist once. Never replace a 4th with a 1st.
                samples.append(np.tile([dollar[j].sum(), price[j].sum()], (10000, 1)))
            else:
                a = rng.choice(j, (10000, len(j)))
                samples.append(np.stack([dollar[a].sum(1), price[a].sum(1)], axis=1))
        x, y = np.stack(samples, axis=1).transpose(2, 0, 1)
        e = (x - y * (x.sum(1) / y.sum(1))[:, None]) / 12
        out["composition95"] = dict(
            zip(ROLES, np.percentile(e, [2.5, 97.5], axis=0).round(1).T.tolist())
        )
    return out


def today(d, row, lg, interval, published=False):
    base = price_vector(d, row, 100 if lg == "sf" else 50, lg, published)[0]
    c = price_vector(d, row, 125, lg, published)[0] if lg == "sf" else base
    path = base.copy()
    path[:, 0] = c[:, 0]
    return {
        "live": gaps(d, base, interval),
        "current": gaps(d, c, interval),
        "transition": gaps(d, path, interval),
    }


def make(lg):
    rows = json.loads((T / f"months-{lg}.json").read_text())
    books = pd.read_parquet(T / f"books-{lg}.parquet")
    tables = {k: v.set_index("id") for k, v in books.groupby(["month", "board", "n"])}
    for r in rows:
        for board in ["ktc", "dp"]:
            if r[board] is None:
                continue
            d = tables[r["month"], board, SIZE[lg]]
            assert d.index.is_unique and len(d) == SIZE[lg] + 48
            r[board].update(summarize(d, r, lg))
    current = {}
    for (m, market, n), d in tables.items():
        if m == TODAY:
            current[f"{market}-{n}"] = today(d, rows[-1], lg, n == SIZE[lg])
    error = pd.read_csv(T / f"audit-{lg}.csv")
    audit = (
        error.groupby("source")[ROLES[:4]]
        .agg(lambda x: x.abs().mean())
        .round(3)
        .to_dict(orient="index")
    )
    recent = pd.read_csv(T / f"recent-{lg}.csv")
    checks = {}
    for tag, frame in [("archive", error), ("refreshes", recent)]:
        valid = frame[frame.source.eq("repaired")]
        if not valid.empty:
            checks[tag] = {
                "boards": len(valid),
                "playerMAE": valid[ROLES[:4]].abs().mean().round(3).to_dict(),
                "pickMAE": round(valid.pickError.abs().mean(), 3),
            }
    out = {
        "validation": checks,
        "capturePlayerMAE": audit,
        "format": lg,
        "asOf": str(NOW.date()),
        "week": 14,
        "players": SIZE[lg],
        "slots": 48,
        "settlement": {
            "close": "2026-08-28",
            "through": 2025,
            "discount": 0.08,
            "columns": ["replayedDollars", "modelDollars"],
        },
        "description": "Historical reconstruction. Standard KTC, with missing names and rights estimated using prior DP percentiles. Complete seasons only for realized dollars, through 2025. No validated trading signal.",
        "units": "Shares in percent. Ratios to WR12. Per-team dollar gap is model minus a proportional allocation at quoted prices. Composition bands vary the player mix only.",
        "rules": {
            "live": "SF 1.00 TE, 1QB 0.50",
            "current": "SF 1.25 TE held flat, 1QB 0.50",
            "then": "Observed league rules frozen at the date",
            "transition": "SF 1.25 in 2027 then 1.00",
        },
        "usageThroughWeek14": nfl(),
        "months": rows,
        "captures": json.loads((T / f"captures-{lg}.json").read_text()),
        "today": current,
        "basis": "Same dated refit and generic slot ladder through the last month. Published Redux and class-specific prices are a separate closing check.",
        "audit": confidence_cards.read(lg,"position"),
        "published": today(tables[TODAY, "ktc", SIZE[lg]], rows[-1], lg, True, True),
    }
    (HERE / f"positional-{lg}.json").write_text(
        json.dumps(out, allow_nan=False, indent=1) + "\n"
    )


if __name__ == "__main__":
    for league in SIZE:
        make(league)
