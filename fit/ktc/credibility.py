"""Continuous draft-to-NFL pricing. Inputs must be known at the forecast cutoff."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

POSITIONS = ("QB", "RB", "WR", "TE")


def inputs(career, seasons, pick, snap):
    # One unit of exposure is a 16-game season. No threshold at a given game.
    return np.column_stack(
        (
            np.asarray(career) / 16,
            seasons,
            np.log(np.clip(pick, 1, 300) / 100),
            np.nan_to_num(snap) / 800,
        )
    )


def components(x, pars, spec):
    """Return prior weight and a small-sample correction to the NFL estimate."""
    games, seasons, capital, snaps = x.T
    evidence = games * np.exp(pars[:, 0])
    if spec["time"]:
        evidence += seasons * np.exp(pars[:, 1])
    if spec["snaps"]:
        evidence += snaps * np.exp(pars[:, 3])
    evidence *= np.exp(capital * pars[:, 2])
    if spec["family"] == "exp":
        weight = np.exp(-evidence)
    elif spec["family"] == "precision":
        weight = 1 / (1 + evidence)
    else:
        weight = np.zeros(len(x))
    # With no elapsed NFL time, even the NFL-only endpoint starts at the draft prior.
    weight = np.where(seasons > 0, weight, 1.0)
    correction = np.ones(len(x))
    if spec["decay"]:
        correction = np.exp(
            -np.exp(pars[:, 4]) * seasons * np.exp(-16 * games / spec["decay"])
        )
    return weight, correction


def coefficients(frame, spec):
    return np.array([spec["coefficients"][pos] for pos in frame.pos])


def mix(prior, nfl, weight, correction):
    """Before discounting. A missing prior season leaves the NFL price alone."""
    w = weight[:, None]
    nfl = nfl * correction[:, None]
    return np.where(np.isfinite(prior), w * prior + (1 - w) * nfl, nfl)


@lru_cache(maxsize=1)
def _progress():
    """Normalized share of the full draft-to-Week-14 change, at fixed games."""
    path = Path(__file__).resolve().parents[1] / "blend/dated.json"
    fit = json.loads(path.read_text())
    x = np.asarray([0, *fit["weeks"], 14], float)
    if not np.all(np.diff(x) > 0):
        raise ValueError("Invalid checkpoint weeks")
    curves = {}
    for pos in POSITIONS:
        y = np.asarray([0, *fit["progress"][pos], 1], float)
        slopes = 14 * np.diff(y) / np.diff(x)
        if not np.all((slopes >= 0) & (slopes <= 2 + 1e-9)):
            raise ValueError("Invalid checkpoint progression")
        curves[pos] = (x, y)
    return curves


def weekly_weight(pos, games, experience, week, spec):
    """Interpolate a bounded fraction of the Week 14 precision update in year one."""
    if not 0 <= week <= 18:
        raise ValueError("Week outside regular season")
    if (
        spec["fit"],
        spec["family"],
        spec["time"],
        spec["capital"],
        spec["snaps"],
        spec["decay"],
    ) != ("orig", "precision", True, False, False, 0):
        raise ValueError("Expected frozen games and time fit")
    pars = np.array([spec["coefficients"][p] for p in pos])
    g = np.asarray(games, float)
    if not np.isfinite(g).all() or np.any(g < 0):
        raise ValueError("Invalid career games")
    elapsed = np.asarray(experience) + min(week, 17) / 17
    first = 14 / 17
    rate = np.exp(pars[:, 0]) * g / 16 + np.exp(pars[:, 1]) * np.maximum(first, elapsed)
    progress = np.minimum(1, elapsed / first)
    if week < 14 and np.any(np.asarray(experience) == 0):
        path = _progress()
        fraction = np.array([np.interp(week, *path[p]) for p in pos])
        progress = np.where(np.asarray(experience) == 0, fraction, progress)
    return 1 - progress * rate / (1 + rate)


def update(frame, board, years, league, season, week, *, raw=None, through=None):
    """Apply once to undiscounted forecasts after both career adjustments."""
    from prospect_years import annual_prices, future

    home = Path(__file__).resolve().parent
    spec = json.loads((home.parent / "blend/frozen.json").read_text())["winner"]
    shares = json.loads((home / f"rookie_shares_{league}.json").read_text())["shares"]
    annual_prices(board, league, board["title_" + league])
    names = board.set_index("player_id")
    if not names.index.is_unique or not frame.player_id.is_unique:
        raise ValueError("Duplicate player in NFL or draft forecasts")
    selected = frame.player_id.isin(names.index)
    d = frame[selected]
    if len(d) != len(names) or not d.method.eq("one").all():
        raise ValueError("Missing NFL forecast for a recent draft pick")
    p = names.loc[d.player_id]
    exp = season - p.draft_class.to_numpy()
    if not np.array_equal(exp, d.exp.to_numpy()) or (exp < 0).any():
        raise ValueError("Draft class disagrees with NFL experience")
    weight = weekly_weight(d.pos, d.career_games, exp, week, spec)
    young_te = (d.pos.to_numpy() == "TE") & (exp <= 2)
    if young_te.any() and raw is not None and week:
        from te_evidence import evidence, fade

        linked = p[young_te]
        units = evidence(
            raw, linked.index.to_series(), linked.draft_class.to_numpy(), season, week if through is None else through
        )
        weight[young_te] = fade(
            weight[young_te], linked.pick.to_numpy(), units, week, exp[young_te]
        )
    prior = np.full((len(p), len(years)), np.nan)
    for i, (_, r) in enumerate(p.iterrows()):
        sh = shares[r.pos]["share"]
        for j, c in enumerate(years):
            year = int(c[1:])
            if year - r.draft_class < len(sh):
                prior[i, j] = future(r, league, year, sh)
    frame["prior_weight"] = np.nan
    frame.loc[selected, "prior_weight"] = weight
    new = mix(prior, d[years].to_numpy(), weight, np.ones(len(d)))
    if not np.isfinite(new).all() or (new < 0).any():
        raise ValueError("Invalid updated price")
    frame.loc[selected, years] = new
