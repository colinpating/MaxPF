"""Undiscounted player-sheet amounts. Never inputs to prices, grades or odds."""
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np

from fit.ktc.one_method import LV, RULE
from maxpf.desk_names import LEAGUES
from maxpf.scoring import league_points, stat_line

# Value points / PAR. NFL = one_method.rate, 2015–25. Draft = "live" in
# boards/trade_par.json. Pin both so the weekly job never fits on display data.
RATES = {"sf": (0.07638186891264563, 0.08852304510707718),
         "1qb": (0.08651532757130254, 0.1032239464107782)}
DOLLARS = 37


def dollars(key, pos, rookie, points, games):
    """One annual floor. No discount, career multiplier or forecast-error correction."""
    bar = LV[RULE[key][0]][pos]
    par = np.maximum(0., points - bar * games)
    return par * RATES[key][int(rookie)] * DOLLARS


def split(key, pos, rookie, points, games, scores, played):
    """A bad start can reduce an existing surplus. No second floor at the cut."""
    so_far = round(float(dollars(key, pos, rookie, points, games)), 2)
    final = dollars(key, pos, rookie, points + np.maximum(scores, 0).sum(1),
                    games + played.sum(1))
    return [so_far, round(round(float(final.mean()), 2) - so_far, 2)]


def build(L, client, capture, participation):
    """The same MaxPF draws in every roster context, independent of the bracket."""
    key = LEAGUES[L.league_id]
    if L.season != 2026:
        raise ValueError("Review the display cut before rollover")
    roster = {r["pid"]: r for r in L.raw if r["pos"] in LV[RULE[key][0]]}
    index = {(p.pid, p.owner): i for i, p in enumerate(L.players)}
    scores = np.concatenate([s for s, _, _ in capture])
    active = np.concatenate(participation)
    if scores.shape != active.shape:
        raise ValueError("Mismatched player draws")
    points, games = defaultdict(float), defaultdict(int)
    weeks = set(range(1, L.last_scored + 1))
    if L.live_week:
        weeks.add(L.live_week)
    for w in sorted(weeks):
        weekly = client.week_stats(L.season, w, final=w < L.last_scored)
        if not weekly:
            raise ValueError("Missing weekly stats")
        for pid, r in roster.items():
            p = L.players[index[pid, r["owner"]]]
            if w > L.last_scored and w not in (p.fixed or {}):
                continue
            stats = weekly.get(pid) or {}
            stats = stats.get("stats", stats)
            if not stat_line(stats) and not (stats.get("off_snp") or 0) > 0:
                continue
            if r["pos"] == "TE":
                stats = dict(stats, bonus_rec_te=stats.get("rec", 0))
            games[pid] += 1
            points[pid] += max(0., league_points(stats, L.scoring))
    rows, totals, played = {}, {}, {}
    for pid, r in roster.items():
        i = index[pid, r["owner"]]
        fixed = L.players[i].fixed or {}
        remaining = [j for j, w in enumerate(L.sim.weeks) if w > L.last_scored and w not in fixed]
        uid = "n" + pid
        totals[uid], played[uid] = round(points[pid], 2), games[pid]
        rows[uid] = split(key, r["pos"], r["yexp"] == 0, totals[uid], games[pid],
                          scores[:, remaining, i], active[:, remaining, i])
    return dict(through=L.last_scored, live=L.live_week or None, rows=rows, points=totals, games=played,
                asOf=datetime.now(timezone.utc).replace(microsecond=0).isoformat())
