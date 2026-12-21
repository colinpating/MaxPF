"""Render from aggregate results. Keep the entry tables in the private project."""

from rescore import O, P, D, pd, np, timing
from pathlib import Path


def fmt(r, name, d=2):
    v = r[name]
    return "—" if pd.isna(v) or r.flips == 0 else f"{v:+.{d}f}"


def bounds(r):
    if not r.flips:
        return "—"
    if pd.isna(r.lo):
        return "one block"
    return f"[{r.lo:+.2f}, {r.hi:+.2f}]"


def render(x, root):
    columns = "ID and mechanism|Format|Flips / unique|Live $ [95%]|Right|MDE|Sign p|Market $ [95%]|Right|MDE|Sign p|Half $|Earned $|Mature n and $ [95%]"
    header = "|" + columns + "|\n|" + "---|" * (columns.count("|") + 1)
    rows = [
        "# Changed calls by settlement",
        "",
        "Dollar changes per flipped offer in the original directed books. R marks the later follow-up. Right counts tied outcomes as half. Sign p tests positive versus negative **year totals**, two sided. MDE is approximate dollars per flip. One block cannot support a range. A dash means unavailable. Market uses the August 2026 DynastyProcess close. Half splits the closing mark between the two methods. Mature uses only earnings with at least four complete seasons available. All ranges resample entire origin years or classes. No 2026 playing results.",
        "",
        "See [data](scores.csv) for every win fraction, interval, detection limit, support count, deletion check and matched-book score. "
        + (
            "Player intervals in plo and phi resample within draft class and round group. Use class intervals for conclusions."
            if root in (P, O)
            else "See the [interpretation and methods](RESULTS.md). Prospects have their own private tables."
        ),
        "",
    ]
    book = [
        "# Dollar changes per eligible offer",
        "",
        "The denominator includes unchanged calls. Each year, anchor and alternative gets its original weight. Columns show point estimate and lower and upper whole-year bounds. Live and market include the $1 downside screen. Open means inconclusive. Thin means fewer than two blocks with changes. Other guards still apply. A mature season has to be observable, not necessarily played by that player. Weighted dollars per flip multiplied by weighted frequency recover the eligible-offer estimate.",
        "",
    ]
    for prefix, label in [("A", "Originals"), ("R", "Refinements")]:
        subset = x[x.code.str.startswith(prefix)]
        if not len(subset):
            continue
        rows += ["## " + label, "", header]
        book += [
            "## " + label,
            "",
            "|ID|League|Weighted frequency|Live per flip|Market per flip|Live|Market|Half|Earned|Mature|",
            "|" + "---|" * 10,
        ]
        for c in sorted(subset.code.unique()):
            for lg in ("sf", "1qb"):
                a = subset[(subset.code == c) & (subset.lg == lg)].set_index("mark")
                v, m, h, e, f = [
                    a.loc[k] for k in ["live", "market", "half", "earned", "mature"]
                ]

                def stats(r):
                    if not r.flips:
                        return ["—"] * 4
                    return [
                        fmt(r, "mean") + " " + bounds(r),
                        f"{r.win:.1%}",
                        f"{r.mde:.1f}" if np.isfinite(r.mde) else "—",
                        f"{r.p:.4f}" if np.isfinite(r.p) else "—",
                    ]

                values = [
                    c + " " + v.idea,
                    lg.upper(),
                    f'{v.flips:,} / {v["unique"]:,}',
                    *stats(v),
                    *stats(m),
                    fmt(h, "mean"),
                    fmt(e, "mean"),
                    f"{f.flips:,} " + fmt(f, "mean") + " " + bounds(f),
                ]
                rows.append("|" + "|".join(values) + "|")

                def cash(r, s=False):
                    return (
                        fmt(r, "book", 3)
                        + (
                            f" [{r.blo:+.2f}, {r.bhi:+.2f}]"
                            if np.isfinite(r.blo)
                            else ""
                        )
                        + (" " + r.screen if s else "")
                    )

                book.append(
                    "|"
                    + "|".join(
                        [
                            c,
                            lg.upper(),
                            f"{v.rate:.4%}",
                            fmt(v, "weighted"),
                            fmt(m, "weighted"),
                            cash(v, True),
                            cash(m, True),
                            cash(h),
                            cash(e),
                            cash(f),
                        ]
                    )
                    + "|"
                )
        rows.append("")
        book.append("")
    for file, lines in [("FLIPS.md", rows), ("BOOK.md", book)]:
        (root / file).write_text("\n".join(lines).rstrip() + "\n")
    x.to_csv(root / "scores.csv", float_format="%.8f", index=False)


if __name__ == "__main__":
    x = pd.read_csv(O / "all.csv")
    for root, mode in [(D / "scoring", False), (P, True), (O, False)]:
        part = x if root == O else x[x.code.map(timing).eq("entry") == mode]
        assert part.code.nunique() == (96 if root == O else 24 if mode else 72)
        render(part, root)
