"""Rookie draft logic from pick_values, evaluated entirely in undiscounted annual PAR."""
import numpy as np
import pandas as pd
from inputs import K,ROOT,POS

H=5
YS=[f'y{h}' for h in range(1,6)]
GRID=np.arange(1,301)
UDFA=300.
BOARD_SHIFT,BOARD_SD=.04,dict(QB=.78,RB=.40,WR=.42,TE=.35)
OWN_SHARE=.67
TEAMS=12

def kern(x, y, x0, bw):
    w = np.exp(-0.5 * ((np.asarray(x)[None, :] - np.asarray(x0)[:, None]) / bw) ** 2)
    return (w * np.asarray(y)[None, :]).sum(1) / w.sum(1)


def loclin(x, y, x0, bw):
    """Locally linear kernel smoother: no pull toward the middle at the ends."""
    x, y, out = np.asarray(x, float), np.asarray(y, float), []
    for a in np.asarray(x0, float):
        w = np.exp(-0.5 * ((x - a) / bw) ** 2)
        m, my = np.average(x, weights=w), np.average(y, weights=w)
        b = np.sum(w * (x - m) * (y - my)) / np.sum(w * (x - m) ** 2)
        out.append(my + b * (a - m))
    return np.array(out)



def history_spots(R, N, sims=2000, seed=2):
    """(N, H) lineup points a season for each of the first N spots of a rookie draft, from the rebuilt past drafts, with the
    same managers' spread around each player's place as the 2027 picks (0.5 + 0.2 x place; since Dec 12, 2026, before
    which the rebuilt order was taken as it stood, which ran the late rounds low against the 2027 picks: pick_draft_test.py)."""
    rng = np.random.default_rng(seed)
    per = []
    for _, g in R.groupby('rookie_season'):
        v = g.sort_values('spot')[YS].values; base = np.arange(1, len(v) + 1); acc = np.zeros((N, H))
        for _ in range(sims):
            acc += v[np.argsort(base + rng.normal(0, 1, len(v)) * (0.5 + 0.2 * base))[:N]]
        per.append(acc / sims)
    raw = pd.DataFrame(np.mean(per, 0), index=range(1, N + 1), columns=YS)
    spots = np.arange(1, N + 1)
    V = np.column_stack([np.minimum.accumulate(np.maximum(0.0, loclin(spots, raw[c].values, spots, 2.5))) for c in YS])
    return V, raw



def order_by_pick(F):
    """(position -> (300,)) expected log rank in a post-draft rookie draft at each NFL pick (rebuilt_drafts' kernel)."""
    F = F.assign(lr=np.log(F['rank'].where(F.ranked, F.n_ranked + 20)))
    return {pos: kern(np.log(F[F.pos == pos].pick), F[F.pos == pos].lr, np.log(GRID), 0.35) for pos in ('QB', 'RB', 'WR', 'TE')}


def after_draft(x, T, avg, fv, F, N, sims, rng):
    """(N, H) mean lineup points by spot and (N, players) how often each player goes there, in rookie drafts held after the NFL
    draft: picks drawn around the board rank and values moved with the pick; each player keeps his place in today's
    consensus (avg), moved by what his NFL pick does to a player's place in post-draft rookie drafts against his board
    rank (order_by_pick), plus managers' spread."""
    pos, n = x.pos.values, len(x)
    rank = np.log(x.proj_pick.fillna(UDFA).clip(1, UDFA).values)
    at_rank = np.clip(np.rint(np.exp(rank)), 1, UDFA).astype(int) - 1
    sd = np.array([BOARD_SD[p] for p in pos])
    picks = np.exp(rank[None, :] + BOARD_SHIFT + rng.normal(0, 1, (sims, n)) * sd[None, :])
    idx = np.where(picks > 262, int(UDFA), np.clip(np.rint(picks), 1, UDFA)).astype(int) - 1     # past the 7th round: undrafted
    ob = order_by_pick(F)
    scale = np.column_stack([fv[pos[j]][idx[:, j]] for j in range(n)]) ** OWN_SHARE
    scale /= scale.mean(0, keepdims=True)                   # each player's average over the draws stays his value now
    lr = np.log(avg)[None, :] + np.column_stack([ob[pos[j]][idx[:, j]] - ob[pos[j]][at_rank[j]] for j in range(n)])
    V = np.zeros((N, H)); who = np.zeros((N, n))
    for s in range(sims):
        o = np.lexsort((avg, lr[s])); spot = np.empty(n); spot[o] = np.arange(1, n + 1)
        order = np.argsort(spot + rng.normal(0, 1, n) * (0.5 + 0.2 * spot))[:N]
        V += T[order] * scale[s, order][:, None]; who[np.arange(N), order] += 1
    return V / sims, who / sims




