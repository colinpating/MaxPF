"""The same change on players already in the NFL. PROS is a build from before this change, NEW_PROS a checkout with it.

usage: see panel.py. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
exec(open(os.path.join(ROOT,'fit/rookie_bias/receiver.py')).read().split("OUT={}")[0].replace('os.path.abspath(__file__)','os.path.abspath("'+__file__+'")'))
sys.path.insert(0,ROOT+'/fit/ktc'); import credibility as cr; sys.path.insert(0,'/tmp/wtpm/tools')
from importlib.machinery import SourceFileLoader; tn=SourceFileLoader('tn',os.environ['NEW_PROS']+'/tools/trade_par.py').load_module()
spec=json.loads(open(ROOT+'/fit/blend/frozen.json').read())['winner']; save={}
for lg in('sf','1qb'):
    d,fr=F.forecasts(lg,rates[lg],S); d=d[d.gid.notna()].drop_duplicates('gid').reset_index(drop=True); k=F.NFL[lg]; slope,t=rates[lg]['live']; sh=json.load(open(ROOT+f'/fit/ktc/rookie_shares_{lg}.json'))['shares']
    # undiscounted annual draft values with the career step, old and new formula
    def annual(raise_,b,cutb):
        out=np.zeros((len(d),5))
        for (pos,cls),g in d.groupby(['pos','cls']):
            par=np.stack(g.par); kk=raise_*k; pts=tp.price(par,kk,[b[pos]]*len(g)); f=fr[pos].loc[g.row].assign(k=kk,beta=b[pos],par=par[:,-1],live=pts@W); sc,_=tp.extend(f,career[lg]['held'].get(str(cls),career[lg]['live'])); out[g.index]=pts*sc[:,None]
        if cutb: out*=np.where(d.pos=='RB',tn.back_share(d.pick.fillna(300),[True]*len(d)),1.)[:,None]
        return out
    PR={'old':annual(slope/k,t,False),'new':annual(1.1,{**t,'WR':0.},True),'10% only':annual(1.1,{**t,'WR':0.},False)}
    idx=pd.Series(d.index,index=d.gid); val=study.dollars(lg,v.drop_duplicates('player_id').set_index('player_id').pos.to_dict(),F.LATEST); disc=om.discounts(v,lg,k); rows=[]
    for t0 in range(2014,2021):
        o,ff=om.project(v,lg,t0,with_fifth=True); g=v[(v.t==t0)&(v.h==1)].drop_duplicates('player_id'); par=o.loc[g.player_id].values; f=par*k; f=f*(1+g.pos.map(disc).values[:,None]*(1-f/2).clip(min=0))
        sc,_x=om.extend_prices(lg,ff.loc[g.player_id].reset_index().assign(age=g.age.values+1,pos=g.pos.values,par=par[:,-1],k=k,beta=g.pos.map(disc).values,live=f@W)); f=f*np.asarray(sc)[:,None]
        w=pd.DataFrame(dict(gid=g.player_id.values,cls=t0+1,pos=g.pos.values,exp=g.exp.values,games=g.career.values if 'career' in g else np.nan,nfl=37*f@W)); w['got']=F.returned_rows(lg,w,val)
        young=w.gid.isin(idx.index)&(w.exp<=3); wt=np.zeros(len(w)); wt[young]=cr.weekly_weight(w.pos[young],w.games[young],w.exp[young],18,spec)
        for n,P in PR.items():
            z=f.copy()
            for i in np.where(young)[0]:
                q=d.loc[idx[w.gid[i]]]; e=int(w.exp[i]); s=sh[q.pos]['share']; tot=P[q.name]@W
                pri=np.array([ (P[q.name][e+1+h] if e+1+h<5 else tot*s[e+1+h] if e+1+h<len(s) else np.nan) for h in range(5)]); ok=np.isfinite(pri); z[i,ok]=wt[i]*pri[ok]+(1-wt[i])*f[i,ok]
            w[n]=37*z@W
        w['wt'],w['young']=wt,young; w['pick']=[d.pick[idx[x]] if x in idx.index else np.nan for x in w.gid]; rows.append(w)
    w=pd.concat(rows,ignore_index=True); save[lg]=w; y=w[w.young&(w.exp<=2)]
    r=lambda g,c:round(g.got.sum()/g[c].sum(),2); e=lambda g,c:round(((g[c]-g.got)**2).mean()**.5,1)
    print('=====',lg,'all young',len(y),{c:(r(y,c),e(y,c)) for c in('nfl','old','10% only','new')},'| vets exp4+',r(w[w.exp>=4],'nfl'))
    for p in tp.POS: g=y[y.pos==p]; print(p,len(g),{c:(r(g,c),e(g,c)) for c in('old','10% only','new')})
    b=y[y.pos=='RB']; 
    for x,g in b.groupby(pd.cut(b.pick,[0,32,64,105,150,262])): print('  RB picks',x,len(g),'avg',round(g.old.mean()),'got',round(g.got.mean()),{c:(r(g,c),e(g,c)) for c in('old','10% only','new')})
    for x,g in b.groupby('exp'): print('  RB exp',x,len(g),{c:(r(g,c),e(g,c)) for c in('old','new')})
    for n in('new','10% only'):
        G=[]
        for c in range(2015,2022):
            a=y[y.cls==c]; V=w[(w.cls==c)&(w.exp>=4)]
            if len(a)==0 or len(V)==0: continue
            near=np.abs(a.old.values[:,None]-V.nfl.values)<=np.maximum(37,.25*a.old.values[:,None]); mv=(np.sign(a[n].values[:,None]-V.nfl.values)-np.sign(a.old.values[:,None]-V.nfl.values))/2; q=(mv*(a.got.values[:,None]-V.got.values)*near).sum(1)/np.maximum(1,near.sum(1)); G.append(q[a.old.values>=20].mean())
        print('  close trades',n,round(np.mean(G),2),np.round(G,1))
pickle.dump(save,open(os.environ['SCRATCH']+'/young.pkl','wb'))
