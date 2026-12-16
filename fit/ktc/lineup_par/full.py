"""Adapter for the full refresh host. Refit the existing usage model for each scoring rule.

Launch via build.py --full from the normal MaxPF fitting environment. No fallback
to the compact model when the original components or parquet files are missing.
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from inputs import K,ROOT


def refit(i,r,m):
    # All features and all target horizons in one pass must use a single rule.
    m.LV=i.lv[r]
    m.K=1.0
    m.TE_BONUS=float(r)/100-.5
    m.LG='1qb' if r=='50' else 'sf'
    # Keep the original expected-touchdown adjustment separate from the TE premium.
    d=m.d
    adj=d.pts_lvl-d.pts_lg
    d['pts_lg']=(d.pts+m.TE_BONUS*d.receptions.fillna(0)*(d.position=='TE')).clip(lower=0)
    d['pts_lvl']=d.pts_lg+adj
    m.FULL=m.seasons(d)
    m.FULL['pos']=m.FULL.player_id.map(m.pos)
    m.FULL['value']=i.annual(m.FULL.rename(columns={'pts':r}),m.FULL.pos,r)
    m.B,m.TYPICAL=m.build()
    B=m.B
    f=m.boosted.add_features(B[B.t.between(2013,2024)|(B.t==2026)],d,m.LV,m.TE_BONUS,m.WEEK_NOW)
    past=f[f.t<=2024].copy()
    past['fold']=past.player_id.map(m.boosted.folds(past.player_id))
    # Common evaluation population so the two SF runs can be stitched by player.
    past['test']=past.t.between(2014,2020)&(past.g+past.g_prev>=4)
    c=m.heldout(past,['player_id','pos','age','pick','exp']).set_index(['player_id','t']).sort_index()
    now=f[(f.t==2026)&(f.g+f.g_prev>=4)].copy()
    tree=m.boosted.fit_predict(past,now,m.SEEDS)
    pred=np.zeros_like(tree)
    for p,lv in m.LV.items():
        subset=past[past.pos==p]
        mask=now.pos.eq(p).to_numpy()
        fits=[m.marcel_fit(subset,h,lv) for h in range(1,6)]
        pred[mask]=m.marcel(fits,now.loc[mask],lv)
    wt=np.where(now.g>0,m.BOOST,0.)[:,None]
    pred=pred*(1-wt)+tree*wt
    qb=now.pos.eq('QB').to_numpy()
    pred[qb]=m.QB_MIX*pred[qb]+(1-m.QB_MIX)*now.loc[qb].apply(m.flat,axis=1).values[:,None]
    o=now[['player_id','pos','age','pick','exp']].copy()
    o.age+=.25
    o[[f't{y}' for y in range(2027,2032)]]=pred
    return c,o.set_index('player_id').sort_index()


def combine(i,lg,passes):
    import recal
    base=passes[i.rule(lg,2027)]
    c,o=[frame.copy() for frame in base]
    for h in range(1,6):
        ck,ok=passes[i.rule(lg,2026+h)]
        if not (ck.index.equals(c.index) and ok.index.equals(o.index)):
            raise ValueError('Inconsistent full-model cohorts')
        c[f'p{h}']=ck[f'p{h}']
        c[f'a{h}']=ck[f'y{h}']
        c[f'y{h}']=ck[f'y{h}']
        o[f't{2026+h}']=ok[f't{2026+h}']
    c['pred3']=c.p1+c.p2+c.p3
    c['act3']=c.y1+c.y2+c.y3
    # Refit every age and draft adjustment on PAR. Retain a small upper tail
    # for the piecewise fit, in place of the old title-unit breakpoint.
    old=recal.KNEE
    try:
        recal.KNEE=float(c[[f'p{h}' for h in range(1,6)]].sum(axis=1).quantile(.95))
        sa=recal.fit_chain(c)
    finally:
        recal.KNEE=old
    path=i.out/f'full_age_{lg}.json'
    path.write_text(json.dumps(sa,allow_nan=False))
    out,_,_=recal.apply(o,c,season_age=path)
    cols=[str(y) for y in range(2027,2032)]
    out[cols]=out[['t'+k for k in cols]].values
    out['estimate']=out[cols].values@i.w
    if not np.isfinite(out.estimate).all() or (out[cols]<0).any().any():
        raise ValueError('Invalid full model projection')
    c.to_csv(i.out/f'full_folds_{lg}.csv')
    return out[['pos',*cols,'estimate']]


def run(i):
    if not Path('/tmp/nfl/raw/ep_weekly_2026.parquet').is_file():
        raise FileNotFoundError('Full mode requires the weekly refresh raw files in /tmp/nfl/raw')
    sys.path[:0]=[str(K),str(ROOT/'fit'),str(ROOT)]
    original=sys.argv
    try:
        sys.argv=['dynasty_title.py','sf']
        import dynasty_title as m
    finally:
        sys.argv=original
    assert m.WEEK_NOW==i.week and m.LINE and not m.COMPS
    m.d=m.d[m.d.week<=np.where(m.d.season<=2020,16,17)].copy()
    passes={r:refit(i,r,m) for r in i.lv}
    proj={lg:combine(i,lg,passes) for lg in ('sf','1qb')}
    pd.concat(proj,names=['league']).to_csv(i.out/'veterans.csv')
    return proj
