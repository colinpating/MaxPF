"""Compare three ways of valuing the same players and fixed rosters, as of Week 17.

No incoming classes or post-cutoff transactions. All three see the same player pool.
The two path models start at the career transition, conditional on the observed anchor.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from fit import five_seasons as fs
from maxpf import sim
from maxpf.lineup import parse_slots

DATA = Path("/tmp/nfl/ktc")
ROOT = Path(__file__).resolve().parent
NAMES = ["Redux", "paths", "hybrid"]
DISC = 1.08**-np.arange(5, dtype=float)
TEAMS = 12
POS = fs.POS[:4]
H = np.arange(1, 6)


def blend_weights(values, target, ridge=1.):
    """Choose probabilities on 10 whole paths to approximate Redux annual title contributions.

    Nonnegative least squares on the simplex with a penalty for departing from
    uniform. One unit of penalty per squared probability, in title-point units.
    """
    n, k, _ = values.shape
    w = np.full((n,k), 1/k)
    step = 1 / ((values**2).sum(axis=(1,2)) + ridge)
    for _ in range(80):
        residual = np.einsum("nk,nkh->nh", w, values) - target
        grad = np.einsum("nh,nkh->nk", residual, values) + ridge*(w-1/k)
        z = w - step[:, None]*grad
        sorted_z = np.sort(z, axis=1)[:, ::-1]
        theta = ((np.cumsum(sorted_z, axis=1)-1)/np.arange(1,k+1)).max(axis=1)
        w = np.maximum(0, z - theta[:, None])
    return w


def history(weekly, meta, end):
    """Only complete donor paths. Include scoreless draft years and missed seasons."""
    known = weekly[weekly.season <= end]
    agg = known.groupby(["player_id","season"]).agg(
        pos=("position","last"), pts=("pts_lg","sum"), g=("week","nunique")).reset_index()
    annual = agg.set_index(["player_id","season"])[["pts","g"]]
    active = agg[["player_id","season","pos"]]
    rookie = meta.rename(columns={"rookie_season":"season","position":"pos"}).reset_index()
    rookie = rookie[rookie.pos.isin(POS) & rookie.draft_pick.notna()]
    rows = pd.concat([active, active.assign(season=active.season+1), rookie[active.columns]])
    rows = rows[rows.season.between(2012, end-5)].drop_duplicates(["player_id","season"]).reset_index(drop=True)
    assert (rows.season+5 <= end).all()
    profile = meta.reindex(rows.player_id).reset_index(drop=True)
    rows["age"] = rows.season + .666 - profile.birth
    rows["pick"] = profile.draft_pick.fillna(300)
    rows["rookie"] = rows.season.eq(profile.rookie_season) & profile.draft_pick.notna()
    def at(h):
        keys = pd.MultiIndex.from_arrays([rows.player_id, rows.season+h])
        return annual.reindex(keys).fillna(0).to_numpy(float)
    a, prev = at(0), at(-1)
    rows["games"] = a[:,1]
    rows["form"] = np.where(a[:,1]>0, a[:,0]/np.maximum(1,a[:,1]), prev[:,0]/np.maximum(1,prev[:,1]))
    return rows, np.stack([at(h) for h in H], axis=1)


def neighbors(x, donors):
    """Same age/pick, availability and scoring distance as the pilot, excluding self."""
    out = np.empty((len(x),10), int)
    for p in POS:
        for rookie in [True,False]:
            ix = np.flatnonzero((x.pos==p) & (x.exp.eq(0)==rookie))
            if not len(ix):
                continue
            pool = donors[(donors.pos==p) & (donors.rookie==rookie) & donors.age.notna()]
            q = x.iloc[ix]
            def gaps(a,b):
                return (a.to_numpy()[:,None]-b.to_numpy()[None,:])**2
            diff = (gaps(np.log1p(q.pick),np.log1p(pool.pick)) if rookie else gaps(q.age,pool.age)/4)
            diff += gaps(q.level,pool.form)/(3.5 if p=="QB" else 2.5)**2 + gaps(q.g,pool.games)/25
            diff[q.player_id.to_numpy()[:,None]==pool.player_id.to_numpy()[None,:]] = np.inf
            nearest = np.argsort(diff, axis=1, kind="stable")[:,:10]
            assert nearest.shape[1]==10 and np.isfinite(np.take_along_axis(diff,nearest,axis=1)).all()
            out[ix] = pool.index.to_numpy()[nearest]
    return out


def inputs(x, donors, future, sf):
    raw = future[neighbors(x, donors)]
    rates = np.maximum(raw[:,:,:,0],0)/np.maximum(raw[:,:,:,1],1)
    games = raw[:,:,:,1].astype(int)
    lv = dict(QB=15.47375 if sf else 18.59025, RB=9.5895, WR=10.164, TE=9.66075 if sf else 8.42325)
    values = np.maximum(0, rates-x.pos.map(lv).to_numpy()[:,None,None])*games*(.0757 if sf else .094)
    redux = x[["v"+str(i) for i in H]].to_numpy()
    w = blend_weights(values, redux)
    est = np.stack([redux, values.mean(axis=1), np.einsum("nk,nkh->nh",w,values)])
    return rates, games, w, est


def select(w, uniform):
    return np.minimum((w.cumsum(axis=1)[None] < uniform[:,:,None]).sum(axis=2), w.shape[1]-1)


def agreement(pred, actual):
    """Unweighted pair accuracy. Half credit for a forecast tie, ignore outcome ties."""
    i,j = np.triu_indices(len(actual),1)
    delta = actual[i]-actual[j]
    keep = np.abs(delta)>1e-9
    sign = np.sign(np.round(pred[i]-pred[j],9))
    return float(np.mean((1+np.sign(delta[keep])*sign[keep])/2)) if keep.any() else np.nan


def lineup_value(positions, values, sf):
    """Redux teamValue in the fixed-player case, with QB preference and four backups."""
    order = np.argsort(-values, kind="stable")
    chosen = set()
    def fill(allowed, count, threshold=0.):
        for i in order:
            if count == 0:
                break
            if i not in chosen and positions[i] in allowed and values[i]>=threshold:
                chosen.add(i)
                count -= 1
        return count
    for p,k in zip(POS,[1,2,2,1]):
        fill([p],k)
    fill(POS[1:],3 if sf else 2)
    if sf and fill(["QB"],1,.1):
        fill(POS,1)
    bench = [i for i in order if i not in chosen][:4]
    return sum(values[i] for i in chosen)+.25*values[bench].sum()


def team_score(owner, pos, values, sf):
    return np.array([lineup_value(pos[owner==i],values[owner==i],sf) for i in range(TEAMS)])


def mock(x, sf, rng):
    """Equal position counts. Randomize within each 12-player round of recent form."""
    owner = np.full(len(x),-1)
    for p, count in zip(POS, [3 if sf else 2,6,7,2]):
        ix = np.flatnonzero(x.pos==p)
        group = ix[np.argsort(-x.level.to_numpy()[ix])[:TEAMS*count]]
        assert len(group)==TEAMS*count
        owner[group] = np.concatenate([rng.permutation(TEAMS) for _ in range(count)])
    return owner


def observed(weekly, x, end, years):
    keys = pd.MultiIndex.from_product([x.player_id, np.arange(end+1,end+years+1), np.arange(1,18)])
    group = weekly[weekly.season.between(end+1,end+years)].groupby(["player_id","season","week"]).pts_lg.sum()
    v = group.reindex(keys).to_numpy().reshape(len(x),years,17).transpose(1,0,2)
    return np.maximum(np.nan_to_num(v),0.), np.isfinite(v)


def forecast(pts, active, prior):
    # Same trailing five-game prior as the simulated manager, with no current-week scores.
    total = pts.cumsum(axis=-1)
    played = active.cumsum(axis=-1)
    pred = ((5*prior[...,None]+total-pts)/(5+played-active))*active
    return pred, (5*prior+total[...,-1])/(5+played[...,-1])


def calendar(rng):
    reg = list(range(1,15))
    return sim.Season(list(range(1,18)),reg,fs.ns.round_robin(12,reg,rng),{},6,[[15],[16],[17]])


def finish(owner, pos, slots, pts, exp, seasons):
    n = len(pts)
    cols = np.broadcast_to(pos,(n,len(pos)))
    mx, act = fs.lineups(slots,owner,cols,pts,exp,12)
    teams = [sim.Team(i,str(i)) for i in range(12)]
    # Seasons can share one realized weekly score path over multiple schedule draws.
    results = []
    for season, rows in zip(seasons, np.array_split(np.arange(n), min(n,len(seasons))) if n>1 else [np.array([0])]*len(seasons)):
        r = sim._finish(teams,season,mx[rows],act[rows],{w:w-1 for w in season.weeks},len(rows))
        results.append(np.stack([r.maxpf, r.playoffs, r.place==1], axis=-1))
    return np.concatenate(results, axis=0)

def score_rosters(x, owner, fit, truth, sf, seed, paths=400):
    """Paired draws of players and schedules. Add the same fixed waiver options to every team."""
    rates, games, w, est = fit
    keep = owner>=0
    pos = x.pos.to_numpy()[keep]
    ix = np.array([POS.index(p) for p in pos])
    ids = np.flatnonzero(keep)
    own = owner[keep]
    slots = parse_slots(["QB","RB","RB","WR","WR","TE","FLEX","FLEX"] +
                        (["FLEX","SUPER_FLEX"] if sf else []))
    pool = dict(QB=17.,RB=10.,WR=10.,TE=9. if sf else 7.)
    waiver = np.tile([10. if sf else 13.,5.,5.,4.],12)
    full_owner = np.r_[own,np.repeat(np.arange(12),4)]
    full_pos = np.r_[ix,np.tile(np.arange(4),12)]
    horizon = len(truth[0])
    calendars = np.random.default_rng([seed,5])
    seasons = [[calendar(calendars) for _ in range(20)] for _ in range(horizon)]
    def scored(pts, exp, h):
        floor = np.broadcast_to(waiver[None,:,None], (len(pts),len(waiver),17))
        return finish(full_owner, full_pos, slots, np.concatenate([pts,floor],axis=1),
                      np.concatenate([exp,floor],axis=1),seasons[h])
    # A fixed observed weekly performance, played against 20 different schedules.
    prior = x.level.to_numpy()[keep].copy()
    observed_result = []
    for h,(pts, active) in enumerate(zip(*truth)):
        pred, prior = forecast(pts[keep],active[keep],prior)
        observed_result.append(scored(pts[keep][None],pred[None],h))
    predicted = []
    u = np.random.default_rng([seed,7]).random((paths,len(ids)))
    for probs in [np.full_like(w,.1), w]:
        choice = select(probs[keep],u)
        prior = np.broadcast_to(x.level.to_numpy()[keep],(paths,len(ids)))
        results = []
        for h in range(horizon):
            pts, exp, prior = fs.weekly(np.broadcast_to(ix,choice.shape),rates[ids,choice,h],
                                        games[ids,choice,h],prior,pool,np.random.default_rng([seed,h,13]),17)
            results.append(scored(pts,exp,h))
        predicted.append(np.stack(results))
    r = np.stack([team_score(own,pos,est[0,keep,h],sf) for h in range(horizon)])
    return r, np.stack(predicted), np.stack(observed_result)


def metrics(redux, sims, actual):
    """Keep lineup scores on their own scale. Compare ranks across all three."""
    # actual: season x schedule x team x outcome. sims: method x season x path x team x outcome
    avg = actual.mean(axis=1)
    pred = sims.mean(axis=2)
    out = {}
    for j,name in enumerate(["maxpf","playoffs","title"]):
        ranks = np.concatenate([redux[None], pred[...,j]])
        out[name+"_rank"] = [np.nanmean([agreement(p,a) for p,a in zip(m,avg[:,:,j])]) for m in ranks]
        if j:
            p = np.concatenate([np.full_like(pred[:1,...,j], .5 if j==1 else 1/12),pred[...,j]])
            out[name+"_brier"] = ((p[:,:,None,:]-actual[None,:,:,:,j])**2).mean(axis=(1,2,3))
    out["bias"] = (pred[...,0]-avg[None,...,0]).mean(axis=(1,2))
    if len(redux)==5:
        pwin = (sims[...,2]>0).any(axis=1).mean(axis=1)
        y = (actual[...,2]>0).any(axis=0)
        score = np.vstack([redux.sum(axis=0),pwin])
        out["any_rank"] = [agreement(row,y.mean(axis=0)) for row in score]
        prob = np.vstack([np.full(12,1-(11/12)**5),pwin])
        out["any_brier"] = ((prob[:,None,:]-y[None])**2).mean(axis=(1,2))
    return out


def league_rosters(folder, fmt, x, year):
    """Use the archived opening roster, with only returning players valued as of last December."""
    leagues = pd.read_csv(folder/"leagues.csv")
    league = leagues[(leagues.season==year) & (leagues.roster_positions.str.contains("SUPER_FLEX")== (fmt=="sf"))]
    if league.empty:
        return None
    from download import REL, get
    file = f"/tmp/nfl/raw/roster_weekly_{year}.csv"
    get(f"{REL}/weekly_rosters/roster_weekly_{year}.csv", file)
    lookup = pd.read_csv(file, usecols=["gsis_id","sleeper_id"],low_memory=False).dropna()
    mapping = dict(zip(lookup.sleeper_id.astype(float).astype(int).astype(str),lookup.gsis_id))
    weeks = pd.read_csv(folder/"weeks.csv.gz",dtype={"player_id":str})
    week = weeks[(weeks.league_id==league.league_id.iloc[0]) & (weeks.week==1)]
    result = pd.read_csv(ROOT/"replay/outcomes.csv.gz")
    result = result[(result.league==league.name.iloc[0]) & (result.season==year)].sort_values("roster_id")
    assert len(result)==12 and len(week)>0
    teams = dict(zip(result.roster_id,range(12)))
    holders = {mapping[p]:teams[r] for p,r in zip(week.player_id,week.roster_id) if p in mapping}
    own = x.player_id.map(holders).fillna(-1).astype(int).values
    assert min(np.bincount(own[own>=0],minlength=12))>=4
    labels = np.stack([result.maxpf, result.playoffs.astype(int), result.place.eq(1).astype(int)],axis=1)
    return own,labels[None,None]


def emit(kind, year, result):
    print("METRIC", kind, year, json.dumps({k:np.round(v,6).tolist() for k,v in result.items()}),flush=True)


def read_inputs(fmt):
    meta = pd.read_parquet("/tmp/nfl/raw/players.parquet")
    if "position" not in meta:
        meta["position"] = meta["position_group"]
    meta = meta.drop_duplicates("gsis_id").rename(columns={"gsis_id":"player_id"}).set_index("player_id")
    bd = pd.to_datetime(meta.birth_date,errors="coerce")
    meta["birth"] = bd.dt.year+(bd.dt.dayofyear-1)/365.25
    projected = pd.read_csv(DATA/f"redux_{fmt}.csv")
    weekly = pd.read_csv(DATA/f"weeks_{fmt}.csv")
    return meta, weekly, projected


def main(fmt, folder, repeats=8):
    sf = fmt=="sf"
    meta, weekly, projected = read_inputs(fmt)
    measured = pd.read_csv(ROOT/"ktc"/f"replay_title_odds_{fmt}.csv").set_index(["pid","season"]).d_title*100
    for end,x in projected.groupby("t"):
        end = int(end)
        x = x.reset_index(drop=True)
        assert x.player_id.is_unique
        fit = inputs(x, *history(weekly,meta,end), sf)
        horizon = min(5,2025-end)
        truth = observed(weekly,x,end,horizon)
        template = mock(x,sf,np.random.default_rng(1))
        selected = template>=0
        actual = np.array([[measured.get((p,end+h),0.) for h in H[:horizon]] for p in x.player_id])
        y = actual[selected] @ DISC[:horizon]
        guesses = fit[3][:,selected,:horizon] @ DISC[:horizon]
        emit("players",end,dict(n=int(selected.sum()), pair=[agreement(g,y) for g in guesses],
                                 rmse=np.sqrt(((guesses-y)**2).mean(axis=1)),
                                 top24=[y[np.argsort(-g)[:24]].mean() for g in guesses]))
        live = league_rosters(folder,fmt,x,end+1)
        if live:
            own, labels = live
            r,p,_ = score_rosters(x,own,fit,tuple(v[:1] for v in truth),sf,9000+end,paths=2000)
            out = metrics(r,p,labels)
            out["coverage"] = int((own>=0).sum())
            out["champ_rank"] = [rankdata(-v)[labels[0,0,:,2]==1].item() for v in
                                 [r[0], *p[:,0,:,:,2].mean(axis=1)]]
            emit("actual",end+1,out)
        scores = []
        for i in range(repeats):
            seed = end*100+i
            own = mock(x,sf,np.random.default_rng(seed))
            scores.append(metrics(*score_rosters(x,own,fit,truth,sf,seed)))
        emit("mock",end,{k:np.mean([s[k] for s in scores],axis=0) for k in scores[0]})


if __name__=="__main__":
    main(sys.argv[1],Path(sys.argv[2]))

