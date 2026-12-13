"""Outcome-blind intent-level comparison of the existing and revised continuation triggers (FOCUSED_SPEC 1.2)."""
import time, numpy as np, pandas as pd, b1v2 as B, cont
from pathlib import Path
R,R3,P,FIVE,res=B.prepare(Path("../dev"))
rows=[]; t0=time.time()
for sym,(X,m,_,mask) in P.items():
    a=B.arrays15(X,mask); f=FIVE[sym]; lo5=cont.lows5(f)
    ob=B.recognize_b(a); ib,_,_=B.decide_b(a,f,ob,sym)
    on=B.recognize_b(a); inb,crn,_=cont.decide_b1(a,f,on,sym,lo5)
    byo={f"B+1:{o['i0']}":o for o in ob}
    for r in ib:
        o=byo[r["opp"]]; ph=cont.protected_high_at(f,lo5,o,a,r["b"])
        rows.append({"arm":"B0","instrument":sym,"opp":r["opp"],"b":r["b"],"T":r["T"],"close":r["trigger_close"],
                     "ph":None if ph is None else ph["price"],"ph_inside":None if ph is None else (ph["v"]>o["p_bar"] and ph["price"]<o["P0"])})
    for r in inb: rows.append({"arm":"B1","instrument":sym,"opp":r["opp"],"b":r["b"],"T":r["T"],"close":r["trigger_close"]})
print("secs",round(time.time()-t0))
d=pd.DataFrame(rows); b0=d[d.arm=="B0"]; b1=d[d.arm=="B1"]
print("intents B0",len(b0),"opps",b0.opp.nunique()," B1",len(b1),"opps",b1.opp.nunique())
ok=b0.ph.notna()&b0.ph_inside.fillna(False).astype(bool)
print("B0 intents with a correction protected high at b-1:",int(ok.sum()),"of",len(b0),"; close above it:",int((ok&(b0.close>b0.ph)).sum()),"; T equals ph:",int((ok&np.isclose(b0["T"],b0.ph)).sum()))
f0=b0.groupby(["instrument","opp"]).first(); f1=b1.groupby(["instrument","opp"]).first()
both=f0.index.intersection(f1.index)
print("opps both",len(both),"only B0",len(f0.index.difference(f1.index)),"only B1",len(f1.index.difference(f0.index)))
dd=(f1.loc[both,"b"]-f0.loc[both,"b"]); print("first-intent delay (5m bars) B1-B0:",dd.describe().round(2).to_dict(), "same bar",int((dd==0).sum()))
print("ref diff (B1 T - B0 T) median",float((f1.loc[both,"T"]-f0.loc[both,"T"]).median()), "same T",int(np.isclose(f1.loc[both,"T"],f0.loc[both,"T"]).sum()))
