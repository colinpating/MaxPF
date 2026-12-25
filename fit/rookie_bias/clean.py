"""A 10% raise with no receiver discount and the fourth-round cut, against the two-part raise. Set PROS to a build from before this change.

usage: see panel.py. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
exec(open(os.path.join(ROOT,'fit/rookie_bias/receiver.py')).read().split("OUT={}")[0].replace('os.path.abspath(__file__)','os.path.abspath("'+__file__+'")'))
O=pickle.load(open(os.environ['SCRATCH']+'/out.pkl','rb')); cut=lambda pk:1-.3*np.interp(pk,[98,112,132,160],[0,1,1,0])
for lg in('sf','1qb'):
    d,fr=F.forecasts(lg,rates[lg],S); d=d[d.gid.notna()].reset_index(drop=True); d['got']=F.returned_rows(lg,d,study.dollars(lg,dict(zip(d.gid,d.pos)),F.LATEST,2008)); k=F.NFL[lg]; slope,t=rates[lg]['live']; w=O[lg]['w']; R=om.replay_points(lg)
    c=np.where(d.pos=='RB',cut(d.pick.astype(float)),1.); raw_=F.lifetime(d,fr,lambda x:slope,lambda x:t,career[lg]); keep=F.lifetime(d,fr,lambda x:1.1*k,lambda x:t,career[lg]); nod=F.lifetime(d,fr,lambda x:1.1*k,lambda x:{**t,'WR':0.},career[lg])
    loo=lambda b:d.cls.map({y:d.got[d.cls!=y].sum()/b[d.cls!=y].sum() for y in F.CLASSES})
    V={'today':raw_,'today+cut':raw_*c,'10% no disc':nod,'10% no disc+cut':nod*c,'balanced no disc+cut':nod*c*loo(nod*c),'10% keep disc+cut':keep*c}
    print('=====',lg,'raise needed: no discount',round(100*(1.1*d.got.sum()/nod.sum()-1),1),'no discount with cut',round(100*(1.1*d.got.sum()/(nod*c).sum()-1),1))
    at=rk[rk.league==lg].drop_duplicates(['cls','gsis_id']).set_index(['cls','gsis_id'])['rank']; d['rank']=[at.get((a,g),np.nan) for a,g in zip(d.cls,d.gid)]; zz=d[d.cls>=2010]; base=F.picks(zz,V['today'][zz.index],1,48)
    # fresh classes, prizes through 2025
    rows=[]
    for p in tp.POS:
        dd=tp.read(p,F.PROS/'work',F.PROS/'outputs')
        for idx,par,_ in tp.project(dd[(dd.draft_class<=2021)|dd.pick.notna()],S,lg,rates[lg]):
            g=dd.set_index('row').loc[idx]; y=int(g.draft_class.iloc[0])
            if not 2022<=y<=2025: continue
            b0=tp.price(par,slope,[t[p]]*len(g)); b1=tp.price(par,1.1*k,[0. if p=='WR' else t[p]]*len(g)); b2=tp.price(par,1.1*k,[t[p]]*len(g)); m=cut(g.pick.astype(float).values)[:,None] if p=='RB' else 1.
            q={'today':b0,'today+cut':b0*m,'10% no disc':b1,'10% no disc+cut':b1*m,'balanced no disc+cut':b1*m*d.got.sum()/(nod*c).sum(),'10% keep disc+cut':b2*m}
            for h in range(2026-y): rows.append(pd.DataFrame(dict(who=g.gsis_id.values,pos=p,won=37*R.reindex(pd.MultiIndex.from_arrays([g.gsis_id,[y+h]*len(g)])).fillna(0).values*W[h],**{n:37*x[:,h]*W[h] for n,x in q.items()})))
    f=pd.concat(rows); fp=f.groupby(['who','pos'],as_index=False).sum()
    for n,p in V.items():
        g=[]
        for y in range(2014,2022):
            a=(d.cls==y).values;b=(w.cls==y).values;q0,q1,z=V['today'][a].values,p[a].values,d.got[a].values;Q,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-Q)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-Q)-np.sign(q0[:,None]-Q))/2; e=(mv*(z[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); g.append(e[q0>=20].mean())
        g=np.array(g); q=F.picks(zz,p[zz.index],1,48); gg=pd.DataFrame(dict(c=base.cls,x=base['name'],y=q['name'],gain=q.got-base.got)); u=gg.query('x!=y').drop_duplicates(['c','x','y'])
        print(f"{n:21s} ret {d.got.sum()/p.sum():.2f} "+' '.join(f"{x} {d.got[d.pos==x].sum()/p[d.pos==x].sum():.2f}" for x in tp.POS)+f" | avg "+' '.join(f"{x} {p[d.pos==x].mean():.0f}" for x in tp.POS)+f" | rmse {((p-d.got)**2).mean()**.5:.1f} | trades {g.mean():+.2f} ({(g>0).sum()}/8) no2014 {g[1:].mean():+.2f} | per pick {gg.groupby('c').gain.mean().mean():+.1f} n{len(u)} better {(u.gain>0).sum()} | 22-25 ret {f.won.sum()/f[n].sum():.2f} "+' '.join(f"{x} {z_.won.sum()/z_[n].sum():.2f}" for x,z_ in f.groupby('pos'))+f" rmse {((fp[n]-fp.won)**2).mean()**.5:.1f}")
