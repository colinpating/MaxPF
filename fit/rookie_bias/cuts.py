"""Projected against scored points by position, NFL round, rookie draft spot and career year.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 cuts.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd,numpy as np
P=pd.read_pickle(os.path.join(os.environ['SCRATCH'],'panel.pkl')); P['F'],P['A']=P.f*P.w,P.a*P.w
H=P[(P.kind=='loo')|((P.kind=='fwd')&(P.cls>=2022))].copy(); print('all',{l:round(g.A.sum()/g.F.sum(),3) for l,g in H.groupby('lg')}, H[H.lg=='sf'].groupby(['cls','gid']).ngroups)
H['round']=np.select([H.pick<=32,H.pick<=64,H.pick<=105,H.pick<=150],['1','2','3','4'],'5-7'); 
# exact NFL rounds from pick are uneven across years; approximate with fixed cuts
H['rk']=pd.cut(H['rank'].fillna(999),[0,3,6,12,24,36,60,1000],labels=['1-3','4-6','7-12','13-24','25-36','37-60','unranked']).astype(str)
def line(z,by,order):
    r=[]
    for k in order:
        g=z[z[by]==k]; n=g.groupby(['cls','gid']).ngroups; c=g.groupby('cls')[['F','A']].sum(); r.append((k,n,round(g.F.sum()/n,1),round(g.A.sum()/n,1),round(100*(g.A.sum()/g.F.sum()-1)),f'{(c.A>c.F).sum()}/{len(c)}'))
    return r
for lg in('sf','1qb'):
    z=H[H.lg==lg]; f=z[z.cls>=2022]; k=z[z.cls>=2010]
    print(lg,'round',line(z,'round',['1','2','3','4','5-7'])); print(lg,'round settled',line(z[z.cls<2022],'round',['1','2','3','4','5-7'])); print(lg,'round fresh',line(f,'round',['1','2','3','4','5-7']))
    print(lg,'rank',line(k,'rk',['1-3','4-6','7-12','13-24','25-36','37-60','unranked'])); print(lg,'rank fresh',line(f,'rk',['1-3','4-6','7-12','13-24','25-36','37-60','unranked']))
    print(lg,'pos fresh',line(f,'pos',['QB','RB','WR','TE'])); print(lg,'pos fwd13-21',line(P[(P.lg==lg)&(P.kind=='fwd')&(P.cls<2022)],'pos',['QB','RB','WR','TE']))
    for p in('RB','WR'): print(lg,p,'round',line(z[z.pos==p],'round',['1','2','3','4','5-7']),'fresh',line(f[f.pos==p],'round',['1','2','3','4','5-7']))
    z2=z.assign(y=z.yr.astype(str)); print(lg,'yr',line(z2,'y',list('12345')),'fresh',line(z2[z2.cls>=2022],'y',list('1234')))
