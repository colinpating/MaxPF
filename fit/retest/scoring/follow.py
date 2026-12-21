"""Restore the later ten policies rather than silently replacing the originals."""

from recover import D, O, save, pd, sys, os, np

sys.path.insert(0, str(D / "ten"))
import evaluate, report


def record(k, lg, v, m, *args, custom=None, **kw):
    for i, (f, a, _) in report.arms.items():
        if a == k:
            z = (
                custom
                if custom is not None
                else pd.concat(evaluate.edges(v, m), ignore_index=True)
            )
            row = (
                pd.read_csv(D / "ten" / f"{f}.csv").query("lg==@lg and id==@a").iloc[0]
            )
            save(z, "R" + i[1:], lg, row)


evaluate.run = record
import refinement, markets, survival

if sys.argv[1] == "qb":
    import direction

    direction.D = O
    list(direction.audit())
else:
    for lg in ["sf", "1qb"]:
        v = pd.read_pickle(evaluate.X / f"line-{lg}.pkl")
        for k in ["A03", "A60"]:
            record(k, lg, v.assign(new=v.old + v[k]), v.kind.ne("pick"))
        next(refinement.update(lg))
        gen = refinement.tests(lg)
        next(gen)
        next(gen)
        next(survival.tests(lg))
        v = pd.read_pickle(evaluate.X / f"crowd-{lg}.pkl")
        record("A24", lg, v, v.board.gt(0))
        next(markets.swaps(lg, True))