def historical(i,lg,start,F):
    # Realized annual points under the target class's rules, before discount.
    d=i.draft
    r=d[d.season.between(2013,2021)].copy().rename(columns={'season':'rookie_season'})
    r=r[r.rookie_season+4<=2025].reset_index(drop=True)
    for j,c in enumerate(YS):
        a=i.lookup(r.gsis_id,r.rookie_season+j)
        r[c]=i.annual(a,r.position,i.rule(lg,start+j))
    for pos,g in r.groupby('position'):
        f=F[F.pos==pos]
        rank=f['rank'].where(f.ranked,f.n_ranked+20)
        r.loc[g.index,'order']=kern(np.log(f.pick),np.log(rank),np.log(g.pick),.35)
    r=r.sort_values(['rookie_season','order','pick'])
    r['spot']=r.groupby('rookie_season').cumcount()+1
    return r


def shares(i,r):
    z=r[r.spot<=48].groupby('position')[YS].sum()
    v=z.div(z.values@i.w,axis=0)
    np.testing.assert_allclose(v.values@i.w,1)
    return v


def current(i,lg,r,F,n,sims=4000):
    rk=pd.read_csv(ROOT/'data/rookies_2027.csv')
    b=i.board[(i.board.league==lg)&(i.board.draft_class==2027)]
    x=rk.merge(b[['player','pos','par5']],on=['player','pos'],how='left',validate='1:1')
    if len(x)<n or len(b.merge(rk,on=['player','pos']))!=len(b):
        raise ValueError('Check the exchange of rookie boards')
    for k in x.index[x.par5.isna()]:
        t=r[r.position==x.pos[k]]
        slot=x.proj_pick.fillna(UDFA).clip(1,UDFA)[k]
        x.loc[k,'par5']=kern(np.log(t.pick),t[YS].values@i.w,[np.log(slot)],.35)[0]
    T=shares(i,r).loc[x.pos].values*x.par5.values[:,None]
    np.testing.assert_allclose(T@i.w,x.par5)
    avg=x['avg_'+lg].values
    rng=np.random.default_rng(1)
    now=np.zeros((n,5))
    for _ in range(sims):
        now+=T[np.argsort(avg+rng.normal(size=len(x))*(.5+.2*avg))[:n]]/sims
    hist=i.history[(i.history.league==lg)&(i.history.draft_class>=2015)]
    fv={p:np.maximum(.001,kern(np.log(t.pick),t.direct,np.log(GRID),.3)) for p,t in hist.groupby('pos')}
    post,who=after_draft(x,T,avg,fv,F,n,sims,rng)
    np.testing.assert_allclose(who.sum(1),1)
    return np.minimum.accumulate(post,0),np.minimum.accumulate(now,0)


def run(i,lg,n):
    F=pd.read_csv(K/'rookie_ranks_2021-2025.csv')
    F=F[F.league==lg]
    past={y:historical(i,lg,y,F) for y in range(2025,2029)}
    v,now=current(i,lg,past[2027],F,n)
    generic,_=history_spots(past[2028],n)
    rows=[]
    for start,m in [(2027,v),(2028,generic)]:
        assert m.shape==(n,5) and np.isfinite(m).all() and (m>=0).all()
        assert np.all(np.diff(m,axis=0)<=1e-8)
        for k,a in enumerate(m):
            lag=start-2027
            rows.append(dict(league=lg,season=start,slot=k+1,par_window=a[:5-lag]@i.w[lag:],
                             par_full=a@i.w/(1.08**lag),**dict(zip(map(str,range(start,start+5)),a))))
    pd.DataFrame(rows).to_csv(i.out/f'slots_{lg}.csv',index=False)
    return {2027:v,2028:generic,'now':now},{y:shares(i,past[y]) for y in (2025,2026)}
