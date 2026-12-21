"""Translate the frozen rules to a common preseason liquidation date."""

from recover import D, O, pd, np, os, sys, ast, re
import inspect

sys.path.insert(0, str(D / "ten"))
import nfl, markets, refinement, football
import displaced
import lineup

sys.path.insert(0, str(D.parents[1]))
from fit.young_qb import roles, medical
from nfl import T


def locked(name):
    return pd.read_csv(D / f"{name}.csv").query("lg==@lg").set_index("id").rule


def nfl_rules(lg, b):
    # Add a missing row at the terminal date, with a completed 2025 feature cut.
    base = nfl.load(lg, feat)
    rows = pd.concat(
        [base[base.t <= 2014], b.merge(feat[0], on=["t", "player_id"], how="left")],
        ignore_index=True,
    )
    d = rows[rows.kind.ne("pick")].fillna(0)
    rules = locked("nfl")
    names = {
        k: i
        for i, k, f in re.findall(
            r"### (A\d+).*?\n\[(\w+)\]\((\w+)\.csv",
            (D / "RESULTS.md").read_text(),
            re.S,
        )
        if f == "nfl"
    }
    src = inspect.getsource(nfl.fit)
    src = src[: src.index("    losses = []")] + """    sel=int(rules[k])
""" + src[src.index("    j = mask & (years > 2015)") :]
    ns = dict(vars(nfl), rules=rules)
    exec(src, ns)
    for key, (mask, x, sgn) in nfl.specs(d).items():
        delta = ns["fit"](d, x, mask, sgn, key)[0] - d.old.to_numpy()
        yield names[key], delta[d.t == 2025]


def starts(lg, b):
    p = displaced.p
    v = p.panel(lg, 2024)
    c = p.prices(b, lg, 2025)
    data = p.data(lg, 2025)
    v = pd.concat([v[v.t < 2021], c], ignore_index=True)
    opts = [(("marginal", "all", 500, 0.125), 10)] + [
        ast.literal_eval(x) for x in locked("starts")
    ]
    opt, s = zip(*opts)
    a, m = displaced.fit(lg, v, data, 2025, opt, s, 2021)
    ann = p.annual(v, lg, data)
    te, changes = lineup.predict(lg, 2025, 2021, ann, data)
    assert te.row.equals(a.row)
    for name, rule in [
        ("R03", (2500, "all", 2000, 0.25, 15)),
        ("R60", (250, "all", 50, 0.0625, 50)),
    ]:
        k = "A" + name[1:]
        m = np.column_stack([m, changes[k][:, lineup.arms.index(rule)]])
    ch = pd.DataFrame(m * p.W[a.h.values - 1, None], index=a.row).groupby(level=0).sum()
    assert len(ch) == len(c)
    return dict(zip(["A03", "A58", "A59", "A60", "A61", "R03", "R60"], ch.values.T))


def market(lg, b):
    # Frozen closing universe. No post-close prices or outcomes.
    end = pd.read_pickle(O / f"mark-{lg}.pkl").set_index("pid")
    prev = b.player_id.map(end.prev)
    prev = prev * b.old[prev.notna()].sum() / prev.sum()
    m = b.market
    # The crowd comparison rebudgets both overlapping books on the same players.
    common = m > 0
    crowd = m * b.old[common].sum() / m.sum()
    gap = crowd - b.old
    # At the preseason date acute injuries, missing-workload credits and current
    # lineup vacancies have lapsed. Draft and price information is still available.
    rb = b.pos.eq("RB")
    yield "A24", 0.1 * gap.where(m > 0, 0)
    cap = 0.10 * b.old.clip(lower=250)
    yield "R24", (0.1 * gap.where(m > 0, 0)).clip(-cap, cap)
    yield "A69", 0.1 * crowd * np.log(100 / b.pick.clip(1, 300)).clip(-1, 1) * (
        rb & b.exp.between(0, 1)
    )
    yield "A84", 0.1 * (prev - crowd).clip(-crowd, crowd).fillna(0)
    yield "A86", -0.1 * gap.where((m > 0) & (gap < 0) & b.exp.eq(1), 0)
    age = b.player_id.map(end.age)
    wr = b.pos.eq("WR")
    # Include the 2026 entrants in the common market rank via the whole closing board.
    ix = b.player_id.map(end["rank"])
    yr = b.exp + 1
    rounds = b.player_id.map(info.draft_round).fillna(8)
    for number, sign, mask in [
        (70, 1, b.player_id.map(end.older)),
        (72, 1, b.player_id.map(end.lag)),
        (73, -1, wr & age.between(21, 23) & (rounds <= 2)),
        (74, 1, rb & age.between(23, 27)),
        (75, 1, b.pos.eq("TE") & yr.isin([1, 2])),
        (76, 1, b.pos.eq("QB") & age.ge(30)),
        (77, 1, wr & age.le(24) & rounds.ge(4) & ix.between(85, 180)),
        (78, 1, b.pos.eq("QB")),
        (79, 1, rb),
        (80, -1, wr),
        (81, 1, b.pos.eq("TE")),
        (82, -1, wr & (b.player_id.map(end.prank) > 12)),
        (83, 1, rb),
    ]:
        yield "A" + str(number), 0.1 * sign * m.where(mask & ix.le(180), 0)
    stats = pd.read_parquet(
        T.RAW / "stats_player_week_2025.parquet",
        filters=[("season_type", "=", "REG"), ("week", "<=", 17)],
    )
    stats["work"] = stats.carries + stats.targets
    stats["total"] = stats.groupby(["team", "week"]).work.transform("sum")
    usage = stats.groupby("player_id").agg(
        g=("week", "size"),
        work=("work", "sum"),
        targets=("targets", "sum"),
        total=("total", "sum"),
    )
    usage["share"] = usage.work / usage.total.clip(lower=1)
    coef, _ = markets.fit_role(lg, 2026)
    yield "R83", np.minimum(
        0.20 * b.old, markets.workload(usage.reindex(b.player_id).fillna(0)) @ coef
    ) * (rb & ix.le(180))


