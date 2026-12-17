"""Matched five-horizon refit from weekly stats, using the same cut in each year."""
import json
import numpy as np
import pandas as pd
from scipy.special import ndtr
from sklearn.ensemble import HistGradientBoostingRegressor
from inputs import POS, ROOT


def panels(i):
    a=i.cut.reset_index().rename(columns={'season':'t'})
    # Include players absent through the cutoff in the same way in train and test.
    prev=i.whole.reset_index()[['player_id','season','pos']].rename(columns={'season':'t'})
    prev.t+=1
    b=pd.concat([a[['player_id','t','pos']],prev]).drop_duplicates(['player_id','t'])
    b=b[b.t.between(2010,2026)].reset_index(drop=True)
    info=i.draft.set_index('gsis_id')
    first=b.player_id.map(i.whole.reset_index().groupby('player_id').season.min())
    b['exp']=b.t-b.player_id.map(info.season).fillna(first)
    b['age']=b.player_id.map(info.age).fillna(22.5)+b.exp
    b['pick']=b.player_id.map(info.pick).fillna(300)
    # Current metadata also covers undrafted players and veterans active before 2008.
    live=pd.read_csv(i_path())
    live=live.drop_duplicates('player_id').set_index('player_id')
    for key in ['age','exp','pick']:
        b.loc[b.t==2026,key]=b.player_id.map(live[key]-(.25 if key=='age' else 0)).fillna(b[key])
    # Honor the position used by the current projection if a player changed positions.
    b.loc[b.t==2026,'pos']=b.player_id.map(live.pos).fillna(b.pos)
    params=json.loads((ROOT/'maxpf/next_params.json').read_text())['by_cut']
    xp=[0,3,6,9,12,15,17]
    decay={p:np.interp(i.week,xp,[params[k]['level'][p]['plain']['d'] for k in
        ('w0','w3','w6','w9','w12','w15','full')]) for p in POS}
    w=b.pos.map(decay)
    now,one,two=[i.lookup(b.player_id,b.t-h,h==0) for h in range(3)]
    b['g']=now.g
    b['prev']=one.g
    b['avail']=(now.g+one.g)/(min(i.week,16)+np.where((b.exp>0)|(one.g>0),16,0))
    b['n']=now.g+w*one.g+w*w*two.g
    for k in ['rec','rush',*i.lv]:
        b[k]=(now[k]+one[k]*w+two[k]*w*w)/b.n.clip(lower=.01)
        b['now'+k]=now[k]/now.g.clip(lower=1)
        b['last'+k]=one[k]/one.g.clip(lower=1)
    for p in POS:
        b['is'+p]=(b.pos==p).astype(int)
    return b[(b.g+b.prev>=4)&(b.exp>=0)].reset_index(drop=True)


def i_path():
    return ROOT/'fit/ktc/current/dynasty_title.csv'


def forecast(i,b,r,h,test_year):
    # Targets always end before the season at the test cutoff.
    train=b[b.t+h<test_year].copy().reset_index(drop=True)
    test=b[b.t==test_year].copy().reset_index(drop=True)
    later=i.lookup(train.player_id,train.t+h)
    train['games']=later.g
    train['ppg']=later[r]/later.g.clip(lower=1)
    train['par']=i.annual(later,train.pos,r)
    # Fit an age correction against PAR only. Inner folds hold out whole players.
    # No title calibration is applied to this forecast.
    fold=pd.util.hash_pandas_object(train.player_id,index=False).values%3
    for k in range(3):
        mask=fold==k
        train.loc[mask,'oof']=blend(i,train[~mask].copy(),train[mask].copy(),r).estimate.values
    test=blend(i,train.copy(),test,r)
    test['uncalibrated']=test.estimate
    for p,g in train.groupby('pos'):
        t=test[test.pos==p]
        bounds={'QB':[25,28,32,35],'RB':[25,28,29.5,31],'WR':[25,28,31],'TE':[25,28,31]}[p]
        for k in range(len(bounds)+1):
            sel=t.index[np.digitize(t.age,bounds,right=True)==k]
            u=g[np.digitize(g.age,bounds,right=True)==k]
            if p=='RB' and k==len(bounds):
                u=g[g.age>28]
            den=u.oof.sum()
            prior=.25*den+120
            test.loc[sel,'estimate']*=(u.par.sum()+prior)/(den+prior)
    return test[['player_id','pos','t','g','prev','estimate','uncalibrated','flat','marcel']]


