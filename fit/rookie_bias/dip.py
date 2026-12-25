"""Cut fourth-round backs alone, and check them on 1999-2007.

usage: see panel.py. Also needs OLD_RAW weekly stats back to 1999 in RAW. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import curve as C, numpy as np, pandas as pd, pickle, json
F,tp,S,W=C.F,C.tp,C.S,C.W; sys.path[:0]=[ROOT+'/fit/ktc/rookie_classes']; import rank_pull as rp
old=pd.read_pickle(os.environ['SCRATCH']+'/old.pkl'); rng=np.random.default_rng(3); keep=pickle.load(open(os.environ['SCRATCH']+'/pull.pkl','rb')); out=pickle.load(open(os.environ['SCRATCH']+'/out.pkl','rb')); H=pd.read_pickle(os.environ['SCRATCH']+'/panel.pkl')
shape=lambda pk,m:1-(1-m)*np.interp(pk,[98,112,132,160],[0,1,1,0])
for lg in('sf','1qb'):
    # independent: slot-only curve from 2008-21 applied to 1999-2007
    for p in('RB','WR'):
        n=old[(old.lg==lg)&(old.pos==p)&(old.cls>=2008)&(old.rawpos!='FB')]; o=old[(old.lg==lg)&(old.pos==p)&(old.cls<2008)&(old.rawpos!='FB')].copy(); o['f']=C.fit(np.sqrt(n.pick.values.astype(float))[:,None],n.a.values,np.sqrt(o.pick.values.astype(float))[:,None],0,0.); o['f']*=o.a.sum()/o.f.sum()
        o['b']=pd.cut(o.pick,[0,32,64,105,150,300],labels=['R1','R2','R3','R4','R5-7']); print(lg,p,'1999-2007 slot-only:',{b:(len(g),round(g.f.mean(),1),round(g.a.mean(),1),round(g.a.sum()/g.f.sum()-1,2),f"{(g.groupby('cls').a.sum()>g.groupby('cls').f.sum()).sum()}/{g.cls.nunique()}") for b,g in o.groupby('b',observed=True)})
    d,V=keep[lg]; live=V['live']; w=out[lg]['w']; done=d.cls<=2021; rb=(d.pos=='RB').values; m4=rb&d.pick.between(106,150).values
    def trades(p):
        g=[]
        for c in range(2014,2022):
            a=(d.cls==c).values;b=(w.cls==c).values;q0,q1,y=live[a].values,p[a].values,d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        return np.array(g)
    base=rp.picks(d,live,1,48)
    for m in(.4,.5,.6,.7,.8):
        p=live*np.where(rb,shape(d.pick.values,m),1); e=lambda q,s:((q-d.got)[s]**2).mean()**.5; q=rp.picks(d,p,1,48); gg=pd.DataFrame(dict(c=base.cls,x=base['name'],y=q['name'],gain=q.got-base.got)); u=gg.query('x!=y').drop_duplicates(['c','x','y']); t=trades(p); a=rb&(d.pick.between(99,159)).values
        print(f"  keep {m} rmse {e(live,a&done):.1f}->{e(p,a&done):.1f} fresh {e(live,a&~done):.1f}->{e(p,a&~done):.1f} closer {sum(e(p,a&(d.cls==c))<e(live,a&(d.cls==c)) for c in d.cls.unique() if (a&(d.cls==c)).any())}/16 returned per $1 {d.got[a].sum()/live[a].sum():.2f}->{d.got[a].sum()/p[a].sum():.2f} | trades {t.mean():+.2f} ({(t>0).sum()}/8) {t.round(1)} | per pick {gg.groupby('c').gain.mean().mean():+.1f} fresh {gg[gg.c>2021].gain.mean():+.1f} n{len(u)} better {(u.gain>0).sum()} no best {np.sort(u.gain)[:-1].sum()/len(gg):+.1f}")
