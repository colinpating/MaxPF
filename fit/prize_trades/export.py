"""Score only the same-release, reviewed Finder universe and package shortlist."""
from pathlib import Path
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fit.prize_trades.engine import RATE, sample
from fit.prize_trades.play import play

PATHS = 32768


def pool(rows, slots, h):
    """Pre-fill fixed positions. Leave future picks to compete in the simulation."""
    groups = {k: [] for k in ('QB', 'RB', 'WR', 'TE', 'PICK')}
    for pos, value in rows:
        groups[pos].append(value)
    total = 0.
    for pos, values in groups.items():
        values.sort(reverse=True)
        count = slots.get(pos, 0)
        total += sum(values[:count])
        del values[:count]
    flex = slots['FLEX']
    qb = groups.pop('QB')
    skills = sum(groups.values(), [])
    if slots['SFLEX']:
        if qb and qb[0] >= .1 * 37 * (1 + RATE)**h:
            total += qb.pop(0)
        else:
            # Only one QB can fill the unrestricted fallback. Choosing
            # the best FLEX + 1 from skill players and that QB is equivalent.
            flex += 1
            if qb:
                skills.append(qb.pop(0))
    return [total, flex, *sorted(skills + [0.] * 8, reverse=True)[:8], *(qb + [0.] * 4)[:4]]


def draft(assets, years):
    """Index a draft by original team and route the result to the current owner."""
    rights = {(e, r, t): t for e in range(3, 6) for r in range(5) for t in range(12)}
    for a in assets:
        if a['p'] != 'PICK':
            continue
        e = years.index(a['season'])
        if not e:
            continue
        key = (e, a['rd'] - 1, a['frm'])
        if e > 2 or not 0 <= key[1] < 5 or not 0 <= key[2] < 12 or key in rights:
            raise ValueError("Duplicated or unsupported draft slot")
        rights[key] = a['o']
    if len(rights) != 300:
        raise ValueError("Missing future pick")
    return rights


def pack(rights, target):
    # Store incoming picks by season and team. Keep terminal credit separate.
    for (entry, rd, origin), owner in rights.items():
        for h in range(entry, 5):
            q = target[h, owner]
            if q[0] >= 42:
                raise ValueError("Too many draft rights")
            k = 3 * q[0] + 1
            q[k:k+3] = entry, rd, origin
            q[0] += 1
        q = target[entry-1, owner, 128:]
        k = 2 * q[0] + 1
        q[k:k+2] = rd, origin
        q[0] += 1


def inputs(folder, L, season, swaps):
    sf = L['key'] == 'sf'
    if (season['playoff_teams'], season['reg_end'], season['draft_rounds'], season['fifth_winner_first'],
        L['disc'], L['lineup'], len(L['teams'])) != (6, 14, 5, True, RATE,
        dict(QB=1, RB=2, WR=2, TE=1, FLEX=3 if sf else 2, SFLEX=int(sf)), 12):
        raise ValueError("Recheck league format before estimating prizes")
    assets, years, me = L['players'], L['years'], L['me']
    raw = play(folder, L, season)
    # Reapply the career weighting only for valuing continuation. The price
    # export rounds at two decimal places. Keep its cent-level precision.
    prices = [[v * (1 + RATE)**h for h, v in enumerate(p.get('t') or [0.] * 5)] for p in assets]
    published = json.loads((folder/'pick_values.json').read_text())[L['key']]
    curves = np.array([published['spots_' + str(y)] for y in (years[1], *([years[2]] * 4))])
    curves = curves.reshape(5, 5, 12, 5) * 37
    base = draft(assets, years)
    n = len(swaps) + 1
    plain = np.zeros((n, 5, 12, 14))
    weighted = np.zeros_like(plain)
    rights = np.zeros((n, 5, 12, 256), np.int32)
    owners = [a['o'] for a in assets]
    partners = []
    for j, pair in enumerate([None, *swaps]):
        owner = owners.copy()
        current = base.copy()
        if pair:
            give, get = pair
            partner = owner[get[0]]
            if (not give or partner == me or len(set(give + get)) != len(give + get)
                    or any(owner[i] != me for i in give) or any(owner[i] != partner for i in get)):
                raise ValueError("Invalid comparison identity")
            partners.append(partner)
            for i in give + get:
                a = assets[i]
                owner[i] = me if i in get else partner
                if a['p'] == 'PICK' and a['season'] != years[0]:
                    current[years.index(a['season']), a['rd']-1, a['frm']] = owner[i]
            plain[j], weighted[j] = plain[0], weighted[0]
        pack(current, rights[j])
        for team in ([me, partner] if pair else range(12)):
            indices = [i for i, a in enumerate(assets) if owner[i] == team and
                       (a['p'] != 'PICK' or a['season'] == years[0])]
            for h in range(5):
                for table, values in ((plain, raw), (weighted, prices)):
                    rows = [(assets[i]['p'], 37 * values[i][h]) for i in indices]
                    table[j, h, team] = pool(rows, L['lineup'], h)
    return partners, dict(pools=plain, sf=sf, rights=rights, curves=curves, weighted=weighted)


def project(folder, league, season, swaps, paths=PATHS, **options):
    partners, arrays = inputs(folder, league, season, swaps)
    means, se = sample(**arrays, paths=paths, **options)
    delta = means - means[:1]
    me = league['me']
    result = []
    for row, them in enumerate(partners, 1):
        x, y, z = delta[row, me]
        data = dict(us=x+y+z, them=delta[row, them].sum(), se=se[row, me],
                    otherSe=se[row, them], finish=x, weekly=y, tail=z)
        result.append({k: round(float(v), 2) for k, v in data.items()})
    return dict(method='paired-v1', paths=paths, rate=RATE, primary='lineup', years=5), result


if __name__ == '__main__':
    folder, latest = map(Path, sys.argv[1:])
    league, swaps = json.load(sys.stdin)
    season, = (s for s in json.loads(latest.read_text())['leagues'] if s['teams'] == league['teams'])
    print(json.dumps(project(folder, league, season, swaps), allow_nan=False))
