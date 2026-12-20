"""Post-freeze diagnostics. No model or threshold selected here."""

import numpy as np
import pandas as pd
from scipy.special import expit

from pricing import FORMATS, HERE, SPEC, K, Panel, W, Y, book, now, om
from roles import RAW
from score import NAMED, RULES, USE, frame, outcomes
from select_qb import life


def check_prior(panel):
    from credibility import _progress, weekly_weight

    d = panel.d
    for key in ["A", "AB"]:
        a, b = RULES[key]
        _, wt, _ = panel.predict(a, b)
        selected = panel.ok & d.linked
        c = d[selected]
        end = weekly_weight(c.pos, c.career, c.exp, 14, SPEC)
        np.testing.assert_allclose(panel.old[selected], end)
        # Freeze Week 14 evidence and vary time alone to check the progress path.
        target = wt[selected]
        seq = []
        for w in np.linspace(0, 14, 141):
            f = np.where(c.exp == 0, np.interp(w, *_progress()["QB"]), 1)
            seq.append(1 - f * (1 - target))
        path = np.array(seq)
        assert np.all(np.diff(path, axis=0) <= 1e-8)
        assert 0 <= path.min() <= path.max() <= 1
        np.testing.assert_allclose(path[0, c.exp == 0], 1)
        np.testing.assert_allclose(path[-1], target)
        print("weight ramp", key, abs(np.diff(path[::10], axis=0)).max())


def price_path():
    # Same QB games design in both leagues. Hold attained age constant across horizons.
    d, pars = now("sf")
    d = d.merge(
        pd.read_parquet(Y / "roles-now.parquet").query("h==1")[
            ["player_id", "name", "direct2", "starter"]
        ],
        on="player_id",
        how="left",
    )
    print(
        "unlinked current",
        d.loc[d.name.isna(), ["player_id", "pick", "g", "year"]].to_dict("records"),
    )
    coef, scale, *_ = pars["sf", 2026]
    g = d[d.name.isin(NAMED)].copy()
    z = g.loc[g.index.repeat(5)].copy()
    z["h"] = np.tile(np.arange(1, 6), len(g))
    x = om.design(z, "100", "QB")
    flat = x.copy()
    flat[:, -len(om.KNOTS) :] = x[::5, -len(om.KNOTS) :].repeat(5, axis=0)
    play, conditional, hit, m = expit(x @ coef.T).T
    ageless = expit(flat @ coef.T).T
    z["p_play"] = play
    z["games_if_active"] = 1 + 16 * conditional
    z["expected"] = play * z.games_if_active
    z["expected_same_age"] = ageless[0] * (1 + 16 * ageless[1])
    z["par_game"] = hit * m * scale
    z["par"] = z.expected * z.par_game
    z["par_same_age"] = z.expected_same_age * ageless[2] * ageless[3] * scale
    z = z.merge(
        pd.read_parquet(Y / "roles-now.parquet")[
            ["player_id", "h", "direct2", "opener2"]
        ],
        on=["player_id", "h"],
        suffixes=("_one", ""),
    )
    z["par_B"] = z.direct2 * z.par_game
    z[
        [
            "name",
            "h",
            "p_play",
            "games_if_active",
            "expected",
            "expected_same_age",
            "par_game",
            "par",
            "par_same_age",
            "direct2",
            "opener2",
            "par_B",
        ]
    ].to_csv(HERE / "state.csv", index=False, float_format="%.5f")


