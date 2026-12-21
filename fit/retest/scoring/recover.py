"""Recover only the changed calls in protected scratch. Check against frozen aggregates."""

import os, sys, ast, re
from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1]
O = Path(os.environ["O"]).resolve()
assert not any(
    (p / ".git").is_file() or (p / ".git/HEAD").is_file() for p in [O, *O.parents]
)
P = Path(os.environ["PROS"]) / "explore/retest"
sys.path.insert(0, str(D))
import score

key = sys.argv[1] if len(sys.argv) > 1 else "nfl"
root = P if key.startswith("p_") else D
file = key.removeprefix("p_")
tag = {"class_test": "college", "market": "markets"}.get(file, file)
names = {
    k: i
    for i, k, f in re.findall(
        r"### (A\d+).*?\n\[(\w+)\]\((\w+)\.csv", (root / "RESULTS.md").read_text(), re.S
    )
    if f == tag
}


def save(z, code, lg, ref):
    z = z.copy()
    z["call"] = (np.sign(z.new - z.b1) - np.sign(z.old - z.b0)) / 2
    z["count"] = z.groupby(["t", "player_id"]).t.transform("size")
    z["anchors"] = z.groupby("t").player_id.transform("nunique")
    z["w"] = 1 / z["count"] / z.anchors
    z["blocks"] = z.t.nunique()
    z["origin"] = ",".join(map(str, sorted(z.t.unique())))
    n = len(z)
    z = z[z.call.ne(0)].copy()
    g = (z.call * (z.truth - z.y) * z.w).sum() / ref.years
    print(code, lg, n, len(z), g, ref.gain, flush=True)
    assert n == ref.pairs and len(z) == ref.flips and abs(g - ref.gain) < 0.00001
    z.to_pickle(O / f"{code}-{lg}.pkl")


def pair(a, b=None):
    global last
    x = []
    for t, r in a.groupby("t"):
        v = a if b is None else b
        v = v[v.t == t]
        m = r.old.to_numpy()[:, None]
        i, j = np.where(
            (abs(m - v.old.to_numpy()) <= np.maximum(37, 0.25 * m))
            & (r.player_id.to_numpy()[:, None] != v.player_id.to_numpy())
        )
        xx = r.iloc[i]
        yy = v.iloc[j]
        x.append(
            pd.DataFrame(
                dict(
                    t=t,
                    player_id=xx.player_id.values,
                    peer=yy.get("pid", yy.player_id).values,
                    old=xx.old.values,
                    new=xx.new.values,
                    b0=yy.old.values,
                    b1=yy.new.values,
                    truth=xx.truth.values,
                    y=yy.truth.values,
                    earned=xx.earned.values,
                    e=yy.earned.values,
                )
            )
        )
    last = pd.concat(x, ignore_index=True)
    return original(a, b)


def aug(x, post):
    global last
    last = pd.DataFrame(
        dict(
            t=x.year,
            player_id=x.a,
            peer=x.b,
            old=x.basea,
            new=x.new,
            b0=x.baseb,
            b1=x.new - post,
            truth=x.casha,
            y=x.cashb,
            earned=x.paida,
            e=x.paidb,
        )
    )


def review(a, k, lg, rule, *args, **kw):
    r = ref[(ref.id == k) & (ref.lg == lg)]
    target = 1 if k == "offseason" else 0.1
    if tag in ["markets", "late"] and rule != target:
        return {}
    row = r.iloc[0] if len(r) == 1 else r[r.rule == rule].iloc[0]
    if tag != "rates" or rule == "shared":
        save(last, names[k], lg, row)
    return row.to_dict()


def main():
    global original, ref
    original = score.paired
    score.paired = pair
    score.review = review
    score.save = lambda *args: None
    ref = pd.read_csv(root / (tag + ".csv"))
    sys.path.insert(0, str(root))
    src = (root / (file + ".py")).read_text()
    if file == "market":
        src = src.replace(
            "flip = (np.sign(post)", "aug(a,post)\n            flip = (np.sign(post)"
        )
    if file == "nfl":
        src = (
            src[: src.index("    losses = []")]
            + """    sel = int(ref[(ref.lg==lg)&(ref.id==k)].iloc[0].rule)
"""
            + src[src.index("    j = mask & (years > 2015)") :]
        )
    if file == "starts":
        src = src.replace(
            "rules = select()",
            "rules = {x.id:ast.literal_eval(x.rule) for x in ref.itertuples()}",
        )
    exec(
        compile(src, str(root / (file + ".py")), "exec"),
        dict(
            __file__=str(root / (file + ".py")),
            __name__="__main__",
            aug=aug,
            ref=ref,
            ast=ast,
        ),
    )


if __name__ == "__main__":
    main()
