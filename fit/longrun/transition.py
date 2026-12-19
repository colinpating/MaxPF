"""Four one-step aging fits. Integrate over states instead of aging a fractional starter."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.special import expit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ktc"))
import one_method as om

# Active by games and points per game relative to replacement. One year away
# can return. The remaining probability is in an absorbing state, worth zero.
GAMES=np.array([1.,5.,10.,14.,17.])
MARG=np.array([-11.,-5.,-1.,.25,2.,5.,8.,12.,17.,24.])
G=np.repeat(GAMES,len(MARG))
M=np.tile(MARG,len(GAMES))
ACTIVE=len(G)
VALUE=np.r_[G*M.clip(min=0),0.,0.]
N=len(VALUE)
MC=np.arange(18,56)
RULES={'sf':'100','1qb':'50'}


def split(grid,x):
    i=np.searchsorted(grid,x).clip(1,len(grid)-1)
    w=((x-grid[i-1])/(grid[i]-grid[i-1])).clip(0,1)
    return i-1,1-w,i,w


def sprinkle(dst,p,g,m):
    """Bilinear assignment preserves expected games and positive margin."""
    lo,l,hi,h=split(GAMES,g)
    j,a,k,b=split(MARG,m)
    rows=np.arange(len(dst))
    for x,r in [(lo,l),(hi,h)]:
        for y,s in [(j,a),(k,b)]:
            dst[rows,x*len(MARG)+y]+=p*r*s


def state(play,games,share,margin,lv,typ):
    v=np.zeros((len(play),N))
    sprinkle(v,play*share,games,np.clip(margin,.25,24))
    # Two kinds of sub-replacement player. Keep the negative margin below zero.
    below=np.clip(typ-lv-1,-10,-1.)
    sprinkle(v,play*(1-share),games,below*np.ones(len(play)))
    return v


def design(g,m,age,lv,typ):
    # One annual step. At year five there is no observed draft or recent-trend update.
    shrunk=((m+lv-typ)*g/(g+4)/5).clip(-2.5,2)
    return np.column_stack([np.ones(len(g)),shrunk,shrunk.clip(min=0),
        (shrunk-1).clip(min=0),g/14,(g==0)*1.,((g==0)&(m>0))*1.,
        np.log1p(g)/3]+[(age+1-k).clip(min=0)/4 for k in om.KNOTS])


def observations(seasons,meta,lg):
    """One exposure per active year plus one possible comeback after an absence."""
    key=RULES[lg]
    x=seasons.reset_index().query('season<=2025').copy()
    x['age']=((pd.to_datetime(x.season.astype(str)+'-09-01')-
        pd.to_datetime(x.player_id.map(meta.birth_date),errors='coerce')).dt.days/365.25).fillna(
        x.season-x.player_id.map(meta.rookie_season)+22.98).fillna(26)
    x['m']=x[key]/x.g-x.pos.map(om.LV[key])
    def follow(d):
        f=seasons.reindex(pd.MultiIndex.from_arrays([d.player_id,d.season+1])).fillna(0)
        d['nextg']=f.g.to_numpy()
        d['nextm']=f[key].to_numpy()/np.maximum(d.nextg,1)-d.pos.map(om.LV[key])
        return d
    active=follow(x[x.season<2025].copy())
    away=active[(active.nextg==0)&(active.season<2024)].copy()
    away['age']+=1
    away['season']+=1
    away['g']=0
    return pd.concat([active,follow(away)],ignore_index=True)


class Kernel:
    def __init__(self,pairs,pos,lg,end,ridge):
        self.lv=om.LV[RULES[lg]][pos]
        self.typ=om.TYPICAL[pos]
        d=pairs[(pairs.pos==pos)&pairs.season.between(max(1999,end-15),end-1)]
        assert d.season.max()==end-1
        self.support=(len(d),d.player_id.nunique(),int((d.g>0).sum()))
        x=design(d.g.values,d.m.values,d.age.values,self.lv,self.typ)
        g=d.nextg.to_numpy()
        m=d.nextm.to_numpy()
        cap=max(24.,float(m.max())+1)
        self.co=[om.fit(x,y,w,q*ridge) for y,w,q in [
            ((g>0)*1.,np.ones(len(g)),4),
            ((g-1)/16,(g>0)*1.,3),
            ((m>0)*1.,g/12,3),
            (m.clip(min=0)/cap,(m>0)*g/12,1)]]
        self.cap=cap
        # A rookie has a projected annual PAR but no separate survival fit.
        # Use the distribution of observed positive seasons to split this expectation.
        positive=d[(d.g>0)&(d.m>0)]
        self.scale=(positive.m*positive.g).mean()
        self.rgames=positive.g.mean()
        self.base_share=len(positive)/max(1,(d.g>0).sum())
        self.active_mean=d.loc[d.g>0,'g'].mean()

    def transitions(self,shift,returning):
        g=np.tile(np.r_[G,0.,0.],len(MC))
        m=np.tile(np.r_[M,-1.,1.],len(MC))
        x=design(g,m,np.repeat(MC,N),self.lv,self.typ)
        play=expit(x@self.co[0]+shift)
        games,hit,margin=[expit(x@c) for c in self.co[1:]]
        p=state(play,1+16*games,hit,margin*self.cap,self.lv,self.typ)
        if returning:
            p[np.arange(len(g)),ACTIVE+(m>0).astype(int)]=(1-play)*(g>0)
        assert (p.sum(1)<=1+1e-10).all()
        return p.reshape(len(MC),N,N)

    def initial(self,d,method):
        if 'survival' in d and method=='direct':
            p=state(d.survival.to_numpy(),d.games_if_active.to_numpy(),d.hit.to_numpy(),
                    d.margin.to_numpy(),self.lv,self.typ)
        else:
            # Reconstruct a mixture with E[PAR] equal to the fifth forecast.
            # High means imply both a better chance of surviving and more per start.
            y=d.par.to_numpy().clip(min=0)
            active_above=np.minimum(.98,y/self.scale)
            extra=np.sqrt(active_above)*(1-self.base_share)
            if method=='sparse':
                extra=active_above*(1-self.base_share)
            play=np.minimum(1,active_above+extra)
            p=np.zeros((len(y),N))
            sprinkle(p,active_above,np.full(len(y),self.rgames),
                np.clip(y/np.maximum(1e-10,active_above)/self.rgames,.25,24))
            sprinkle(p,play-active_above,np.full(len(y),self.active_mean),
                     np.full(len(y),np.clip(self.typ-self.lv-1,-10,-1.)))
        np.testing.assert_allclose(p@VALUE,d.par,atol=1e-7)
        return p


def roll(p,age,t):
    """Time step starts at year five. The first returned expectation is for year six."""
    active=[]
    par=[]
    for step in range(5):
        yr=(age+step-MC[0]).clip(0,len(MC)-1).astype(int)
        new=np.zeros_like(p)
        for j in np.unique(yr):
            use=yr==j
            new[use]=p[use]@t[j]
        p=new
        par.append(p@VALUE)
        active.append(p[:,:ACTIVE].sum(1))
    return np.column_stack(par),np.column_stack(active)
