"""Diagnostic only. Test the first recurring positional concentrations on the frozen book."""

from itertools import product
from types import SimpleNamespace

import numpy as np
import pandas as pd
from pricing import FORMATS, HERE, W, book, panel
from score import outcomes, stats


def groups(stage, lg, pos, peers, rows):
    d = peers[peers.kind.eq("young") & peers.pos.eq(pos)].copy().reset_index(drop=True)
    d = d.astype({"entry": int, "tier": int, "year": int})
    study = SimpleNamespace(
        lg=lg, d=d.assign(recent=np.nan), peers=peers, base=book.arr(d, "base")
    )
    b = book.arr(d, "base")
    mask = d.entry.between(*((2009, 2014) if stage == "early" else (2016, 2022)))
    delta = 37 * (b @ W - d.paidcash - d.balance)
    for name, test in [("few", d.g <= 8), ("more", d.g > 8)]:
        use = mask & test
        wc, wp = book.weights(d[use].reset_index(drop=True))
        a = wc @ delta[use].values
        s = wp @ delta[use].values
        rows.append(
            dict(
                stage=stage,
                lg=lg,
                pos=pos,
                games=name,
                n=d.loc[use, "player_id"].nunique(),
                bias=a[0],
                lo=np.percentile(a[1:], 2.5),
                hi=np.percentile(a[1:], 97.5),
                plo=np.percentile(s[1:], 2.5),
                phi=np.percentile(s[1:], 97.5),
            )
        )
    return study, b, mask


def adjust(b, d, lo, hi):
    return b * (1 + lo + (hi - lo) * d.g.clip(0, 14).values[:, None] / 14)


def main():
    rows = []
    results = []
    early = {lg: panel("early", lg)[1] for lg in FORMATS}
    choices = {}
    for pos, sign in [("TE", -1), ("WR", 1)]:
        panels = [groups("early", lg, pos, early[lg], rows) for lg in FORMATS]
        axes = [
            sign * np.arange(11) / 20
            if any(
                r["pos"] == pos and r["games"] == k and sign * r["bias"] < 0
                for r in rows
            )
            else [0]
            for k in ["few", "more"]
        ]
        pars = list(product(*axes))
        scores = []
        for study, b, mask in panels:
            d = study.d
            prices = np.stack([adjust(b, d, *p) for p in pars])
            _, res = outcomes(study, prices, "lifetime")
            gain, count, _, old, z, y = book.combine(res)
            w = book.weights(d[mask].reset_index(drop=True))[0][0]
            ok = mask & (count > 0)
            g = book.weights(d[ok].reset_index(drop=True))[0][0] @ gain[ok]
            err = w @ (
                (z[mask] - y[mask, None]) ** 2 - (old[mask] - y[mask])[:, None] ** 2
            )
            scores.append(np.column_stack([g, err]))
        gain, err = np.mean(scores, axis=0).T
        best = np.argmax(np.where(err <= 1e-8, gain, -np.inf))
        choices[pos] = pars[best]
        print(pos, len(pars), choices[pos], gain[best], err[best], flush=True)
    for lg in FORMATS:
        peers = panel("later", lg)[1]
        for pos in choices:
            study, b, _ = groups("later", lg, pos, peers, rows)
            lo, hi = choices[pos]
            if lo == hi == 0:
                continue
            value = adjust(b, study.d, lo, hi)
            # Reuse the four-column inference routine, B holds the one tested alternative.
            for r in stats(study, np.stack([b, b, value, b])):
                if r["rule"] == "B" and r["sample"] in [
                    "lifetime",
                    "R1",
                    "R2_3",
                    "late",
                    "rest_R1",
                    "top10",
                    "short",
                    "five",
                    "vet",
                    "redraw",
                    "newest",
                ]:
                    results.append(dict(pos=pos, lo=lo, hi=hi, **r))
    pd.DataFrame(rows).to_csv(
        HERE / "position_bias.csv", index=False, float_format="%.4f"
    )
    if results:
        pd.DataFrame(results).drop(columns=["prior", "rule", "h"]).to_csv(
            HERE / "position_test.csv", index=False, float_format="%.4f"
        )


if __name__ == "__main__":
    main()
