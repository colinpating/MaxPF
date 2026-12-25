"""Projected and scored rookie points by season, each class left out of its own fit.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 panel.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys,json,warnings; warnings.filterwarnings('ignore')
sys.argv=['x',os.environ['PROS'],os.environ['LATEST'],os.environ['INPUTS']]
sys.path.insert(0,os.path.join(ROOT,'fit/conversion'))
import fourteen as F, numpy as np, pandas as pd
om,study,tp,W=F.om,F.study,F.tp,F.W
S=tp.seasons(); LAST=2025
rk=pd.concat([pd.read_csv(study.HERE/'mfl_ranks.csv'),pd.read_csv(os.environ['INPUTS']+'/orders.csv').rename(columns={'slot':'rank'})]).drop_duplicates(['league','cls','gsis_id']).set_index(['league','cls','gsis_id'])['rank']
D={p:tp.read(p,F.PROS/'work',F.PROS/'outputs') for p in tp.POS}; rows=[]
for lg in('sf','1qb'):
    R=om.replay_points(lg)
    for p,d in D.items():
        t=d[(d.cap_source=='held out')&(d.draft_class<=2021)]; x,y,c=t[tp.COLS[p]].to_numpy(float),tp.targets(t,S,lg),t.draft_class.values
        def add(g,f,a,kind):
            for i,r in enumerate(g.itertuples()):
                for h in range(5):
                    cc=int(r.draft_class)
                    if cc+h<=LAST: rows.append((lg,kind,p,cc,r.player,r.gsis_id,r.pick,r.draft_age,getattr(r,'career',np.nan),rk.get((lg,cc,r.gsis_id),np.nan),h+1,f[i,h],a[i,h],37*R.get((r.gsis_id,cc+h),np.nan) if cc+h>=2015 else np.nan))
        for k in range(2008,2022):
            m=c==k
            if not m.any(): continue
            add(t[m],tp.annual_fits(x[~m],y[~m],x[m]),y[m],'loo')
            if k>=2013: add(t[m],tp.annual_fits(x[c<k],y[c<k],x[m]),y[m],'fwd')
        n=d[d.draft_class.between(2022,LAST)&d.pick.notna()]
        add(n,tp.annual_fits(x,y,n[tp.COLS[p]].to_numpy(float).clip(x.min(0),x.max(0))),tp.targets(n,S,lg),'fwd')
P=pd.DataFrame(rows,columns='lg kind pos cls name gid pick age career rank yr f a usd'.split()); P['w']=W[P.yr-1]
P.to_pickle(os.path.join(os.environ['SCRATCH'],'panel.pkl')); print(P.groupby(['lg','kind','pos']).name.nunique().unstack(), P.isna().sum())
