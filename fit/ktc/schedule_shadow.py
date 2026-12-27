"""A paired, fixed-pool schedule experiment. Never write to the pricing CSV.

Run after one_method and before next_starters. Both arms keep the same annual
dollar scale, QB job decisions, NFL opportunity corrections and prospect blend.
The games and PAR vectors describe the NFL projection before blending or pricing.
"""
import argparse
import json
from pathlib import Path
import sys

K = Path(__file__).resolve().parent
sys.path[:0] = [str(K.parents[1]), str(K)]
from fit.ktc import nflweek, one_method as om, prospect_years
from fit.young_qb import starter
import numpy as np
import pandas as pd
from scipy.special import expit

DOLLARS = 37.
DISCOUNT = 1.08 ** -np.arange(5)


def opportunities(season):
    """Regular-season games in the scoring window net of a bye.

    The window ends one week before the NFL regular season does. Count 15
    games through 2020 and 16 starting in 2021. This convention uses no
    knowledge of a player's future team, trade, cancellation or actual bye.
    """
    return np.where(np.asarray(season) <= 2020, 15., 16.)


def participation_target(games, seasons):
    """Fraction of additional games played after appearing once.

    The fit gives zero weight to nonparticipants. Cap exceptional counts
    such as a player missing his team's bye through a trade.
    """
    return np.clip((games - 1) / (opportunities(seasons) - 1), 0, 1)


def paired_games(panel, league, jobs):
    """Fit the alternate games head on exactly the incumbent training rows."""
    tr = panel[(panel.t + panel.h < om.NOW) & (panel.t < om.NOW)].copy()
    tr['weight'] = 1 / tr.groupby(['player_id', tr.t + tr.h, 'pos']).h.transform('size')
    now = panel[panel.t == om.NOW]
    rows = []
    for pos in om.POS:
        sample = tr[tr.pos == pos]
        g, w = sample.games.to_numpy(), sample.weight.to_numpy()
        for rule in sorted(set(om.RULE[league])):
            te = now[(now.pos == pos) & now.h.map(lambda h: om.RULE[league][h - 1] == rule)]
            if te.empty:
                continue
            x, z = om.design(sample, rule, pos), om.design(te, rule, pos)
            play = expit(z @ om.fit(x, (g > 0) * 1., w, 4))
            count_weight = w * (g > 0)
            old = expit(z @ om.fit(x, (g - 1) / 16, count_weight, 3))
            target = participation_target(g, sample.t + sample.h)
            fraction = expit(z @ om.fit(x, target, count_weight, 3))
            alternative = 1 + (opportunities(te.t + te.h) - 1) * fraction
            if pos == 'QB' and jobs is not None:
                # A job decision fixes exposure in both arms. Keep the
                # incumbent distribution for the career extension too.
                prev_play, prev_old = play.copy(), old.copy()
                play, old = starter.apply(te, play, old, jobs, None)
                fixed = (play != prev_play) | (old != prev_old)
                alternative[fixed] = 1 + 16 * old[fixed]
            rows.append(te[['player_id', 'h']].assign(
                games=play * (1 + 16 * old), schedule_games=play * alternative))
    return pd.concat(rows).pivot(index='player_id', columns='h')


def nfl_value(league, par, fifth, players, rate, beta):
    """Nominal annual dollars, including the relative career adjustment once."""
    low = players.pos.map(beta).to_numpy()
    raw = par * rate
    raw *= 1 + low[:, None] * np.maximum(0, 1 - raw / 2)
    row = fifth.reset_index().assign(
        age=players.age.to_numpy() + 1, pos=players.pos.to_numpy(),
        par=par[:, -1], k=rate, beta=low, live=raw @ DISCOUNT)
    scale, _ = om.extend_prices(league, row)
    return DOLLARS * raw * np.asarray(scale)[:, None]


def fixed_pool(live, old, new):
    """Hold the blended NFL dollar pool fixed separately for each season.

    Add only the NFL delta to the existing price, retaining the prospect
    leg and the young-RB overlay. A negative RB overlay can already be at
    the zero floor. Re-solve the multiplier on uncapped players so clipping
    a few cents there doesn't inflate the annual pool.
    """
    if any(not np.isfinite(a).all() or (a < 0).any() or a.shape != live.shape
           for a in (live, old, new)):
        raise ValueError("Invalid schedule price inputs")
    remainder = live - old
    result = np.zeros_like(live, dtype=float)
    for h in range(live.shape[1]):
        total = live[:, h].sum()
        active = np.ones(len(live), dtype=bool)
        while active.any():
            weight = new[active, h].sum()
            needed = total - remainder[active, h].sum()
            if not weight and abs(needed) > 1e-8:
                raise ValueError("Cannot normalize the schedule projection")
            factor = needed / weight if weight else 0.
            values = remainder[:, h] + factor * new[:, h]
            negative = active & (values < 0)
            if not negative.any():
                result[active, h] = values[active]
                break
            active[negative] = False
    if not np.allclose(result.sum(axis=0), live.sum(axis=0), rtol=0, atol=1e-7):
        raise ValueError("Annual dollar pools differ")
    return result


