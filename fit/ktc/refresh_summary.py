"""Checks a rebuilt trade check and says what changed since the last one, for the weekly refresh (refresh.sh).

Checks each league: enough players valued, KTC values for nearly all, the KTC curve fit on enough veterans, title odds
in a sane range. A failed check prints CHECK FAILED and exits 1, so the refresh stops before anything is published.

Then, for Colin: the data's dates; in each league his players whose 2027-31 title odds moved 1 point or more, the
league's five biggest moves (half a point or more), and players on or off his roster.

usage: python3 refresh_summary.py <previous roster_titles.json or -> <new roster_titles.json>
"""
import json
import os
import sys
from datetime import date


def day(v):
    return date.fromisoformat(v[:10]).strftime('%b %-d')


def check(N):
    bad = []
    for L in N['leagues']:
        pl = [p for p in L['players'] if p['p'] != 'PICK']
        valued = [p for p in pl if p.get('t5') is not None]
        withk = [p for p in pl if p.get('k') is not None]
        top = max((p['t5'] for p in valued), default=0)
        picks = [p for p in L['players'] if p['p'] == 'PICK' and p.get('t5') is not None]
        if len(valued) < 200:
            bad.append(f"{L['name']}: only {len(valued)} players valued")
        if len(withk) < 0.9 * len(pl):
            bad.append(f"{L['name']}: only {len(withk)} of {len(pl)} players with a KTC value")
        if not L.get('curve') or L['curve']['n'] < 200:
            bad.append(f"{L['name']}: the KTC curve has {L.get('curve', {}).get('n')} veterans")
        if not 5 <= top <= 60:
            bad.append(f"{L['name']}: top title odds {top}")
        if not picks:
            bad.append(f"{L['name']}: no picks valued")
    return bad


def main():
    prev_path, new_path = sys.argv[1:3]
    N = json.load(open(new_path))
    bad = check(N)
    if bad:
        print('CHECK FAILED: ' + '; '.join(bad))
        sys.exit(1)
    P = json.load(open(prev_path)) if prev_path != '-' and os.path.exists(prev_path) else None
    print(f"Trade check rebuilt {day(N['built'])}: NFL through week {N['week']}, rosters as of {day(N['asof'])}, "
          f"KTC as of {day(N['ktc_asof'])}.")
    if P is None:
        print('No earlier build to compare with.')
        return
    old_lg = {L['key']: L for L in P['leagues']}
    for L in N['leagues']:
        O = old_lg.get(L['key'])
        if O is None:
            continue
        me, name = L['me'], L['teams']
        was = {(p['n'], p['p']): p for p in O['players'] if p['p'] != 'PICK'}
        now = {(p['n'], p['p']): p for p in L['players'] if p['p'] != 'PICK'}
        mv = []
        for k, p in now.items():
            q = was.get(k)
            if q and p.get('t5') is not None and q.get('t5') is not None and abs(p['t5'] - q['t5']) >= 0.05:
                mv.append((p['t5'] - q['t5'], p, q))
        mine = sorted([m for m in mv if m[1]['o'] == me and abs(m[0]) >= 1], key=lambda m: -abs(m[0]))
        top = sorted([m for m in mv if abs(m[0]) >= 0.5], key=lambda m: -abs(m[0]))[:5]
        f = lambda m: f"{m[1]['n']} {m[2]['t5']:.1f} -> {m[1]['t5']:.1f}"
        print(f"{L['name']}:")
        print('  your players, 1+ point of 2027-31 title odds: ' + ('; '.join(map(f, mine)) if mine else 'none moved that much'))
        print('  biggest moves in the league: ' + ('; '.join(f"{f(m)} ({name[m[1]['o']]})" for m in top) if top else 'no player moved half a point'))
        on = sorted(p['n'] for k, p in now.items() if p['o'] == me and (k not in was or was[k]['o'] != me))
        off = sorted(q['n'] for k, q in was.items() if q['o'] == me and (k not in now or now[k]['o'] != me))
        if on or off:
            print('  your roster: ' + '; '.join(x for x in (('added ' + ', '.join(on)) if on else '', ('gone ' + ', '.join(off)) if off else '') if x))


if __name__ == '__main__':
    main()
