"""Page values (calibrated, discounted five seasons) with the boosted model's contract inputs (the page before Dec 2) and
without (the page after), on the same data: the biggest movers in each league, and a few names."""
import sys
sys.path.insert(0, '/home/claude/maxpf/fit/ktc')
import pandas as pd
import recal

W = '/tmp/nfl/ktc'
K = '/home/claude/maxpf/fit/ktc'
NAMES = ['Antonio Williams', 'Malachi Fields', 'Brock Purdy', 'George Pickens', 'Puka Nacua', 'Trey McBride', 'Joe Burrow',
         'Ashton Jeanty', 'Jaxon Smith-Njigba', 'Josh Allen', "Ja'Marr Chase", 'Bijan Robinson', 'Jahmyr Gibbs', 'Dak Prescott']


def values(suf, key, tag):
    sa = f'{K}/season_age_{key}.json' if tag == '' else f'{W}/season_age_{key}{tag}.json'
    O, _, _ = recal.apply(pd.read_csv(f'{W}/dynasty_title{suf}{tag}.csv'), pd.read_csv(f'{W}/dynasty_title_check{suf}{tag}.csv'),
                          f'{K}/replay_title_odds_{key}.csv', sa)
    return recal.discount(O).set_index('player_id')


for lg, suf, key in (('Super Dynasty', '', 'sf'), ('Die Nasty', '_1qb', '1qb')):
    old, new = values(suf, key, '_contracts'), values(suf, key, '')
    D = old[['name', 'pos', 'age', 'title5']].rename(columns={'title5': 'before'}).join(new.title5.rename('after'), how='inner')
    D['change'] = D.after - D.before
    D = D[(D.before > 1) | (D.after > 1)]
    print(f'{lg}: {len(D)} players worth 1+ either way; median change {D.change.median():+.2f}, '
          f'mean absolute {D.change.abs().mean():.2f}; top 50 before: mean change {D.nlargest(50, "before").change.mean():+.2f}')
    print('  biggest risers:')
    print(D.nlargest(10, 'change').round(1).to_string())
    print('  biggest fallers:')
    print(D.nsmallest(10, 'change').round(1).to_string())
    print('  names:')
    print(D[D.name.isin(NAMES)].sort_values('after', ascending=False).round(1).to_string())
    print()
