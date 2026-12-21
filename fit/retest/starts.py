from score import D, np, pd, review, paired, save
import sys

sys.path.insert(0, str(D.parent / "shortlist"))
import displaced as s

p = s.p


def select():
    groups = {
        "starts": ["start"],
        "playoff": ["joint", "start2", "marginal2"],
        "floor": ["weekly"],
        "cash": ["cash"],
    }
    grid = [
        (o, k)
        for o in p.grid()
        if o[1] == "all" and o[0] in sum(groups.values(), [])
        for k in [0, 10, 30, 75]
    ]
    opts, soft = zip(*grid)
    errors = []
    for lg in p.LG:
        v = p.panel(lg, 2019)
        d = p.data(lg, 2020)
        for t in [2018, 2019]:
            a, m = s.fit(lg, v, d, t, opts, soft, t)
            ix = a.season.le(2020).values
            y = (
                d.set_index(p.KEY)
                .cash.reindex(pd.MultiIndex.from_arrays([a.player_id, a.season]))
                .fillna(0)
                .values
            )
            q = np.choose(a.h - 1, [a["base" + str(j)] for j in range(5)]) * 37
            e = (q - y)[ix, None]
            errors.append(((e + m[ix]) ** 2).mean(0) / (e**2).mean())
    score = np.mean(errors, axis=0)
    return {
        k: grid[
            min(
                (i for i, o in enumerate(opts) if o[0] in labels), key=score.__getitem__
            )
        ]
        for k, labels in groups.items()
    }


def main():
    rules = select()
    print(rules, flush=True)
    cols = list(rules)
    records = []
    examples = []
    for lg in p.LG:
        v = p.panel(lg, 2024)
        d = p.data(lg, 2025)
        z = v[v.t.ge(2021)].copy()
        opts, soft = zip(*rules.values())
        for t, g in z.groupby("t"):
            a, m = s.fit(lg, v, d, t, opts, soft, 2021)
            change = (
                pd.DataFrame(m * p.W[a.h.values - 1, None], index=a.row)
                .groupby(level=0)
                .sum()
            )
            z.loc[g.index, cols] = (
                g.old.values[:, None] + change.reindex(g.index, fill_value=0).values
            )
        z["name"] = z.player_id.map(p.info().display_name)
        z["earned"] = z.paidcash * 37
        for k in cols:
            z["new"] = z[k]
            a = paired(z[z.kind.ne("pick")], z)
            records.append(review(a, k, lg, str(rules[k]), seed=210126, B=5000))
            examples.append(a.assign(id=k, lg=lg))
    save(records, examples, D, "starts")


if __name__ == "__main__":
    main()
