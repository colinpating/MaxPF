"""Compare public Redux and board outputs with the frozen snapshots on master."""

import io
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def old(file):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", f"d799d47:{file}"])


def read(file):
    return pd.read_csv(io.BytesIO(old(file))), pd.read_csv(ROOT / file)


def discounted_slots(picks, page, lg):
    """Spot files contain annual prices. Confirm every displayed four-slot tier."""
    v = np.asarray(picks[lg]["spots_2027"]) @ (1.08 ** -np.arange(5))
    league = next(l for l in page["leagues"] if l["key"] == lg)
    checked = 0
    for row in league["ktc_picks"]:
        year, tier, rd = row["n"].split()
        if year != "2027":
            continue
        i = 12 * (int(rd[:-2]) - 1) + {"Early": 0, "Mid": 4, "Late": 8}[tier]
        assert round(float(v[i : i + 4].mean()), 1) == row["t5"]
        checked += 1
    assert checked == 12
    return v


def run():
    folder = "fit/ktc/current/"
    picks = [
        json.loads(old(folder + "pick_values.json")),
        json.loads((ROOT / folder / "pick_values.json").read_text()),
    ]
    pages = [
        json.loads(old(folder + "roster_titles.json")),
        json.loads((ROOT / folder / "roster_titles.json").read_text()),
    ]
    for lg, suffix in [("sf", "_tep"), ("1qb", "_1qb")]:
        print(lg)
        for name, page in zip(picks, pages, strict=True):
            print("picks", discounted_slots(name, page, lg)[[0, 5, 11, 17]])
        a, b = read(folder + "ktc_vs_dynasty_title" + suffix + ".csv")
        assert len(a) == len(b) == 367
        pd.testing.assert_series_equal(
            a.set_index("player_id").ktc.sort_index(),
            b.set_index("player_id").ktc.sort_index(),
        )
        for v in a, b:
            print(
                "mean absolute KTC gap",
                abs(v.gap).mean(),
                "rho",
                v.ktc.corr(v.title5, method="spearman"),
            )
        x = []
        for page in pages:
            l = next(l for l in page["leagues"] if l["key"] == lg)
            d = pd.DataFrame(l["players"])
            x.append(d[d.p != "PICK"].set_index(["p", "n"]).t5)
        a, b = x
        assert a.index.is_unique and a.index.symmetric_difference(b.index).empty
        t = pd.concat([a, b], axis=1, keys=["old", "new"])
        t["change"] = t.new - t.old
        for p, g in t.groupby(level="p"):
            print(
                p,
                len(g),
                g.old.mean(),
                g.new.mean(),
                g.nlargest(1, "change").index[0][1],
                g.nlargest(1, "change").values,
                g.nsmallest(1, "change").index[0][1],
                g.nsmallest(1, "change").values,
            )
        a, b = read(folder + "dynasty_title" + ("_1qb" if lg == "1qb" else "") + ".csv")
        pd.testing.assert_frame_equal(
            *[
                f.set_index("player_id").sort_index().filter(regex="^old_t")
                for f in (a, b)
            ]
        )
        a, b = read("data/prospect_model_2027.csv")
        pd.testing.assert_frame_equal(
            *[f.drop(columns=f.filter(regex="^title_").columns) for f in (a, b)]
        )
        c = "title_tep_sf" if lg == "sf" else "title_1qb"
        diff = (b[c] - a[c]).abs()
        print(
            "board",
            [
                (
                    a.player.iloc[i],
                    round(100 * a[c].iloc[i], 2),
                    round(100 * b[c].iloc[i], 2),
                )
                for i in diff.nlargest(3).index
            ],
        )


if __name__ == "__main__":
    run()
