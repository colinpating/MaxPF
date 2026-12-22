"""Post-hoc direction checks of the group calls, on the same locked book."""

import os
from pathlib import Path

import pandas as pd

from explicit import HERE, avg, matches, score

SUBJECTS = (
    "depth",
    "est",
    "veteranVsOthers",
    "early",
    "WR1",
    "WR13",
    "WR25",
    "WR49",
    "older",
    "TE",
    "first",
    "QB",
    "swap",
)
SELL = {
    "depth",
    "est",
    "veteranVsOthers",
    "early",
    "WR1",
    "WR13",
    "WR25",
    "WR49",
    "older",
}


def orient(book, sell):
    direction = -1 if sell else 1
    pairs = book[
        ((book.price_model - book.price_model2) * direction > 0)
        & ((book.cost - book.cost2) * direction < 0)
    ].copy()
    pairs["gain"] = direction * (pairs.paid + pairs.half - pairs.paid2 - pairs.half2)
    pairs["prizes"] = direction * (pairs.paid - pairs.paid2)
    return pairs


def stress(pairs):
    """Delete each possible player from either side, then greedily repeat."""
    keep = pairs.copy()
    out = {}
    for step in range(3):
        if keep.unit.nunique() < 3:
            break
        # Evaluate every deletion on both sides. Re-average peers, assets and years.
        x = keep.groupby(["year", "unit"]).ngroup().to_numpy()
        count = int(x.max()) + 1
        import numpy as np

        candidates = pd.unique(pd.concat([keep.unit, keep.id2]))
        idx = pd.Index(candidates)
        n = len(idx)
        matrix = np.zeros((n, count))
        freq = np.zeros((n, count))
        for key in ["unit", "id2"]:
            loc = idx.get_indexer(keep[key])
            np.add.at(matrix, (loc, x), keep.gain.to_numpy())
            np.add.at(freq, (loc, x), 1)
        remaining = np.bincount(x) - freq
        total = np.bincount(x, weights=keep.gain) - matrix
        mean = total / np.where(remaining > 0, remaining, np.nan)
        years = keep.groupby(["year", "unit"]).size().index.get_level_values(0)
        yearly = np.stack(
            [np.nanmean(mean[:, years == y], axis=1) for y in years.unique()]
        )
        estimates = yearly.mean(axis=0)
        if np.isnan(estimates).all():
            break
        worst = np.nanargmin(estimates)
        out[f"delete{step + 1}"] = estimates[worst]
        asset = candidates[worst]
        keep = keep[(keep.id2 != asset) & (keep.unit != asset)]
    return out


def replay(lg):
    z = pd.read_pickle(Path(os.environ["WORK"]) / f"priced-{lg}.pkl")
    for key in SUBJECTS:
        book = matches(z[z.year <= 2021], key, True, "price_model")
        pairs = orient(book, key in SELL)
        s = score(pairs)
        if not s:
            continue
        clean = pairs[pairs.clean & pairs.clean2]
        yield dict(
            lg=lg,
            key=key,
            sell=int(key in SELL),
            players=pairs.unit.nunique(),
            n=pairs.groupby(["year", "unit"]).ngroups,
            prizes=avg(pairs, ["prizes"]).prizes,
            cleanN=len(clean),
            screen=avg(clean, ["gain"]).gain,
            **s,
            **stress(pairs),
        )


if __name__ == "__main__":
    pd.DataFrame([r for lg in ["sf", "1qb"] for r in replay(lg)]).to_csv(
        HERE / "explicit_directions.csv", index=False, float_format="%.4f"
    )
