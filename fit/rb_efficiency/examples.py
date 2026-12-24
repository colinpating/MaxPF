"""Today's profiles, support-matched peers and forecasts frozen before looking forward."""

from ast import literal_eval
from fit.rb_efficiency.panel import pd, np, EXTRA, ID, K, ROLE, PAR, FEATS, VOLS
from fit.rb_efficiency.scoring import price, pairs, D
from fit.rb_efficiency.workload import GRID, PEN, LIMIT, setup, fit_fold

NAMES = ["Ashton Jeanty", "Jonah Coleman", "Woody Marks", "RJ Harvey", "Blake Corum"]


def examples(data, pred):
    # As of W14 in earlier years. Keep five distinct players, never rank on outcomes.
    past = data[(data.t <= 2024) & data.week.eq(14)]
    panel = data[(data.t == 2026) & data.name.isin(NAMES)]
    assert set(panel.name) == set(NAMES)
    cohort = data[(data.t == 2026)]
    rates = []
    similar = []
    numbers = []
    for name in NAMES:
        x = panel[panel.name == name].iloc[0]
        # W15 all NFL years 1-3. Same sample-size neighborhood by metric.
        for metric, n in zip(FEATS, VOLS):
            full = cohort[cohort[metric].notna() & cohort.name.ne(name)]
            volume = "targets" if n == "targets" else "carries"
            sample = full.loc[(full[volume] - x[volume]).abs().nsmallest(12).index]
            rates.append(
                [
                    name,
                    metric,
                    x[n],
                    x[metric],
                    sample[metric].median(),
                    sample[volume].min(),
                    sample[volume].max(),
                ]
            )
        g = past[past.exp.eq(x.exp) & past.player_id.ne(x.player_id)].copy()
        dst = ((g.age - x.age) / 2) ** 2 + (np.log(g.pick / x.pick) / 1.35) ** 2
        for key, scale in [
            ("carry", 0.13),
            ("target", 0.045),
            ("carries", 60),
            ("targets", 24),
            ("games", 4),
            ("mates", 0.65),
            ("qb", 0.16),
            ("ppg", 6),
            ("success", 0.12),
            ("ypc", 1.2),
            ("ypt", 3.5),
        ]:
            dst += ((g[key] - x[key]) / scale) ** 2
        nearest = g.assign(dist=np.sqrt(dst)).nsmallest(5, "dist")
        for j, b in nearest.iterrows():
            similar.append(
                [
                    name,
                    b["name"],
                    b.t,
                    b.pick,
                    b.carries,
                    b.targets,
                    b.ypc,
                    b.dist,
                    b.carry,
                    b.carry1,
                    b.target,
                    b.target1,
                    b.games1,
                ]
            )
        o = pred[(pred.t == 2026) & (pred.name == name) & (pred.h == 1)].iloc[0]
        numbers.append(
            [
                name,
                x.team,
                x.pick,
                x.games,
                x.carries,
                x.targets,
                x.other,
                x.room,
                x.qb,
                x["pass"],
                x.carry,
                x.target,
                *[o[k + str(i)] for k in ROLE for i in (0, 1)],
            ]
        )
    pd.DataFrame(
        similar,
        columns="match name year pick runs targets ypc distance carry nextCarry target nextTarget nextGames".split(),
    ).to_csv(D / "analogs.csv", index=False, float_format="%.5f")
    pd.DataFrame(
        rates, columns="player rate n observed peerMedian minVolume maxVolume".split()
    ).to_csv(D / "peers.csv", index=False, float_format="%.5f")
    player = pd.DataFrame(
        numbers,
        columns="name team pick games carries targets mateYPC mateRuns qbCarry passYPA carry target baseC newC baseT newT baseG newG".split(),
    )
    for lg in PAR:
        d = pd.read_csv(EXTRA / f"current-{lg}.csv").set_index("name")
        for k in ["old", "new"]:
            player[lg + k] = player.name.map(d[k])
    player.to_csv(D / "today.csv", index=False, float_format="%.5f")


