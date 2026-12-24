"""Freeze the expanding 2026 fold without carrying training examples into production."""

import json
from fit.ev.optimize import (
    matrix,
    FEATURES,
    KNOTS,
    SCALE,
    ROLE,
    PAR,
    controls,
    nnls,
)
from fit.ev.situation import TMP, OUT, basis, plays, np, pd, EXTRA
from fit.rb_efficiency.routes import design


def linear(x, y, pen):
    mean = x.mean(0)
    scale = x.std(0).clip(0.01)
    q = (x - mean) / scale
    slope = (
        np.linalg.solve(q.T @ q + pen * np.eye(x.shape[1]), q.T @ (y - y.mean(0)))
        / scale[:, None]
    )
    return np.vstack((y.mean(0) - mean @ slope, slope))


def export(a, cy, mode="before_contact"):
    a = a[a.t < 2026].copy()
    x = controls(a)
    u = x[:, :-4]
    n, tot, team = matrix(a, mode)
    rules = []
    for r in cy.itertuples():
        tr = ((a.t + r.h < 2026) & a.week.eq(14)).values
        y = a[[k + str(r.h) for k in ROLE]].values[tr]
        money = a[[k + str(r.h) for k in PAR]].values[tr]
        reg = (y - y.mean(0)) / SCALE
        prices = (
            np.column_stack([nnls(reg, c - c.mean())[0] for c in money.T])
            / SCALE[:, None]
        )
        base = linear(x[tr], y, r.pen)
        e = (y - np.c_[np.ones(len(y)), x[tr]] @ base) / SCALE
        mu = u[tr].mean(0)
        sd = u[tr].std(0).clip(0.01)
        q = np.c_[np.ones(len(y)), (u[tr] - mu) / sd]
        assert r.strength == 0
        parts = []
        # Store only knots with nonzero weight.
        for i, k in enumerate(KNOTS):
            frac = np.interp(np.log(r.k), np.log(KNOTS), np.eye(len(KNOTS))[i])
            if not frac:
                continue
            betas = np.zeros((q.shape[1], len(FEATURES)))
            z = np.zeros((len(y), len(FEATURES)))
            for j in range(len(FEATURES)):
                vol = n[tr, j] / (n[tr, j] + k)
                if not vol.sum():
                    continue
                rates = tot[tr, j] / n[tr, j].clip(1e-8)
                qt = q.T * vol
                beta = np.linalg.solve(
                    qt @ q + np.diag([0.0] + [125.0] * (q.shape[1] - 1)), qt @ rates
                )
                z[:, j] = vol * (rates - q @ beta)
                betas[1:, j] = beta[1:] / sd
                betas[0, j] = beta[0] - mu @ betas[1:, j]
            root = np.linalg.cholesky(z.T @ z + 55 * np.eye(z.shape[1])).T
            co = np.column_stack(
                [nnls(root, b)[0] for b in np.linalg.solve(root.T, z.T @ e).T]
            )
            parts.append(
                [
                    k,
                    betas,
                    co * SCALE * np.array(5 * [r.rush] + 3 * [r.rec])[:, None] * frac,
                ]
            )
        rules.append(dict(base=base, parts=parts, prices=prices))
    return rules


def main():
    a = pd.read_parquet(TMP / "input.parquet")
    f = pd.read_parquet(TMP / "selected.parquet").query("t==2026")
    assert f["mode"].eq("before_contact").all()
    model = export(a, f.drop_duplicates("h").sort_values("h"))
    # The role coefficient is the one estimated through 2025.
    lag = a.query("t==2025 and week==14")
    n, y, _ = matrix(lag, "before_contact")
    prior = {pid: [i, j] for pid, i, j in zip(lag.player_id, n, y)}
    q = pd.read_parquet(EXTRA / "routes/snaps.parquet")
    q = q[q.valid & (q.t < 2026) & (q.week <= 14)]
    b, x = design(q)
    lhs = x.T * q.offense_snaps.values
    route = np.linalg.solve(
        lhs @ x + 200 * np.eye(x.shape[1]), lhs @ (q.actual / q.offense_snaps - b)
    )
    xx = xy = 0
    for t in range(2006, 2026):
        p = plays(t, 17 if t == 2025 else 14)
        x = basis(p)
        xx = xx + x.T @ x
        xy = xy + x.T @ p.yards_gained.values
    play = np.linalg.solve(xx + 50 * np.eye(x.shape[1]), xy)
    doc = dict(
        season=2026,
        through=2025,
        prior=prior,
        model=model,
        route=route,
        play=play,
        role=a[a.t == 2026].role_beta.dropna().iat[0],
    )
    (OUT / "frozen.json").write_text(
        json.dumps(
            doc,
            default=lambda x: x.tolist(),
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
