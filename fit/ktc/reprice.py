"""Price fresh evidence at an earlier clock for the weekly audit only."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

K = Path(__file__).resolve().parent
sys.path.insert(0, str(K))
sys.path.insert(0, str(K.parents[1]))
import next_starters
import team_signs
from credibility import update

from fit.ktc import one_method as om
from fit.young_qb import roles, starter
from fit.young_qb.medical import unavailable


def jobs_at(t, evidence, clock, observed, training):
    """Refit on historical slates at clock, keep this season's observed job and health."""
    f, y = training
    # Preserve the earlier training indices used by the label table.
    current = observed[observed.t.eq(t)].copy()
    current["game0"] *= evidence / clock
    mixed = pd.concat([f.assign(t=f.t.where(f.t < t, -1)), current], ignore_index=True)
    y = y[f.t.values[y.ix] + y.h.values < t]
    p = roles.predict(mixed, y, t, penalties=(2,))
    reserve, out = unavailable(om.RAW, t, evidence)
    p["medical"] = p.player_id.isin(reserve | set(out))
    first = p[p.h.eq(1)].set_index("player_id")
    p["retained"] = starter.retention(
        p.direct2,
        p.player_id.map(first.direct2),
        p.player_id.map(first.opener2),
        p.starts,
        p.recent_n,
    )
    return p.set_index(["player_id", "h"])


def prices(directory, evidence, clock, *, previous=False):
    """Current quoted players only. The fallback below four games is unpriced."""
    from fit.ev.runtime import adjustments, apply
    delta = {} if previous else adjustments(om.RAW, om.NOW, evidence)
    clock = min(17, clock)
    cur = om.read_metadata(directory / "dynasty_title.csv")
    board = pd.read_csv(directory / "prospect_recent.csv")
    current, whole = om.panel(
        evidence, cur, expanded=True, prospects=board, clock=clock
    )
    tr, _ = om.panel(clock, cur, expanded=True, prospects=board)
    b = pd.concat([tr[tr.t < om.NOW], current[current.t == om.NOW]], ignore_index=True)
    if clock == 0:
        b["avail"] = b.avail.fillna(0)
    b = om.pricing_panel(b, board)
    now = b[(b.t == om.NOW) & (b.h == 1)].set_index("player_id")
    jobs = None
    if starter.enabled(clock):
        jobs = jobs_at(
            om.NOW,
            evidence,
            clock,
            roles.features(om.NOW, evidence, om.RAW, live=True)[0],
            roles.features(om.NOW - 1, clock, om.RAW, live=False),
        )
    out = {}
    for lg in om.RULE:
        p, state = om.project(b, lg, with_fifth=True, jobs=jobs)
        k = om.rate(whole, lg)
        beta = om.SMALL[lg]
        x = now.loc[p.index].copy()
        z = p.values * k
        z *= 1 + x.pos.map(beta).values[:, None] * np.maximum(0, 1 - z / 2)
        rows = state.assign(
            age=x.age + 1,
            pos=x.pos,
            par=p.iloc[:, -1],
            k=k,
            beta=x.pos.map(beta),
            live=z @ (1.08 ** -np.arange(5)),
        )
        scale, _ = om.extend_prices(lg, rows.reset_index())
        x[om.YEARS] = om.nfl_price(lg, z, scale)
        x = x.reset_index().assign(method="one", career_games=x.career.to_numpy())
        apply(x, om.YEARS, lg, k, scale, delta)
        update(x, board, om.YEARS, lg, om.NOW, clock, raw=om.RAW, through=evidence)
        signs = team_signs.read(om.RAW, x.player_id, x.pos, om.NOW, clock)
        x[om.YEARS] = x[om.YEARS].to_numpy() * team_signs.keep(signs, lg)
        x[om.YEARS] = next_starters.cut(x, lg, next_starters.read())
        out[lg] = dict(zip(x.player_id, x[om.YEARS].values.tolist()))
    return out


def bridge(directory, latest, root, output):
    """Run manually in the prior checkout on a deliberate release, using fresh inputs."""
    import json
    import subprocess
    import tempfile

    import asof
    import moves

    current = Path(directory) / "previous_calendar.json"
    if not current.is_file():
        raise ValueError("Need the current published archive pointer")
    stamp = json.loads(current.read_text())["as_of"]
    old = moves.read_record(root / (stamp.replace(":", "-") + ".json.gz"))
    if old["model_hash"] != asof.model_hash():
        raise ValueError("Use the checkout that generated the archived prior")
    # Snapshot the new evidence independently. This checkout needs the same
    # incoming rookie lists as the refresh. Never use an older board silently.
    from datetime import datetime, timezone

    new = asof.snapshot(
        directory, latest, Path(om.RAW), datetime.now(timezone.utc).isoformat()
    )
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "picks.json"
        subprocess.run(
            [
                sys.executable,
                str(K / "pick_values.py"),
                str(latest),
                str(K / "rookie_ranks_2021-2025.csv"),
                str(target),
            ],
            check=True,
        )
        prior_picks = moves.picks(target, old["season"])
        result = moves.make_bridge(old, new, directory, prices, prior_picks, force=True)
        output.write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    bridge(*map(Path, sys.argv[1:]))
