"""Reprice only closing balances on the locked trade ledger. Run from this directory."""

import pickle
from functools import lru_cache

import numpy as np
import pandas as pd

from archetype_panel import RUN
from lifetime import CLOSE, discount, opening
from panels import alias, last_board
from trade_boards import Prices, calendar, checkpoint, rights
from trade_book import Replay, drafts, position_map
from trade_results import FORMATS, T, ledger, margin

V = [f"v{i}" for i in range(5)]
W = 1.08 ** -np.arange(5)
WHEN = (2026, 2025, 17, 0)


def quotes():
    # Use Prices.quote on the single closed preseason vintage. No in-season files.
    model = Prices.__new__(Prices)
    model.values, model.pick, model.entrants = {}, {}, set()
    assert checkpoint(CLOSE, *calendar()) == WHEN
    q = pd.read_parquet(T / "week-17.parquet", filters=[("t", "=", 2025)])
    assert q.closed.all() and q.w.eq(17).all() and not q[V].isna().any().any()
    for lg in FORMATS:
        row = q[q.lg.eq(lg)].set_index("player_id")
        assert row.index.is_unique and row.entrant.eq(True).sum() == 79
        model.values[lg, 2025, 17] = dict(zip(row.index, row[V].to_numpy()))
        model.entrants.update((2025, k) for k in row.index[row.entrant.eq(True)])
        p = pd.read_parquet(T / f"pick-{lg}-2026.parquet")
        assert p.slot.tolist() == list(range(1, 61))
        model.pick[lg, 2026] = p[V].to_numpy()
    return model


def terminal(lg, model):
    _, _, ids, aug, _, _, budget = opening(lg)
    dp = aug[2026]
    assert dp.date.eq(CLOSE).all() and np.isclose(dp.q.head(180).sum(), 1)
    price = "value_2qb" if lg == "sf" else "value_1qb"
    raw = pd.read_csv(RUN / "dp2026.csv")
    generic = rights(raw.assign(name=raw.player, price=raw[price]))
    market = (dp.q * budget).to_dict()
    market.update(
        {k: v * budget / dp.price.iloc[:180].sum() for k, v in generic.items()}
    )
    check = last_board(RUN, ids, lg)
    unmatched = set(check.loc[~check.ok, "player"].map(alias))
    candidates = set(ids.loc[ids.name.map(alias).isin(unmatched), "gsis_id"])
    labels = ids.drop_duplicates("gsis_id").set_index("gsis_id").name.to_dict()
    by_name = ids.dropna(subset=["gsis_id"]).assign(
        key=ids.name.map(alias) + ids.position
    )
    names = by_name.groupby("key").gsis_id.agg(set).to_dict()

    @lru_cache(None)
    def mark(asset):
        assert asset not in candidates
        q = model.quote(lg, CLOSE, WHEN, asset)
        if isinstance(asset, tuple):
            assert q is not None and asset in market
        dp_value = market.get(asset, 0.0)
        mv = q @ W if q is not None else 0.0
        assert np.isfinite(dp_value + mv)
        return (
            dp_value,
            mv,
            int(dp_value > 0 and q is None),
            int(mv > 0 and asset not in market),
        )

    def identified(meta):
        name = meta["first_name"] + " " + meta["last_name"]
        k = alias(name)
        assert k not in unmatched
        keys = names.get(k + meta["position"], set())
        if len(keys) == 1:
            return next(iter(keys))
        # Known draft selection absent from both ID registries. Confirm there is no quoted namesake.
        assert not keys and not dp.player.map(alias).eq(k).any()
        return "unlisted-" + k

    return mark, labels, identified


def draft_audit():
    _, _, _, targets = pickle.loads((T / "raw.pkl").read_bytes())
    lookup, _, _ = position_map()
    listings = lru_cache(None)(drafts)

    def resolve(r, z, identified):
        if not z.y:
            assert pd.notna(z.who)
            return z.who
        if z.y > 2026:
            return (z.y, z.asset[1], "")
        if not z.selected:
            return None
        dest = targets[r.league, z.y]
        hits = [
            (d, b)
            for d, _, players in listings(dest)
            for b in players.get((z.asset[1], int(z.slot)), [])
            if pd.isna(z.who) or lookup.get(str(b["player_id"])) == z.who
        ]
        assert len(hits) == 1
        info, selection = hits[0]
        if pd.Timestamp(info["last_picked"], unit="ms") >= CLOSE + pd.Timedelta(days=1):
            assert pd.Timestamp(info["start_time"], unit="ms") > CLOSE
            return (z.y, z.asset[1], "")
        if pd.notna(z.who):
            return z.who
        assert z.y == 2026
        return identified(selection["metadata"])

    return resolve


