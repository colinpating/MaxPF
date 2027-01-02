"""Actual rookie draft labels for the Sleeper peer replay, isolated from forecasts.

Set private C and S as in peer_sample. Run python -m fit.peer_drafts --collect
once, then use the offline readers. No team, league or owner IDs are printed.
"""
import argparse
from collections import Counter
import gzip
import json

from fit.peer_sample import api, cached


def _draft(a):
    """Identify the target year's completed draft following the frozen winter."""
    if not a.get('previous_league_id') or a.get('previous_league_id') == '0':
        raise ValueError('Missing prior winter')
    drafts = [d for d in cached(a['league_id'], 'drafts') or []
              if d.get('league_id') == a['league_id'] and d.get('season') == a['season']
              and d.get('sport') == 'nfl' and d.get('status') == 'complete']
    if len(drafts) != 1 or not a.get('draft_id') or drafts[0].get('draft_id') != a['draft_id']:
        raise ValueError('Missing or ambiguous target draft')
    info = drafts[0]['settings']
    if (info.get('teams') != 12 or drafts[0].get('type') != 'linear'
            or info.get('rounds') != a['settings']['draft_rounds']
            or info.get('player_type') not in (0, 1)):
        raise ValueError('Unexpected draft format')
    return drafts[0]


def _classify(draft, picks, winter_ids):
    """Never count a redrafted winter veteran twice. Check the unfiltered slots first."""
    rounds = draft['settings']['rounds']
    expected = 12 * rounds
    if not picks or sorted(p.get('pick_no', 0) for p in picks) != list(range(1, expected + 1)):
        raise ValueError('Incomplete or duplicate draft slots')
    chosen, pool, rookies = set(), {}, {}
    for p in picks:
        pid, rd = p.get('player_id'), p.get('round')
        meta = p.get('metadata') or {}
        exp = str(meta.get('years_exp'))
        if (p.get('draft_id') != draft['draft_id'] or p.get('is_keeper')
                or rd != (p['pick_no'] - 1) // 12 + 1
                or not pid or pid == '0' or pid != meta.get('player_id') or pid in chosen
                or meta.get('position') not in ('QB', 'RB', 'WR', 'TE') or not exp.isdecimal()):
            raise ValueError('Unverified draft selection')
        chosen.add(pid)
        if not int(exp):
            if pid in winter_ids:
                raise ValueError('Rookie already present on a winter roster')
            rookies[pid] = rd
        if pid not in winter_ids:
            pool[pid] = rd
    return pool, rookies, dict(rounds=rounds, picks=expected, rookies=len(rookies),
                              veterans=expected - len(rookies), overlap=expected - len(pool))


def draft_audit(a, winter_ids):
    """Return all new picks by round, the zero-experience subset and coverage counts.

    Use each player's experience recorded at this draft. Today's player
    directory would incorrectly classify most historical rookies as veterans.
    """
    draft = _draft(a)
    path = api.cache('draft/' + draft['draft_id'] + '/picks')
    if not path.is_file():
        raise ValueError('Missing draft picks')
    return _classify(draft, json.loads(gzip.decompress(path.read_bytes())), winter_ids)


def draft_pool(a, winter_ids):
    """Map each drafted player outside the winter pool to the actual round."""
    return draft_audit(a, winter_ids)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--collect', action='store_true', help='Fill missing public draft responses')
    args = ap.parse_args()
    d = api.recall('discovery')
    for name in ('peer_panel', 'peer_five'):
        ids = api.recall(name)
        if args.collect:
            api.batch([f'league/{i}/drafts' for i in ids])
            api.batch(['draft/' + _draft(d[i])['draft_id'] + '/picks' for i in ids])
        totals = Counter()
        for i in ids:
            prior = d[i]['previous_league_id']
            winter = {pid for m in cached(prior, 'matchups/17') for pid in m['players']}
            _, _, flags = draft_audit(d[i], winter)
            totals.update(flags)
            totals['mixed'] += int(flags['veterans'] > 0)
            totals['rounds_changed'] += int(flags['rounds'] != d[prior]['settings']['draft_rounds'])
        print(name, len(ids), dict(totals))


if __name__ == '__main__':
    main()
