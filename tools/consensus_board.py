"""Consensus rookie board for next season's rookie draft, by format, from published dynasty rookie rankings and mocks.

The next-season simulation drafts rookies in this order, with some shuffle. Each source counts once in its format
(superflex or 1QB), and a player's consensus is his average spot across that format's sources. A list that stops
before reaching him (a 24-pick mock, say) counts him just past its end, or at his consensus if that's later, so a short
list neither helps nor hurts players it doesn't reach. A list that mixes draft classes (KeepTradeCut's devy values)
keeps only players from this class, renumbered. Players no source in a format ranks go after the ranked ones.

A rookie's year-one level comes from his NFL draft slot. Until the NFL draft, that's his projected slot from the NFL
prospect model's board (data/prospect_model_<year>.csv, its consensus big-board rank). For players the model doesn't
have, it's estimated from his place among his position in the dynasty consensus, fitted on players on both lists.

The NFL prospect model's tools/export_mocks.py applies the same rule, tie-breaks included, to the same lists for its 2027
class tab (since Nov 30, 2026), so the two orders match; a change to the rule here belongs there too.

usage: python3 -I tools/consensus_board.py <year>
reads data/rookies_<year>_consensus_sources.csv (copied from the prospect model's boards/dynasty_mocks_<year>.json by
tools/export_rookies.py) and data/prospect_model_<year>.csv; writes data/rookies_<year>.csv
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
sys.path.insert(0, ROOT)
from maxpf.usage import _norm

# same player, different spellings across sources
ALIAS = {'gio lopez': 'giovanni lopez', 'conner weigman': 'connor weigman', 'daylan smothers': 'hollywood smothers'}
FORMATS = {'sf': 'superflex', '1qb': '1QB'}


def key(name):
    k = _norm(name)
    return ALIAS.get(k, k)


def consensus(lists, universe):
    """lists: {source: {key: rank}}. Average rank over sources, a missing rank counted as max(list length + 1,
    the player's own consensus), solved by iterating. Returns (average, number of lists that rank him, standard
    deviation of the ranks the lists give him)."""
    keys = list(universe)
    S = list(lists)
    R = np.full((len(keys), len(S)), np.nan)
    idx = {k: i for i, k in enumerate(keys)}
    for j, s in enumerate(S):
        for k, r in lists[s].items():
            R[idx[k], j] = r
    n = np.array([len(lists[s]) for s in S], float)
    seen = ~np.isnan(R)
    m = seen.sum(1)
    c = np.where(m > 0, np.where(seen, R, 0).sum(1) / np.maximum(m, 1), n.max() + 1)
    for _ in range(500):
        filled = np.where(seen, R, np.maximum(n[None, :] + 1, c[:, None]))
        c_new = filled.mean(1)
        if np.max(np.abs(c_new - c)) < 1e-9:
            break
        c = c_new
    spread = np.array([np.std(R[i, seen[i]], ddof=1) if m[i] > 1 else np.nan for i in range(len(keys))])
    return pd.Series(c, keys), pd.Series(m, keys), pd.Series(spread, keys)


def main(year, root=ROOT):
    src = pd.read_csv(os.path.join(root, 'data', f'rookies_{year}_consensus_sources.csv'), dtype={'classes': str})
    pm = pd.read_csv(os.path.join(root, 'data', f'prospect_model_{year}.csv'))
    src['key'] = src.player.map(key)
    pm['key'] = pm.player.map(key)
    assert not pm.key.duplicated().any(), pm[pm.key.duplicated()]

    # this class: anyone on a list for this class only, or on the prospect model's board
    in_class = set(src.loc[src.classes == str(year), 'key']) | set(pm.key)
    dropped = sorted(set(src.loc[src.classes != str(year), 'player'][~src.key.isin(in_class)]))
    src = src[src.key.isin(in_class)].copy()
    src = src.sort_values(['source', 'rank']).drop_duplicates(['source', 'key'])
    src['rank'] = src.groupby('source').cumcount() + 1                 # renumber after dropping other classes

    # one row per player: name and college from the prospect model when it has him, else the commonest spelling
    pmi = pm.set_index('key')
    info = src.groupby('key').agg(player=('player', lambda s: s.mode().iloc[0]), pos=('pos', lambda s: s.mode().iloc[0]))
    info = pd.concat([info, pmi.loc[~pmi.index.isin(info.index), ['player', 'pos']]])
    on_pm = info.index.isin(pmi.index)
    for k in info.index[on_pm]:
        if pmi.at[k, 'pos'] != info.at[k, 'pos']:
            print(f'position differs for {info.at[k, "player"]}: sources {info.at[k, "pos"]}, prospect model {pmi.at[k, "pos"]}; using the model')
    info.loc[on_pm, ['player', 'pos']] = pmi.loc[info.index[on_pm], ['player', 'pos']].values
    info['college'] = pmi.college.reindex(info.index)

    out = info.copy()
    for f in FORMATS:
        d = src[src.format == f]
        lists = {s: dict(zip(g.key, g['rank'])) for s, g in d.groupby('source')}
        c, k_lists, spread = consensus(lists, out.index)
        out[f'avg_{f}'] = c.round(2)
        out[f'lists_{f}'] = k_lists
        out[f'spread_{f}'] = spread.round(1)
    # order: consensus average; unranked in a format go after the ranked, by the other format then the prospect model
    for f, other in (('sf', '1qb'), ('1qb', 'sf')):
        pv = pmi['value_sf' if f == 'sf' else 'value_1qb'].reindex(out.index).fillna(-1)
        ranked = out[f'lists_{f}'] > 0
        tail_other = np.where(out[f'lists_{other}'] > 0, out[f'avg_{other}'], np.inf)
        order = pd.DataFrame({'unranked': ~ranked, 'avg': np.where(ranked, out[f'avg_{f}'], 0), 'lists': -out[f'lists_{f}'],
                              'other': np.where(ranked, 0, tail_other), 'pv': -pv}, index=out.index)
        order = order.sort_values(['unranked', 'avg', 'lists', 'other', 'pv'])
        out.loc[order.index, f'rank_{f}'] = np.arange(1, len(order) + 1)
        out[f'rank_{f}'] = out[f'rank_{f}'].astype(int)

    # NFL draft slot: the prospect model's projection, else estimated from the player's place at his position
    out['proj_pick'] = pmi.proj_pick.reindex(out.index)
    out['nfl_slot'] = np.where(out.proj_pick.notna(), 'prospect model', 'estimated')
    # his place at his position: in each format among the players it ranks, averaged over the formats that rank him
    pr = pd.DataFrame(index=out.index)
    for f in FORMATS:
        r = out[out[f'lists_{f}'] > 0]
        pr[f] = r.groupby('pos')[f'avg_{f}'].rank(method='first')
    out['_pos_rank'] = pr.mean(axis=1)
    fits = {}
    for pos, g in out[out._pos_rank.notna()].groupby('pos'):
        have = g.proj_pick.notna()
        x, y = np.log(g._pos_rank[have]), np.log(g.proj_pick[have])
        b, a = np.polyfit(x, y, 1) if have.sum() >= 3 else (0.0, float(np.log(g.proj_pick[have].median())))
        fits[pos] = (a, b, int(have.sum()))
        miss = g.index[~have]
        out.loc[miss, 'proj_pick'] = np.clip(np.exp(a + b * np.log(g._pos_rank[miss])), 1, 260).round()
    out = out.drop(columns='_pos_rank')
    assert out.proj_pick.notna().all(), out[out.proj_pick.isna()]

    dates = sorted(src.date.unique())
    names = sorted({s.split(' ')[0] if not s.startswith(('Draft', 'Dynasty')) else ' '.join(s.split(' ')[:2]) for s in src.source})
    label = (f"consensus of {src.source.nunique()} published dynasty rookie rankings and mocks "
             f"({', '.join(names)}; {pd.Timestamp(dates[0]):%b %-d} to {pd.Timestamp(dates[-1]):%b %-d, %Y})")
    out['source'] = label
    cols = ['player', 'pos', 'college', 'proj_pick', 'nfl_slot', 'rank_sf', 'rank_1qb', 'avg_sf', 'avg_1qb',
            'lists_sf', 'lists_1qb', 'spread_sf', 'spread_1qb', 'source']
    out = out[cols].sort_values('rank_sf').reset_index(drop=True)
    path = os.path.join(root, 'data', f'rookies_{year}.csv')
    out.to_csv(path, index=False)

    print(label)
    print(f'{len(out)} players; {int((out.lists_sf > 0).sum())} ranked in superflex, {int((out.lists_1qb > 0).sum())} in 1QB; '
          f'{int((out.nfl_slot == "estimated").sum())} NFL slots estimated')
    if dropped:
        print('not in this class, dropped from mixed lists:', ', '.join(dropped))
    for pos, (a, b, m) in sorted(fits.items()):
        print(f'  {pos}: projected NFL pick ~ {np.exp(a):.0f} x (position rank)^{b:.2f}, from {m} players')
    return out


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2027)
