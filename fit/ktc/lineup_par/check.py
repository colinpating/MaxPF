"""Independent reconciliation of both formats against input snapshots."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inputs import K


def check(folder,latest,prospect):
    old=json.loads((K/'current/roster_titles.json').read_text())
    new=json.loads((folder/'rosters.json').read_text())
    assert new['model']=='lineup-par-1'
    draft=pd.read_csv(prospect/'data/nfl/draft_picks.csv',low_memory=False).drop_duplicates('gsis_id').set_index('gsis_id')
    h=pd.read_csv(folder/'prospect_history.csv')
    assert (h.groupby('league').draft_class.nunique()==14).all()
    b=pd.read_csv(folder/'prospects.csv')
    groups=json.loads(latest.read_text())['leagues']
    comp=pd.read_csv(folder/'comparison.csv')
    w=1/1.08**np.arange(5)
    for a,l in zip(old['leagues'],new['leagues']):
        lg=l['key']
        assert a['key']==lg and a['maxpf_next']==l['maxpf_next']
        assert a['trades']==l['trades'] and a['teams']==l['teams']
        g=next(g for g in groups if g['name']==l['name'])
        ident=lambda z:(z['n'],z['p'],z['o'])
        before={ident(z):z for z in a['players']}
        assert set(before)=={ident(z) for z in l['players']}
        slots=pd.read_csv(folder/f'slots_{lg}.csv')
        assert len(slots)==len(g['pick_owners'])
        for z in l['players']:
            ref=before[ident(z)]
            assert z.get('k')==ref.get('k')
            if z.get('t') is None:
                assert ref.get('t') is None
                continue
            if z['p']=='PICK':
                y=z['season']
                probs=g['next' if y==2028 else 'now']['probs'][z['frm']]
                row=slots[(slots.season==y)&((slots.slot-1)//12==z['rd']-1)]
                np.testing.assert_allclose(z['t5'],np.average(row.par_window,weights=probs),atol=.053)
                if y==2028: assert z['t'][0]==0
        c=comp[comp.league==lg]
        np.testing.assert_allclose(c.par5,c[[str(y) for y in range(2027,2032)]].values@w,atol=.053)
        f=b[(b.league==lg)&(b.draft_class==2027)]
        print(lg,len(c),'valued entries,',len(f),'rookies, top 12 overlap',
              len(f[(f.rank_par<=12)&(f.rank_before<=12)]))
    if new.get('one_method'):
        vets=pd.read_csv(folder/'veterans.csv')
        assert not vets.duplicated(['league','player_id']).any()
        for lg in ['sf','1qb']:
            ref=pd.read_csv(K/'current'/('dynasty_title'+('_1qb' if lg=='1qb' else '')+'.csv'))
            rows=vets[vets.league==lg]
            assert set(rows.player_id)==set(ref.loc[ref.method=='one','player_id'])
            annual=rows[[str(y) for y in range(2027,2032)]].to_numpy()
            assert np.isfinite(annual).all() and (annual>=0).all()
            np.testing.assert_allclose(annual@w, rows.estimate)
    elif not new['full_features']:
        v=pd.read_csv(folder/'veteran_test.csv')
        v['age']=v.t-v.player_id.map(draft.season)+v.player_id.map(draft.age)
        v=v[v.age.notna()].copy()
        v['band']=np.where(v.age>=29,'29+','under 29')
        summary=v.groupby(['league','pos','band']).agg(n=('actual','size'),players=('player_id','nunique'),
              estimated=('estimate','mean'),realized=('actual','mean'),simulated=('started','mean'))
        summary.to_csv(folder/'age_check.csv')
        print(summary.loc[('sf','RB','29+')].to_dict())
    rates=pd.read_csv(folder/'title_calibration.csv')
    assert len(rates)==3 and rates.titles_per_100_PAR.between(0,1).all()
    print('Trade inputs, draft slot weighting, scores, rosters and KTC checks passed.')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
