"""One new column only, to the two production rate fits. Never touch play or games."""

from pathlib import Path
import json, sys, os
import numpy as np
from verify import panel
import pandas as pd
from scipy.special import expit
from live import ID, om
from build import OUT, POS

R = Path(os.environ.get("ROLES", "/tmp/maxpf-retention"))
ERAS = {"early": (2013, 2014, 2016, 2020), "late": (2016, 2019, 2021, 2024)}


def design(base, extra):
    k = len(om.KNOTS)
    return np.column_stack([base[:, :-k], extra, base[:, -k:]])


def rate(x, z, a, r, pos):
    g = a.games.values
    w = a.w.values * g / 12
    delta = a["total" + r].values / np.maximum(1, g) - om.LV[r][pos]
    cap = max(24.0, delta.max() + 1)
    hit = delta > 0
    prob = expit(z @ om.fit(x, hit * 1.0, w, 3))
    size = cap * expit(z @ om.fit(x, delta.clip(min=0) / cap, w * hit, 1))
    return prob * size


def contrast(b):
    cut, full = [pd.read_parquet(OUT / (k + ".parquet")) for k in ("cut", "full")]

    def look(db, lag):
        d = db.reindex(pd.MultiIndex.from_arrays([b.player_id, b.t - lag])).fillna(0)
        d.index = b.index
        return d

    d, p, q = look(cut, 0), look(full, 1), look(full, 2)
    for decay in (0.0, 0.4, 0.8):
        v = d + decay * p + decay**2 * q
        td = -6 * v.tdgap
        yards = (v.xry + v.xcy - v.receiving_yards - v.rushing_yards) * 0.1
        for r in om.LV:
            coeff = np.where(b.pos == "TE", float(r) / 100, 0.5)
            other = yards + coeff * (v.xcatch - v.receptions)
            for kind, score in [("td", td), ("all", td + other)]:
                b[f"{r}_{kind}{decay}"] = score / (v.g + 4)
    return b


def select(codes, d, kind):
    # errors for each column, normalized to production separately by league
    g = d.games.to_numpy()
    truth = d.truth.to_numpy()
    f = d[codes].to_numpy()
    par = ((d.gamehat.to_numpy()[:, None] * f - truth[:, None]) ** 2).sum(0)
    per = g @ ((f - (truth / np.maximum(1, g))[:, None]) ** 2)
    availability = ((d[codes].to_numpy() - g[:, None]) ** 2).sum(0) if kind == "games" else None
    if availability is not None:
        return availability / availability[0]
    return (2 * per / per[0] + par / par[0]) / 3


def run(confirm):
    b = contrast(panel()).reset_index(drop=True)
    grid = {
        f"{k}{d}_{s}": (f"{k}{d}", s)
        for k in ["td", "all"]
        for d in [0.0, 0.4, 0.8]
        for s in [0.01, 0.04, 0.15, 0.6, 2.0]
    }
    chosen = (
        json.loads(
            Path(__file__)
            .with_name("light_dated.json" if OUT.name == "historical" else "light.json")
            .read_text()
        )
        if confirm
        else {}
    )
    if confirm:
        assert chosen == json.loads((R / "light.json").read_text())
    result = []
    for era, (first, last, start, end) in ERAS.items():
        if not confirm:
            chosen[era] = {}
        for pos in POS:
            opts = [chosen[era][pos]] if confirm else list(grid)
            loss = []
            for lg, rules in om.RULE.items():
                live = pd.read_parquet(OUT / f"{lg}.parquet")
                dfs = []
                for t in range(start if confirm else first, (end if confirm else last) + 1):
                    a = b[(b.t + b.h < t) & (b.pos == pos)]
                    te = b[(b.t == t) & (b.pos == pos)]
                    if not confirm:
                        te = te[te.h == 1]
                    for r, v in te.groupby(te.h.map(lambda i: rules[i - 1])):
                        x, z = om.design(a, r, pos), om.design(v, r, pos)
                        w = v[ID + ["pos", "games"]].copy()
                        w["truth"] = (v["total" + r] - v.games * om.LV[r][pos]).clip(lower=0)
                        if t == 2013:
                            from live import live_rate

                            w["gamehat"], w["rate"] = live_rate(a, v, r, pos)
                        else:
                            w = w.merge(live[ID + ["gamehat", "rate"]], on=ID, validate="1:1")
                        assert (w.player_id.values == v.player_id.values).all()
                        for opt in opts:
                            name, s = grid[opt]
                            w[opt] = rate(
                                design(x, a[r + "_" + name] * s), design(z, v[r + "_" + name] * s), a, r, pos
                            )
                        dfs.append(w)
                d = pd.concat(dfs, ignore_index=True)
                if confirm:
                    d["light"] = d[opts[0]] * d.gamehat
                    d["league"] = lg
                    result.append(d[ID + ["league", "light"]])
                else:
                    assert (d.t + d.h).max() <= last + 1
                    loss.append(select(["rate", *opts], d, "rate"))
            if not confirm:
                score = np.mean(loss, axis=0)[1:]
                chosen[era][pos] = opts[np.argmin(score)]
                print(era, pos, chosen[era][pos], score.min(), flush=True)
    if confirm:
        pd.concat(result).to_parquet(R / "light.parquet")
    else:
        (R / "light.json").write_text(json.dumps(chosen, indent=2) + "\n")


if __name__ == "__main__":
    run("--confirm" in sys.argv)
