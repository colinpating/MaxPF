"""One smooth bend per position, held toward the live curve.

usage: see panel.py. Also needs OLD_RAW weekly stats back to 1999 in RAW. Prints totals.
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import curve as C, numpy as np, pandas as pd, pickle
F,tp,S,W=C.F,C.tp,C.S,C.W; PK=np.arange(1,263); BB=np.column_stack([np.sqrt(PK),C.cub(np.sqrt(PK))]); 
def basis(u,ref):
    A=np.column_stack([u,C.cub(u)]); m,sd=ref.mean(0),ref.std(0); r=(ref-m)/sd; U,D,Vt=np.linalg.svd(r,full_matrices=False); keep=D>1e-6*D[0]; return ((A-m)/sd)@Vt.T[:,keep]/(D[keep]/np.sqrt(len(ref)))
def mult(F0,y,B,lam,old=None):
    # y ~ F0*exp(level + B g), Poisson weights, ridge lam on g, free level (old classes get their own)
    n=1+(old is not None and old.any()); X=np.column_stack([np.ones(len(y))]+([old*1.] if n==2 else [])+[B]); P=np.zeros(X.shape[1]); P[n:]=lam; b=np.zeros(X.shape[1])
    for _ in range(100):
        mu=np.maximum(F0*np.exp(np.clip(X@b,-4,4)),.05); g=X.T@(y-mu)-P*b; H=X.T@(X*mu[:,None])+np.diag(P+1e-6); st=np.linalg.solve(H,g); b=b+np.clip(st,-1,1)
        if np.abs(st).max()<1e-7: break
    return b[n:]
def dev(y,m): m=np.maximum(m,.3); return 2*(np.where(y>0,y*np.log(np.maximum(y,1e-9)/m),0)-(y-m)).sum()
old=pd.read_pickle(os.environ['SCRATCH']+'/old.pkl'); old=old[(old.cls<2008)&(old.rawpos!='FB')]
LAM=[1e9,10000,3000,1000,300,100]; D={p:tp.read(p,F.PROS/'work',F.PROS/'outputs') for p in tp.POS}; OUT={}
for lg in('sf','1qb'):
    for p in tp.POS:
        t=D[p][(D[p].cap_source=='held out')&(D[p].draft_class<=2021)]; x,y,c=t[tp.COLS[p]].to_numpy(float),tp.targets(t,S,lg),t.draft_class.values; T=y@W; u=x[:,0]
        # predictions for class k from fits without k, and for inner use without k and j
        f1=np.zeros_like(y); two={}
        for k in np.unique(c): m=c==k; f1[m]=tp.annual_fits(x[~m],y[~m],x[m])
        for k in np.unique(c):
            for j in np.unique(c):
                if j!=k: m=(c!=k)&(c!=j); two[k,j]=tp.annual_fits(x[m],y[m],x[c==j])@W
        o=old[(old.lg==lg)&(old.pos==p)]; uo=np.sqrt(o.pick.values.astype(float)); To=o.a.values
        ref=np.column_stack([u,C.cub(u)]); Bn,Bo=basis(u,ref),basis(uo,ref)
        for useold in(0,1):
            seen={}
            def gam(train_mask,f,lam):
                key=train_mask.tobytes()
                if useold and key not in seen: seen[key]=C.fit(u[train_mask][:,None],T[train_mask],uo[:,None],0,0.)     # slot-only curve from the same classes, for the old ones
                fo=seen.get(key)
                if useold: return mult(np.r_[f,fo],np.r_[T[train_mask],To],np.r_[Bn[train_mask],Bo],lam,np.r_[np.zeros(train_mask.sum()),np.ones(len(To))])
                return mult(f,T[train_mask],Bn[train_mask],lam)
            tot=np.zeros(len(LAM)); pick={}; adj=np.ones(len(T)); full=np.zeros((len(LAM),len(T)))
            for k in np.unique(c):
                tr=c!=k; f=np.concatenate([two[k,j] for j in np.unique(c) if j!=k]); idx=np.concatenate([np.where(c==j)[0] for j in np.unique(c) if j!=k]); ff=np.zeros(len(T)); ff[idx]=f
                inner=[]
                for li,lam in enumerate(LAM):
                    g=gam(tr,ff[tr],lam); a=np.exp(Bn@g); lev=T[tr].sum()/(ff*a)[tr].sum()/(T[tr].sum()/ff[tr].sum()); full[li][c==k]=(a*lev)[c==k]
                    e=0
                    for j in np.unique(c[tr]):
                        t2=tr&(c!=j); g2=gam(t2,ff[t2],lam); a2=np.exp(Bn@g2); l2=ff[t2].sum()/(ff*a2)[t2].sum(); h=c==j; e+=dev(T[h],ff[h]*a2[h]*l2)
                    inner.append(e)
                b=int(np.argmin(inner)); pick[k]=LAM[b]; adj[c==k]=full[b][c==k]
            f0=f1@W; dv=[round(dev(T,f0*full[i])-dev(T,f0)) for i in range(len(LAM))]; nested=round(dev(T,f0*adj)-dev(T,f0)); rm=lambda f:((f-T)**2).mean()**.5
            allm=np.ones(len(T),bool); b=int(np.argmin(dv)); lamf=pd.Series(list(pick.values())).mode()[0]; g=gam(allm,f0,LAM[b] if b else 3000); up=np.sqrt(PK.astype(float)); a=np.exp(basis(up,ref)@g); cur=a*f0.sum()/(f0*np.exp(Bn@g)).sum()
            OUT[lg,p,useold]=dict(adj=adj,full=full,cls=c,gid=t.gsis_id.values,curve=cur,pick=pick,dv=dv,nested=nested)
            print(lg,p,'old classes' if useold else 'new only  ','dev change by strength',dict(zip(['none','10k','3k','1k','300','100'],dv)),f'(base {dev(T,f0):.0f}) nested {nested} rmse {rm(f0):.1f}->{rm(f0*adj):.1f} | picks {pd.Series(pick).value_counts().to_dict()} | curve at 10,25,48,85,125,190:',cur[[9,24,47,84,124,189]].round(2),flush=True)
pickle.dump(OUT,open(os.environ['SCRATCH']+'/curve2.pkl','wb'))
