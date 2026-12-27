import sys,json,pickle
from pathlib import Path
import numpy as np,pandas as pd
A=Path('/home/user/quant-lab-2/research/asps'); C=A/'dev/data/cache/stocks'
sys.path[:0]=[str(A/'stocks')]
import htcx                      # corporate actions only
import exchange_calendars as xc
sch=xc.get_calendar('XNYS').schedule.loc['2016-01-04':'2021-12-31']
days=pd.DatetimeIndex(sch.index.tz_localize(None).normalize()); N=len(days)
NY='America/New_York'
cl=sch['close'].dt.tz_convert(NY); clmin=(cl.dt.hour*60+cl.dt.minute).to_numpy()
sess=pd.DataFrame({'open':sch['open'].to_numpy()},index=days)
CA=htcx.corp_actions('dev'); RT=htcx.daily_ratio('dev')
resv=days.isin(pd.to_datetime(pd.read_csv(A/'dev/replay_reserved_sessions_2016_2021.csv').session))
syms=[u['symbol'] for u in json.load(open(A/'earnings/prelim_universe.json'))['universe']]
off=pd.read_parquet(C/'daily_raw_dev.parquet'); off=pd.concat([off[off.symbol!='BABA'],pd.read_parquet(C/'daily_raw_dev_BABA_noasof.parquet')])
off['d']=pd.to_datetime(off.timestamp,utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
def stock(sym):
    fr=[]
    for y in range(2016,2022):
        p=C/'bars30_fix'/f'{sym}_raw_30m_{y}.parquet'
        if not p.exists(): p=C/'bars30'/f'{sym}_raw_30m_{y}.parquet'
        fr.append(pd.read_parquet(p))
    b=pd.concat(fr).sort_index(); b=b[~b.index.duplicated()]
    good=(b.high>=b[['open','close','low']].max(axis=1))&(b.low<=b[['open','close']].min(axis=1))&(b[['open','high','low','close','volume']]>0).all(axis=1)
    b=b[good]; ix=b.index.tz_convert(NY); m=np.asarray(ix.hour*60+ix.minute); d=ix.tz_localize(None).normalize()
    assert ix.max()<pd.Timestamp('2022-01-01',tz=NY)
    j=days.get_indexer(d); inn=j>=0; b,m,j=b[inn],m[inn],j[inn]
    reg=(m>=570)&(m<clmin[j]); assert ((m[reg]-570)%30==0).all()
    r=b[reg]; js=j[reg]; sl=(m[reg]-570)//30
    O=np.full((N,13),np.nan);H=O.copy();L=O.copy();K=O.copy();V=np.zeros(N)
    O[js,sl]=r.open;H[js,sl]=r.high;L[js,sl]=r.low;K[js,sl]=r.close;np.add.at(V,js,r.volume.to_numpy())
    X=np.zeros(N); post=(m>=clmin[j]+30)&(m<1200); pre=(m>=240)&(m<570); vv=b.volume.to_numpy()
    q=j[post]+1; w=q<N; np.add.at(X,q[w],vv[post][w]); np.add.at(X,j[pre],vv[pre])
    ns=(clmin-570)//30
    c=K[np.arange(N),ns-1]; full=(ns==13)&np.isfinite(O).all(1)&np.isfinite(K).all(1)
    import warnings; warnings.simplefilter('ignore')
    # ATR uses first/last available bar per session
    h=np.nanmax(H,1);l=np.nanmin(L,1); lc=pd.DataFrame(K).ffill(axis=1).iloc[:,-1].to_numpy()
    tr=np.full(N,np.nan); atr=np.full(N,np.nan)
    for i in range(N):
        tr[i]=h[i]-l[i] if i==0 else max(h[i]-l[i],abs(h[i]-lc[i-1]),abs(l[i]-lc[i-1]))
        if i==13: atr[i]=np.mean(tr[:14])
        elif i>13: atr[i]=(13*atr[i-1]+tr[i])/14
    disc,_,dv,_,_=htcx.events(sym,CA,RT,sess)
    D=np.zeros(N); 
    for a,v in dv.items(): D[a]=v
    dm=np.zeros(N,bool); dm[disc]=True
    r0=np.full(N,np.nan); r0[1:]=(K[1:,0]+D[1:])/c[:-1]-1
    lr=np.full(N,np.nan); lr[1:]=np.log((c[1:]+D[1:])/c[:-1]); lr[dm]=np.nan
    rv=np.full(N,np.nan); ok=np.zeros(N,bool)
    for i in range(1,N):
        if i>=21: rv[i]=np.std(lr[i-20:i],ddof=1)
        ok[i]=np.isfinite(c[i-1]) and full[i] and not resv[i] and not dm[max(0,i-59):i+1].any() and rv[i]>0 and atr[i-1]>0 and abs(r0[i])>0
    oc=off[off.symbol==sym].drop_duplicates('d').set_index('d').close.reindex(days).to_numpy()
    return dict(O=O,c=c,V=V,X=X,atr=atr,D=D,dm=dm,r0=r0,rv=rv,ok=ok,oc=oc,do=O[:,0],full=full,disc=disc)
def rets(p,exitpx,k=3,sl=.02,bp=.0005):
    R=np.full(N,np.nan)
    for i in np.flatnonzero(p['ok']):
        if i+k>=N or p['dm'][i+1:i+k+1].any() or not np.isfinite(np.r_[p['do'][i+1:i+k+1],p['c'][i+1:i+k+1]]).all(): continue
        e,x=p['O'][i,1],exitpx[i+k]; dv=p['D'][i+1:i+k+1].sum()
        cost=2*sl+bp*(e+x)
        g=(x-e+dv) if p['r0'][i]>0 else (e-x-dv)
        R[i]=(g-cost)/p['atr'][i-1]
    return R
def cls(p,s):
    if s<22 or s+1>=N: return 'not_checkable'
    v=p['V'][s-1:s+2]; m=np.median(p['X'][s-21:s-1]); t=int(np.argmax(v))
    if t==1: return 'consistent'
    if not m>0: return 'unresolved'
    x=p['X'][s-1:s+2]/m; b=int(np.argmax(x))
    if b==1 and x[1]>=2: return 'volume_variation'
    if b==t and x[t]>=2 and x[t]>=1.5*x[1]: return 'timing_conflict'
    return 'unresolved'
def build():
    P={};rows=[]
    for sym in syms:
        p=P[sym]=stock(sym)
        q=pd.DataFrame(json.load(open(C/f'earnings/AV_{sym}.json'))['quarterlyEarnings'])
        rd=pd.to_datetime(q.reportedDate); assert not rd.duplicated().any()
        rd_s=np.sort(rd.to_numpy())
        near=np.zeros(N,bool)
        for r in rd[(rd>='2015-12-01')&(rd<='2022-01-30')]:
            for s in (days.searchsorted(r,'left'),days.searchsorted(r,'right')): near[max(0,s-5):max(0,s+6)]=True
        for a,b in zip(rd_s[:-1],rd_s[1:]):
            if (b-a)/np.timedelta64(1,'D')>120: near|=np.asarray((days>a)&(days<b))
        p['pool']=p['ok']&~near
        p['R']=rets(p,p['c']); p['Roff']=rets(p,p['oc']); p['G']=rets(p,p['c'],3,0,0)
        for r,t in zip(rd,q.reportTime):
            if not pd.Timestamp('2016-01-04')<=r<=pd.Timestamp('2021-12-30'): continue
            s=days.searchsorted(r,'left' if t=='pre-market' else 'right')
            assert t in('pre-market','post-market')
            if s>=N: continue
            rows.append(dict(sym=sym,report=r,s=s,S=days[s],cls=cls(p,s),ok=p['ok'][s],r0=p['r0'][s],R=p['R'][s],Roff=p['Roff'][s],gross=p['G'][s],atr=p['atr'][s-1] if s else np.nan,x=p['c'][s+3] if s+3<N else np.nan,xo=p['oc'][s+3] if s+3<N else np.nan))
    E=pd.DataFrame(rows); E=E[E.ok].reset_index(drop=True); assert not E.duplicated(['sym','s']).any()
    cs=[]
    for e in E.itertuples():
        p=P[e.sym]; r=p['r0']
        c=np.flatnonzero(p['pool']&np.isfinite(p['R'])&(r*e.r0>0)&(abs(r-e.r0)<=.005)&(abs(p['rv']/p['rv'][e.s]-1)<=.2)); cs.append(c)
    E['cs']=cs; E['nc']=[len(c) for c in cs]
    E['ctrl']=[P[a]['R'][c].mean() if len(c) else np.nan for a,c in zip(E.sym,cs)]
    E['ctrlo']=[np.nanmean(P[a]['Roff'][c]) if len(c) else np.nan for a,c in zip(E.sym,cs)]
    E['ctrlg']=[P[a]['G'][c].mean() if len(c) else np.nan for a,c in zip(E.sym,cs)]
    E['year']=E.S.dt.year
    return P,E
if __name__=='__main__':
    P,E=build(); pickle.dump((P,E,days),open('d.pkl','wb')); print(len(E),E.cls.value_counts().to_dict())
