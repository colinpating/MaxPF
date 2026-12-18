"""Cross-fit role forecasts, then use those forecasts in the four live equations."""

import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
from live import ID, live_rate, om
from light import R, ERAS, design, rate
from components import ridge_many
from build import OUT

BASE = "usage load oldload recent start_share usage_change opps receiving gone capital young older season_g past_g skill reserve released others incoming crowded".split()
NEWS = "move bigmove draft first high threat swing".split()
STRENGTH = (0.1, 0.5, 2.0, 8.0)


def roles(train, test, aug):
    # Each fit sees only the current outer training window. Keep all rows for a player together.
    cols = BASE + (NEWS if aug else [])
    a = train[train.h == 1]
    v = test[test.h == 1]
    fold = pd.util.hash_array(a.player_id.to_numpy(dtype=object)) % 5
    x = a[cols].to_numpy(float)
    z = v[cols].to_numpy(float)
    assert np.isfinite(x).all() and np.isfinite(z).all()
    y = a.actual_role.to_numpy()
    penalties = [0.03, 0.3, 2.0]
    cross = np.zeros((len(a), len(penalties)))
    for i in range(5):
        mask = fold != i
        assert not set(a.player_id[mask]) & set(a.player_id[~mask])
        cross[~mask] = ridge_many(x[mask], y[mask], np.ones(mask.sum()), x[~mask], penalties)
    pred = ridge_many(x, y, np.ones(len(x)), z, penalties)

    def expand(panel, q, r):
        ix = pd.MultiIndex.from_frame(q[["player_id", "t"]])
        idx = ix.get_indexer(pd.MultiIndex.from_frame(panel[["player_id", "t"]]))
        assert idx.min() >= 0
        return r[idx].clip(0, 1)

    return expand(train, a, cross), expand(test, v, pred)


def factors(a, v, r, pos, role, code):
    x, z = om.design(a, r, pos), om.design(v, r, pos)
    if code == "end":
        return live_rate(a, v, r, pos)
    kind, j, s = code.split("_")

    def add(rows, base, p):
        extra = []
        if kind in ("news", "both"):
            extra.append(rows[NEWS].values)
        if kind in ("role", "both"):
            pr = p[:, int(j)]
            extra.append(np.column_stack([pr, pr**2, pr - rows.load]))
        return design(base, float(s) * np.column_stack(extra) / rows.h.values[:, None])

    xx = add(a, x, role[0])
    zz = add(v, z, role[1])
    g, w = a.games.values, a.w.values
    play = expit(zz @ om.fit(xx, 1.0 * (g > 0), w, 4))
    games = 1 + 16 * expit(zz @ om.fit(xx, (g - 1) / 16, w * (g > 0), 3))
    return play * games, rate(xx, zz, a, r, pos)


def options(pos, aug):
    out = []
    if aug:
        out.extend(f"news_0_{s}" for s in STRENGTH)
    if pos in ("RB", "QB"):
        kind = "both" if aug else "role"
        out.extend(f"{kind}_{j}_{s}" for s in STRENGTH for j in range(3))
    return out


def run(confirm=False):
    cfg = (
        json.loads(
            Path(__file__)
            .with_name("roles_dated.json" if OUT.name == "historical" else "roles.json")
            .read_text()
        )
        if confirm
        else {}
    )
    if confirm:
        assert cfg == json.loads((R / "roles.json").read_text())
    outputs = []
    for mode in ["week", "aug"]:
        aug = mode == "aug"
        b = pd.read_parquet(R / f"{mode}.parquet")
        for pos in (om.POS if aug else ["RB", "QB"]):
            d = b[b.pos == pos]
            for era, (first, last, start, end) in ERAS.items():
                key = f"{mode}_{pos}_{era}"
                chosen = cfg[key].copy() if confirm else {}
                if confirm and aug and "role" in chosen:
                    # Isolate the predicted role while holding the direct context penalty fixed.
                    chosen["matched"] = "news_0_" + chosen["role"].split("_")[-1]
                opts = list(dict.fromkeys(chosen.values())) if confirm else options(pos, aug)
                scores = {}
                for t in range(start if confirm else first, (end if confirm else last) + 1):
                    a = d[d.t + d.h < t + int(aug)]
                    v = d[d.t == t]
                    if not confirm:
                        v = v[v.h == 1]
                    assert a.t.max() < t and (a.t + a.h).max() <= t - 1 + int(aug)
                    pr = roles(a, v, aug) if pos in ("RB", "QB") else (None, None)
                    for lg, rules in om.RULE.items():
                        for r, part in v.groupby(v.h.map(lambda j: rules[j - 1])):
                            rr = (
                                pr[0],
                                pr[1][v.index.get_indexer(part.index)] if pr[1] is not None else None,
                            )
                            g0, v0 = factors(a, part, r, pos, rr, "end")
                            out = part[ID + ["games", "actual_role", "load", "move"]].copy()
                            out["season_end_g"] = g0
                            out["season_end"] = g0 * v0
                            out["league"] = lg
                            out["pos"] = pos
                            truth = (part["total" + r] - part.games * om.LV[r][pos]).clip(lower=0).values
                            for code in ["end", *opts]:
                                gp, rt = (g0, v0) if code == "end" else factors(a, part, r, pos, rr, code)
                                if not confirm:
                                    z = scores.setdefault((lg, code), np.zeros(2))
                                    z += np.array(
                                        [
                                            np.sum((gp - part.games.values) ** 2),
                                            np.sum((gp * rt - truth) ** 2),
                                        ]
                                    )
                                else:
                                    for name, choice in chosen.items():
                                        if choice != code:
                                            continue
                                        out[name + "_g"] = gp
                                        out[name] = gp * rt
                                        out[name + "_games_only"] = gp * v0
                                        if name == "role":
                                            out["rolehat"] = rr[1][:, int(choice.split("_")[1])]
                            if confirm:
                                outputs.append(out.assign(mode=mode))
                if not confirm:
                    obj = {k: np.mean([scores[lg, k] / scores[lg, "end"] for lg in om.RULE]) for k in opts}
                    if aug:
                        chosen["news"] = min((k for k in opts if k.startswith("news")), key=obj.get)
                    if pos in ("RB", "QB"):
                        chosen["role"] = min((k for k in opts if not k.startswith("news")), key=obj.get)
                    cfg[key] = chosen
                    print(key, {name: (k, round(float(obj[k]), 5)) for name, k in chosen.items()}, flush=True)
    if confirm:
        z = pd.concat(outputs, ignore_index=True)
        assert not z.duplicated(ID + ["mode", "league"]).any()
        z.to_parquet(R / "roles.parquet")
    else:
        (R / "roles.json").write_text(json.dumps(cfg, indent=2) + "\n")


if __name__ == "__main__":
    run("--confirm" in sys.argv)
