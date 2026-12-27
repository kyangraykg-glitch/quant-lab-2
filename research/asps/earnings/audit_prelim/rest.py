from cmp import *
import own
syms=own.syms; H=J['horizons_secondary_except_primary']
u=U.assign(o=[syms.index(a) for a in U.sym]).sort_values(['o','s'])
for n,q in(('bullish',u.r0>0),('bearish',u.r0<0)): print(n,'dd symbol order',book(u[q].R)['dd'],'reported',H['3']['sides'][n]['max_dd'],'chronological',book(srt(U[(U.r0>0) if n=='bullish' else (U.r0<0)]).R)['dd'])
print('by_stock maxdiff',max(abs(U.R[U.sym==s].mean()-v['net']) for s,v in J['by_stock'].items()))
bins=pd.cut(U.r0.abs(),[0,.01,.02,.04,np.inf]); print(U.R.groupby(bins,observed=False).agg(['size','mean'])); print((U.R-U.ctrl).groupby(bins,observed=False).agg(['count','mean']))
for k in range(6):
    r=[];x=[];ne=[]
    RR={s:own.rets(p,p['c'],k) for s,p in P.items()}
    for e in U.itertuples():
        p=P[e.sym];c=np.flatnonzero(p['pool']&np.isfinite(RR[e.sym])&(p['r0']*e.r0>0)&(abs(p['r0']-e.r0)<=.005)&(abs(p['rv']/p['rv'][e.s]-1)<=.2))
        r.append(RR[e.sym][e.s]); x.append(r[-1]-(RR[e.sym][c].mean() if len(c) else np.nan))
    r=pd.Series(r,U.index); x=pd.Series(x,U.index); b=book(r[srt(U).index].dropna()); h=H[str(k)]
    print(k,'maxdiff',max(abs(b['exp']-h['net']['exp']),abs(b['win']-h['net']['win']),abs(b['pf']-h['net']['pf']),abs(b['dd']-h['net']['max_dd']),abs(x.mean()-h['excess'])),b['n']==h['net']['n'],x.notna().sum()==h['n_excess'])
w=[];ov=[];it=[]
for e in U.itertuples():
    p=P[e.sym];d=np.sign(e.r0);j=np.arange(e.s+1,e.s+4);g=d*(p['do'][j]-p['c'][j-1]+p['D'][j])/e.atr;ov.append(g.sum());w.append(max(0,-g.min()));it.append(e.gross-g.sum())
print('path',np.mean(it),np.mean(ov),[np.mean(np.array(w)>t) for t in(1,2,3)],max(w),'reported',J['path'])
mo=np.array(days.year*12+days.month); rng=np.random.default_rng(3)
def cb(v,s):
    g=pd.Series(v).groupby(mo[s]).agg(['sum','size']).to_numpy();pk=rng.integers(0,len(g),(5000,len(g)));z=g[pk,0].sum(1)/g[pk,1].sum(1);return np.quantile(z,[.025,.05,.95,.975]).round(3)
print('gross CI',cb(U.gross.to_numpy(),U.s.to_numpy())); m=U.ctrl.notna(); print('matched evt gross',cb(U.gross[m].to_numpy(),U.s[m].to_numpy()),'ctrl gross',cb(U.ctrlg[m].to_numpy(),U.s[m].to_numpy()))
print('single-control events',(U.nc==1).sum(),'nc<=3',((U.nc>0)&(U.nc<=3)).sum()); big=(U.r0.abs()>.04)&m; print('ctrl >4%',U.ctrl[big].mean(),U.nc[big].tolist())
sc=pd.read_json(own.C/'earnings/AV_AMZN.json') if 0 else None
