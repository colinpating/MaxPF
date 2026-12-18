"""Private PAR build. Never overwrite the weekly production data."""
from pathlib import Path
import argparse
import copy
import json
import os
import sys
import subprocess
import re
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parent))
from inputs import Inputs,K
import veterans
import picks
sys.path.insert(0,str(K))
import compare_ktc as market


def ktc(i,lg,proj):
    market.KTC_FILE=str(K/'current/ktc.csv')
    prices=market.load_ktc(lg)
    names=pd.read_csv(K/'current/dynasty_title.csv').set_index('player_id').name
    v=proj.join(names).dropna(subset=['name']).copy()
    v['key']=v.name.map(market.canon)
    j=v.merge(prices[~prices.rookie],on=['key','pos'])
    x,y=market.pays(j.estimate,j.ktc)
    assert np.isfinite(y).all() and np.all(np.diff(y)>=0)
    return dict(x=x.tolist(),y=y.tolist(),n=len(j))


def pick_array(z,v,g):
    year=z['season']
    pr=np.array(g['now' if year==2027 else 'next']['probs'][z['frm']],float)
    assert len(pr)==12 and np.all(pr>=0) and pr.sum()>0
    pos=12*(z['rd']-1)
    scores=pr@v[year][pos:pos+12]/pr.sum()
    return np.r_[np.zeros(year-2027),scores][:5]


def aggregate(i,lg,g,L,proj,coef):
    n=12*g['draft_rounds']
    v,share=picks.run(i,lg,n)
    assert g['teams']==L['teams'] and g['slots']==L['slots']
    ids={(r['name'],r['pos']):r for r in g['rosters']}
    owners={(p['season'],p['round'],p['from']):p['owner'] for p in g['pick_owners']}
    L['curve']=ktc(i,lg,proj)
    L['contend']=None
    L['title_scale']=[coef[i.rule(lg,y)] for y in L['years']]
    gap=lambda z: round(z['k']-float(market.at((L['curve']['x'],L['curve']['y']),z['t5'])))
    for z in L['ktc_picks']:
        year,tier,rnd=z['n'].split()
        year=int(year)
        start=12*(int(rnd[:-2])-1)+{'Early':0,'Mid':4,'Late':8}[tier]
        value=lambda key:v[key][start:start+4].mean(axis=0)
        lag=year-2027
        z['t5']=round(float(value(year)[:5-lag]@i.w[lag:]),1)
        z['gap']=gap(z)
        if lag:
            z['t5_all']=round(float(value(year)@i.w/1.08),1)
        else:
            z['t5_now']=round(float(value('now')@i.w),1)
    board=i.board[(i.board.league==lg)&(i.board.draft_class<2027)].set_index(['draft_class','pick','pos'],verify_integrity=True)
    changes=[]
    for z in L['players']:
        old=z.pop('t5',None)
        z.pop('t',None)
        z.pop('gap',None)
        if z['p']=='PICK':
            assert owners[z['season'],z['rd'],z['frm']]==z['o']
            annual=pick_array(z,v,g)
        else:
            rec=ids[z['n'],z['p']]
            assert rec['owner']==z['o']
            pid=rec['gsis']
            if z.get('src')=='prospect':
                y=z['cls']
                par=board.loc[(y,z['pick'],z['p']),'par5']
                arr=share[y].loc[z['p']].values*float(par)
                annual=np.pad(arr[2027-y:],(0,2027-y))
            elif pid in proj.index:
                annual=proj.loc[pid,[str(y) for y in L['years']]].to_numpy(float)
            else:
                if old is not None:
                    raise ValueError(('missing projection',lg,z['n']))
                continue
        assert np.isfinite(annual).all() and np.all(annual>=0)
        z.pop('f',None)
        z['t']=(annual*i.w).round(3).tolist()
        z['t5']=round(sum(z['t']),1)
        if z.get('k') is not None:
            z['gap']=gap(z)
        changes.append(dict(league=lg,player=z['n'],pos=z['p'],previous_units=old,par5=z['t5'],
            ktc=z.get('k'),gap=z.get('gap'),**dict(zip(map(str,L['years']),annual))))
    L['players'].sort(key=lambda p:-(p.get('t5') or 0))
    df=pd.DataFrame(changes)
    for c in ['previous_units','par5']:
        df[c+'_rank']=df[c].rank(method='min',ascending=False)
    return df


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('prospect','latest','replay','out'):
        p.add_argument('--'+k,type=Path,required=True)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--one',action='store_true',help='Use the December 17 veteran fits before title conversion')
    mode.add_argument('--full',action='store_true',help='Run on the full weekly refresh host')
    a=p.parse_args()
    if a.out.resolve().is_relative_to((K/'current').resolve()):
        raise ValueError('Use a comparison folder')
    script=a.prospect/'explore/lineup_par/export_par.py'
    subprocess.run([sys.executable,'-I',str(script),str(a.out)],check=True)
    i=Inputs(a.prospect,a.out,a.latest,a.replay)
    coef=i.calibrate()
    if a.one:
        import one
        proj=one.run(i)
    elif a.full:
        import full
        proj=full.run(i)
    else:
        proj=veterans.run(i)
    d=copy.deepcopy(i.live)
    d['model']='lineup-par-1'
    d['full_features']=a.full
    d['one_method']=a.one
    rows=[]
    for L in d['leagues']:
        lg=L['key']
        g=next(g for g in i.lgs if g['name']==L['name'])
        rows.append(aggregate(i,lg,g,L,proj[lg],coef))
    pd.concat(rows).to_csv(i.out/'comparison.csv',index=False)
    (i.out/'rosters.json').write_text(json.dumps(d,allow_nan=False,separators=(',',':')))
    from preview import render
    render(i,d)


if __name__=='__main__':
    main()
