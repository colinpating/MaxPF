"""Whether and how to tank (Dec 12, 2026; Colin: MaxPF "is for figuring out if I should tank or not and how best to
tank").

MaxPF is the best lineup in hindsight, so benching players doesn't lower it: only a roster without them does. For each
of the manager's players, the season is simulated again with him gone (no games; next season the waiver floor fills
in as usual), on the same random draws as the roster as it stands, so the two runs differ only by him. What changes:

- MaxPF, and the points the lineups he'd really start score (points for): a player who rarely starts can still post
  the bench weeks MaxPF counts, so selling him lowers MaxPF while the real lineup barely changes;
- the slots of the draft and with them what the picks the manager owns in it are worth, in the value points KTC Redux
  gives each spot (fit/ktc/current/pick_values.json: a pick's seasons inside the next five seasons, discounted annually at 8%,
  as on that page), whichever team they came from;
- his team's chance of winning the title that season, from the same simulated seasons.

Net = pick value gained - title odds lost that season. One percentage point of first prize equals $37.
Only pick gains include ancillary prizes. The lost side remains a title-only cost. It prices only the season he'd miss: selling him for a return
worth his later seasons (KTC Redux's trade box checks that) keeps the rest even. It assumes whatever comes back doesn't
score that season, as with picks and prospects.

The ladder then sells players together, the ones whose sale costs the fewest real points per point of MaxPF first,
simulating each step again: as a team falls out of contention its title odds can't fall much further while its slot
keeps improving, so a tank's worth isn't the sum of single sales.

Kickers and defenses are left out: they carry no trade value and a lineup without one isn't a real option.
"""
import json
import os

import numpy as np

from .sim import Player

DISCOUNT = 0.08            # same annual rate as fit/ktc/recal.py
SELLABLE = ('QB', 'RB', 'WR', 'TE')
PICK_VALUES = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'fit', 'ktc', 'current', 'pick_values.json')


def spot_values(path, fmt, season, *, first=None):
    """Value points of each spot (round-major, 1.01 first) in `season`'s rookie draft as KTC Redux values them: the spot's
    seasons inside the five-year window, discounted from its first year. None if the file or that draft isn't there."""
    if not path or not os.path.exists(path):
        return None
    D = json.load(open(path)).get('sf' if fmt.get('superflex') else '1qb') or {}
    spots = D.get(f'spots_{season}')
    if not spots:
        return None
    # A stale second-draft table must never become the new first draft.
    drafts = sorted(int(k[6:]) for k in D if k.startswith('spots_') and k[6:].isdigit())
    if first is None:
        first = drafts[0]
    if drafts != [first, first + 1]:
        return None
    lag = season - first
    return np.array([sum(r[h] * (1 + DISCOUNT) ** -(h + lag) for h in range(len(r)) if 0 <= h + lag < 5) for r in spots])