def blend(i,train,test,r):
    typical=(train[r]*train.n).groupby(train.pos).sum()/train.groupby('pos').n.sum()
    for d in (train,test):
        d['level']=(d[r]*d.n+4*d.pos.map(typical))/(d.n+4)
        d['surplus']=d.level-d.pos.map(i.lv[r])
        d['flat']=np.maximum(0,d[r]-d.pos.map(i.lv[r]))*np.clip(d.avail,0,1)*16
    for p,g in train.groupby('pos'):
        t=test[test.pos==p]
        gx=lambda z: np.c_[np.ones(len(z)),z.avail,z.age-27,(z.age-27)**2,z.surplus]
        px=lambda z: np.c_[np.ones(len(z)),z.level,z.age-27]
        gm=np.linalg.lstsq(gx(g),g.games,rcond=None)[0]
        u=g[g.games>=6]
        pm=np.linalg.lstsq(px(u),u.ppg,rcond=None)[0]
        sd=max(.01,np.std(u.ppg-px(u)@pm))
        gap=px(t)@pm-i.lv[r][p]
        z=gap/sd
        test.loc[t.index,'marcel']=np.clip(gx(t)@gm,0,16)*(gap*ndtr(z)+sd*np.exp(-z*z/2)/np.sqrt(2*np.pi))
    feat=['level','surplus','age','exp','avail','g','prev','pick','rush','rec',r,'now'+r,'last'+r,
          'nowrec','nowrush',*['is'+p for p in POS]]
    # Compact offline challenger. No contract, depth chart or snap data in the weekly panel.
    reg=HistGradientBoostingRegressor(max_iter=80,max_leaf_nodes=9,min_samples_leaf=35,
        learning_rate=.055,l2_regularization=10,random_state=73,early_stopping=False,
        monotonic_cst=[1,1]+[0]*(len(feat)-2))
    reg.fit(train[feat],train.par)
    wt=np.where(test.g>0,max(.25,.5-.05*max(0,i.week-12)),0.)
    val=test.marcel*(1-wt)+wt*np.maximum(0,reg.predict(test[feat]))
    test['estimate']=np.where(test.pos=='QB',.7*val+.3*test.flat,val)
    return test

def run(i):
    b=panels(i)
    projected={}
    checks=[]
    for year in [2018,2019,2020,2026]:
        for lg in ['sf','1qb']:
            for j in range(5):
                r=i.rule(lg,2027+j)
                t=forecast(i,b,r,j+1,year)
                if j==0:
                    x=t[['player_id','pos','t','g','prev']].copy()
                    x['league']=lg
                    for c in ['estimate','uncalibrated','flat','marcel','actual','started']:
                        x[c]=0.
                assert x.player_id.equals(t.player_id)
                x[str(2027+j)]=t.estimate
                for c in ['estimate','uncalibrated','flat','marcel']:
                    x[c]+=i.w[j]*t[c]
                if year!=2026:
                    y=i.lookup(t.player_id,t.t+j+1)
                    x['actual']+=i.w[j]*i.annual(y,t.pos,r)
                    if lg=='sf':
                        sim=pd.read_csv(i.replay/f'annual-{r}.csv')
                        lookup=sim[sim.season==year+j+1].set_index('pid').d_started
                        x['started']+=i.w[j]*t.player_id.map(lookup).fillna(0)
            if year==2026:
                projected[lg]=x.drop(columns=['actual','started']).set_index('player_id')
            else:
                if lg=='1qb': x['started']=np.nan
                checks.append(x)
    pd.concat(projected.values()).to_csv(i.out/'veterans.csv')
    valid=pd.concat(checks,ignore_index=True)
    valid.to_csv(i.out/'veteran_test.csv',index=False)
    rows=[]
    for lg,d in valid.groupby('league'):
        for label,u in [('all',d),*d.groupby('pos')]:
            for col in (['actual','started'] if lg=='sf' else ['actual']):
                for method in ['flat','marcel','uncalibrated','estimate']:
                    e=u[method]-u[col]
                    rows.append(dict(league=lg,group=label,n=len(u),outcome=col,forecast=method,
                        rmse=np.sqrt((e**2).mean()),mae=e.abs().mean(),bias=e.mean()))
    pd.DataFrame(rows).to_csv(i.out/'validation.csv',index=False)
    return projected
