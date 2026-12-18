"""Compare league roster prices on their natural scales, without fitting to the market."""

import io
import json
import subprocess
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from thresholds import FIT, K

# isort: split
from compare_ktc import canon, load_ktc
from prospect_years import future
from roster_titles import norm

VERSIONS = ("live", "dec", "raw")


def previous(ref, file):
    return subprocess.check_output(
        ["git", "-C", str(FIT.parent), "show", f"{ref}:fit/ktc/current/{file}"]
    )


def cohort(out, lg):
    pages = {}
    for name, ref in [("live", "d799d47"), ("dec", "a4c4005")]:
        page = json.loads(previous(ref, "roster_titles.json"))
        assert page["week"] == 14
        l = next(x for x in page["leagues"] if x["key"] == lg)
        a = pd.DataFrame(l["players"])
        pages[name] = a[a.p != "PICK"].set_index(["p", "n"]).sort_index()
        b = pd.read_csv(io.BytesIO(previous(ref, "prospect_recent.csv")))
        p = pd.read_csv(out / f"recent_{name}.csv")
        ix = ["player", "pos", "draft_class"]
        pd.testing.assert_frame_equal(
            b.set_index(ix).sort_index(),
            p[b.columns].set_index(ix).sort_index(),
            atol=1e-8,
        )
    current = json.loads((K / "current/roster_titles.json").read_text())
    raw = pd.DataFrame(next(x for x in current["leagues"] if x["key"] == lg)["players"])
    pages["raw"] = raw[raw.p != "PICK"].set_index(["p", "n"]).sort_index()
    a = pages["live"]
    for other in ("dec", "raw"):
        pd.testing.assert_frame_equal(
            a[["o", "k", "src", "g"]], pages[other][["o", "k", "src", "g"]]
        )
        assert a.t5.notna().equals(pages[other].t5.notna())
    assert a.index.is_unique
    market = load_ktc(lg, int(lg == "sf"))
    market = (
        market[market.pos != "PICK"]
        .drop_duplicates(["key", "pos"], keep=False)
        .set_index(["key", "pos"])
        .ktc
    )
    latest = json.loads(
        subprocess.check_output(
            [
                "git",
                "-C",
                str(FIT.parent.parent / "vibe-projects-hub"),
                "show",
                "7a1c7c5:maxpf/data/latest.json",
            ]
        )
    )
    L = next(
        x for x in latest["leagues"] if ("superflex" in x["slots"]) == (lg == "sf")
    )
    ids = {(r["pos"], r["name"]): r.get("gsis") for r in L["rosters"]}
    vet = (
        pd.read_parquet(out / f"vet_{lg}.parquet")
        .query("t==2026")
        .set_index("player_id")
    )
    suffix = "_1qb" if lg == "1qb" else ""
    v = pd.read_csv(io.BytesIO(previous("d799d47", f"dynasty_title{suffix}.csv")))
    v["key"] = v.name.map(norm)
    alt = (
        v.drop_duplicates(["key", "pos"], keep=False)
        .set_index(["key", "pos"])
        .player_id
    )
    prices = {}
    shares = {}
    for name in VERSIONS:
        p = pd.read_csv(out / f"recent_{name}.csv")
        prices[name] = p.assign(key=p.player.map(norm)).set_index(["key", "pos"])
        assert prices[name].index.is_unique
        fp = K / f"rookie_shares_{lg}.json"
        content = (
            fp.read_bytes()
            if name == "raw"
            else subprocess.check_output(
                ["git", "-C", str(FIT.parent), "show", f"a4c4005:fit/ktc/{fp.name}"]
            )
        )
        shares[name] = json.loads(content)["shares"]
    data = []
    for (pos, who), r in a.dropna(subset=["k", "t5"]).iterrows():
        assert r.k == market.at[(canon(who), pos)]
        row = {"ktc": r.k, "prospect": r.src == "prospect"}
        key = norm(who), pos
        if row["prospect"]:
            for name in VERSIONS:
                q = prices[name].loc[key]
                sh = shares[name][pos]["share"]
                vals = [
                    future(q, lg, y, sh) * np.float64(1.08 ** -(y - 2027))
                    for y in range(2027, 2032)
                ]
                row[name] = sum(vals)
                row[name + "_display"] = round(sum(round(f, 2) for f in vals), 1)
        else:
            pid = ids[pos, who]
            if pid not in vet.index:
                pid = alt.at[key]
            for name in VERSIONS:
                row[name] = vet.at[pid, name]
                row[name + "_display"] = round(float(row[name]), 1)
        for name, page in pages.items():
            assert row[name + "_display"] == page.at[(pos, who), "t5"], (
                pos,
                who,
                name,
                row[name],
                page.at[(pos, who), "t5"],
            )
        data.append(row)
    return pd.DataFrame(data)


def slope(k, x):
    return np.polyfit(np.log(x), np.log(k), 1)[0]


def profile(frame, label):
    keys = ["ktc", *VERSIONS]
    use = frame[keys].min(axis=1) > 0
    core = (frame[keys] / frame[keys].max()).min(axis=1) >= 0.01
    market = frame.ktc.sort_values(ascending=False)
    curve = market.cumsum().values / market.sum()
    for key in keys:
        s = frame[key]
        assert (s >= 0).all()
        z = s.sort_values(ascending=False)
        ranked = z.to_numpy()
        ratio = np.median(ranked[:12]) / np.median(ranked[59:80])
        bins = [0, 12, 36, 72, 150, len(s)]
        own = s > 0
        r = {
            "label": label,
            "measure": key,
            "n": len(s),
            "zero": (s == 0).sum(),
            "near": (s < s.max() / 100).sum(),
            "positive": use.sum(),
            "beta": slope(frame.ktc[use], s[use]),
            "under_tenth": (s < 0.1).sum(),
            "log_sd": np.log(s[use]).std(),
            "log_corr": np.log(s[use]).corr(np.log(frame.ktc[use])),
            "own_positive": own.sum(),
            "own_beta": slope(frame.ktc[own], s[own]),
            "core": core.sum(),
            "core_beta": slope(frame.ktc[core], s[core]),
            "ratio": ratio,
            "top": np.median(ranked[:12]),
            "depth": np.median(ranked[59:80]),
            "distance": 100 * np.abs(z.cumsum().values / z.sum() - curve).mean(),
        }
        for i, j in pairwise(bins):
            r[f"share{i + 1}"] = 100 * ranked[i:j].sum() / s.sum()
            r[f"fixed{i + 1}"] = 100 * s.loc[market.index[i:j]].sum() / s.sum()
        yield r


def run(out):
    rows = []
    for lg in ["sf", "1qb"]:
        f = cohort(out, lg)
        for label, a in [
            ("all", f),
            ("veteran", f[~f.prospect]),
            ("page", f.assign(**{k: f[k + "_display"] for k in VERSIONS})),
        ]:
            rows.extend(dict(lg=lg, **r) for r in profile(a, label))
    a = pd.DataFrame(rows)
    a.to_csv(out / "market.csv", index=False)
    print(a.round(4).to_string(index=False))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