def settlement():
    raw = pd.read_pickle(T / "ledger.pkl")
    legs = pd.read_pickle(T / "legs.pkl")
    offsets = np.r_[0, raw.identities.str.len().cumsum()]
    assert raw.index.equals(pd.RangeIndex(len(raw))) and offsets[-1] == len(legs)
    book = ledger(raw)[-1]
    assert len(book) == 1824
    resolve = draft_audit()
    model = quotes()
    boards = {lg: terminal(lg, model) for lg in FORMATS}
    sources = {lg: Replay(lg) for lg in FORMATS}
    rows = []
    for r in book.itertuples():
        mark, labels, identified = boards[r.lg]
        a = legs.iloc[offsets[r.Index] : offsets[r.Index + 1]]
        assert list(a.identity) == list(r.identities) and list(a.pos) == list(
            r.kind[0]
        ) + list(r.kind[1])
        assert r.year + r.n == 2026 and a.year.eq(r.year).all() and a.lg.eq(r.lg).all()
        idx = [discount(r.date, f"{y}-12-31") for y in range(r.year, 2026)]
        disc = discount(r.date, CLOSE)
        out = {
            "future": 0,
            "unresolved": 0,
            "missing_model": 0,
            "missing_dp": 0,
            "settled": [],
            "pieces": [],
        }
        for j, b in enumerate((a.iloc[: len(r.kind[0])], a.iloc[len(r.kind[0]) :])):
            cash = np.stack(list(b.cash)).sum(axis=0)
            checks = {
                "real": cash[0, 0],
                "redraw": cash[0, 1],
                "allcash": cash[:, 0] @ (1.08 ** -np.arange(r.n)),
                "full": np.stack(list(b.model)).sum(axis=0) @ W,
                "market": b.market.sum(),
            }
            for col, v in checks.items():
                assert np.isclose(v, getattr(r, col + str(j)), equal_nan=True)
            dp = mv = 0.0
            for z in b.itertuples():
                # Reconcile every cached annual payment to the original marginal
                # dollar draws. Earlier seasons of delayed draft rights are zero.
                replay = [
                    sources[r.lg].dollars(None if pd.isna(z.who) else z.who, y, z.y)
                    for y in range(r.year, 2026)
                ]
                assert np.allclose(replay, z.cash, equal_nan=True)
                key = resolve(r, z, identified)
                future = isinstance(key, tuple)
                out["future"] += future
                out["unresolved"] += key is None
                out["settled"].append(z.identity if future or key is None else key)
                if key is None:
                    u, v = np.nan, np.nan
                else:
                    u, v, mm, md = mark(key)
                    out["missing_model"] += mm
                    out["missing_dp"] += md
                dp += disc * u
                mv += disc * v
                out["pieces"].append(
                    (
                        j,
                        labels.get(key, str(key)),
                        z.asset,
                        z.cash[:, 0],
                        u * disc,
                        v * disc,
                        z.model[0],
                        z.market,
                        key,
                    )
                )
            for k, v in {
                "cash": idx @ cash[:, 0],
                "check": idx @ cash[:, 1],
                "dp": dp,
                "mv": mv,
                "early": idx[0] * cash[0, 0],
            }.items():
                out[k + str(j)] = v
        rows.append(out)
    book = book.join(pd.DataFrame(rows, index=book.index))
    for k in ("cash", "check", "dp", "mv", "early", "real", "full", "first", "market"):
        book[k] = margin(book, k)
    assert book["cash"].isna().equals(book["check"].isna())
    assert book.dp.isna().equals(book.unresolved.gt(0)) and book.mv.isna().equals(
        book.dp.isna()
    )
    return outcomes(book)


def outcomes(book):
    book = book.copy()
    book["market_end"] = book.cash + book.dp
    book["model_end"] = book.cash + book.mv
    book["half"] = book.cash + (book.dp + book.mv) / 2
    book["cash3"] = book.cash.where(book.n >= 3)
    book["redrawn"] = book.check + book.dp
    book["low"] = book.cash + 0.75 * book.dp
    book["high"] = book.cash + 1.25 * book.dp
    assert (
        book.types.map(lambda d: "disagree" in d) == (book["first"] * book.market < 0)
    ).all()
    for lg, g in book.groupby("lg"):
        print(lg, len(g), g.market_end.count(), g.cash.count(), flush=True)
    return book


if __name__ == "__main__":
    settlement().to_pickle(T / "settled-private.pkl")
