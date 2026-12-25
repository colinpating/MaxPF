"""Move only the rookies the rankings and our model disagree on.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 disagree.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd,numpy as np,pickle,sys,warnings; warnings.filterwarnings('ignore'); from scipy.optimize import minimize_scalar
sys.path[:0]=[os.path.join(ROOT,'fit/ktc/rookie_classes'),os.path.join(ROOT,'fit/ktc'),ROOT]; import rank_pull as rp
P=pd.read_pickle(os.path.join(os.environ['SCRATCH'],'panel.pkl')); P['F'],P['A']=P.f*P.w,P.a*P.w; keep=pickle.load(open(os.path.join(os.environ['SCRATCH'],'pull.pkl'),'rb')); out=pickle.load(open(os.path.join(os.environ['SCRATCH'],'out.pkl'),'rb')); rng=np.random.default_rng(4)
H=P[((P.kind=='loo')&(P.cls>=2010))|((P.kind=='fwd')&(P.cls>=2022))]
for lg in('sf','1qb'):
    z=H[H.lg==lg].groupby(['pos','cls','gid','name','pick'],as_index=False).agg(F=('F','sum'),A=('A','sum'),rank=('rank','first'),n=('yr','max')); z['mr']=z.groupby('cls').F.rank(ascending=False); z['r']=z['rank'].fillna(100)
    z['era']=np.where(z.cls<=2021,'2010-21','2022-25')
    G={'both top 12':(z.r<=12)&(z.mr<=12),'rankings only':(z.r<=12)&(z.mr>12),'ours only':(z.r>12)&(z.mr<=12)}
    for e in('2010-21','2022-25','all'):
        for g,m in G.items():
            s=z[m&((z.era==e)|(e=='all'))]; print(lg,e,g,len(s),'proj',round(s.F.mean(),1),'real',round(s.A.mean(),1),'ratio',round(s.A.sum()/s.F.sum(),2),'beat',round((s.A>s.F).mean(),2),'classes over',(s.groupby('cls').A.sum()>s.groupby('cls').F.sum()).sum(),'/',s.cls.nunique(),'RB/WR/TE/QB',[int((s.pos==p).sum()) for p in('RB','WR','TE','QB')])
    for p in('RB','WR','TE','QB'):
        for g in('rankings only','ours only'): s=z[G[g]&(z.pos==p)]; 
        a,b=z[G['rankings only']&(z.pos==p)],z[G['ours only']&(z.pos==p)]; print('  ',p,'rankings only',len(a),round(a.A.sum()/max(a.F.sum(),1),2),'ours only',len(b),round(b.A.sum()/max(b.F.sum(),1),2))
    # price version: tilt by disagreement
    d,V=keep[lg]; live=V['live']; w=out[lg]['w']; d=d.assign(mr=live.groupby(d.cls).rank(ascending=False)); r=d['rank'].fillna(80); gap=np.log2(d.mr.clip(upper=80)/r).clip(-2,2); on=(np.minimum(d.mr,r)<=24)
    def tilt(g,p=live): return p*np.where(on,np.exp(g*gap),1)
    def fit(m):
        f=lambda g:(((tilt(g)-d.got)[m&on])**2).mean(); return minimize_scalar(f,bounds=(-1,1),method='bounded').x
    done=d.cls<=2021; gs={c:fit(done&(d.cls!=c)) for c in d.cls.unique()}
    def trades(p1,p0=live):
        g=[]
        for c in range(2014,2022):
            a=(d.cls==c).values;b=(w.cls==c).values;q0,q1,y=p0[a].values,np.asarray(p1)[a],d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        return f'{np.mean(g):+.2f} ({sum(np.array(g)>0)}/8)'
    base=rp.picks(d,live,1,24)
    for nm,p in [('fitted',pd.Series(live*np.where(on,np.exp(d.cls.map(gs)*gap),1)))]+[(str(g),pd.Series(tilt(g))) for g in(.05,.1,.15,.2,.3)]:
        e=lambda q,s:((q-d.got)[s]**2).mean()**.5; q=rp.picks(d,p,1,24); gg=pd.DataFrame(dict(c=base.cls,gain=q.got-base.got)); cl=sum(e(p,on&(d.cls==c))<e(live,on&(d.cls==c)) for c in d.cls.unique())
        print(f"  tilt {nm:6s} rmse settled {e(live,on&done):.1f}->{e(p,on&done):.1f} fresh {e(live,on&~done):.1f}->{e(p,on&~done):.1f} classes {cl}/16 trades {trades(p)} pick1-24 {gg.groupby('c').gain.mean().mean():+.1f} fresh {gg[gg.c>2021].gain.mean():+.1f} mean price {p[on].mean()/live[on].mean():.3f}")
    print('  gammas',{c:round(x,2) for c,x in gs.items()}, 'fresh-only fit',round(fit(~done),2))
