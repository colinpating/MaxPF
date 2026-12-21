"""Sensitivity. Let the unreserved quarter of the age signal through only if workload lasts."""

from football import X, T, np, pd, run, write, arr


def tests(lg):
    v = pd.read_pickle(X / f"football-{lg}.pkl")
    annual = arr(v, "base") * 37
    # One normal weekly prize of prior mass protects near-zero quotes. The
    # continuation rate compares like-for-like annual quotes before discount.
    support = np.clip(annual[:, 4] / (annual[:, 0] + 40), 0, 1)
    flag = v.kind.ne("pick")
    v["new"] = v.old + support * v.A42
    for label, m in [
        ("supported", flag),
        ("complete", flag & v.t.le(2019)),
        ("late", flag & v.t.ge(2020)),
    ]:
        yield run(label, lg, v, m, check=False)


if __name__ == "__main__":
    write([r for lg in T.LG for r in tests(lg)], "durable")
