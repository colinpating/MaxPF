"""What we'd have priced every NFL player at after a given week of 2012-24, with fits that only saw earlier seasons.

The live steps in order: the NFL forecast (one_method.py), the small-season discount, the career step, then the draft
estimate for players in their first four seasons (credibility.py). That estimate is rebuilt with the raise and rate the mixing
weights were fitted on, nfl_blend in the prospect model's trade_par.json, which exports them as blend_* for current players only. If
nfl_blend names positions, the others use the rookie board's price. From Week 14 a quarterback in his first three seasons gets the
starter forecast (fit/young_qb), refitted on earlier seasons too. One small live part is left out: a young back's rushing profile.

usage: RAW=... python3 prices.py PROSPECTS LATEST.json INPUTS OUT_DIR [week ...]      (arguments as in fit/conversion/fourteen.py)
Writes OUT_DIR/prices-w<week>.pkl, one row per player and season. Kept outside Git because the draft side is private.
"""
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT, WEEKS = Path(sys.argv[4]), [int(w) for w in sys.argv[5:]] or [15]
sys.path[:0] = [str(ROOT / "fit/conversion"), str(ROOT / "fit/ktc"), str(ROOT)]
import fourteen as F
import numpy as np
import pandas as pd

import credibility
import te_evidence

om, tp, W = F.om, F.tp, F.W
# KTC's scores start in 2020. December and the end of the season go back further, to check our own price.
SEASONS = {15: range(2012, 2025), 17: range(2012, 2025)}


def draft_prices(lg, rates, career):
    """Five annual draft estimates for every drafted player, the way credibility.py mixes them in today."""
    seasons, out = tp.seasons(), {}
    for pos in tp.POS:
        d = tp.read(pos, F.PROS / "work", F.PROS / "outputs")
        look = d.assign(age=tp.entry_age(d)).set_index("row")
        rows = json.loads((F.PROS / f"outputs/{pos.lower()}_players.json").read_text())["rows"]
        slope, small = rates["nfl_blend"][lg]
        research = pos in rates["nfl_blend"].get("positions", tp.POS)
        for idx, par, points in tp.project(d, seasons, lg, {"live": rates["nfl_blend"][lg]}, tp.COLS):
            g = look.loc[idx]
            if g.draft_class.iloc[0] > om.NOW:
                continue
            if research:
                share = tp.back_share(g.pick, g.pick.notna()) if pos == "RB" else np.ones(len(g))
                f = g.assign(k=slope * share, beta=g.pos.map(small), par=par[:, -1], live=(points * share[:, None]) @ W)
                scale, _ = tp.extend(f, career[lg]["held"].get(str(int(g.draft_class.iloc[0])), career[lg]["live"]))
                annual = points * (share * scale)[:, None]
            else:
                annual = np.array([[rows[i][f"title_points_{lg}_{y}"] for y in range(1, 6)] for i in idx])
            for i, a in zip(idx, annual):
                p = look.loc[i]
                if isinstance(p.gsis_id, str):
                    out[p.gsis_id] = dict(cls=int(p.draft_class), pick=float(p.pick), annual=a)
    return out


def starters(t, week):
    """The live job forecast for quarterbacks in years one to three, as it would have stood that week."""
    from reprice import jobs_at, roles, starter
    if not starter.enabled(week):
        return None
    return jobs_at(t, week, week, roles.features(t, week, om.RAW, live=True)[0], roles.features(t - 1, week, om.RAW, live=False))


