"""Original candidates as positive controls. No adjustment of doses on scoring years."""

from football import D, X, T, np, pd, run, write
import medical


def cases(lg):
    v = pd.read_pickle(X / f"football-{lg}.pkl")
    player = v.kind.ne("pick")
    rb = player & v.pos.eq("RB")
    med = rb & T.mask(v, "return")
    capital = rb & v.exp.le(2)
    qb = player & v.pos.eq("QB")
    young = qb & v.exp.le(2) & v.pick.le(64)
    relief = qb & v.ns.ge(3)
    v["credit"] = 0.0
    v.loc[med, "credit"] = medical.doses(
        v[med], v.old[med].values, [("role", 1, 8, 0.03125)]
    )[0]
    v["capital"] = np.maximum(
        -v.old, (v.old + 37) * np.log(105 / v.pick.clip(1, 300)) / 128
    ).where(capital, 0)

    def score(k, m, delta):
        return run(k, lg, v.assign(new=(v.old + delta).clip(lower=0)), m, check=False)

    for k, m, ref, code in [
        ("credit", med, "previous", "med"),
        ("capital", capital, "nfl", "pedigree"),
    ]:
        row = score(k, m, v[k])
        benchmark = (
            pd.read_csv(D.parent / f"{ref}.csv").query("id==@code and lg==@lg").iloc[0]
        )
        for stat in ["gain", "flips", "rmse1", "lo", "n", "pairs"]:
            assert abs(row[0][stat] - benchmark[stat]) < 0.00001, (
                stat,
                row[0][stat],
                benchmark[stat],
            )
        yield row
    yield score("rbPair", med | capital, v.credit + v.capital)
    yield score("qbPair", young | relief, v.A08 + v.A13)
    for label, years in [("mature", v.t.le(2019)), ("recent", v.t.ge(2020))]:
        # Every quote on this book still receives the same challenger values.
        yield score(label, player & years, v.A42)
    keys = ["t", "player_id"]
    line = pd.read_pickle(X / f"line-{lg}.pkl")
    w = v.merge(
        line[keys + ["old", "truth", "A03", "A60"]],
        on=keys,
        validate="1:1",
        suffixes=("", "_replay"),
    )
    for c in ["truth", "old"]:
        np.testing.assert_allclose(w[c], w[c + "_replay"])
    assert len(w) == len(line) == v.t.ge(2021).sum()
    main = w.A03 + w.credit + w.capital
    for name, delta in [
        ("stack", main),
        ("both", main + w.A42),
        ("body", w.credit + w.capital),
        ("stack60", main + w.A60),
    ]:
        yield run(
            name,
            lg,
            w.assign(new=(w.old + delta).clip(lower=0)),
            w.kind.ne("pick"),
            check=False,
        )


if __name__ == "__main__":
    write([r for lg in T.LG for r in cases(lg)], "interaction")
