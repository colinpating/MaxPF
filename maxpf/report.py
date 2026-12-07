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


def _r3(x):
    return round(float(x), 3)


def _record(w, l, t=0):
    return f'{int(w)}-{int(l)}' + (f'-{int(t)}' if t else '')


def standings(L, res):
    """The standings as they stand: Sleeper's record and points for through the last week scored, the week under way's
    points so far (its final games), who each team still plays and its playoff chance. In Sleeper's order: wins, then
    points for (team indexes into L.teams)."""
    live = L.sim.live.get(L.live_week) if L.live_week else None
    left = {i: [] for i in range(len(L.teams))}
    for w in L.sim.reg_weeks:
        for x, y in L.sim.schedule.get(w, []):
            left[x].append({'week': w, 'opp': y})
            left[y].append({'week': w, 'opp': x})
    order = sorted(range(len(L.teams)), key=lambda i: (-(L.teams[i].wins + 0.5 * L.teams[i].ties), -L.teams[i].pf))
    return [{'i': i, 'record': _record(L.teams[i].wins, L.teams[i].losses, L.teams[i].ties), 'pf': round(L.teams[i].pf, 2),
             'now': round(float(live[0][i]), 2) if live else None, 'left': left[i],
             'playoffs': _r3(res.playoffs[:, i].mean())} for i in order]


def _swings(mask, t, res, skip, top, min_swing, z):
    """Within the simulations in mask, the other games whose result moves team t's playoff chance most: the chance if
    team a wins and if team b wins. A game counts if the gap is at least min_swing and z standard errors, so the list
    isn't simulation noise, and both results happen often enough to tell."""
    po = res.playoffs[:, t]
    floor = max(30, 0.02 * mask.sum())
    out = []
    for k, (w, a, b, aw, tie) in enumerate(res.games):
        if k in skip:
            continue
        ma, mb = mask & aw, mask & ~aw & ~tie
        na, nb = int(ma.sum()), int(mb.sum())
        if na < floor or nb < floor:
            continue
        pa, pb = float(po[ma].mean()), float(po[mb].mean())
        se = np.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
        if abs(pa - pb) >= max(min_swing, z * se):
            out.append({'g': k, 'p_a': _r3(pa), 'p_b': _r3(pb), 'share_a': _r3(na / (na + nb))})
    out.sort(key=lambda x: -abs(x['p_a'] - x['p_b']))
    return out[:top]


def playoff_scenarios(L, res, max_path=3, top=4, min_swing=0.03, z=3.0, min_share=0.005):
    """What decides each team's playoff chances, from the simulated seasons, for every team with a chance between 0.5%
    and 99.5%. Its own results: each way its remaining games can go (or how many it wins, when more than max_path are
    left), how often that happens and its playoff chance then; and within each, the other games whose result moves
    that chance most. Standings ties go to points for, as Sleeper breaks them, so a team can win and still miss.
    Returns {'games': [{week, a, b, p_a, live?}], 'teams': {team index: {p, own: [game indexes], rows, other}}}: rows
    as {path: [won each own game] or None, wins, of, record, share, p, games: [{g, p_a, p_b, share_a}]}, other the share
    of simulations in paths too rare to show (team and game indexes into L.teams and games)."""
    G = res.games
    live = L.sim.live.get(L.live_week) if L.live_week else None
    games = []
    for w, a, b, aw, tie in G:
        g = {'week': w, 'a': a, 'b': b, 'p_a': _r3(aw.mean())}
        if live is not None and w == L.live_week:
            done, todo = live
            g['live'] = {'a': round(float(done[a]), 2), 'b': round(float(done[b]), 2),
                         'a_left': int(len(todo[a])), 'b_left': int(len(todo[b]))}
        games.append(g)
    teams = {}
    for t, team in enumerate(L.teams):
        p = float(res.playoffs[:, t].mean())
        if not 0.005 <= p <= 0.995:
            continue
        own = [k for k, g in enumerate(G) if t in (g[1], g[2])]
        won = np.stack([G[k][3] if G[k][1] == t else ~G[k][3] & ~G[k][4] for k in own], 1) if own else np.zeros((res.n_sims, 0), bool)
        if len(own) <= max_path:
            code = (won * (1 << np.arange(len(own)))).sum(1)
            groups = [(code == c, [bool(c >> j & 1) for j in range(len(own))]) for c in range(1 << len(own))]
        else:
            nw = won.sum(1)
            groups = [(nw == k, None) for k in range(len(own) + 1)]
        rows, other = [], 0.0
        for j, (mask, path) in enumerate(groups):
            share = float(mask.mean())
            k = sum(path) if path is not None else j
            if share < min_share:
                other += share
                continue
            pr = float(res.playoffs[mask, t].mean())
            rows.append({'path': path, 'wins': k, 'of': len(own), 'share': _r3(share), 'p': _r3(pr),
                         'record': None if L.sim.median_win else _record(team.wins + k, team.losses + len(own) - k, team.ties),
                         'games': _swings(mask, t, res, set(own), top, min_swing, z) if 0.005 <= pr <= 0.995 else []})
        rows.sort(key=lambda r: (-r['wins'], [not x for x in (r['path'] or [])]))
        teams[t] = {'p': _r3(p), 'own': own, 'rows': rows, 'other': _r3(other)}
    return {'games': games, 'teams': teams}


def scenario_lines(L, sc, t):
    """Team t's playoff scenarios as lines of text (the app and the command line)."""
    T = sc['teams'].get(t)
    if T is None:
        return []
    names = [x.name for x in L.teams]
    G = sc['games']
    pct = lambda p: '>99%' if p >= 0.995 else '<1%' if 0 < p < 0.005 else f'{p:.0%}'
    out = []
    for r in T['rows']:
        if r['path'] is not None:
            what = ', '.join(f"{'win' if won else 'lose'} wk {G[k]['week']}" for k, won in zip(T['own'], r['path']))
            what = what[:1].upper() + what[1:]
        else:
            what = f"Win {r['wins']} of {r['of']}"
        rec = f" ({r['record']})" if r['record'] else ''
        out.append(f"{what}{rec}: playoffs {pct(r['p'])}, {pct(r['share'])} of simulations")
        for s in r['games']:
            g = G[s['g']]
            good, bad, pg, pb = (g['a'], g['b'], s['p_a'], s['p_b']) if s['p_a'] >= s['p_b'] else (g['b'], g['a'], s['p_b'], s['p_a'])
            out.append(f"    wk {g['week']}: {names[good]} over {names[bad]}: {pct(pg)} (if {names[bad]} wins: {pct(pb)})")
    if T['other'] >= 0.0005:
        out.append(f"Other paths: {pct(T['other'])} of simulations, too few to show.")
    return out
