"""League scoring and discounted lineup points for the 2027–31 comparison."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

K=Path(__file__).resolve().parents[1]
ROOT=K.parents[1]
POS=['QB','RB','WR','TE']


class Inputs:
    def __init__(self, prospect, out, latest, replay):
        self.out=Path(out)
        self.replay=Path(replay)
        schema=json.loads((self.out/'rules.json').read_text())
        if schema['version']!='lineup-par-1':
            raise ValueError('Incompatible board')
        self.lv=schema['thresholds']
        self.rate=schema['scoring']
        self.w=np.array(schema['weights'])
        np.testing.assert_allclose(self.w,1/1.08**np.arange(5))
        self.board=pd.read_csv(self.out/'prospects.csv')
        self.history=pd.read_csv(self.out/'prospect_history.csv')
        self.live=json.loads((K/'current/roster_titles.json').read_text())
        self.lgs=json.loads(Path(latest).read_text())['leagues']
        self.week=self.live['week']
        assert len(self.lgs)==2 and all(g['season']==2026 and not g['error'] and g['last_scored']==self.week for g in self.lgs)
        self.draft=pd.read_csv(Path(prospect)/'data/nfl/draft_picks.csv',low_memory=False)
        self.draft=self.draft[self.draft.gsis_id.notna() & self.draft.position.isin(POS)].drop_duplicates('gsis_id')
        weekly=[]
        for y in range(2008,2027):
            d=pd.read_csv(Path(prospect)/f'data/nflw/stats_player_week_{y}.csv')
            d=d[(d.season_type=='REG') & d.position.isin(POS) & d.week.between(1,16 if y<=2020 else 17)].copy()
            if y==2026 and d.week.max()!=self.week:
                raise ValueError('Refresh weekly data and the two league snapshots together')
            weekly.append(d)
        d=pd.concat(weekly,ignore_index=True)
        assert not d.duplicated(['player_id','season','week']).any()
        d['rec']=d.receptions.fillna(0)
        for r in self.lv:
            d[r]=(d.fantasy_points_ppr.fillna(0)-.5*d.rec+(float(r)/100-.5)*d.rec*(d.position=='TE')).clip(lower=0)
        self.whole=self.aggregate(d)
        self.cut=self.aggregate(d[d.week<=self.week])

    def aggregate(self,d):
        return d.groupby(['player_id','season']).agg(g=('week','size'),pos=('position','last'),
            rec=('rec','sum'),rush=('rushing_yards','sum'),**{r:(r,'sum') for r in self.lv})

    def rule(self,lg,year):
        return str(self.rate[lg][str(year)])

    def lookup(self,idx,year,partial=False):
        keys=pd.MultiIndex.from_arrays([idx,year])
        return (self.cut if partial else self.whole).reindex(keys).reset_index(drop=True).fillna(0)

    def annual(self,a,pos,r):
        return np.maximum(0,a[r].to_numpy()-a.g.to_numpy()*np.array([self.lv[r][p] for p in pos]))

    def calibrate(self):
        rows=[]
        for r in self.lv:
            a=pd.read_csv(self.replay/f'annual-{r}.csv')
            assert not a.duplicated(['pid','season']).any() and set(a.season)==set(range(2015,2026))
            x=np.maximum(0,a.pts-a.g*a.pos.map(self.lv[r])).to_numpy()
            y=a.d_title.to_numpy()
            good=np.isfinite(x)&np.isfinite(y)
            assert good.all()
            def slope(mask):
                return float(x[mask]@y[mask]/(x[mask]@x[mask]))
            train=a.season<2020
            b=slope(train)
            err=(b*x-y)[~train]
            rows.append(dict(TE_points=float(r)/100,titles_per_100_PAR=100*slope(good),
                fit_2015_19=100*b,validation_mae_titles=np.abs(err).mean(),validation_bias_titles=err.mean(),
                n_test=len(err),n=len(a)))
        pd.DataFrame(rows).to_csv(self.out/'title_calibration.csv',index=False)
        return {str(round(t['TE_points']*100)):t['titles_per_100_PAR'] for t in rows}