def audit(lg):
    early = Panel("early", lg, USE)
    d, pred = frame(early)
    valid = d.entry.ge(2009)
    _, result = outcomes(early, pred, "lifetime")
    gains, counts, _, *_ = book.combine(result)
    assert np.all(counts[valid])
    z = d[valid].reset_index(drop=True)
    weights = book.weights(z)[0][0]
    models = ["live", *RULES]
    prices = z[models].values
    bands = np.quantile(
        abs(prices - z.total.values[:, None]) / np.sqrt(1 + prices / 37), 0.8, axis=0
    )
    print("early gain", lg, weights @ gains[valid])
    x = Panel("later", lg, USE)
    check_prior(x)
    d, pred = frame(x)
    p = x.peers.copy()
    # Sensitivity to missing payout records (incl. position switches).
    cal = pd.read_csv(K / f"replay_payout_{lg}.csv")
    omit = np.zeros(len(p), bool)
    for t in range(2017, 2026):
        seen = pd.read_parquet(
            RAW / f"stats_player_week_{t}.parquet",
            filters=[
                ("week", "<=", 16 if t <= 2020 else 17),
                ("season_type", "=", "REG"),
            ],
            columns=["player_id"],
        )
        missing = set(seen.player_id) - set(cal[cal.season == t].pid)
        omit |= ((p.t < t) & p.pid.isin(missing)).values
    main = d.entry.between(2016, 2022)
    z = d[main].reset_index(drop=True)
    mask = main.values
    r = book.weights(z)[0][0]
    all_arms = z[models].values
    errors = abs(all_arms - z.total.values[:, None])
    cover = r @ (errors <= (bands * np.sqrt(1 + all_arms / 37)))
    for group, excl in [("full", np.zeros(len(p), bool)), ("complete_replays", omit)]:
        x.peers = p[~excl]
        _, result = outcomes(x, pred, "lifetime")
        gain, counts, _, *_ = book.combine(result)
        if group == "full":
            full_gain = gain.copy()
        assert np.all(counts[mask])
        for j, m in enumerate(models):
            yield {
                "lg": lg,
                "group": group,
                "model": m,
                "pairs": counts[mask].sum(),
                "gain": r @ gain[mask, j],
                "empirical80": cover[j],
                "band": bands[j],
            }
    # Remove each QB both as anchor and as a player counterparty, including pick outcomes.
    x.peers = p
    y, paid, _ = life(x)
    a = book.arr(d, "base") @ W
    b = book.arr(p, "base") @ W
    idx = pd.MultiIndex.from_frame(d[book.KEY]).get_indexer(
        pd.MultiIndex.from_frame(p[book.KEY])
    )
    i, j = np.nonzero(
        (d.t.values[:, None] == p.t.values)
        & (np.abs(a[:, None] - b) <= np.maximum(1, 0.25 * a[:, None]))
        & (idx != np.arange(len(a))[:, None])
        & mask[:, None]
    )
    assert len(i) > 0
    ix, players = pd.factorize(d.player_id, sort=True)
    counterpart = players.get_indexer(p.pid)
    for k, m in enumerate(models[1:], 1):
        bid = pred[k] @ W
        ask = b.copy()
        ask[idx >= 0] = bid[idx[idx >= 0]]
        dollars = (
            37
            * (y[i] - paid[j])
            * (np.sign(bid[i] - ask[j]) - np.sign(a[i] - b[j]))
            / 2
        )
        amount = np.bincount(i, dollars, minlength=len(d))
        size = np.bincount(i, minlength=len(d))
        np.testing.assert_allclose(
            r @ (amount[mask] / size[mask]), full_gain[mask, k] @ r, atol=1.0e-6
        )
        samples = []
        for num in np.unique(ix[main]):
            f = counterpart[j] == num
            q = mask & (ix != num)
            cash = amount - np.bincount(i[f], dollars[f], minlength=len(d))
            n = size - np.bincount(i[f], minlength=len(d))
            q &= n > 0
            small = d[q]
            weight = 1 / (
                small.groupby("player_id").t.transform("size")
                * small.groupby("entry").player_id.transform("nunique")
                * small.entry.nunique()
            )
            me = d.name[ix == num].iloc[0]
            samples.append((weight.values @ (cash[q] / n[q]), me))
        print(lg, m, "delete both sides", min(samples), max(samples))


if __name__ == "__main__":
    pd.DataFrame([r for lg in FORMATS for r in audit(lg)]).to_csv(
        HERE / "sensitivity.csv", index=False, float_format="%.5f"
    )
    price_path()
