"""Point-in-time August interaction. Recreate the NFL component and verify against frozen board before changing jobs."""

import os, sys, json
from pathlib import Path
import pandas as pd
import numpy as np
from trial import B, RAW, HERE, features, credit, mask, RULE, W

sys.path.insert(0, str(HERE.parents[1]))
from tools.prospect_path import source_dir

sys.path.insert(1, str(source_dir() / "explore/payout"))
import pos_history as ph
from fit.young_qb.starter import forecast, exposure
from te_evidence import fade, evidence

tw = ph.tw
DIR = Path(os.environ["POSDIR"])


def nfl(f, r, theta, cfg, hist, year, jobs=None):
    f = f.copy()
    if jobs is not None:
        i = f.player_id.isin(r.query("exp<=2 and pos=='QB'").player_id)
        j = jobs.reindex(pd.MultiIndex.from_frame(f.loc[i, ["player_id", "h"]]))
        target = j.retained.where(j.medical.eq(False)).values
        p, g = exposure(
            f.loc[i, "survival"].values,
            (f.loc[i, "games_if_active"].values - 1) / 16,
            target,
        )
        f.loc[i, "survival"] = p
        f.loc[i, "games_if_active"] = 1 + 16 * g
        f["par"] = f.survival * f.games_if_active * f.hit * f.margin
    st = f[f.h.eq(5)].set_index("player_id").loc[r.player_id].reset_index()
    par = f.pivot(index="player_id", columns="h", values="par").loc[r.player_id].values
    if isinstance(theta, float):
        return tw.draft.price(par, theta, r.beta.values) @ W
    y = tw.draft.price(par, r.slope.iat[0], r.beta.values) @ W
    if jobs is None:
        np.testing.assert_allclose(y, r.discounted, atol=0.001)
    mature = hist[hist.start + 9 < year].groupby("player_id")[["y5", "y10"]].sum()
    rest = mature.sum().values - mature.reindex(st.player_id).fillna(0).values
    st = st.assign(
        age=r.age.values + 1,
        k=r.slope.values,
        beta=r.beta.values,
        live=y,
        excess=rest[:, 1] / rest[:, 0] - 1,
    )
    m = st.margin.clip(0.25, 24)
    st = st.assign(hit=st.hit * st.margin / m, margin=m)
    return y * tw.extend(st, cfg)[0]


def main():
    ds, meta, weekly, s = tw.prep()
    from relief import recode, coeff, LOCK
    from scipy.special import expit

    n, strength = json.loads(LOCK.read_text())["rule"]
    ref = {
        (r[1], int(r[2])): float(r[3])
        for r in (x.split() for x in (DIR / "run.log").read_text().splitlines())
        if r and r[0] == "reference"
    }
    lock = json.loads(RULE.read_text())
    for year in range(2019, 2026):
        cut = 16 if year <= 2021 else 17
        if year in (2019, 2022):
            b, g = tw.grid(ds, weekly[weekly.season.le(2025)], s, cut)
        t = year - 1
        jobs = forecast(RAW, t, cut)
        for lg, key in [("sf", "100"), ("1qb", "50")]:
            if lg == "sf" and year < 2021:
                continue
            folder = DIR / key
            orig = pd.read_parquet(folder / f"base-{cut}-{t}.parquet")
            assert orig.closed.all()
            r = orig[orig.entrant.ne(True)].merge(
                b[b.t.eq(t)][["player_id", "exp", "pick", "g", "prev"]],
                how="left",
                on="player_id",
                validate="1:1",
            )
            theta = pd.read_csv(folder / "rates.csv").set_index("cut").loc[year]
            tw.om.LV[key] = {pos: theta[pos] for pos in tw.om.POS}
            f = ph.single(b, g, t, key, True)
            hist = pd.read_parquet(tw.OLD / f"{lg}_mature.parquet")
            pairs = tw.observations(s, meta, lg)
            cfg = tw.config(pairs, lg, year, hist)
            cfg["reference"] = ref[key, year]
            old = nfl(f, r, theta, cfg, hist, year)
            np.testing.assert_allclose(old, r.career, atol=0.001)
            inc = nfl(f, r, theta, cfg, hist, year, jobs)
            r["archive"] = 37 * (r[tw.Y].values @ W)
            w = r.weight.copy()
            te = r.pos.eq("TE") & r.exp.le(2) & r.weight.gt(0)
            part = r[te]
            units = evidence(
                RAW, part.player_id, (t - part.exp).astype(int).values, t, cut
            )
            w.loc[te] = fade(
                w[te].values, part.pick.values, units, cut, part.exp.values
            )
            r["inc"] = 37 * (inc + (r.prior.values - inc) * w.values)
            r = features(r.assign(kind="player"), cut)
            for label, q in lock.items():
                i = mask(r, "return" if label in ("general", "return") else "starter")
                r[label] = r.inc
                r.loc[i, label] += credit(r[i], r.inc.values[i], [q["rule"]])[0]
            tr = g[(g.t + g.h <= t) & g.pos.eq("QB")]
            coef, cap = coeff(recode(tr, key, cut, n), key)
            q = b[(b.t == t) & b.player_id.isin(r[mask(r, "starter")].player_id)]
            a = recode(q, key, cut, n)
            a = pd.concat([a.assign(h=h) for h in range(1, 6)], ignore_index=True)
            hit, margin = expit(tw.om.design(a, key, "QB") @ coef.T).T
            z = f.copy()
            j = pd.MultiIndex.from_frame(z[["player_id", "h"]]).get_indexer(
                pd.MultiIndex.from_frame(a[["player_id", "h"]])
            )
            assert min(j) >= 0
            z.loc[j, "hit"] = hit
            z.loc[j, "margin"] = margin * cap
            relief = nfl(z, r, theta, cfg, hist, year, jobs)
            r["relief"] = r.inc + strength * 37 * (relief - inc) * (1 - w)
            from threshold import levels, source, LOCK as LEVEL_LOCK
            from unittest.mock import patch

            prior, power = json.loads(LEVEL_LOCK.read_text())["rule"]
            before = source(lg, False)
            k = float(r.slope.iat[0])
            lv, newk = levels(before[before.season < year], theta.QB, k, prior)
            with patch.dict(tw.om.LV[key], QB=lv):
                coef, cap = coeff(tr, key)
            a = pd.concat([q.assign(h=h) for h in range(1, 6)], ignore_index=True)
            hit, margin = expit(tw.om.design(a, key, "QB") @ coef.T).T
            z = f.copy()
            z.loc[j, "hit"] = hit
            z.loc[j, "margin"] = margin * cap
            bc = nfl(f, r, k, cfg, hist, year, jobs)
            nc = nfl(z, r, float(newk), cfg, hist, year, jobs)
            r["threshold"] = r.inc
            i = mask(r, "starter")
            r.loc[i, "threshold"] += (
                37 * power * (nc - bc)[i] * inc[i] / bc[i] * (1 - w[i])
            )
            r.to_pickle(B / f"{lg}-{year}-open.pkl")
            print(year, lg, len(r), np.max(abs(old - r.career)), flush=True)


if __name__ == "__main__":
    main()