def main(lg, jobs):
    b = pd.read_pickle(O / f"close-{lg}.pkl").assign(kind="player")
    b = T.features(b, 17)
    mark = pd.read_pickle(O / f"mark-{lg}.pkl").set_index("pid")
    b["old"] = b.player_id.map(mark.inc).fillna(0)
    b["market"] = b.player_id.map(mark.market).fillna(0)
    assert max(abs(b.old - football.money(football.arr(b, "base")))) < 0.02
    weekly = pd.read_parquet(
        T.RAW / "stats_player_week_2025.parquet",
        filters=[("season_type", "=", "REG"), ("week", "<=", 17)],
    )
    weekly["opp"] = weekly.carries.fillna(0) + weekly.targets.fillna(0)
    weekly["room"] = weekly.groupby(["team", "week"]).opp.transform("sum")
    usage = weekly.groupby("player_id")[["opp", "room"]].sum()
    b["opp"] = b.player_id.map(usage.opp).fillna(0)
    b["share"] = b.player_id.map(usage.opp / usage.room.clip(lower=1)).fillna(0)
    results = dict(nfl_rules(lg, b))
    results.update(starts(lg, b))
    results.update(market(lg, b))
    results["A05"] = b.shared
    results["R42"] = b["tail"] * (b.base4 * 37 / (b.base0 * 37 + 40)).clip(0, 1)
    funcs = vars(refinement).copy()
    exec(
        inspect.getsource(refinement.rb_changes)
        .replace('"<=", 14', '"<=", 17')
        .replace("14 / 18", "17 / 18"),
        funcs,
    )
    funcs["rb_changes"](b)
    results["R14"] = b.fadeRB
    q = b.join(jobs, on="player_id").assign(
        medical=b.player_id.isin(medical.unavailable(T.RAW, 2025, 17)[0])
    )
    s = (
        q.pos.eq("QB")
        & q.ns.ge(3)
        & q.starter.eq(1)
        & ~q.medical.fillna(False)
        & q.recent_n.ge(2)
    )
    level = 15.305364 if lg == "sf" else 17.644286
    results["R13"] = (
        q.cameo.clip(lower=0)
        * ((q.opener2 - 0.35) / 0.4).clip(0, 1).fillna(0)
        * ((q.rate - level) / 3).clip(0, 1)
        * s
    )
    q = q[q.pos.eq("QB") & q.pick.le(64) & q.exp.le(2)].copy()
    # Apply protection to the *actual* terminal role. No intermediate weeks
    # generated at this cut. Do not construct a hypothetical set of 2026 starts.
    a = pd.read_parquet(
        T.RAW / "stats_player_week_2025.parquet",
        filters=[
            ("season_type", "=", "REG"),
            ("week", "<=", 17),
            ("position", "=", "QB"),
        ],
    )
    team = (
        a.sort_values("week")
        .drop_duplicates("player_id", keep="last")
        .set_index("player_id")
        .team
    )
    blocked = q.player_id.map(team).isin(
        team.reindex(b[b.exp.gt(0) & b.ns.ge(6)].player_id).dropna()
    )
    elig = (q.exp.eq(0) & (blocked | q.medical | q.starter.eq(1))) | (
        q.exp.eq(1) & q.medical & q.starter.eq(1)
    )
    elig &= ~(q.ns.gt(0) & q.starter.eq(0) & ~q.medical)
    off = (
        a.fantasy_points_ppr
        - 0.5 * a.receptions
        - (a.attempts + a.sacks_suffered) * 12 / 35
    )
    strength = (
        1 + q.player_id.map(off.groupby(a.player_id).sum()).fillna(0) / 12
    ).clip(0, 1)
    prior = football.arr(q, "p")
    base = football.arr(q, "base")
    new = football.protect(
        base,
        prior,
        q.ns.values,
        (elig * (q.opener2 + 0.25) / 1.25).values,
        q.pick.values,
        0.5,
    )
    results["R08"] = (football.money(new - base) * strength).reindex(
        b.index, fill_value=0
    )
    x = pd.DataFrame(results)
    assert x.notna().all().all()
    x = x.clip(lower=-b.old, axis=0).where(b.old.gt(0), 0, axis=0)
    x.index = b.player_id
    x.to_pickle(O / f"deltas-{lg}.pkl")
    print(lg, (x != 0).sum().to_dict(), flush=True)


if __name__ == "__main__":
    from pathlib import Path

    info = (
        pd.read_parquet(T.RAW / "players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    src = (
        inspect.getsource(nfl.features)
        .replace("range(2008, 2025)", "range(2008, 2026)")
        .replace('"<=", 14', '"<=", (17 if t==2025 else 14)')
    )
    ns = dict(vars(nfl))
    exec(src, ns)
    feat = ns["features"]()
    f, l = roles.features(2025, week=17, live=True)
    jobs = roles.predict(f, l, 2025, penalties=[2])

    jobs = jobs[jobs.h.eq(1)].set_index("player_id")[["starter", "recent_n", "opener2"]]
    for lg in T.LG:
        main(lg, jobs)