def directed(a, pred):
    # Perturb the rate only. Keep usage, exposure, health, points, all teammates
    # and the previously selected rule fixed. Separate weak/strong room test.
    mods = dict(zip(FEATS, [0.5, 0.05, 0.05, 0.5, 0.5, 1.0]))
    out = []
    for h in (1, 2, 3):
        z = pred[(pred.t == 2026) & (pred.h == h)]
        spec = literal_eval(z.rule.iloc[0])
        j = PEN.index(z.pen.iloc[0])
        m = a.t.eq(2026)

        def project(q):
            base, cloud, prices = fit_fold(q, setup(q), h, 2026, 15)
            b = base[j]
            x, opts = cloud[GRID.index(spec)]
            extra = np.clip(b + x @ opts[j][0], 0, LIMIT) - b
            return extra @ prices, extra[:, 0]

        orig, car = project(a)
        np.testing.assert_allclose(orig, z[["sfDelta", "1qbDelta"]].values, atol=1e-10)
        for key, move in {**mods, "mates": -0.5}.items():
            v = a.copy()
            v.loc[m, key] += move
            new, c = project(v)
            d = new - orig
            if key in mods:
                assert d.min() >= -1e-10
            if key == "mates" and spec[1] > 0:
                assert (c - car).mean() > 0
            out.append(
                [
                    h,
                    key,
                    move,
                    (c - car).mean(),
                    d.min(),
                    d.mean(),
                    d.max(),
                    np.sum(d[:, 0] > 1e-9),
                ]
            )
        # Merely advancing the clock without ingesting a game must be inert.
        frozen = a.copy()
        frozen.loc[m, "week"] = 14
        np.testing.assert_allclose(setup(frozen)[0], setup(a)[0])
        for k in (1, 2):
            for u, v in zip(setup(a)[k], setup(frozen)[k]):
                np.testing.assert_allclose(u[m], v[m])
    pd.DataFrame(
        out,
        columns="h measure shock avgCarry minimumPAR meanPAR maximumPAR nPositiveSF".split(),
    ).to_csv(D / "direction.csv", index=False, float_format="%.7f")


def concentration(pred, folder=D, scratch=EXTRA):
    # Recompute the whole book after excluding a player as *either* side.
    # Reweight the remaining peers after each deletion without creating offers.
    rows = []
    cuts = []
    for lg in PAR:
        a = price(lg, pred, scratch)
        calls = pairs(a)
        for settle in ["blend", "market"]:
            df = calls.pivot_table(
                index=["t", "p"], columns="q", values=settle, aggfunc="sum"
            )
            names = (
                pd.read_parquet(EXTRA / "panel.parquet")
                .drop_duplicates(ID)
                .set_index(ID)
                .name
            )
            yrs = []
            for t, g in df.groupby(level="t"):
                val = g.fillna(0).values
                n = g.notna().values
                rem = (
                    g.index.get_level_values("p").to_numpy()[:, None]
                    != g.columns.to_numpy()
                )
                remaining = n.sum(1)[:, None] - n
                total = val.sum(1)[:, None] - val
                ok = rem & (remaining > 0)
                yrs.append((total / remaining.clip(1) * ok).sum(0) / ok.sum(0))
            deleted = pd.Series(np.mean(yrs, 0), index=df.columns)
            base = df.mean(axis=1).groupby(level=0).mean()
            rows.append(
                [
                    lg,
                    settle,
                    base.mean(),
                    deleted.min(),
                    names.get(deleted.idxmin(), deleted.idxmin()),
                    deleted.max(),
                    names.get(deleted.idxmax(), deleted.idxmax()),
                    deleted["00-0032764"],
                    (base.sum() - base.max()) / (len(base) - 1),
                ]
            )
            # How often does an apparent win come from cheap reserves?
            v = calls.merge(
                a[a.anchor][K + ["old"]].rename(columns={ID: "p"}), on=["p", "t"]
            )
            for group, g in v.groupby(
                pd.cut(v.old, [-1, 37, 100, 300, np.inf]), observed=True
            ):
                f = g[g.flip]
                avg = g.groupby(["t", "p"])[settle].mean().groupby("t").mean()
                cuts.append(
                    [lg, settle, group, len(g), len(f), f[settle].mean(), avg.mean()]
                )
    pd.DataFrame(
        rows,
        columns="lg settle base dropMin missingMin dropMax missingMax noHenry worstLeaveYear".split(),
    ).to_csv(folder / "influence.csv", index=False, float_format="%.5f")
    pd.DataFrame(
        cuts, columns="lg settle price pairs flips perflip book".split()
    ).to_csv(folder / "tiers.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    data = pd.read_parquet(EXTRA / "panel.parquet")
    pred = pd.read_parquet(EXTRA / "pred.parquet")
    concentration(pred)
    examples(data, pred)
    directed(data, pred)
