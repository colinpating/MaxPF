"""Neutral selection before matching, plus a non-causal two-factor sensitivity."""

import os
from pathlib import Path
import numpy as np
import pandas as pd
import expert
from model import reception_points
from evaluate import scores
from light import R
from audit import comparison


def split(y, g, r, eg, er):
    def mse(u, v):
        return np.mean((u * v - y) ** 2)

    a = mse(g, r)
    b = mse(eg, r)
    c = mse(g, er)
    d = mse(eg, er)
    games = 0.5 * (a - b + c - d)
    level = 0.5 * (a - c + b - d)
    assert np.isclose(a - d, games + level)
    return dict(
        net=a - d,
        games=games,
        level=level,
        share=games / (a - d) if abs(a - d) > 1e-8 else np.nan,
        common=np.sqrt(c),
        external=np.sqrt(d),
    )


def neutral(d):
    # All eligible players are ranked first. Current-season outcomes never enter the ranking.
    d = d.sort_values(["league", "t", "pos", "player_id"]).copy()
    for k in ("prior", "live"):
        d[k + "_top"] = d.groupby(["league", "t", "pos"])[k].rank(method="first", ascending=False) <= 10
    return d


def run():
    expert.OUT = Path(os.environ.get("ARCHIVE", str(expert.OUT)))
    panel = pd.read_parquet(R / "paired.parquet")
    z = panel[(panel.h == 1) & (panel.pos != "QB") & (panel.t >= 2021)].copy()
    august = pd.read_parquet(R / "aug.parquet")
    a = august[august.h == 1][["player_id", "t", "now50", "now125", "g"]]
    z = z.merge(a, on=["player_id", "t"], suffixes=("_week", ""), validate="m:1")
    z["prior"] = ((np.where(z.rule == "125", z.now125, z.now50) - z.lv) * z.g).clip(lower=0)
    z = neutral(z)
    metrics = []
    shares = []
    uncertainty = []
    available = []
    for label, source in [("fft", expert.expert), ("fp", expert.consensus)]:
        rows = source()
        eligible = z[z.t.isin(rows.t.unique())]
        d = expert.match(eligible, rows)
        assert len(d) == 2 * dict(fft=994, fp=87)[label]
        d["points"] = d.yards * 0.1 + d.tds * 6 + d.catches * reception_points(d) - 2 * d.get("fumbles", 0)
        er = (d.points / 17 - d.lv).clip(lower=0)
        d["external"] = er * 16
        d["common"] = er * d.gamehat
        d["augcommon"] = er * d.news_g
        d["weight"] = 1.0
        for sample, part in [("all", d), ("prior", d[d.prior_top]), ("live", d[d.live_top])]:
            total = len(eligible) // 2 if sample == "all" else int(eligible[sample + "_top"].sum() / 2)
            t = scores(
                part, ["live", "season_end", "news", "update", "external", "common", "augcommon"], True
            )
            metrics.append(t.assign(source=label, sample=sample, eligible=total))
            for lg, x in part.groupby("league"):
                tag = dict(source=label, sample=sample, league=lg)
                uncertainty.append({**tag, **comparison(x, "news", "external")})
                if sample == "all":
                    loss = (x.news - x.truth) ** 2 - (x.external - x.truth) ** 2
                    for group, mask in [
                        ("0–12", x.games <= 12),
                        ("13–15", x.games.between(13, 15)),
                        ("16+", x.games >= 16),
                    ]:
                        available.append(
                            {
                                **tag,
                                "played": group,
                                "n": int(mask.sum()),
                                "mse_gain": loss[mask].sum() / len(x),
                                "share": loss[mask].sum() / loss.sum(),
                            }
                        )
                for model, gcol in [("live", "gamehat"), ("news", "news_g")]:
                    for gp in (13.0, 14.0, 15.0, 16.0):
                        # Hold the published scoring total fixed at 16/17 and vary assumed appearances.
                        implied = (x.points * 16 / 17 / gp - x.lv).clip(lower=0)
                        out = split(x.truth, x[gcol], x[model] / x[gcol], gp, implied)
                        shares.append(
                            dict(source=label, sample=sample, league=lg, base=model, assumed=gp, **out)
                        )
    tab = pd.concat(metrics, ignore_index=True)
    tab.to_csv(R / "bench.csv", index=False)
    pd.DataFrame(uncertainty).to_csv(R / "expert_range.csv", index=False)
    pd.DataFrame(available).to_csv(R / "played.csv", index=False)
    s = pd.DataFrame(shares)
    s.to_csv(R / "split.csv", index=False)
    print(
        tab[(tab.pos == "all") & (tab.base == 0)][
            [
                "league",
                "source",
                "sample",
                "n",
                "eligible",
                "live",
                "season_end",
                "news",
                "update",
                "external",
                "common",
                "augcommon",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )
    print(s[(s["sample"] == "all") & (s.assumed == 16)].round(3).to_string(index=False))


if __name__ == "__main__":
    run()
