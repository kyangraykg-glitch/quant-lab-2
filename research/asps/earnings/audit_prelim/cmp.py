import pickle,json,numpy as np,pandas as pd
P,E,days=pickle.load(open('d.pkl','rb')); B='/home/user/quant-lab-2/research/asps/earnings/evidence/prelim/'
J=json.load(open(B+'results.json')); C=pd.read_csv(B+'events.csv',parse_dates=['S'])
K=3
U=E[E.cls!='timing_conflict'].copy()
m=U.merge(C,on=['sym','S'],how='outer',suffixes=('','_c'),indicator=True); print(m._merge.value_counts().to_dict())
for a,b in (('r0','r0_c'),('R','R_c'),('ctrl','ctrl_c'),('nc','n_ctrl'),('gross','gross_c')):
    d=(m[a]-m[b]).abs(); print(a,'mismatch>1e-9:',int((d>1e-9).sum()),'nan-pattern:',int((m[a].isna()!=m[b].isna()).sum()),'max',d.max())
print('timing mism',int((m.cls!=m.timing).sum()))
def book(r):
    r=np.asarray(r);eq=np.r_[0,np.cumsum(r)]
    return dict(n=len(r),exp=r.mean(),med=np.median(r),win=(r>0).mean(),pf=r[r>0].sum()/-r[r<0].sum(),dd=(np.maximum.accumulate(eq)-eq).max(),net=r.sum())
def gates(U,R='R',c='ctrl'):
    x=(U[R]-U[c]); mm=x.notna(); yr=x[mm].groupby(U.year[mm]).mean(); bu,be=x[mm&(U.r0>0)].mean(),x[mm&(U.r0<0)].mean()
    return dict(n=int(mm.sum()),ex=x.mean(),bull=bu,bear=be,yr=yr.round(4).to_dict(),S0=mm.sum()>=50,S1=x.mean()>=.05,S2=np.sign(bu)==np.sign(be),S3=(yr>0).sum()>=4,S4=U[R].mean()>0,net=U[R].mean())
def ovl(U,tie=None):
    V=U.assign(t=U.sym if tie is None else tie).sort_values(['s','t']); keep=[];busy=-1;wk={}
    for i,s,S in zip(V.index,V.s,V.S):
        w=S.isocalendar()[:2]
        if s<=busy or wk.get(w,0)>=3: continue
        keep.append(i);busy=s+3;wk[w]=wk.get(w,0)+1
    return keep
srt=lambda U:U.sort_values(['s','sym'])
pr=lambda d:{k:(round(float(v),5) if isinstance(v,(float,np.floating)) else v) for k,v in d.items()}
if __name__=='__main__':
    b=book(srt(U).R); print(pr(b)); h=J['horizons_secondary_except_primary']['3']; print({k:round(v,5) for k,v in h['net'].items()})
    print('gross',U.gross.mean(),h['gross_exp'])
    for n,s in(('bull',U.r0>0),('bear',U.r0<0)): print(n,pr(book(srt(U[s]).R)))
    g=gates(U);print(pr(g)); print('yr net',U.R.groupby(U.year).mean().round(5).to_dict())
    g5=gates(E);print('conflicts restored',pr(g5)); print('no unresolved',pr(gates(U[U.cls!='unresolved'])))
    k=ovl(U); print('overlay',pr(book(U.loc[k].R)), 'set equal',set(zip(U.loc[k].sym,U.loc[k].S))==set(zip(C[C.overlay].sym,C[C.overlay].S)))
    mt=U.ctrl.notna(); print('matched net',U.R[mt].mean(),'unm',U.R[~mt].mean(),'ctrl mean net',U.ctrl.mean(),'ctrl gross',U.ctrlg.mean(),'ev gross matched',U.gross[mt].mean(),'gross excess',(U.gross-U.ctrlg).mean(),'gross unm',U.gross[~mt].mean())
    print('\n=== A8'); 
    print('missing official close',U.xo.isna().sum(), 'pool Roff nan',sum((np.isfinite(p['R'])&~np.isfinite(p['Roff'])).sum() for p in P.values()))
    O=U.copy(); print('all off',pr(book(srt(O).Roff))); print('ovl off',pr(book(O.loc[k].Roff)))
    for n,X in(('547',U),('553',E),('no-unres',U[U.cls!='unresolved'])):
        print(n,'ctrl official',pr(gates(X,'Roff','ctrlo'))); print(n,'ctrl frozen',pr(gates(X,'Roff','ctrl')))
    d=U.Roff-U.R; f=np.sign(U.R)!=np.sign(U.Roff); print('sign changes',f.sum(),f.mean(),'overlay',f[k].sum(),f[k].mean(),'win->loss',(f&(U.R>0)).sum())
    print(d.describe(percentiles=[.01,.05,.25,.5,.75,.95,.99]).round(5).to_dict(),'mean abs',d.abs().mean(),'n abs>.05',(d.abs()>.05).sum(),'>.02',(d.abs()>.02).sum())
    T=U.assign(d=d,dp=(U.xo/U.x-1)*1e4,exitd=[days[s+3].date() for s in U.s],ov=U.index.isin(k)); print(T.loc[d.abs().sort_values(ascending=False).index[:10],['sym','S','exitd','r0','x','xo','dp','R','Roff','d','ov']].round(4).to_string())
    print(T[f][['sym','S','R','Roff']].round(4).to_string())
    print('\n=== WFC'); w=(U.sym=='WFC')&U.report.isin(pd.to_datetime(['2017-03-01','2018-03-01'])); print(U[w][['sym','S','r0','R','nc','ctrl','cls']])
    X=U[~w]; print(pr(book(srt(X).R)),pr(gates(X)),'restored',pr(gates(E[~((E.sym=='WFC')&E.report.isin(pd.to_datetime(['2017-03-01','2018-03-01'])))])),'ovl',pr(book(X.loc[ovl(X)].R)))
    print('official,noWFC', pr(gates(X,'Roff','ctrlo')))
