"""Frozen RB opportunity update. Apply only to the NFL leg before the blend."""

import json
from pathlib import Path

from fit.rb_efficiency.panel import volume, weekly, efficiency, pd, np, ID
from fit.rb_efficiency.routes import season, design, collect
from fit.rb_efficiency.workload import controls, LIMIT
from fit.ev.situation import plays, basis, role
from fit.ev.optimize import matrix

MODEL = Path(__file__).with_name("frozen.json")


def features(raw, t, w, cfg):
    players = (
        pd.read_parquet(raw / "players.parquet")
        .dropna(subset=["gsis_id"])
        .drop_duplicates("gsis_id")
        .set_index("gsis_id")
    )
    mapping = (
        players.reset_index().dropna(subset=["pfr_id"]).set_index("pfr_id").gsis_id
    )
    ngs = pd.read_csv(raw / "ngs_rushing.csv.gz")
    p = plays(t, w, raw)
    if p.empty:
        raise ValueError("Missing rushing evidence")
    p["diff"] = p.yards_gained - basis(p) @ cfg["play"]
    p["offset"] = cfg["role"] * (role(p) - 0.5)
    a = (
        p.groupby([ID, "week"])
        .agg(n=("week", "size"), dd=("diff", "sum"), offset=("offset", "sum"))
        .reset_index()
    )
    ng = ngs[(ngs.season == t) & (ngs.season_type == "REG") & ngs.week.between(1, w)]
    a = a.merge(
        ng[
            ["player_gsis_id", "week", "rush_yards_over_expected", "rush_attempts"]
        ].rename(columns={"player_gsis_id": ID}),
        on=[ID, "week"],
        how="left",
        validate="m:1",
    )
    a["hybrid"] = (
        a.rush_yards_over_expected.mul(a.n / a.rush_attempts).fillna(a.dd) - a.offset
    )
    g = a.groupby(ID)[["hybrid", "n"]].sum()
    stats = weekly(t, raw, w)
    v = efficiency(volume(stats), t, w, ngs, mapping, raw)
    if p.week.max() < stats.week.max():
        raise ValueError("Play feed behind RB stats")
    v["hybrid"] = g.hybrid / g.n
    v["blocking"] = 0.0  # zero direct teammate subtraction selected in each horizon
    v["pick"] = players.draft_pick.reindex(v.index).fillna(300)
    v["exp"] = t - players.draft_year.fillna(players.rookie_season).reindex(v.index)
    v["age"] = (
        (
            pd.Timestamp(t, 9, 1) - pd.to_datetime(players.birth_date.reindex(v.index))
        ).dt.days
        / 365.25
    ).fillna(23 + v.exp)
    prev = volume(weekly(t - 1, raw, 17))
    cols = ["games", "ppg", "cpg", "carry", "target", "work"]
    for k in cols:
        v[k + "-1"] = prev[k].reindex(v.index, fill_value=0)
    q = season(t, mapping, raw, w)
    b, x = design(q)
    upper = (1 - q.carries / q.offense_snaps).clip(lower=0)
    q["simple"] = b * q.offense_snaps
    q["routes"] = np.maximum(
        q.targets, q.offense_snaps * np.clip(b + x @ cfg["route"], 0, upper)
    )
    z = collect(q, w).set_index(ID)
    v["routes"] = z.routes.reindex(v.index, fill_value=0)
    v["yprr"] = z.yards / v.routes.replace(0, np.nan)
    v["tprr"] = z.paired / v.routes.replace(0, np.nan)
    v = v[(v.targets + v.carries > 0) & v.exp.between(0, 2)]
    return v.assign(t=t, week=w).reset_index()


def predict(a, cfg):
    x = np.column_stack((np.ones(len(a)), controls(a)))
    n, y, _ = matrix(a, "before_contact")
    for i, p in enumerate(a.player_id):
        if p in cfg["prior"]:
            cnt, dev = cfg["prior"][p]
            n[i] += np.array(cnt) * 0.5
            y[i] += np.array(dev) * 0.5
    deltas = []
    for rule in cfg["model"]:
        base = (x @ rule["base"]).clip(0, LIMIT)
        d = 0
        for k, coef, slope in rule["parts"]:
            z = (y - n * (x[:, :-4] @ coef)) / (k + n)
            d = d + z @ slope
        deltas.append(((base + d).clip(0, LIMIT) - base) @ rule["prices"])
    return np.stack(deltas, axis=1)


def adjustments(raw, t, w):
    if not w:
        return {}
    cfg = json.loads(MODEL.read_text())
    if cfg["season"] != t or cfg["through"] >= t:
        raise ValueError("Refresh frozen RB model for season")
    a = features(Path(raw), t, w, cfg)
    return dict(zip(a.player_id, predict(a, cfg)))


def apply(frame, years, league, k, scale, delta):
    """PAR × value points per PAR × career multiplier, before the incumbent prior."""
    i = frame.player_id.isin(delta) & frame.pos.eq("RB") & frame.method.eq("one")
    if not i.any():
        return
    shift = np.stack(frame.loc[i, "player_id"].map(delta).values)[
        :, :, ["sf", "1qb"].index(league)
    ]
    j = years[:3]
    frame.loc[i, j] = np.maximum(
        0, frame.loc[i, j].to_numpy() + shift * k * np.asarray(scale)[i, None]
    )
