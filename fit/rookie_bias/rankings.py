"""Let rookie rankings move prices through the whole draft.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 rankings.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys,json,warnings; warnings.filterwarnings('ignore'); sys.path[:0]=[os.path.join(ROOT,'fit/ktc/rookie_classes'),os.path.join(ROOT,'fit/ktc'),ROOT]
from pathlib import Path
import numpy as np,pandas as pd,pickle,late,study,rank_pull as rp
inputs,latest,pros=Path(os.environ['INPUTS']),json.loads(Path(os.environ['LATEST']).read_text()),Path(os.environ['PROS'])
ranks=pd.concat([pd.read_csv(study.HERE/'mfl_ranks.csv'),pd.read_csv(inputs/'orders.csv').rename(columns={'slot':'rank'})]); out=pickle.load(open(os.path.join(os.environ['SCRATCH'],'out.pkl'),'rb')); keep={}
def mix(price,rank,ret,off,w0,w1,start=1,full=60):
    r=np.nan_to_num(rank,nan=80); s=np.log(np.clip(r,start,full)/start)/np.log(full/start); w=w0+(w1-w0)*s; w=np.where(np.isnan(rank),w1,w)
    return (1-w)*price+w*np.where(np.isnan(rank),off,ret[np.clip(r,1,80).astype(int)-1])
for lg in('sf','1qb'):
    d=late.panel(lg,inputs,latest,pros); d=d[d.cls.between(2010,2025)].reset_index(drop=True); at=ranks[ranks.league==lg].drop_duplicates(['cls','gsis_id']).set_index(['cls','gsis_id'])['rank']; d['rank']=[at.get((c,g),np.nan) for c,g in zip(d.cls,d.gsis_id)]
    done=d[d.cls<=study.SETTLED]; ret={c:rp.returns(done[done.cls!=c]) for c in d.cls.unique()}
    f=lambda w0,w1,start=1:pd.Series(np.concatenate([mix(g.price.values,g['rank'].values,*ret[c],w0,w1,start) for c,g in d.groupby('cls')]),index=np.concatenate([g.index for _,g in d.groupby('cls')])).sort_index()
    V={'none':d.price,'live':pd.Series(np.concatenate([rp.pull(g.price.values,g['rank'].values,*ret[c]) for c,g in d.groupby('cls')]),index=np.concatenate([g.index for _,g in d.groupby('cls')])).sort_index()}
    for w in(.25,.33,.5,.75,1.): V[f'all {w}']=f(w,max(w,.5))
    keep[lg]=(d,V); w=out[lg]['w']
    def trades(p0,p1,cs):
        g=[]
        for c in cs:
            a=(d.cls==c).values;b=(w.cls==c).values
            if not b.any(): continue
            q0,q1,y=p0[a].values,p1[a].values,d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        return f'{np.mean(g):+.2f} ({sum(np.array(g)>0)}/{len(g)})'
    print('=====',lg,len(d),'level: price sum/got settled',round(done.got.sum()/done.price.sum(),2))
    X=np.column_stack([d.price,[ret[c][0][int(min(r,80))-1] if r==r else ret[c][1] for c,r in zip(d.cls,d['rank'])]]); m=(d['rank']<=24).values
    for nm,s in(('top 24, settled',m&(d.cls<=2021).values),('top 24, 2022-25',m&(d.cls>2021).values)): print('  best fit weights on (ours, rankings)',nm,np.linalg.lstsq(X[s],d.got[s],rcond=None)[0].round(2))
    base=rp.picks(d,V['live'],1,24)
    for n,p in V.items():
        e=lambda s:((p-d.got)[s]**2).mean()**.5; q=rp.picks(d,p,1,24); g=pd.DataFrame(dict(c=base.cls,x=base['name'],y=q['name'],gain=q.got-base.got)); u=g.query('x!=y').drop_duplicates(['c','x','y'])
        won=sum(((p-d.got)[(d.cls==c).values&m]**2).mean()<((V['live']-d.got)[(d.cls==c).values&m]**2).mean() for c in d.cls.unique()); r=lambda s:round(d.got[s].sum()/p[s].sum(),2)
        print(f"  {n:9s} rmse top24 settled {e(m&(d.cls<=2021).values):.1f} fresh {e(m&(d.cls>2021).values):.1f} all {e(d.cls>0):.1f} classes closer {won}/16 | trades vs live {trades(V['live'],p,range(2014,2022))} | pick 1-24 {g.groupby('c').gain.mean().mean():+.1f} fresh {g[g.c>2021].gain.mean():+.1f} n{len(u)} mean {u.gain.mean() if len(u) else 0:+.0f} med {u.gain.median() if len(u) else 0:+.0f} | ret top12 {r((d['rank']<=12).values)} 13-24 {r(((d['rank']>12)&(d['rank']<=24)).values)}")
pickle.dump(keep,open(os.path.join(os.environ['SCRATCH'],'pull.pkl'),'wb'))
