"""Score the fixed diagnostic. Do not select an alternative here."""

import json

import numpy as np
import pandas as pd
from book import arr, book4, combine, summary
from reasons import HOME, LEAGUES, REASONS, attach, panel, prediction

LOCK = json.loads((HOME / "frozen.json").read_text())
SETTINGS = LOCK["rule"]


def portfolio(lg):
    allrows, peers = panel("later", lg)
    # The 2015 sophomores are peers in 2016 but never confirmation anchors.
    extra = peers[(peers.kind == "young") & (peers.entry == 2015) & (peers.year == 2)]
    allrows = pd.concat(
        [
            allrows,
            attach(
                extra[allrows.columns.difference([*REASONS, "active_blocked"])]
            ).reindex(columns=allrows.columns),
        ],
        ignore_index=True,
    )
    allrows = allrows.astype({"linked": bool, "year": int, "entry": int, "tier": int})
    assert not allrows.duplicated(["player_id", "t"]).any()
    assert np.isfinite(allrows.factor).all()
    return allrows, peers


def score(lg):
    allrows, peers = portfolio(lg)
    for test in ["primary", "five", "recent", "redraw"]:
        mask = {
            "primary": allrows.entry <= 2023,
            "redraw": allrows.entry <= 2023,
            "five": allrows.t <= 2020,
            "recent": allrows.t >= 2022,
        }[test]
        ix = allrows.t.isin(allrows.t[mask])
        d = allrows[ix].reset_index(drop=True)
        anchor = mask[ix].to_numpy() & d.entry.ge(2016).to_numpy()
        name = {"recent": "one", "redraw": "primary"}.get(test, test)
        n = {"primary": np.minimum(3 - d.year, 2025 - d.t), "five": 5, "one": 1}[name]
        assert (d.t + n <= 2025).all()
        pred = prediction(d, SETTINGS)
        live = arr(d, "base")
        none = ~d.linked | d.blocked.eq(0)
        np.testing.assert_array_equal(pred[none], live[none])
        assert np.isfinite(pred).all() and (pred >= 0).all()
        # Identical quotes must make no flips, even on exact zeros.
        opts = {"protected": pred}
        if test == "primary":
            opts["identity"] = live
            for key, settings in LOCK["diagnostics"].items():
                opts[key] = prediction(d, settings)
            for variant in ["strict", "active"]:
                filtered = attach(
                    d.drop(columns=[*REASONS, "active_blocked"]), variant=variant
                )
                opts[variant] = prediction(filtered, SETTINGS)
        p = book4(
            d,
            peers,
            np.stack(list(opts.values())),
            n,
            truth="other" if test == "redraw" else "cash",
            validate=test == "primary",
        )
        vals = combine(p)
        widths = np.array(LOCK["widths"][lg][name])
        h = "2/1" if name == "primary" else n

        def show(
            label,
            ok,
            vals=vals,
            full=False,
            all_rules=False,
            widths=widths,
            d=d,
            h=h,
            opts=opts,
            lg=lg,
        ):
            keep = np.asarray(ok)
            rules = list(opts) if all_rules else ["protected"]
            selected = [x[keep, : len(rules)] if x.ndim == 2 else x[keep] for x in vals]
            for r in summary(
                d[keep].reset_index(drop=True),
                lg,
                label if full else "year_" + label,
                "p",
                h,
                *selected,
                widths if not all_rules else np.repeat(widths[:1], len(rules) + 1),
                rules=rules,
            ):
                r["sample"] = label
                if all_rules and (
                    r["rule"] in ["protected", "identity"]
                    or r["metric"] not in ["decision", "rmse", "bias"]
                ):
                    continue
                yield r

        if test == "primary":
            assert not vals[2][:, 1].any()
            yield from show("diagnostics", anchor, full=True, all_rules=True)
        yield from show(test, anchor, full=True)
        print(
            lg,
            test,
            int(vals[1][anchor].sum()),
            int(vals[2][anchor, 0].sum()),
            flush=True,
        )
        if test == "redraw":
            continue
        if test == "recent":
            yield from show("forward", anchor & (d.entry >= 2023), full=True)
            for y in (2023, 2024, 2025):
                yield from show(f"return_{y}", anchor & (d.t == y - 1))
            continue
        for pos in d.pos.unique():
            yield from show(test + "_" + pos, anchor & d.pos.eq(pos), full=True)
        for year in sorted(d.entry[anchor].unique()):
            yield from show(f"{test}_{year}", anchor & d.entry.eq(year))
        for tier in [1, 2, 4]:
            yield from show(f"{test}_tier{tier}", anchor & d.tier.eq(tier), full=True)
        for kind in ["vet", "young", "pick"]:
            only = combine(p, [kind])
            yield from show(test + "_" + kind, anchor, only)
            if kind == "vet" and test == "primary":
                yield from show("vet_yr1", anchor & d.year.eq(1), only)
        yield from show(
            test + "_blocked", anchor & d.blocked.gt(0) & d.linked, full=True
        )
        for year in (1, 2):
            yield from show(f"{test}_y{year}", anchor & d.year.eq(year))


if __name__ == "__main__":
    rows = []
    for lg in LEAGUES:
        rows.extend(score(lg))
        pd.DataFrame(rows).to_csv(HOME / "checks.csv", index=False, float_format="%.8f")
