"""Tables for the app and the command line."""
import numpy as np
import pandas as pd


def summary(L, res):
    """One row per team: banked and projected MaxPF, playoff chance, pick odds."""
    sp = res.slot_probs()
    T = len(L.teams)
    rows = []
    for i, t in enumerate(L.teams):
        mp = res.maxpf[:, i]
        owner = L.picks.get((L.season + 1, 1, i))
        rows.append({
            'Team': t.name,
            'Exp pick': round(float(res.slot[:, i].mean()), 2),
            'Pick 1': round(float(sp[i, 0]), 3),
            'Top 3': round(float(sp[i, :3].sum()), 3),
            'Playoffs': round(float(res.playoffs[:, i].mean()), 3),
            'Proj MaxPF': round(float(mp.mean()), 1),
            'Range (10-90%)': f"{np.percentile(mp, 10):,.0f}-{np.percentile(mp, 90):,.0f}",
            'MaxPF so far': round(t.banked_maxpf, 1),
            'Record': f"{int(t.wins)}-{int(t.losses)}" + (f"-{int(t.ties)}" if t.ties else ''),
            '1st owned by': L.teams[owner].name if owner is not None else '',
        })
    return pd.DataFrame(rows).sort_values('Exp pick').reset_index(drop=True)


def slot_table(L, res):
    sp = res.slot_probs()
    df = pd.DataFrame(sp, columns=[str(k + 1) for k in range(sp.shape[1])])
    df.insert(0, 'Team', [t.name for t in L.teams])
    df['_exp'] = res.slot.mean(0)
    return df.sort_values('_exp').drop(columns='_exp').reset_index(drop=True)


def week_grid(L, res):
    """Each team's MaxPF in every regular-season week. Weeks played: rebuilt from Sleeper's weekly player points
    (Sleeper reports Max PF only as a season total). Weeks left: the simulations' average, byes and injuries in it.
    A week under way (L.live_week) is among the weeks left, its final games as scored.
    Returns (weeks, weeks played, (n_teams, n_weeks) array)."""
    played = sorted(w for w in L.week_maxpf if w <= L.reg_end)
    left = [w for w in L.sim.reg_weeks if w not in L.week_maxpf]
    cols = [np.asarray(L.week_maxpf[w], float) for w in played]
    cols += [res.week_maxpf[:, L.sim.weeks.index(w)] for w in left]
    grid = np.stack(cols, 1) if cols else np.zeros((len(L.teams), 0))
    return played + left, played, grid


VIEWS = ('week', 'total', 'rank')


def weekly_table(L, res, view='week'):
    """One row per team, one column per regular-season week, lowest projected MaxPF first. view: 'week' (MaxPF that
    week), 'total' (season total through that week; weeks left run on from Sleeper's own total, as the projection does)
    or 'rank' (1 = the league's highest MaxPF that week). Projected weeks' columns, the week under way's included, are in
    df.attrs['proj_cols']."""
    weeks, played, g = week_grid(L, res)
    banked = np.array([t.banked_maxpf for t in L.teams])
    k = len(played)
    if view == 'total':
        out = np.cumsum(g, 1)
        out[:, k:] = banked[:, None] + np.cumsum(g[:, k:], 1)
    elif view == 'rank':
        out = (-g).argsort(0).argsort(0) + 1
    else:
        out = g
    live = getattr(L, 'live_week', None)
    cols = [f'Wk {w}' if w in played else f'Wk {w} (live)' if w == live else f'Wk {w} (proj)' for w in weeks]
    df = pd.DataFrame(np.round(out, 1) if view != 'rank' else out, columns=cols)
    df.insert(0, 'Team', [t.name for t in L.teams])
    df['So far'] = banked.round(1)
    df['Proj MaxPF'] = res.maxpf.mean(0).round(1)
    df = df.sort_values('Proj MaxPF').reset_index(drop=True)
    df.attrs['proj_cols'] = cols[k:]
    return df
