"""The bends in lifetime dollars.

usage: see panel.py. Also needs OLD_RAW weekly stats back to 1999 in RAW. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd,numpy as np,pickle,sys,warnings; warnings.filterwarnings('ignore')
sys.path[:0]=[ROOT+'/fit/ktc/rookie_classes',ROOT+'/fit/ktc',ROOT]; import rank_pull as rp
keep=pickle.load(open(os.environ['SCRATCH']+'/pull.pkl','rb')); out=pickle.load(open(os.environ['SCRATCH']+'/out.pkl','rb')); C2=pickle.load(open(os.environ['SCRATCH']+'/curve2.pkl','rb')); LAM=['none','10k','3k','1k','300','100']; POS=['QB','RB','WR','TE']; save={}
for lg in('sf','1qb'):
    d,V=keep[lg]; live=V['live']; w=out[lg]['w']; done=d.cls<=2021
    def priced(pos,useold,li):
        m=pd.Series(1.,index=d.index)
        for p in pos:
            o=C2[lg,p,useold]; a=pd.Series(o['full'][li],index=pd.MultiIndex.from_arrays([o['cls'],o['gid']])); a=a[~a.index.duplicated()]; s=(d.pos==p)
            # settled classes: curve learned without them. Newer: curve from all settled classes, same strength
            z=np.sqrt(np.arange(1,263)); k=s&done; m[k]=a.reindex(pd.MultiIndex.from_arrays([d.cls[k],d.gsis_id[k]])).fillna(1).values
            f=s&~done; tab=pd.DataFrame(dict(pick=[d.pick[(d.cls==c)&(d.gsis_id==g)].iloc[0] if ((d.cls==c)&(d.gsis_id==g)).any() else np.nan for c,g in zip(o['cls'],o['gid'])],a=o['full'][li])).dropna(); g=tab.groupby('pick').a.mean(); m[f]=np.interp(d.pick[f],g.index,g.values)
        q=live*m
        for p in pos: s=(d.pos==p)&done; q[(d.pos==p)]*=live[s].sum()/q[s].sum()
        return q
    def trades(p):
        g=[]
        for c in range(2014,2022):
            a=(d.cls==c).values;b=(w.cls==c).values;q0,q1,y=live[a].values,p[a].values,d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        return np.array(g)
    base=rp.picks(d,live,1,48)
    print('=====',lg)
    for name,pos in(('backs',['RB']),('receivers',['WR']),('QBs',['QB']),('tight ends',['TE']),('all four',POS)):
        for useold in(0,1):
            for li in((1,3,5) if name in('backs','all four') else (3,)):
                p=priced(pos,useold,li); s=d.pos.isin(pos); e=lambda q,m:((q-d.got)[m]**2).mean()**.5; q=rp.picks(d,p,1,48); gg=pd.DataFrame(dict(c=base.cls,x=base['name'],y=q['name'],gain=q.got-base.got)); u=gg.query('x!=y').drop_duplicates(['c','x','y']); t=trades(p)
                cl=sum(e(p,s&(d.cls==c))<e(live,s&(d.cls==c)) for c in d.cls.unique())
                print(f"{name:10s} {'with 1999-07' if useold else 'new only    '} {LAM[li]:>3s} rmse settled {e(live,s&done):.1f}->{e(p,s&done):.1f} fresh {e(live,s&~done):.1f}->{e(p,s&~done):.1f} classes closer {cl}/16 | trades {t.mean():+.2f} ({(t>0).sum()}/8, no best {np.sort(t)[:-1].mean():+.2f}) | per pick {gg.groupby('c').gain.mean().mean():+.1f} fresh {gg[gg.c>2021].gain.mean():+.1f} n{len(u)} better {(u.gain>0).sum()} no best {np.sort(u.gain)[:-1].sum()/len(gg):+.1f}")
                save[lg,name,useold,li]=p
pickle.dump(save,open(os.environ['SCRATCH']+'/curve3.pkl','wb'))
