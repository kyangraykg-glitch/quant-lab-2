import numpy as np,pandas as pd
from cmp import *
rng=np.random.default_rng(1)
M=U[U.ctrl.notna()].copy(); M['x']=M.R-M.ctrl; mo=np.array(days.year*12+days.month-2016*12-1)
def ci(v): return np.quantile(v,[.05,.95]).round(4),np.quantile(v,[.025,.975]).round(4)
g=M.groupby(mo[M.s]).x.agg(['sum','size']).to_numpy(); pk=np.random.default_rng(0).integers(0,len(g),(5000,len(g))); v=g[pk,0].sum(1)/g[pk,1].sum(1); print('repo-type boot',ci(v),'P<=0',(v<=0).mean(),'P<.05',(v<.05).mean(), 'months',len(g))
g=U.groupby(mo[U.s]).R.agg(['sum','size']).to_numpy(); pk=rng.integers(0,len(g),(5000,len(g)));v=g[pk,0].sum(1)/g[pk,1].sum(1);print('net',ci(v),'P>0',(v>0).mean())
# linear representation: coef on every stock-session
L={}
for e in M.itertuples():
    L[(e.sym,e.s)]=L.get((e.sym,e.s),0)+1/len(M)
    for c in e.cs: L[(e.sym,c)]=L.get((e.sym,c),0)-1/len(M)/e.nc
print('unique controls',sum(v<0 for v in L.values()),'control uses',M.nc.sum())
# joint month/quarter bootstrap, events and controls reweighted together
def joint(block,reps=4000):
    ev=block[M.s.to_numpy()]; R=M.R.to_numpy(); idx=np.repeat(np.arange(len(M)),M.nc); cs=np.concatenate(M.cs.tolist()); cr=np.concatenate([P[a]['R'][c] for a,c in zip(M.sym,M.cs)]); cb=block[cs]; nb=block.max()+1; out=[]
    for _ in range(reps):
        w=np.bincount(rng.integers(0,nb,nb),minlength=nb).astype(float)
        den=np.bincount(idx,w[cb],len(M)); num=np.bincount(idx,w[cb]*cr,len(M)); we=w[ev]*(den>0)
        out.append((we*(R-np.divide(num,den,out=np.zeros_like(num),where=den>0))).sum()/we.sum())
    return np.array(out)
for n,b in(('month',mo),('quarter',mo//3)):
    v=joint(b); print('joint',n,'mean',v.mean().round(4),'sd',v.std().round(4),*ci(v),'P<=0',(v<=0).mean(),'P<.05',(v<.05).mean())
# cluster-sandwich, event side day clusters & controls
xbar=M.x.mean(); inf={}
for e in M.itertuples():
    r=P[e.sym]['R']; inf[mo[e.s]]=inf.get(mo[e.s],0)+(e.R-e.ctrl-xbar)/len(M)
    for c in e.cs: inf[mo[c]]=inf.get(mo[c],0)-(r[c]-e.ctrl)/len(M)/e.nc
se=np.sqrt(sum(v*v for v in inf.values())); print('sandwich se',se,'t',xbar/se,'iid se',M.x.std()/len(M)**.5)
print('entry days',M.s.nunique(),'all',U.s.nunique(),'max same day',U.groupby('s').size().max())
print('LOYO excess/net',{y:(round(M.x[M.year!=y].mean(),4),round(U.R[U.year!=y].mean(),4)) for y in range(2016,2022)})
t=M.sort_values('x',ascending=False); 
for k in(1,3,5,10): print('drop top',k,t.x[k:].mean().round(4),'drop bottom',t.x[:-k].mean().round(4),'drop both',t.x[k:-k].mean().round(4))
print(t.head(5)[['sym','S','r0','R','ctrl','x']]); print('median excess',M.x.median(),'share>0',(M.x>0).mean())
tt=U.R.sort_values(); print('net: drop top1,3,5',[tt[:-k].mean().round(4) for k in(1,3,5)],'bottom',[tt[k:].mean().round(4) for k in(1,3,5)])
sc=U.groupby('sym').R.sum(); print('PFE sum',sc['PFE'],'total',sc.sum())
print('PFE events',U[U.sym=='PFE'][['S','R','atr']].R.round(2).tolist())
for a,q in(('bull',M.r0>0),('bear',M.r0<0)): print(a,M.x[q].mean(),'ctrl',M.ctrl[q].mean(),'ev',M.R[q].mean())
z=M[M.year==2018]; print('2018 by month',z.groupby(mo[z.s]%12+1).x.agg(['sum','size']).round(2).to_dict())
# overlay sims
k0=ovl(U); ob=U.R[k0].mean(); r=U.R.to_numpy(); rest=U.R.drop(k0).mean(); print('overlay',ob,'rest',rest,'se',U.R[k0].std()/127**.5,'sd',U.R[k0].std())
s=np.array([rng.choice(r,127,False).mean() for _ in range(20000)]); print('random 127: mean',s.mean(),'sd',s.std(),ci(s),'P>=',(s>=ob).mean())
sims=[]
V=U.sort_values('s')
for _ in range(3000):
    kk=ovl(U,rng.random(len(U))); q=book(U.R[kk]); sims.append((q['n'],q['exp'],q['pf'],q['dd'],q['win']))
sims=np.array(sims); print('random tie: mean',sims.mean(0),'sd',sims.std(0),'exp q',np.quantile(sims[:,1],[.05,.25,.5,.75,.95]),'P exp>=',(sims[:,1]>=ob).mean(),'P>0',(sims[:,1]>0).mean(),'P>=.30',(sims[:,1]>=.3).mean(), 'share dd<=10.7',(sims[:,3]<=10.7).mean(),'dd q95',np.quantile(sims[:,3],.95))
g=U.loc[k0].groupby(mo[U.loc[k0].s]).R.agg(['sum','size']).to_numpy();pk=rng.integers(0,len(g),(5000,len(g)));v=g[pk,0].sum(1)/g[pk,1].sum(1);print('overlay month CI',ci(v),'P<=0',(v<=0).mean())
print('overlay by year',U.loc[k0].groupby('year').R.agg(['size','mean']).round(3).to_dict('index')); print('symbols',U.loc[k0].sym.value_counts().to_dict()); q=U.loc[k0]; print('overlay sum, top5 removed',q.R.sum(),q.R.sort_values()[:-5].mean())
print('overlay excess',(q.R-q.ctrl).mean(),(q.R-q.ctrl).notna().sum())
big=U.r0.abs()>.04; print('>4%',big.sum(),(big&U.ctrl.notna()).sum(),U.R[big].mean(),'big matched',U.R[big&U.ctrl.notna()].mean(),'share of net unmatched',big[U.ctrl.isna()].mean()); g=U[big].groupby(mo[U[big].s]).R.agg(['sum','size']).to_numpy();pk=rng.integers(0,len(g),(5000,len(g)));v=g[pk,0].sum(1)/g[pk,1].sum(1);print(ci(v))
ex=M.x.std(); print('sd R',U.R.std(),'cost mean',(U.gross-U.R).mean())
