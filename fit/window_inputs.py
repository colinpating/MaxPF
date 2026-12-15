"""Week 17 Redux refits for the roster backtest. Run via fit/window_backtest.sh."""
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import dynasty_title as dt
import recal

boost = dt.boosted
DIR = Path("/tmp/nfl/ktc")
ROOT = Path(__file__).resolve().parent
LINE = ["v"+str(h) for h in range(1, 6)]


def project(train, test, end, seeds=1):
    """Keep partial cohorts only for horizons that had actually completed."""
    s = boost.stacked(train)
    s = s[s.t + s.h <= end]
    assert (s.t + s.h <= end).all() and (train.t < end).all()
    features = boost.GFEATS
    trees = []
    for seed in range(seeds):
        model = lgb.LGBMRegressor(verbose=-1, n_jobs=2, random_state=7+seed, **boost.SETTINGS)
        model.fit(s[features], s.yy, categorical_feature=["posc"] if "posc" in features else "auto")
        trees.append(boost.predict(model, test))
    out = dt.BOOST * np.mean(trees, axis=0)
    for pos, lv in dt.LV.items():
        mask = test.pos.eq(pos).to_numpy()
        if not mask.any():
            continue
        part = test[mask]
        pool = train[train.pos == pos]
        fits = [dt.marcel_fit(pool[pool.t+h <= end], h, lv) for h in range(1, 6)]
        out[mask] += (1 - dt.BOOST) * dt.marcel(fits, part, lv)
        if pos == "QB":
            flat = np.array([dt.flat(x) for _, x in part.iterrows()])
            out[mask] = dt.QB_MIX*out[mask] + (1-dt.QB_MIX)*flat[:, None]
    return out


def calibrate(train, test, raw, measured, end):
    # Refitting the correction on out-of-fold forecasts from completed past windows
    # keeps every test outcome out of the age, draft and upper-tail adjustments.
    folds = train.player_id.map(boost.folds(train.player_id))
    check = (train.t >= 2014) & (train.t+5 <= end) & (train.level_sel > train.pos.map(dt.LV)-4)
    check &= train.g + train.g_prev >= 4
    rows = []
    for k in sorted(folds[check].unique()):
        tx = train[check & (folds == k)].copy()
        fit = train[folds != k]
        assert not fit.player_id.isin(tx.player_id).any()
        pr = project(fit, tx, end)
        for h in range(1, 6):
            tx[f"p{h}"] = pr[:, h-1]
            tx[f"a{h}"] = [measured.get((p, y+h), 0.) for p, y in zip(tx.player_id, tx.t)]
        rows.append(tx)
    c = pd.concat(rows)
    assert (c.t+5 <= end).all()
    c["pred3"] = c.p1+c.p2+c.p3
    c["act3"] = c.a1+c.a2+c.a3
    chain = recal.fit_chain(c)
    # Keep any QB older than 45 in the last defined calibration band.
    test = test.assign(age=test.age.clip(upper=45))
    annual = raw * recal.row_factor(*recal.factors(c), test)[:, None]
    annual *= recal.season_age_matrix(chain, test.age, test.pos)
    top = chain["top"]
    total = annual.sum(axis=1)
    target = top["below"] * np.minimum(total, top["knee"]) + top["above"] * np.maximum(0, total-top["knee"])
    scale = np.divide(target, total, out=np.ones_like(total), where=total>0)
    result = np.maximum(0, annual*scale[:, None])
    if not np.isfinite(result).all():
        raise ValueError(f"Invalid calibration in {end}")
    return result


def main():
    assert dt.WEEK_NOW == 17
    measured = pd.read_csv(ROOT / "ktc" / f"replay_title_odds_{dt.LG}.csv").set_index(["pid", "season"]).d_title*100
    weekly = dt.d[dt.d.season <= 2025].copy()
    weekly[["season", "week", "player_id", "position", "pts_lg"]].to_csv(DIR/f"weeks_{dt.LG}.csv", index=False)
    results = []
    for end in range(2019, 2025):
        dt.d = weekly[weekly.season <= end].copy()
        # Avoid future position switches and the pooled level over all vintages.
        dt.info["pos"] = dt.d.groupby("player_id").position.last()
        dt.FULL = dt.seasons(dt.d)
        dt.FULL["pos"] = dt.FULL.player_id.map(dt.info.pos)
        dt.FULL["value"] = dt.K * np.maximum(0., dt.FULL.pts-dt.FULL.pos.map(dt.LV)*dt.FULL.g)
        base, _ = dt.build()
        f = boost.add_features(base[base.t.between(2013, end)], dt.d, dt.LV, dt.TE_BONUS, 17)
        train = f[f.t < end].copy()
        test = f[(f.t == end) & (f.g+f.g_prev >= 4)].copy()
        raw = project(train, test, end, seeds=10)
        annual = calibrate(train, test, raw, measured, end)
        cols = ["player_id", "pos", "age", "pick", "exp", "t", "level", "level_raw", "g", "g_prev"]
        part = test[cols].copy()
        part[LINE] = annual
        results.append(part)
        print("REFIT", dt.LG, end, len(part), "players", flush=True)
    pd.concat(results).to_csv(DIR/f"redux_{dt.LG}.csv", index=False)


if __name__ == "__main__":
    main()
