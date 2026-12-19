"""Unselected football checks. Reconcile individual flips with the primary book."""

import numpy as np
import pandas as pd
from book import W, arr
from confirm import SETTINGS, portfolio
from reasons import HOME, LEAGUES, prediction, weekly


def reconcile(lg):
    d, peers = portfolio(lg)
    z = prediction(d, SETTINGS)
    names = weekly().set_index("player_id").display_name.to_dict()
    idx = pd.MultiIndex.from_frame(d[["player_id", "t"]])
    positions = idx.get_indexer(pd.MultiIndex.from_frame(peers[["player_id", "t"]]))
    new = arr(peers, "base")
    new[positions >= 0] = z[positions[positions >= 0]]
    base = arr(peers, "base")
    paid = arr(peers, "cash")
    actual = arr(d, "cash")
    anchors = d[d.entry.between(2016, 2023)].copy()
    frames = []
    for h in [1, 2]:
        w = W[:h]
        for t, g in anchors[anchors.year == 3 - h].groupby("t"):
            j = np.where(peers.t == t)[0]
            i = g.index.to_numpy()
            # This implementation computes payoffs of selected sides directly.
            q = (arr(g, "base")[:, :h] @ w)[:, None]
            a = base[j, :h] @ w
            ok = (peers.player_id.to_numpy()[j] != g.player_id.to_numpy()[:, None]) & (
                abs(a - q) <= np.maximum(1, 0.25 * q)
            )
            b = z[i, :h] @ w
            old = np.sign(q - a)
            changed = np.sign(b[:, None] - new[j, :h] @ w)
            r, c = np.where((old != changed) & ok)
            x = actual[i[r], :h] @ w * 37
            y = paid[j[c], :h] @ w * 37

            def payout(s, x=x, y=y, r=r, c=c):
                call = s[r, c]
                return np.where(call == 0, (x + y) / 2, np.where(call > 0, x, y))

            frames.append(
                pd.DataFrame(
                    {
                        "anchor": i[r],
                        "other": peers.player_id.to_numpy()[j[c]],
                        "kind": peers.kind.values[j[c]],
                        "delta": payout(changed) - payout(old),
                    }
                )
            )
            anchors.loc[i, "matches"] = ok.sum(axis=1)
    calls = pd.concat(frames, ignore_index=True)
    anchors = anchors[anchors.matches > 0].copy()
    anchors["weight"] = 1 / (
        anchors.matches
        * anchors.groupby("player_id").t.transform("size")
        * anchors.groupby("entry").player_id.transform("nunique")
        * anchors.entry.nunique()
    )
    calls["contribution"] = calls.delta * calls.anchor.map(anchors.weight)
    calls["player"] = calls.anchor.map(anchors.player_id)
    s = pd.read_csv(HOME / "checks.csv")
    row = s[(s.lg == lg) & s["sample"].eq("primary") & s.metric.eq("decision")].iloc[0]
    assert row.pairs == anchors.matches.sum() and len(calls) == row.flips
    np.testing.assert_allclose(calls.contribution.sum(), row.change, atol=1e-7)
    p = calls.groupby("player").contribution.sum().sort_values()
    print(
        lg,
        "largest anchor effects",
        [
            (names.get(k), round(v, 5))
            for k, v in pd.concat([p.head(3), p.tail(3)]).items()
        ],
    )
    for kind, g in calls.groupby("kind"):
        yield {
            "lg": lg,
            "peer": kind,
            "flips": len(g),
            "better": (g.delta > 0).sum(),
            "worse": (g.delta < 0).sum(),
            "flat": (g.delta == 0).sum(),
            "contribution": g.contribution.sum(),
        }
    q = d[
        (d.year == 1) & (d.entry <= 2023) & (d.pos == "QB") & (d.tier == 1) & (d.g <= 3)
    ]
    print(
        lg,
        "first-round sitters",
        [
            (names.get(k), n, round(a, 1), round(b, 1), round(c, 1))
            for k, n, a, b, c in zip(
                q.player_id,
                q.blocked,
                37 * (arr(q, "base")[:, :2] @ W[:2]),
                37 * (z[q.index, :2] @ W[:2]),
                37 * (arr(q, "cash")[:, :2] @ W[:2]),
                strict=True,
            )
        ],
    )


if __name__ == "__main__":
    pd.DataFrame([r for lg in LEAGUES for r in reconcile(lg)]).to_csv(
        HOME / "contributions.csv", index=False, float_format="%.8f"
    )