def draft_terms(league, quoted, board):
    """Separate the actual prospect dollars, including the end of each prior."""
    shares = json.loads((K / f'rookie_shares_{league}.json').read_text())['shares']
    named = board.set_index('player_id')
    if not named.index.is_unique or set(named.index) != set(quoted.index[quoted.prior_weight.notna()]):
        raise ValueError("Draft forecast universe differs from live")
    nfl = np.ones((len(quoted), len(om.YEARS)))
    draft = np.zeros_like(nfl)
    for i in np.flatnonzero(quoted.prior_weight.notna()):
        p = named.loc[quoted.index[i]]
        weight = quoted.prior_weight.iloc[i]
        if not 0 <= weight <= 1:
            raise ValueError("Inconsistent draft blend")
        # A player may have switched positions since his draft.
        share = shares[p.pos]['share']
        for j, col in enumerate(om.YEARS):
            year = int(col[1:])
            if year - p.draft_class < len(share):
                nfl[i, j] -= weight
                draft[i, j] = DOLLARS * weight * prospect_years.future(p, league, year, share)
    return nfl, draft


def paired(league, week, prices, panel, rate, beta, jobs, board):
    """Pair the two games fits on the current NFL model population only."""
    quoted = prices[prices.method == 'one'].set_index('player_id')
    players = panel[(panel.t == om.NOW) & (panel.h == 1)].set_index('player_id')
    if not quoted.index.is_unique or not players.index.is_unique:
        raise ValueError("Repeated NFL player")
    if set(players.index) != set(quoted.index) or not len(players):
        raise ValueError("Schedule player universe differs from live")
    ids = players.index.sort_values()
    players, quoted = players.loc[ids], quoted.loc[ids]
    if (not np.array_equal(players.pos, quoted.pos)
            or not np.array_equal(players.career, quoted.career_games)):
        raise ValueError("Schedule cutoff or player data differs from live")
    base, state = om.project(panel, league, with_fifth=True, jobs=jobs)
    base = base.loc[ids].to_numpy()
    state = state.loc[ids]
    counts = paired_games(panel, league, jobs).loc[ids]
    games, adjusted = counts.games.to_numpy(), counts.schedule_games.to_numpy()
    if (games <= 0).any() or not np.allclose(
            games[:, -1], state.survival * state.games_if_active, rtol=0, atol=1e-8):
        raise ValueError("Inconsistent incumbent exposure")
    # The survival and scoring heads are identical. Recompute the career
    # factor using the new conditional exposure in the fifth season.
    ratio = adjusted / games
    other = base * ratio
    shadow = state.assign(games_if_active=state.games_if_active * ratio[:, -1])
    old = nfl_value(league, base, state, players, rate, beta)
    new = nfl_value(league, other, shadow, players, rate, beta)
    nfl, draft = draft_terms(league, quoted, board)
    live = quoted[om.YEARS].to_numpy() * DOLLARS
    if np.any(live < draft - 1e-8):
        raise ValueError("The prospect component exceeds the blended value")
    # Protect the exact draft leg even if the NFL leg is pinned at zero.
    schedule = draft + fixed_pool(np.maximum(0, live - draft), old * nfl, new * nfl)
    arrays = dict(live=live, schedule=schedule, games=games, schedule_games=adjusted,
                  par=base, schedule_par=other)
    if any(v.shape != (len(ids), 5) or not np.isfinite(v).all() or (v < 0).any()
           for v in arrays.values()):
        raise ValueError("Invalid paired annual forecast")
    return dict(schema=1, league=league, season=om.NOW, week=week,
                years=[int(y[1:]) for y in om.YEARS],
                players={pid: {k: v[i].tolist() for k, v in arrays.items()}
                         for i, pid in enumerate(ids)})


def rebuild(league, week, path):
    """Use the same evidence, before any optional offseason starter cuts."""
    path = Path(path)
    prices = pd.read_csv(path, float_precision='round_trip')
    board = pd.read_csv(path.with_name('prospect_recent.csv'))
    panel, whole = om.panel(week, prices, expanded=True, prospects=board)
    panel = panel[(panel.g + panel.prev >= 4) |
                  ((panel.t == om.NOW) & panel.player_id.isin(board.player_id))]
    rate = om.rate(whole, league)
    return paired(league, week, prices, panel, rate, om.discounts(panel, league, rate),
                  om.starters(week), board)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('league', choices=om.RULE)
    cli.add_argument('csv', type=Path)
    cli.add_argument('week', help='NFL evidence week or auto')
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    if args.output.suffix != '.json' or args.output.resolve() == args.csv.resolve():
        cli.error("Give a separate JSON output path")
    week = nflweek.evidence_week(om.RAW, om.NOW) if args.week == 'auto' else int(args.week)
    record = rebuild(args.league, week, args.csv)
    args.output.write_text(json.dumps(record, allow_nan=False, separators=(',', ':')) + '\n')
    print(f"Schedule comparison {args.league} week {week}: {len(record['players'])} NFL players")


if __name__ == '__main__':
    main()
