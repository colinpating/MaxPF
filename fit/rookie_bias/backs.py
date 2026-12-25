"""Mark down fourth-round backs, and the receiver discount by class.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 backs.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd,numpy as np,pickle,sys,warnings; warnings.filterwarnings('ignore')
sys.path[:0]=[os.path.join(ROOT,'fit/ktc/rookie_classes'),os.path.join(ROOT,'fit/ktc'),ROOT]; import rank_pull as rp
P=pd.read_pickle(os.path.join(os.environ['SCRATCH'],'panel.pkl')); P['F'],P['A']=P.f*P.w,P.a*P.w; H=P[(P.kind=='loo')|((P.kind=='fwd')&(P.cls>=2022))]; keep=pickle.load(open(os.path.join(os.environ['SCRATCH'],'pull.pkl'),'rb')); out=pickle.load(open(os.path.join(os.environ['SCRATCH'],'out.pkl'),'rb'))
for lg in('sf','1qb'):
    z=H[(H.lg==lg)&(H.pos=='RB')].groupby(['cls','gid','name','pick'],as_index=False).agg(F=('F','sum'),A=('A','sum'))
    for a,b in((65,85),(86,105),(106,120),(121,135),(136,150),(151,180),(181,262),(106,262)): s=z[z.pick.between(a,b)]; print(lg,a,b,len(s),round(s.F.mean(),1),round(s.A.mean(),1),round(s.A.sum()/s.F.sum(),2))
    d,V=keep[lg]; live=V['live']; w=out[lg]['w']; m4=(d.pos=='RB')&d.pick.between(106,150); m47=(d.pos=='RB')&(d.pick>=106); done=d.cls<=2021
    print('  dollars: 4th rd backs price',round(live[m4].mean()),'(before late pull',round(d.price[m4].mean()),') got',round(d.got[m4].mean()),'| fresh',round(live[m4&~done].mean()),round(d.got[m4&~done].mean()),'| 5-7',round(live[m47&~m4].mean()),round(d.got[m47&~m4].mean()),'n',m4.sum())
    def ev(p):
        g=[];
        for c in range(2014,2022):
            a=(d.cls==c).values;b=(w.cls==c).values;q0,q1,y=live[a].values,p[a].values,d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        base=rp.picks(d,live,1,48); q=rp.picks(d,p,1,48); gg=pd.DataFrame(dict(c=base.cls,x=base['name'],y=q['name'],gain=q.got-base.got)); u=gg.query('x!=y').drop_duplicates(['c','x','y'])
        e=lambda q,s:((q-d.got)[s]**2).mean()**.5
        return f"rmse all {e(live,d.cls>0):.2f}->{e(p,d.cls>0):.2f} those backs {e(live,m4):.1f}->{e(p,m4):.1f} fresh {e(live,m4&~done):.1f}->{e(p,m4&~done):.1f} trades {np.mean(g):+.2f} ({sum(np.array(g)>0)}/8) picks 1-48 {gg.groupby('c').gain.mean().mean():+.1f} fresh {gg[gg.c>2021].gain.mean():+.1f} changed {len(u)} better {(u.gain>0).sum()} mean {u.gain.mean() if len(u) else 0:+.0f}"
    for nm,m in(('rd4 backs own ratio',m4),('rd4-7 backs own ratio',m47)):
        p=live.copy()
        for c in d.cls.unique(): s=m&done&(d.cls!=c); p[m&(d.cls==c)]*=d.got[s].sum()/live[s].sum()
        h=live+(p-live)/2; print('  ',nm,ev(p)); print('   half',ev(h))
    # receiver discount trades without the 2014 class
    o=out[lg]; dd=o['d']; pr=o['price']
    for n in('none for WR','half WR','rookie WR'):
        res=[]
        for c in range(2014,2022):
            a=(dd.cls==c).values;b=(w.cls==c).values;q0,q1,y=pr['today'][a].values,pr[n][a].values,dd.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); res.append(e[q0>=20].mean())
        print('  ',n,'by class',np.round(res,1),'mean',round(np.mean(res),2),'no 2014',round(np.mean(res[1:]),2))