def _valued_rounds(L, vals):
    """Rounds of the draft that KTC Redux values (its pick values can cover fewer rounds than the league drafts)."""
    return 0 if vals is None else min(L.draft_rounds, len(vals) // len(L.teams))


def owned_value(L, slot, me, season, vals):
    """(n_sims,) value points of the picks `me` owns in `season`'s draft, at the slots their original teams drew."""
    T = len(L.teams)
    snake = getattr(L, 'draft_type', 'linear') == 'snake'
    v = np.zeros(slot.shape[0])
    if vals is None:
        return v
    for rd in range(1, _valued_rounds(L, vals) + 1):
        for o in range(T):
            if L.picks.get((season, rd, o), o) == me:
                x = T + 1 - slot[:, o] if snake and rd % 2 == 0 else slot[:, o]
                v += vals[(rd - 1) * T + x - 1]
    return v


def gone(p):
    """The same player with no games (the column stays, so everyone else's random draws stay put)."""
    return Player(**{**p.__dict__, 'level': 0.0, 'p_lost': 1.0, 'draws': None if p.draws is None else np.zeros_like(p.draws)})


def _measure(L, r, me, season, vals):
    return {'pv': owned_value(L, r.slot, me, season, vals), 'title': 100.0 * (r.place[:, me] == 1),
            'maxpf': r.maxpf[:, me].astype(float), 'pf': r.pf[:, me].astype(float), 'slot': r.slot[:, me].astype(float),
            'playoffs': r.playoffs[:, me].astype(float)}


def _state(m):
    return {'exp_pick': round(float(m['slot'].mean()), 2), 'p1': round(float((m['slot'] == 1).mean()), 3),
            'top3': round(float((m['slot'] <= 3).mean()), 3), 'playoffs': round(float(m['playoffs'].mean()), 3),
            'title': round(float(m['title'].mean()), 2), 'maxpf': round(float(m['maxpf'].mean()), 1),
            'pf': round(float(m['pf'].mean()), 1), 'pick_value': round(float(m['pv'].mean()), 2)}


def _diff(m, m0):
    """Changes from the roster as it stands, each a paired mean over the simulated seasons with its standard error:
    maxpf and pf lost (points), slot (+ = later), gain (pick value), lost (title odds), net = gain - lost."""
    n = len(m0['pv'])
    se = lambda x: round(float(x.std() / np.sqrt(n)), 2)
    d = {'maxpf': m0['maxpf'] - m['maxpf'], 'pf': m0['pf'] - m['pf'], 'gain': m['pv'] - m0['pv'], 'lost': m0['title'] - m['title']}
    net = d['gain'] - d['lost']
    return {'maxpf': round(float(d['maxpf'].mean()), 1), 'pf': round(float(d['pf'].mean()), 1), 'pf_se': se(d['pf']),
            'slot': round(float((m['slot'] - m0['slot']).mean()), 2), 'playoffs': round(float((m['playoffs'] - m0['playoffs']).mean()), 3),
            'gain': round(float(d['gain'].mean()), 2), 'gain_se': se(d['gain']), 'lost': round(float(d['lost'].mean()), 2),
            'lost_se': se(d['lost']), 'net': round(float(net.mean()), 2), 'net_se': se(net)}


def sell_list(L, players, me, run, season, pick_values=PICK_VALUES, ladder=24, waiver_ids=()):
    """The sell list and the ladder for team `me`. run(players) -> sim.Result for the season (the same seed every call);
    season: the draft whose picks it moves. waiver_ids: the team's waiver-floor players (next season), tried as one more
    lever: not making those pickups. One pick point and one percentage point of first prize both represent $37."""
    if me is None:
        return {}
    vals = spot_values(pick_values, L.format, season, first=L.season + 1)
    if vals is None:
        # No advice based on zero-priced picks during the handoff between refreshes.
        return {}
    m0 = _measure(L, run(players), me, season, vals)
    rows = []
    for k, p in enumerate(players):
        if p.owner != me or p.pos not in SELLABLE or p.nfl_team in ('WAIVER', 'ROOKIE') or p.draws is not None:
            continue
        q = list(players)
        q[k] = gone(p)
        rows.append({'pid': p.pid, 'player': p.name, 'pos': p.pos, 'level': round(p.level, 1),
                     **_diff(_measure(L, run(q), me, season, vals), m0)})
    rows.sort(key=lambda z: -z['gain'])
    skip = None
    if waiver_ids:
        q = [gone(p) if p.pid in waiver_ids else p for p in players]
        skip = _diff(_measure(L, run(q), me, season, vals), m0)
    # the ladder: real points lost per point of MaxPF, cheapest first, among sales that move the pick
    cand = [z for z in rows if z['maxpf'] >= 5 and z['gain'] > 2 * z['gain_se']]
    cand.sort(key=lambda z: (max(z['pf'], 0.0) / z['maxpf'], -z['maxpf']))
    steps, q, ids = [], list(players), {p.pid: i for i, p in enumerate(players)}
    for z in cand[:ladder]:
        if steps and steps[-1]['p1'] >= 0.99:            # the top pick nearly every time: nothing left to gain
            break
        q[ids[z['pid']]] = gone(q[ids[z['pid']]])
        m = _measure(L, run(q), me, season, vals)
        d = _diff(m, m0)
        steps.append({'add': z['player'], 'pos': z['pos'], **_state(m), 'maxpf_cut': d['maxpf'], 'pf_cut': d['pf'],
                      **{k: d[k] for k in ('gain', 'gain_se', 'lost', 'lost_se', 'net', 'net_se')}})
    T = len(L.teams)
    rounds = _valued_rounds(L, vals)
    owned = [{'round': rd, 'from': L.teams[o].name, 'own': o == me} for rd in range(1, rounds + 1) for o in range(T)
             if L.picks.get((season, rd, o), o) == me]
    away = [{'round': rd, 'owner': L.teams[L.picks.get((season, rd, me), me)].name} for rd in range(1, rounds + 1)
            if L.picks.get((season, rd, me), me) != me]
    return {'season': season, 'valued': vals is not None, 'base': _state(m0), 'rows': rows, 'ladder': steps,
            'skip_waivers': skip, 'owned': owned, 'own_elsewhere': away}
