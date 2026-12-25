"""Scored points by NFL draft pick for the 1999-2021 classes.

usage: see panel.py. Also needs OLD_RAW weekly stats back to 1999 in RAW. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys,warnings; warnings.filterwarnings('ignore'); import numpy as np,pandas as pd; from pathlib import Path
sys.path[:0]=[os.environ['PROS']+'/tools']; import trade_par as tp
RAW=Path(os.environ['RAW']); pl=pd.read_parquet(RAW/'players.parquet').dropna(subset=['gsis_id','draft_year','draft_pick']).drop_duplicates('gsis_id')
S=[]
for y in range(1999,2026):
    d=pd.read_parquet(RAW/f'stats_player_week_{y}.parquet'); d=d[(d.season_type=='REG')&(d.week<=(16 if y<=2020 else 17))]
    pts=(d.fantasy_points.fillna(0)+d.fantasy_points_ppr.fillna(0))/2; d=d.assign(half=pts,te=pts+.5*d.receptions.fillna(0)); S.append(d.groupby('player_id').agg(half=('half','sum'),te=('te','sum'),g=('week','nunique')).assign(season=y).reset_index())
S=pd.concat(S).set_index(['player_id','season']); LV={'sf':dict(zip(tp.POS,tp.LEVEL['100'])),'1qb':dict(zip(tp.POS,tp.LEVEL['50']))}
pl=pl[pl.position.isin(tp.POS)|pl.position.isin(['FB','HB'])]; pl['pos']=pl.position.replace({'HB':'RB','FB':'RB'}); pl=pl[pl.pos.isin(tp.POS)]
rows=[]
for r in pl[pl.draft_year.between(1999,2021)].itertuples():
    for lg in('sf','1qb'):
        v=0
        for h in range(5):
            k=(r.gsis_id,int(r.draft_year)+h)
            if k in S.index: x=S.loc[k]; v+=max(0,(x.te if r.pos=='TE' and lg=='sf' else x.half)-x.g*LV[lg][r.pos])*tp.W[h]
        rows.append((lg,int(r.draft_year),r.pos,r.position,int(r.draft_pick),v))
D=pd.DataFrame(rows,columns='lg cls pos rawpos pick a'.split()); D.to_pickle(os.environ['SCRATCH']+'/old.pkl')
D['b']=pd.cut(D.pick,[0,16,32,64,105,150,300],labels=['1-16','17-32','33-64','65-105','106-150','151+']); D['era']=np.where(D.cls<2008,'1999-2007','2008-21')
for lg in('sf','1qb'):
    z=D[D.lg==lg]; print(lg); print(z.pivot_table(index=['pos','b'],columns='era',values='a',aggfunc=['mean','size']).round(1).to_string())
    z=z[(z.pos=='RB')&(z.rawpos!='FB')]; print('RB no FB',z.pivot_table(index='b',columns='era',values='a',aggfunc=['mean','size']).round(1).to_string())