def season_prices(B, vet, lg, t, week, draft, spec, shares, small, jobs=None):
    k = F.NFL[lg]
    one = B[(B.t == t) & (B.h == 1)].drop_duplicates("player_id")
    one = one[(one.g + one.prev >= 4) | one.player_id.isin(draft)]
    rows = pd.concat([vet[vet.t < t], *[one.assign(h=h) for h in range(1, 6)]], ignore_index=True)
    P, fifth = om.project(rows, lg, t, with_fifth=True, jobs=jobs)
    d = one.set_index("player_id").loc[P.index].reset_index()
    beta = d.pos.map(small).to_numpy()
    f = P.to_numpy() * k
    f = f * (1 + beta[:, None] * (1 - f / 2).clip(min=0))
    scale, _ = om.extend_prices(lg, fifth.loc[d.player_id].reset_index().assign(
        age=d.age.to_numpy() + 1, pos=d.pos.to_numpy(), par=P.to_numpy()[:, -1], k=k, beta=beta, live=f @ W))
    f = f * np.asarray(scale)[:, None]
    exp = d.exp.to_numpy(float)
    young = np.array([i in draft and draft[i]["cls"] == t - int(e) and e <= 3 for i, e in zip(d.player_id, exp)])
    weight, prior = np.zeros(len(d)), np.full((len(d), 5), np.nan)
    weight[young] = credibility.weekly_weight(d.pos[young], d.career[young], exp[young], week, spec)
    te = young & d.pos.eq("TE").to_numpy() & (exp <= 2)
    if te.any():
        ids = d.player_id[te]
        units = te_evidence.evidence(om.RAW, ids, np.array([draft[i]["cls"] for i in ids]), t, week)
        weight[te] = te_evidence.fade(weight[te], np.array([draft[i]["pick"] for i in ids]), units, week, exp[te])
    for i in np.where(young)[0]:
        p, e, s = draft[d.player_id[i]], int(exp[i]), shares[d.pos[i]]["share"]
        prior[i] = [p["annual"][e + 1 + h] if e + 1 + h < 5 else p["annual"] @ W * s[e + 1 + h] if e + 1 + h < len(s) else np.nan for h in range(5)]
    has = np.isfinite(prior)
    path = 37 * np.where(has, weight[:, None] * np.nan_to_num(prior) + (1 - weight[:, None]) * f, f)
    return pd.DataFrame(dict(gid=d.player_id, t=t, cls=t + 1, pos=d.pos, exp=exp, age=d.age, pick=d.pick, ppg=d["100" if lg == "sf" else "50"], g=d.g,
                             ours=path @ W, **{f"y{j + 1}": path[:, j] for j in range(5)}))


def panel(week, current, board):
    """one_method.panel stops unless this season has reached the week. Every price here is from an earlier season, so one blank line
    for a made-up player stands in until it does. He has too few games to be priced."""
    real = om.weekly

    def reach(**k):
        d = real(**k)
        now = d[d.season == om.NOW]
        return d if now.week.max() >= week else pd.concat([d, now.head(1).assign(player_id="nobody", week=week)], ignore_index=True)

    om.weekly = reach
    try:
        return om.panel(week, current, expanded=True, prospects=board)
    finally:
        om.weekly = real


def main():
    rates, career = [json.loads((F.PROS / "boards" / n).read_text()) for n in ("trade_par.json", "adjacent.json")]
    current, board = [pd.read_csv(ROOT / "fit/ktc/current" / n) for n in ("dynasty_title.csv", "prospect_recent.csv")]
    spec = json.loads((ROOT / "fit/blend/frozen.json").read_text())["winner"]
    draft = {lg: draft_prices(lg, rates, career) for lg in om.RULE}
    OUT.mkdir(parents=True, exist_ok=True)
    for week in WEEKS:
        B, _ = panel(week, current, board)
        years = SEASONS.get(week, range(2020, 2025))
        vet, out, jobs = B[B.g + B.prev >= 4], {}, {t: starters(t, week) for t in years}
        for lg in om.RULE:
            shares = json.loads((ROOT / f"fit/ktc/rookie_shares_{lg}.json").read_text())["shares"]
            small = om.discounts(vet, lg, F.NFL[lg])
            out[lg] = pd.concat([season_prices(B, vet, lg, t, week, draft[lg], spec, shares, small, jobs[t]) for t in years], ignore_index=True)
        (OUT / f"prices-w{week}.pkl").write_bytes(pickle.dumps(out))
        print("week", week, {lg: len(d) for lg, d in out.items()}, flush=True)


if __name__ == "__main__":
    main()
