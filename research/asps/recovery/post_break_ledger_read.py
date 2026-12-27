# descriptive re-read of committed ledgers: move from the prior high H to the recorded runner exit. No bars, no simulation.
import pandas as pd, numpy as np, sys
fs={'SPY/QQQ dev':'htc/evidence/htc2/dev_A_trades.csv.gz','SPY/QQQ ref 22-24':'htc/evidence/htc2/ref_A_trades.csv.gz','10 ETFs dev':'htc/evidence/evaluation/V30_trades.csv.gz','40 stocks dev':'stocks/evidence/trades_setup_dev.csv.gz'}
def show(n,x):
    rng=np.random.default_rng(7)
    m=pd.to_datetime(x.t1_time).dt.to_period('M').astype(str); g=[v.to_numpy() for _,v in x.groupby(m).post_atr]
    bs=[np.concatenate([g[i] for i in rng.integers(0,len(g),len(g))]).mean() for _ in range(2000)]
    print(f"{n:28s} n={len(x):4d} mean {x.post_atr.mean():+.3f} ATR q05 {np.quantile(bs,.05):+.3f} median {x.post_atr.median():+.3f} pos {100*(x.post_atr>0).mean():.0f}% | R_htc {x.post_R.mean():+.3f} | to-K risk med {x.kr.median():.2f} ATR, mean/that {(x.post_atr/x.kr).mean():+.3f}; to-L med {x.lr.median():.2f}, {(x.post_atr/x.lr).mean():+.3f} | ovn hold {x.hold_sessions.median()}")
for n,f in fs.items():
    d=pd.read_csv(f); d=d[d.status=='trade']; x=d[d.t1_hit==True].copy()
    x['post_R']=x.runner_leg_R/0.5-x.room_fill; x['post_atr']=x.post_R*x.risk_fill_atr
    x['kr']=(x.H-x.K)/x.atr+.1; x['lr']=(x.H-x.stop)/x.atr
    print(len(d),'trades'); show(n,x)
    print('   by year',{int(y):(len(g),round(g.post_atr.mean(),2)) for y,g in x.groupby('year')})
    if n!='40 stocks dev': 
        for s in('SPY','QQQ'): 
            g=x[x.sym==s]
            if len(g):print('   ',s,len(g),round(g.post_atr.mean(),2))
    else:
        g=x.groupby('sym').post_atr.mean(); print('   stocks positive',(g>0).sum(),'of',len(g)); print('   ',x.exit_reason.value_counts().to_dict())
print('\nDRIFT CHECK (ledger-only: log growth between first and last fill per symbol, per weekday, in that symbol ATR units)')
for n,f in fs.items():
    d=pd.read_csv(f); d=d[d.status=='trade'].sort_values('entry_time'); x=d[d.t1_hit==True].copy()
    x['post_atr']=(x.runner_leg_R/0.5-x.room_fill)*x.risk_fill_atr
    a=pd.to_datetime(x.t1_time).dt.date.to_numpy('datetime64[D]'); b=pd.to_datetime(x.exit_time).dt.date.to_numpy('datetime64[D]')
    x['days']=np.busday_count(a,b)
    rate={}
    for s,g in d.groupby('sym'):
        k=np.busday_count(pd.to_datetime(g.entry_time.iloc[0]).date(),pd.to_datetime(g.entry_time.iloc[-1]).date())
        rate[s]=(np.log(g.fill.iloc[-1]/g.fill.iloc[0])/k if k>0 else np.nan)
    x['drift']=x.sym.map(rate)*x.days*x.H/x.atr
    # splits distort raw fills: flag symbols
    bad=[s for s,g in d.groupby('sym') if (np.abs(np.log(g.fill/g.fill.shift()))>.45).any()]
    y=x[~x.sym.isin(bad)]; e=y.post_atr-y.drift
    ym=e.groupby(y.year).mean().round(2).to_dict()
    print(n,'n',len(y),'days med/mean',y.days.median(),round(y.days.mean(),1),'post',round(y.post_atr.mean(),3),'drift',round(y.drift.mean(),3),'excess',round(e.mean(),3),'t',round(e.mean()/(e.std()/len(e)**.5),2),'excess/K-risk',round((e/((y.H-y.K)/y.atr+.1)).mean(),3),'dropped',bad,ym)
