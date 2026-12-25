"""Bend the draft-pick curve freely in every career year.

usage: see panel.py. Also needs OLD_RAW weekly stats back to 1999 in RAW. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys,json,warnings; warnings.filterwarnings('ignore')
sys.argv=['x',os.environ['PROS'],os.environ['LATEST'],os.environ['INPUTS']]
sys.path.insert(0,ROOT+'/fit/conversion')
import fourteen as F, numpy as np, pandas as pd, pickle
om,study,tp,W=F.om,F.study,F.tp,F.W; S=tp.seasons(); KN=np.sqrt([4,20,50,90,130,200])
def cub(u):
    # natural cubic spline basis (non-linear part) on sqrt(pick)
    k=KN; d=lambda j:(np.clip(u-k[j],0,None)**3-np.clip(u-k[-1],0,None)**3)/(k[-1]-k[j]); return np.column_stack([d(j)-d(len(k)-2) for j in range(len(k)-2)])/50
class Shape:
    def __init__(s,kind,u): s.kind=kind; s.u=u; A=np.column_stack([np.ones(len(u)),u]); 
    def extra(s,u):
        if s.kind=='base': return np.empty((len(u),0))
        if s.kind=='log': B=lambda x:np.log(x**2)[:,None]
        else: B=cub
        A=np.column_stack([np.ones(len(s.u)),s.u]); b=np.linalg.lstsq(A,B(s.u),rcond=None)[0]; r=B(s.u)-A@b; sd=np.sqrt((r**2).mean(0)); out=(B(u)-np.column_stack([np.ones(len(u)),u])@b)
        if s.kind=='log': return out/sd
        U,D,Vt=np.linalg.svd(r/sd,full_matrices=False); return (out/sd)@Vt.T/ (D[0]/np.sqrt(len(s.u)))
def fit(Xtr,ytr,Xte,np_,lam):
    """frozen_fit with a ridge on the last np_ columns; lam None is an ordinary fit."""
    m,sd=Xtr.mean(0),Xtr.std(0)+1e-12; A=np.column_stack([np.ones(len(Xtr)),(Xtr-m)/sd]); q=Xtr.shape[1]; P=np.zeros(q+1); 
    if np_: P[-np_:]=lam*sd[-np_:]**-2
    b=np.linalg.lstsq(A.T@A+np.diag(P+1e-9),A.T@np.cbrt(ytr+.5),rcond=None)[0]
    for _ in range(300):
        eta=np.maximum(A@b,np.cbrt(.3)); mu,de=eta**3,3*eta**2; w=de**2/mu
        new=np.linalg.solve(A.T@(A*w[:,None])+np.diag(P+1e-9),A.T@(w*(eta+(ytr-mu)/de))); done=np.abs(new-b).max()<1e-8; b=(b+new)/2
        if done: break
    return np.maximum(b[0]+((Xte-m)/sd)@b[1:],0)**3
def annual(x,y,q,kind,lam):
    s=Shape(kind,x[:,0]); et,eq=s.extra(x[:,0]),s.extra(q[:,0]); n=et.shape[1]; X,Q=np.column_stack([x,et]),np.column_stack([q,eq]); return np.column_stack([fit(X,c,Q,n,lam) for c in y.T])
def dev(y,m): m=np.maximum(m,.3); return 2*(np.where(y>0,y*np.log(np.maximum(y,1e-9)/m),0)-(y-m)).sum()
GRID=[('base',0.)]+[('log',l) for l in(100.,30.,10.,3.)]+[('spline',l) for l in(100.,30.,10.,3.,1.)]
def score(x,y,c,g): 
    tot=0
    for k in np.unique(c): m=c==k; p=annual(x[~m],y[~m],x[m],*g); tot+=dev(y[m],p)+dev((y[m]@W),(p@W))
    return tot
if __name__=='__main__':
    from multiprocessing import Pool
    D={p:tp.read(p,F.PROS/'work',F.PROS/'outputs') for p in tp.POS}; res={}
    def job(a):
        lg,p,out=a; t=D[p][(D[p].cap_source=='held out')&(D[p].draft_class<=2021)]; x,y,c=t[tp.COLS[p]].to_numpy(float),tp.targets(t,S,lg),t.draft_class.values; keep=c!=out if out else np.ones(len(c),bool)
        return a,[score(x[keep],y[keep],c[keep],g) for g in GRID]
    jobs=[(lg,p,o) for lg in('sf','1qb') for p in tp.POS for o in [0,*range(2008,2022)]]
    with Pool(2) as po: res=dict(po.map(job,jobs,chunksize=2))
    pickle.dump(res,open(os.environ['SCRATCH']+'/curve_scores.pkl','wb'))
    for lg in('sf','1qb'):
        for p in tp.POS: r=np.array(res[lg,p,0]); print(lg,p,'deviance change vs today, all classes:',{f'{g[0]} {g[1]:.0f}':round(v-r[0]) for g,v in zip(GRID,r)},'base',round(r[0]),'| picked per class:',pd.Series([f'{GRID[int(np.argmin(res[lg,p,o]))][0]} {GRID[int(np.argmin(res[lg,p,o]))][1]:.0f}' for o in range(2008,2022)]).value_counts().to_dict())
