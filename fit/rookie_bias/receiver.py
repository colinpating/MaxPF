"""Six small-season receiver discounts, each recalibrated so other classes return $1 per $1.

usage: RAW=... PROS=<built prospect checkout> LATEST=<latest.json> INPUTS=<folder with orders.csv> SCRATCH=<private folder> python3 receiver.py
Run panel.py and receiver.py first, then rankings.py, then the others. Prints totals. Row-level data stays in SCRATCH.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys,json,warnings; warnings.filterwarnings('ignore')
sys.argv=['x',os.environ['PROS'],os.environ['LATEST'],os.environ['INPUTS']]
sys.path.insert(0,os.path.join(ROOT,'fit/conversion'))
import fourteen as F, numpy as np, pandas as pd, pickle, nflweek
om,study,tp,W=F.om,F.study,F.tp,F.W
rates=json.loads((F.PROS/'boards/trade_par.json').read_text()); career=json.loads((F.PROS/'boards/adjacent.json').read_text()); S=tp.seasons()
cur,board=pd.read_csv(study.K/'current/dynasty_title.csv'),pd.read_csv(study.K/'current/prospect_recent.csv')
B,_=om.panel(nflweek.evidence_week(om.RAW,om.NOW),cur,expanded=True,prospects=board); v=B[B.g+B.prev>=4]
rk=pd.concat([pd.read_csv(study.HERE/'mfl_ranks.csv'),pd.read_csv(os.environ['INPUTS']+'/orders.csv').rename(columns={'slot':'rank'})])
def raw(z,gate=False):
    fade=(1-z.f/2).clip(lower=0); z=z.assign(miss=fade*(z.v-z.f),mass=fade**2*z.f); o={}
    for p,g in z.groupby('pos'):
        g=g.groupby('pid')[['miss','mass']].sum(); D=g.mass.sum(); r=g.miss.sum()/D; o[p]=float(np.clip(r*D/(D+10),-1,1))
    return o
OUT={}
for lg in('sf','1qb'):
    d,frames=F.forecasts(lg,rates[lg],S); d=d[d.gid.notna()].reset_index(drop=True)
    d['got']=F.returned_rows(lg,d,study.dollars(lg,dict(zip(d.gid,d.pos)),F.LATEST,2008)); R,k=om.replay_points(lg),F.NFL[lg]
    z=F.pairs(d,R,k); held=lambda c:rates[lg].get(str(c),rates[lg]['live']); vet=lambda c:held(c)[1]
    N=dict(QB=0.,RB=0.,WR=0.,TE=0.)
    own={}
    def bs(name,c,out=()):
        zz=z[~z.cls.isin([c,*out])]; key=(c,*sorted(out)); 
        if key not in own: own[key]=raw(zz)
        o=own[key]; t=vet(c)
        if name=='none for WR': return {**t,'WR':0.}
        if name=='none': return N
        if name=='rookie WR': return {**t,'WR':o['WR']}
        if name=='half WR': return {**t,'WR':(o['WR']+t['WR'])/2}
        if name=='rookie all': return o
        if name=='vet': return t
    today=F.lifetime(d,frames,lambda c:held(c)[0],vet,career[lg]); price={'today':today}; lift={}
    names=['vet','none for WR','half WR','rookie WR','none','rookie all']
    for n in names:
        base=F.lifetime(d,frames,lambda c:k,lambda c:bs(n,c),career[lg]); up={}
        for c in F.CLASSES:
            m=(d.cls!=c).values
            if n in('rookie WR','half WR','rookie all'):
                zz=F.lifetime(d[m],frames,lambda u:k,lambda u:bs(n,u,(c,)),career[lg]); up[c]=d.got[m].sum()/zz.sum()
            else: up[c]=d.got[m].sum()/base[m].sum()
        price[n]=base*d.cls.map(up); lift[n]=round(d.got.sum()/base.sum(),3)
    # veterans: lifetime with age, and five-season
    val=study.dollars(lg,v.drop_duplicates('player_id').set_index('player_id').pos.to_dict(),F.LATEST); disc=om.discounts(v,lg,k); rows=[]
    for t0 in range(2013,2021):
        o,ff=om.project(v,lg,t0,with_fifth=True); g=v[(v.t==t0)&(v.h==1)].drop_duplicates('player_id'); par=o.loc[g.player_id].values; f=par*k; f=f*(1+g.pos.map(disc).values[:,None]*(1-f/2).clip(min=0))
        sc,_x=om.extend_prices(lg,ff.loc[g.player_id].reset_index().assign(age=g.age.values+1,pos=g.pos.values,par=par[:,-1],k=k,beta=g.pos.map(disc).values,live=f@W))
        w=pd.DataFrame(dict(gid=g.player_id.values,cls=t0+1,pos=g.pos.values,p=37*f@W*np.asarray(sc))); rows.append(w.assign(got=F.returned_rows(lg,w,val)))
    w=pd.concat(rows,ignore_index=True)
    at=rk[rk.league==lg].drop_duplicates(['cls','gsis_id']).set_index(['cls','gsis_id'])['rank']; d['rank']=[at.get((c,g),np.nan) for c,g in zip(d.cls,d.gid)]
    OUT[lg]=dict(d=d,price=price,w=w)
    zz=d[d.cls>=2010]; base=F.picks(zz,zz.assign(p=today)['p'] if False else today[zz.index],1,48)
    def trades(p0,p1,sel=None):
        g=[]
        for c in range(2014,2022):
            a=(d.cls==c).values&(True if sel is None else (d.pos==sel).values); b=(w.cls==c).values; q0,q1,y=p0[a].values,p1[a].values,d.got[a].values; V,Y=w.p[b].values,w.got[b].values
            near=np.abs(q0[:,None]-V)<=np.maximum(37,.25*q0[:,None]); mv=(np.sign(q1[:,None]-V)-np.sign(q0[:,None]-V))/2
            e=(mv*(y[:,None]-Y)*near).sum(1)/np.maximum(1,near.sum(1)); u=q0>=20
            if u.any(): g.append(e[u].mean())
        return f'{np.mean(g):+.2f} ({sum(np.array(g)>0)}/{len(g)})'
    print('=====',lg,'rookie est',{p:round(x,2) for p,x in raw(z).items()},'vet',{p:round(x,2) for p,x in held('live')[1].items()})
    for n in ['today']+names:
        p=price[n]; r=lambda m:round(d.got[m].sum()/p[m].sum(),2); wr=(d.pos=='WR'); small=wr&(today<100)
        new=F.picks(zz,p[zz.index],1,48); ch=pd.DataFrame(dict(c=base.cls,x=base['name'],y=new['name'],gain=new.got-base.got)); u=ch.query('x!=y').drop_duplicates(['c','x','y'])
        print(f"{n:12s} lift {lift.get(n,'')!s:6} ret all {r(d.cls>0)} "+' '.join(f'{q} {r(d.pos==q)}' for q in tp.POS)+f" | WR<100 {r(small)} WR100+ {r(wr&~small)} | mean WR {p[wr].mean():.0f} RB {p[d.pos=='RB'].mean():.0f} | rmse {((p-d.got)**2).mean()**.5:.1f} wr {((p-d.got)[wr]**2).mean()**.5:.1f} | trades {trades(today,p)} WR only {trades(today,p,'WR')} | per pick {ch.groupby('c').gain.mean().mean():+.1f} n {len(u)} mean {u.gain.mean() if len(u) else 0:+.0f}")
pickle.dump(OUT,open(os.path.join(os.environ['SCRATCH'],'out.pkl'),'wb'))
