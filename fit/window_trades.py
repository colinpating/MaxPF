"""Controlled one-for-one choices. No market, pick or trade acceptance assumption."""
import sys
import numpy as np
import pandas as pd

from fit import window_eval as w


def best(pts, positions, sf):
    """Best lineup for 1 QB, 2 RB, 2 WR, TE plus 2 flex or 3 flex and superflex.

    pts: paths x teams x players x weeks. All values are nonnegative.
    """
    total = 0.
    flex = []
    for j, need in enumerate((1,2,2,1)):
        mask = positions==j
        fallback = np.array([10. if sf else 13.,5.,5.,4.])[j]
        floor = np.full((*pts.shape[:2],1,pts.shape[-1]),fallback)
        scores = np.sort(np.concatenate([np.where(mask[None,:,:,None],pts,0.),floor],axis=2),axis=2)
        total = total + scores[:,:,-need:,:].sum(axis=2)
        if j==0:
            second = scores[:,:,-2,:]
        else:
            flex.append(scores[:,:,-(need+4):-need,:])
    left = np.sort(np.concatenate(flex,axis=2),axis=2)
    if sf:
        return total+left[:,:,-3:,:].sum(axis=2)+np.maximum(second,left[:,:,-4,:])
    return total+left[:,:,-2:,:].sum(axis=2)


def offers(x, sf, seed):
    """For each team compare a top-two player at one position to another team's same slot."""
    rng = np.random.default_rng(seed)
    owner = w.mock(x,sf,rng)
    before = np.stack([np.flatnonzero(owner==i) for i in range(12)])
    after = before.copy()
    for i in range(12):
        position = w.POS[(i+seed)%4]
        rank = rng.integers(2)
        def candidate(team):
            ix = before[team]
            loc = np.flatnonzero(x.pos.to_numpy()[ix]==position)
            return loc[np.argsort(-x.level.to_numpy()[ix[loc]])[rank]]
        other = (i+rng.integers(1,12))%12
        after[i,candidate(i)] = before[other,candidate(other)]
    return before, after


def gain(pts, positions, before, after, sf):
    def score(roster):
        return best(pts[:,roster,:14],positions[roster],sf).sum(axis=-1).mean(axis=0)
    return score(after)-score(before)


def run(x, fit, truth, sf, seed, draws=240):
    a,b = offers(x,sf,seed)
    ix = np.unique(a)
    a,b = np.searchsorted(ix,a),np.searchsorted(ix,b)
    positions = x.pos.to_numpy()[ix]
    pos = np.array([w.POS.index(p) for p in positions])
    rates,games,weights,est = fit
    pool = dict(QB=17., RB=10., WR=10., TE=9. if sf else 7.)
    u = np.random.default_rng([seed,7]).random((draws,len(ix)))
    gains = np.zeros((4,12))
    for h,pts in enumerate(truth[0]):
        gains[0] += w.DISC[h]*gain(pts[None,ix,:],pos,a,b,sf)
        def redux(roster):
            return np.array([w.lineup_value(positions[r],est[0,ix[r],h],sf) for r in roster])
        gains[1] += w.DISC[h]*(redux(b)-redux(a))
    for j,probs in enumerate([np.full_like(weights,.1),weights]):
        choice = w.select(probs[ix],u)
        prior = np.broadcast_to(x.level.to_numpy()[ix],choice.shape)
        for h in range(len(truth[0])):
            scores,_,prior = w.fs.weekly(np.broadcast_to(pos,choice.shape),rates[ix,choice,h],
                                        games[ix,choice,h],prior,pool,np.random.default_rng([seed,h,13]),17)
            gains[2+j] += w.DISC[h]*gain(scores,pos,a,b,sf)
    return gains


def summarize(gains):
    diff = gains[0]
    hit = (np.sign(np.round(gains[1:],7))*np.sign(diff)+1)/2
    keep = np.abs(diff)>1e-6
    return dict(n=int(keep.sum()), accuracy=hit[:,keep].mean(axis=1),
                weighted=(hit@np.abs(diff))/np.abs(diff).sum(),
                missed_points=((1-hit)*np.abs(diff)).mean(axis=1),
                tied_forecasts=(np.abs(gains[1:])<1e-7).sum(axis=1))


def main(fmt):
    meta, weekly, projections = w.read_inputs(fmt)
    for end,x in projections.groupby("t"):
        end = int(end)
        x = x.reset_index(drop=True)
        sf = fmt=="sf"
        fit = w.inputs(x,*w.history(weekly,meta,end),sf)
        obs = w.observed(weekly,x,end,min(5,2025-end))
        result = np.hstack([run(x,fit,obs,sf,end*100+i) for i in range(8)])
        w.emit("swaps",end,summarize(result))


if __name__=="__main__":
    main(sys.argv[1])
