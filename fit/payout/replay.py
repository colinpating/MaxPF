"""Use frozen audit draws. All player-level outputs stay in the scratch folder."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT / "replay_audit"))
from engine import PATH, Pool, T, bracket
from real import load
from score import FIT as estimators

COLS = ["first", "second", "third", "playoffs", "high", "post_high"]


def outcomes(table, fixtures, division):
    path = bracket(table, fixtures, division)
    rows = np.arange(len(table))[:, None]

    def game(i, j, w):
        return np.where(table[rows, w, i] >= table[rows, w, j], i, j)

    a, b, c, d, e, f = path[:, :, :6].transpose(2, 0, 1)
    x, y = game(d, e, -3), game(c, f, -3)
    l = np.where(game(a, x, -2) == a, x, a)
    r = np.where(game(b, y, -2) == b, y, b)
    return np.concatenate([path, game(l, r, -1)[:, :, None]], axis=2)


def earned(table, tar, fx, division):
    path = outcomes(table, fx, division)
    match = path == tar[:, None, None]
    scores = table.round(2)
    high = scores == scores.max(axis=2, keepdims=True)
    wins = high[np.arange(len(tar)), :, tar] / high.sum(axis=2)
    return np.column_stack(
        [
            match[:, :, 6:].mean(axis=1),
            match[:, :, :6].sum(2).mean(1),
            wins[:, :-3].sum(1),
            wins[:, -3:].sum(1),
        ]
    )


def impact(A, B, tar, fx, division):
    out = np.zeros((len(A), len(COLS)))
    ii = np.where(np.any(A != B, axis=(1, 2)))[0]
    for i in range(0, len(ii), 400):
        ix = ii[i : i + 400]
        out[ix] = earned(B[ix], tar[ix], fx, division) - earned(
            A[ix], tar[ix], fx, division
        )
    return out


def assemble(p, res):
    a = p.info()
    a[COLS] = res
    a[["prize1", "prize2", "prize3", "weekly"]] = res[:, [0, 1, 2, 4]] * [
        3700,
        1250,
        500,
        40,
    ]
    a["cash"] = a[["prize1", "prize2", "prize3", "weekly"]].sum(axis=1)
    a["payout"] = a.cash / 3700
    a["extended"] = a.payout + 40 * a.post_high / 3700
    return a


def synthetic(p):
    sums = np.zeros((len(p.test), len(COLS)))
    for _, own, tar, fx in p.cases(150):
        _, _, _, A, B, _ = p.simulate(own, p.waivers(own), p.test, tar)
        sums += impact(A, B, tar, fx, np.full(T, -1, "i"))
    return assemble(p, sums / 150)


def actual(p):
    own, _, _, _, scores, outside, opp, div, _ = load(p)
    meta = json.loads(
        (
            PATH / f"api/{'sf' if p.sf else '1qb'}{p.year}_winners_bracket.json"
        ).read_text()
    )
    path = outcomes(scores[None], opp, div)[0, 0] + 1
    third = next(a for a in meta if a.get("p") == 3)
    assert path[8] == third["w"] and third["r"] == 3
    assert path[7] == next(a for a in meta if a.get("p") == 1)["l"]
    tar = np.tile(np.arange(T, dtype="i"), len(p.test))
    _, _, _, A, B, _ = p.simulate(own, players=np.repeat(p.test, T), target=tar)
    rng = np.random.default_rng(202612)
    perm = np.stack([rng.permutation(T) for _ in range(256)])
    fx = perm[
        np.arange(len(perm))[:, None, None],
        opp[0][np.arange(14)[None, :, None], perm.argsort(1)[:, None, :]],
    ].astype("i")
    for mode, fixtures, d, extra in [
        ("exact", opp, None, 0),
        ("mix", fx, None, 0),
        ("league", opp, div, outside),
        ("mixleague", fx, div, outside),
    ]:
        if p.sf and d is not None:
            continue
        m = impact(A + extra, B + extra, tar, fixtures, d)
        yield mode, assemble(p, m.reshape(-1, T, len(COLS)).mean(axis=1))


def fit(df, key):
    z = df.assign(d_title=df[key])
    if key == "playoffs":
        z = z.assign(pts=z.pts_reg, g=z.g_reg)
    return estimators["fit_title"](z, False)


def run(out, lg):
    by = {}

    def store(mode, a):
        old = pd.read_csv(PATH / f"{mode}_{p.key}.csv")
        pd.testing.assert_frame_equal(
            a.iloc[:, :7], old.iloc[:, :7], check_dtype=False, atol=1e-8, rtol=0
        )
        np.testing.assert_allclose(a["first"], old.d_title, atol=1e-10, rtol=0)
        by.setdefault(mode, []).append(a)

    for y in range(2015, 2026) if lg != "premium" else [2025]:
        p = Pool(lg, y)
        store("base", synthetic(p))
        print(lg, y, flush=True)

    def save(mode):
        a = pd.concat(by[mode], ignore_index=True)
        a.to_csv(out / f"{lg}_{mode}.csv", index=False)
        if mode == "base":
            d = fit(a, "payout")
            print(lg, d, flush=True)
            (out / f"{lg}.json").write_text(json.dumps(d))

    save("base")
    for y in range(2023 if lg == "1qb" else 2025, 2026):
        p = Pool(lg, y)
        for mode, a in actual(p):
            store(mode, a)
    for mode in by:
        if mode != "base":
            save(mode)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
