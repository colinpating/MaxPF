"""Continuous draft-to-NFL pricing. Inputs must be known at the forecast cutoff."""
import numpy as np

POSITIONS = ("QB", "RB", "WR", "TE")


def inputs(career, seasons, pick, snap):
    # One unit of exposure is a 16-game season. No threshold at a given game.
    return np.column_stack((np.asarray(career) / 16, seasons,
                            np.log(np.clip(pick, 1, 300) / 100),
                            np.nan_to_num(snap) / 800))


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
    weight = np.where(seasons > 0, weight, 1.)
    correction = np.ones(len(x))
    if spec["decay"]:
        correction = np.exp(-np.exp(pars[:, 4]) * seasons *
                            np.exp(-16 * games / spec["decay"]))
    return weight, correction


def coefficients(frame, spec):
    return np.array([spec["coefficients"][pos] for pos in frame.pos])


def mix(prior, nfl, weight, correction):
    """Before discounting. A missing prior season leaves the NFL price alone."""
    w = weight[:, None]
    nfl = nfl * correction[:, None]
    return np.where(np.isfinite(prior), w * prior + (1 - w) * nfl, nfl)
