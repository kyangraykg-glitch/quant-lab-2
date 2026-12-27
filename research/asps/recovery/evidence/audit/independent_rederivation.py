"""Independent re-derivation from 30m bars (own control/PH/L/K/trigger/areas/exits). Only bar loading, divs, disc, reserved come from inst."""
import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
A0='/home/user/quant-lab-2/research/asps/'
for d in ("source","htc","data_expansion","stocks","earnings","recovery"): sys.path.insert(0,A0+d)
import sr_eval
def swings(h,l):
    H=[];L=[]
    for i in range(2,len(h)-2):
        if h[i]>max(h[i-1],h[i-2]) and h[i]>=max(h[i+1],h[i+2]): H.append(i)
        if l[i]<min(l[i-1],l[i-2]) and l[i]<=min(l[i+1],l[i+2]): L.append(i)
    return H,L
def rederive(sym,side):
    I=sr_eval.inst(sym,"bull"); sg=1 if side=="bull" else -1
    b=I.b30; o=b.open.values*sg; c=b.close.values*sg
    h=b.high.values if sg==1 else -b.low.values; l=b.low.values if sg==1 else -b.high.values
    s=b.s.values.astype(int); t0=b.t0.values; t1=b.t1.values; n=len(b); N=len(I.sess)
    D=np.full((N,4),np.nan); first=np.full(N,-1); last=np.full(N,-1)
    for x in np.unique(s):
        k=np.flatnonzero(s==x); first[x]=k[0]; last[x]=k[-1]; D[x]=[o[k[0]],h[k].max(),l[k].min(),c[k[-1]]]
    dh,dl,dc=D[:,1],D[:,2],D[:,3]
    atr=np.full(N,np.nan); tr=[]
    for i in range(N):
        v=dh[i]-dl[i] if i==0 else np.nanmax([dh[i]-dl[i],abs(dh[i]-dc[i-1]),abs(dl[i]-dc[i-1])]) if np.isfinite(dh[i]) else np.nan
        tr.append(v)
        if i==13: atr[i]=np.mean(tr)
        elif i>13: atr[i]=(atr[i-1]*13+v)/14
    dSH,dSL=swings(np.where(np.isnan(dh),-9e9,dh),np.where(np.isnan(dl),9e9,dl))
    disc=set(I.disc)
    # control
    ctl=[None]*N; state=0; seg=0; ph=None; brk=np.nan; since=0
    for i in range(N):
        if i in disc: state=0; seg=i; since=i
        if np.isfinite(dc[i]):
            hs=[k for k in dSH if k+2<=i and k-2>=seg]; ls=[k for k in dSL if k+2<=i and k-2>=seg]
            amax=lambda a: a+int(np.nanargmax(dh[a:i+1])); amin=lambda a: a+int(np.nanargmin(dl[a:i+1]))
            if state==0:
                if ls and dc[i]<dl[ls[-1]]: state=-1; brk=dl[ls[-1]]; ph=amax(ls[-1]+1); since=i
                elif hs and dc[i]>dh[hs[-1]]: state=1; brk=dh[hs[-1]]; ph=amin(hs[-1]+1); since=i
            elif state==-1:
                q=[k for k in ls if k>=since]
                if dc[i]>dh[ph]: state=1; brk=dh[ph]; ph=amin(ph); since=i
                elif q:
                    r=min(q,key=lambda k:dl[k])
                    if dc[i]<dl[r]: brk=dl[r]; ph=amax(r+1); since=i
            else:
                q=[k for k in hs if k>=since]
                if dc[i]<dl[ph]: state=-1; brk=dl[ph]; ph=amax(ph); since=i
                elif q:
                    r=max(q,key=lambda k:dh[k])
                    if dc[i]>dh[r]: brk=dh[r]; ph=amin(r+1); since=i
        ctl[i]=(state,ph,brk,seg)
    SH,_=swings(h,l); SH=np.array(SH)
    # 4h bars
    off=((t0-t0[np.searchsorted(s,s,'left')])//(240*60*10**9)); key=s*10+off
    f=pd.DataFrame(dict(k=key,h=h,l=l,c=c,t0=t0,t1=t1)).groupby('k').agg(h=('h','max'),l=('l','min'),c=('c','last'),t0=('t0','first'),t1=('t1','last')).reset_index()
    _,SL4=swings(f.h.values,f.l.values)
    out=[]; usedlow=set()
    for j in range(n):
        x=s[j]; d=x-1
        if d<0 or ctl[d][0]!=-1 or not np.isfinite(atr[d]): continue
        st,p,brk,seg=ctl[d]; PH=dh[p]; A=atr[d]
        pj=first[p]+int(np.argmax(h[first[p]:last[p]+1]))
        if j<=pj+1: continue
        # low since PH, up to & incl j
        w=l[pj+1:j+1]; lj=pj+1+int(np.argmin(w)); L=l[lj]
        if lj==j: continue
        q=SH[(SH>pj)&(SH+2<j)]; q=q[h[q]<PH]
        pre=[k for k in q if k<lj and h[k]-L>=0.5*A-0]
        if not pre: continue
        k=pre[-1]; K=h[k]
        if c[j]<=K or (c[lj+1:j]>K).any(): continue
        if (p,pj,lj) in usedlow: continue
        usedlow.add((p,pj,lj))
        r=dict(j=j,s=x,PH=PH,L=L,K=K,Kj=k,Lj=lj); out.append(r)
        ok=lambda z: r.update(why=z)
        if I.reserved[x]: ok('reserved'); continue
        if x<25: ok('warm'); continue
        if any(x-60<z<=x for z in disc): ok('disc'); continue
        if t1[j]<pd.Timestamp('2016-02-01',tz='America/New_York').value: ok('prestart'); continue
        if x-s[lj]>20: ok('old'); continue
        e=j+1; stop=L-0.1*A; fill=o[e]+0.02
        if e>=n or s[e] in disc: ok('disc_e'); continue
        if o[e]<=stop: ok('gapstop'); continue
        if o[e]>=PH: ok('gapPH'); continue
        risk=fill-stop
        # areas
        lo=max(d-119,seg+2); pts=[(dh[z],1) for z in dSH if lo<=z<=d-2]+[(dl[z],1) for z in dSL if lo<=z<=d-2]+[(PH,2),(brk,2)]
        pts.sort(); grp=[]; 
        for v,m in pts:
            if grp and v-grp[-1][0]<=0.25*A: grp[-1][1]+=m
            else: grp.append([v,m])
        cand=[g[0] for g in grp if g[1]>=2 and fill<g[0]<=PH]+[PH]
        cand=[v for v in cand if v-fill>=risk]
        if not cand: ok('lt1R'); continue
        T1=min(cand); T2=2*PH-L
        # exits
        es=s[e]; e4=int(np.searchsorted(f.t0.values,t0[e],'right'))-1
        ev=[]
        for z in SL4:
            if z<=e4 or z>e4+130: continue
            ref=f.h.values[e4:z].max()
            m=z+2
            while m<len(f) and f.c.values[m]<=ref: m+=1
            if m<len(f): ev.append((f.t1.values[m],f.l.values[z]-0.1*A))
        cash=0;pos=1.0;sp=stop;hit=False;why=None;i=e
        while True:
            if i>e and s[i]!=s[i-1] and s[i] in I.divs: cash+=pos*I.divs[s[i]]*sg
            if hit: sp=max([sp]+[v for t,v in ev if t<=t0[i]])
            if i>e and o[i]<=sp: cash+=pos*(o[i]-.02-fill); why='stop_gap'; break
            if i>e and not hit and o[i]>=T1:
                cash+=.5*(T1-fill); pos=.5; hit=True; sp=max([sp]+[v for t,v in ev if t<=t0[i]])
                if o[i]>=T2: cash+=.5*(T2-fill); why='t2_gap'; break
            if l[i]<=sp: cash+=pos*(min(sp,o[i])-.02-fill); why='runner_stop' if hit else 'stop'; break
            if not hit and h[i]>=T1+.01:
                cash+=.5*(T1-fill); pos=.5; hit=True; sp=max([sp]+[v for t,v in ev if t<=t0[i]])
                if l[i]<=sp: cash+=.5*(sp-.02-fill); why='runner_stop_same_bar'; break
            if hit and h[i]>=T2+.01: cash+=.5*(T2-fill); why='t2'; break
            if i+1>=n or s[i+1]!=s[i]:
                z=None
                if not hit and s[i]>=es+15: z='time_t1'
                elif hit and s[i]>=es+30: z='time_runner'
                elif s[i]+1 in disc: z='discontinuity_exit'
                elif i+1>=n: z='data_end'
                if z: cash+=pos*(c[i]-.02-fill); why=z; break
            i+=1
        r.update(why='ok',stop=stop,fill=fill,risk=risk,T1=T1,T2=T2,exit_reason=why,t1_hit=hit,exit_time=t1[i],entry_time=t0[e],R=(cash-.04-.001*abs(fill))/risk)
    return sym,side,pd.DataFrame(out)
def go(a): return rederive(*a)
if __name__=="__main__":
    S=sr_eval.STOCKS
    jobs=[(x,'bull') for x in S]+[(x,'bear') for x in S[::4]]
    with ProcessPoolExecutor(4) as ex: res=list(ex.map(go,jobs))
    pd.to_pickle(res,'rep.pkl')
    for side in ('bull','bear'):
        T=pd.read_csv(f'{A0}recovery/evidence/trades_{side}.csv.gz')
        M=pd.concat([r.assign(sym=y) for y,z,r in res if z==side]); mine=M[M.why=='ok']
        T=T[T.sym.isin(M.sym)]
        m=T.merge(mine,on=['sym','j'],how='outer',suffixes=('','_m'),indicator=True)
        print(side,m._merge.value_counts().to_dict()); print(M.why.value_counts().to_dict())
        z=m[m._merge=='both']
        for k in ('PH','L','K','stop','fill','risk','T1','T2','R','exit_time'): print(k,(z[k]-z[k+'_m']).abs().max(),((z[k]-z[k+'_m']).abs()>1e-6).sum())
        print('exit/t1 mismatch',(z.exit_reason!=z.exit_reason_m).sum(),(z.t1_hit.astype(bool)!=z.t1_hit_m.astype(bool)).sum()); print(z.exit_reason.value_counts().to_dict())
        print(m[m._merge!='both'][['sym','j','R','R_m','exit_reason','why']].head(20))
        b=z[(z.R-z.R_m).abs()>1e-6]; print(b[['sym','j','R','R_m','exit_reason','exit_reason_m']].head(20))
