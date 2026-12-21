"""Second NFL calibration. Keep primary fixed. Expanding information, annual losses only."""

from nfl import *


def path(d, k, x, active):
    # Two-level ridge magnitudes after projecting off live. No re-use of a future baseline
    # as a training label. Select the residual step on earlier one-year cross forecasts.
    v = d.old.values
    y = d.cash0.values * 37
    f = d.base0.values * 37
    years = d.t.values
    hit = np.asarray(active)
    pos = pd.get_dummies(d.pos, dtype=float).values
    out = v.copy()

    def fit(tr, te):
        old = np.column_stack([np.ones(len(v)), f / 50, pos, pos * f[:, None] / 50])
        a = ((x - x[tr].mean(0)) / x[tr].std(0).clip(0.05)).clip(-3, 3)
        u = np.c_[a, (a[:, :, None] * pos[:, None, :]).reshape(len(a), -1)]
        if k not in ("age", "cal", "horizon"):
            u = u - old @ np.linalg.lstsq(old[tr], u[tr], rcond=None)[0]
        if k == "trees":
            r = LGBMRegressor(
                n_jobs=1,
                random_state=191219,
                num_leaves=6,
                n_estimators=100,
                min_child_samples=40,
                learning_rate=0.04,
                verbosity=-1,
                reg_lambda=25,
            )
            b = np.c_[a, old]
            r.fit(b[tr], (y - f)[tr])
            q = r.booster_.predict(b[te], num_threads=1)
            z = np.column_stack([q * t for t in (0.025, 0.0625, 0.125, 0.25, 0.5)])
        else:
            b = u[tr]
            err = (y - f)[tr]
            z = np.column_stack(
                [
                    u[te]
                    @ np.linalg.solve(b.T @ b + ridge * np.eye(b.shape[1]), b.T @ err)
                    * s
                    for ridge in [50, 250, 1250]
                    for s in [0.025, 0.1, 0.3, 1]
                ]
            )
        bound = (f[te, None] + 5) * 0.2
        return z.clip(-bound, bound)

    losses = []
    for t in sorted(set(years[hit])):
        tr = hit & (years + 1 < t)
        te = hit & (years == t)
        if tr.sum() < 12:
            continue
        z = fit(tr, te)
        if losses and t >= 2016:
            arm = (
                np.argmin(np.mean([l for u, l in losses if u + 1 < t], axis=0))
                if losses[0][0] + 1 < t
                else 0
            )
            # Affect near seasons most. Preserve a zero annual forecast at the floor.
            out[te] += z[:, arm] * (v[te] / (f[te] + 5)).clip(0, 3)
        losses.append((t, ((f[te, None] + z - y[te, None]) ** 2).mean(0)))
    return out.clip(min=0)


def main():
    feat = features()
    rs = []
    ex = []
    for lg in T.LG:
        v = load(lg, feat)
        d = v[v.kind.ne("pick")].fillna(0).copy()
        for k, (mask, x, signed) in specs(d).items():
            if signed:
                continue
            v["new"] = v.old
            v.loc[d.index, "new"] = path(d, k, x, mask)
            a = paired(v.loc[d.index[mask & (d.t > 2015)]], v[v.t > 2015])
            rs.append(review(a, k, lg, "rolling"))
            ex.append(a.assign(lg=lg, id=k))
    save(rs, ex, D, "rolling")


if __name__ == "__main__":
    main()
