"""Paired confirmation for the committed specifications in second.json."""

import json
from contextlib import contextmanager
from unittest.mock import patch

import numpy as np
import pandas as pd

from second import LOCK, FORMATS, HERE, book, history, baseline, make, target


def veteran_weights(d):
    ids, ix = np.unique(d.player_id, return_inverse=True)
    years, it = np.unique(d.entry, return_inverse=True)
    rng = np.random.default_rng(book.SEED)

    def multiplicities(n):
        return np.vstack([np.ones(n), rng.multinomial(n, np.ones(n) / n, book.B)])

    wc = multiplicities(len(years))[:, it] / np.bincount(it)[it] / len(years)
    wp = multiplicities(len(ids))[:, ix]
    for _, g in d.groupby("entry"):
        mass = wp[:, g.index].sum(1, keepdims=True)
        wp[:, g.index] /= np.maximum(1, mass)
    return wc, wp / np.maximum(1, wp.sum(1, keepdims=True))


@contextmanager
def estimator(group):
    if group != "C":
        yield
        return
    rank = book.rank

    def within_year(d, prices, y, weights):
        # player bootstrap is already clustered. There is just one veteran
        # forecast per base so no checkpoint divisor to undo within the year.
        return rank(d.assign(player_id=np.arange(len(d))), prices, y, weights)

    with patch.object(book, "weights", veteran_weights), patch.object(
        book, "rank", within_year
    ):
        yield


def evaluate(v, d, pred, group, lg, names):
    for mode in ["cash", "other", "five"]:
        take = d.t.le(2020) if mode == "five" else d.t.ge(2016)
        a = d[take].reset_index(drop=True)
        p = v[v.t <= a.t.max()].copy()
        if mode != "five":
            for data in [a, p]:
                data["total0"] = target(data, mode)
                for j in range(1, 5):
                    data["total" + str(j)] = 0.0
        r = book.book4(
            a,
            p,
            pred[:, take],
            5,
            truth="cash" if mode == "five" else "total",
            validate=True,
        )
        main = a.entry.between(2016, 2022)
        groups = {"primary": main, "vet": main, "newest": a.entry.ge(2023)}
        if group in ["A", "C"]:
            groups.update(
                starters=main & a.use,
                established=main & a.use & a.starts.ge(12),
                takeover=main & a.use & a.starts.lt(12),
            )
        else:
            groups.update(
                low=main & a.work.lt(0.4),
                rookie_low=main & a.work.lt(0.4) & a.year.eq(1),
                active=main & a.work.ge(0.4),
            )
        for tier in a.tier.unique():
            groups["tier" + str(tier)] = main & a.tier.eq(tier)
        if mode != "cash":
            groups = {mode: main}
        for label, mask in groups.items():
            if not mask.any():
                continue
            vals = book.combine(r, ["vet"] if label == "vet" else None)
            args = [x[mask] for x in vals]
            z = a[mask].reset_index(drop=True)
            test = (
                "primary"
                if label == "primary"
                else "year_only" if label in ["vet", "other", "five"] else "tier"
            )
            with estimator(group):
                for row in book.summary(
                    z,
                    lg,
                    test,
                    group,
                    label,
                    *args,
                    np.zeros(1 + len(names)),
                    rules=names
                ):
                    if row["metric"] not in ["coverage", "coverage_error", "width"]:
                        yield row


def confirm():
    lock = json.loads(LOCK.read_text())
    hist = history("later")
    results = []
    paths = []
    for lg in FORMATS:
        v = baseline("later", lg)
        for group, cfg in lock.items():
            print(lg, group, flush=True)
            rules = {k: r for k, r in cfg.items() if k != "eligible"}
            d, pred, w = make(v, hist, group, "later", lg, list(rules.values()))
            if w is not None:
                act, g = w
                for label, keep in [
                    ("all", d.use),
                    ("established", d.starts.ge(12)),
                    ("takeover", d.starts.lt(12)),
                ]:
                    ok = keep & d.entry.ge(2016) & np.isfinite(act).all(1)
                    for name, z in zip(["actual", "live", *rules], [act, *g]):
                        paths.append(
                            [lg, group, label, name, int(ok.sum()), *z[ok].mean(0)]
                        )
            else:
                print("with snaps", d.snaps.gt(0).sum(), len(d), flush=True)
            results.extend(evaluate(v, d, pred, group, lg, list(rules)))
            pd.DataFrame(results).to_csv(
                HERE / "second_guards.csv", index=False, float_format="%.6f"
            )
            pd.DataFrame(
                paths, columns="lg group sample method n g1 g2 g3 g4 g5".split()
            ).to_csv(HERE / "second_games.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    confirm()
