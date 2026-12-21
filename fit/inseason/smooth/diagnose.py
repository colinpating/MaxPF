"""After scoring, check which calls drive the TE loss. Never used in selection."""

import pandas as pd

from fit.inseason.smooth.decisions import score, snapshots
from fit.inseason.smooth.forecast import OUT, om


def explain(lg):
    pieces = []
    for t, w, slots, panel in snapshots(lg):
        if slots:
            continue
        z = score(panel, "full", "all")
        z["fixed"] = score(panel, "full", "fixed").margin
        z["old"] = panel.old
        z["move"] = panel.full - panel.live
        z["base"] = t
        z["week"] = w
        pieces.append(z)
    d = pd.concat(pieces, ignore_index=True)
    names = (
        pd.read_parquet(om.RAW + "/players.parquet")
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
        .display_name
    )
    for pos, sel in [("TE", d.pos == "TE"), ("all", d.pos.notna())]:
        q = d[sel].copy()
        q["band"] = pd.cut(
            q.old, [-1, 37, 100, float("inf")], labels=["0-37", "37-100", "100+"]
        )
        q["w"] = 1 / (
            q.groupby(["base", "week"]).old.transform("size")
            * q.groupby("base").week.transform("nunique")
            * q.base.nunique()
        )
        for k, g in q.groupby("band", observed=True):
            a = g.w / g.w.sum()
            yield {
                "lg": lg,
                "position": pos,
                "band": k,
                "share": g.w.sum(),
                "gain": a @ g.margin,
                "fixed": a @ g.fixed,
                "change": a @ g.move,
                "contribution": g.w @ g.margin,
            }
        if pos == "TE":
            values = (
                q.assign(effect=q.w * q.margin)
                .groupby("player_id")
                .effect.sum()
                .nsmallest(5)
            )
            print(lg, [(names.get(p, "?"), round(v, 3)) for p, v in values.items()])


if __name__ == "__main__":
    pd.DataFrame([r for lg in om.RULE for r in explain(lg)]).to_csv(
        OUT / "tiers.csv", index=False, float_format="%.5f"
    )
