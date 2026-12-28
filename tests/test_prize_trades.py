"""Compare the fast paired replay to the production season engine on identical draws."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from fit.prize_trades import engine
from maxpf import sim, tank

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("sf", [True, False])
def test_paired_cash_matches_season_engine(sf):
    paths = 513  # include a partial simulation block
    noise, schedule = engine.draws(sf, paths, 5, seed=55)
    schedule[:] = schedule[:1]  # _finish uses one schedule for the entire batch
    rng = np.random.default_rng(178)
    pools = np.zeros((3, 5, 12, 14))
    pools[..., 0] = rng.uniform(300, 2100, pools.shape[:3])
    pools[..., 1] = 1  # one open flex slot for the incoming pick
    weighted = pools.copy()
    weighted[..., 0] += rng.uniform(-100, 100, pools.shape[:3])

    # Each team owns its neighbour's first. It earns lineup points on entry
    # and a fifth-season residual beyond the replay, indexed by actual slot.
    origin = np.roll(np.arange(12), 1)
    rights = np.zeros((3, 5, 12, 256), np.int32)
    rights[:, 1:, :, 0] = rights[..., 128] = 1
    rights[:, 1:, :, 1] = np.arange(1, 5)[:, None]
    rights[:, 1:, :, 3] = rights[..., 130] = origin
    curves = np.zeros((5, 5, 12, 5))
    curves[:, 0, :, 0] = 20 * np.arange(12, 0, -1)
    curves[:, 0, :, 4] = np.arange(12, 0, -1)
    mean, se = engine.sample(pools, sf, paths=paths, scenario=(noise, schedule),
                             weighted=weighted, rights=rights, curves=curves)

    teams = [sim.Team(i, str(i)) for i in range(12)]
    division = None if sf else [1, 2, 2, 1, 2, 1, 1, 2, 1, 1, 2, 2]
    weeks = list(range(1, 18))
    check = np.zeros((3, paths, 12, 3))
    pick = np.zeros((3, paths, 12))
    for h in range(5):
        games = {w: schedule[0, h, w-1].reshape(6, 2) for w in weeks[:14]}
        season = sim.Season(weeks, weeks[:14], games, {}, 6, [[15], [16], [17]], division=division)
        for row in range(3):
            lineup = pools[row, h, :, 0]
            points = (lineup + 20 * pick[row]) / (17 * tank.POINT * engine.PAR[sf])
            started = noise[:, h, :17] + points[:, None]
            best = started.copy()
            best[:, 0] += noise[:, h, 17]  # season MaxPF residual
            r = sim._finish(teams, season, best, started, {w: w-1 for w in weeks}, paths)
            pick[row] = 13 - r.slot[:, origin]
            check[row, :, :, 0] += np.take((*tank.PRIZES, 0, 0, 0), r.place) / 1.08**h
            check[row, :, :, 1] += tank.HIGH * r.high_wins / 1.08**h
            check[row, :, :, 2] += (weighted[row, h, :, 0] - lineup) / 1.08**h + pick[row] / 1.08**(h+5)
    # The final draft's debut also falls entirely beyond the replay.
    check[..., 2] += 20 * pick / 1.08**5
    delta = (check - check[:1]).sum(axis=-1)
    np.testing.assert_allclose(mean, check.mean(axis=1), rtol=0, atol=1e-8)
    np.testing.assert_allclose(se, delta.std(axis=1, ddof=1) / paths**.5, rtol=0, atol=1e-8)


def test_the_draft_multipliers_belong_to_the_published_prices():
    # play.py stops the refresh when they don't, and a new prospect board used to leave them behind.
    current = ROOT / "fit/ktc/current"
    board = (current / "prospect_recent.csv").read_bytes()
    scale = json.loads((current / "draft_scale.json").read_text())
    assert scale["board"] == hashlib.sha256(board).hexdigest()
    rows = len(board.decode().strip().splitlines()) - 1
    assert all(len(scale[lg]) == rows and min(scale[lg]) > 0 for lg in ("sf", "1qb"))
    steps = (ROOT / "fit/ktc/refresh.sh").read_text()
    assert steps.index("prospect_recent.py") < steps.index("draft_scale.py") < steps.index("desk.cjs")
