"""Look-ahead check for the frozen Strategy V2 (after the evaluation): rerun on minutes cut at
2023-06-15 17:00 UTC; trades from 2022 that exit a day before the cut must be identical, outcomes included.
Writes results/strategy_v2_truncation.json."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np, pandas as pd
from lab5 import config as c5, data
from scripts import strategy_v2 as S
from strategy import engine as G, engine_v2 as V
R=S.rules(); c=c5.load(); sess=data.dev_sessions(c)
import json
res={}
fz=S.ledger()["frozen"]; cfg=R["configurations"][fz["config"]]
cut=pd.Timestamp("2023-06-15 17:00",tz="UTC").value
for sym in R["instruments"]:
    m=data.load_minutes(c,sym)
    out=[]
    for mm_ in (m, m[m.index.asi8<cut]):
        bars=data.build_bars(c,mm_,sess); X=V.context(R,c,bars,sess); mi=G.minute_arrays(bars,sess,R)
        al=np.ones(len(X["cx"]),bool)
        tr,_=V.run(R,X,mi,V.opportunities(R,X),cfg,al)
        out.append(tr[(tr.exit_t< cut-86400e9)&(tr.t>pd.Timestamp("2022-01-01",tz="UTC").value)])
    cols=["opp","t","fam","d","fill","stop","target","exit","exit_t","why","R","duplicate"]
    a,b=(x[cols].reset_index(drop=True) for x in out)
    print(sym, len(a), len(b), a.equals(b))
    mg=a.merge(b,on=["opp","t"],how="outer",indicator=True)
    both=mg[mg._merge=="both"]
    same=bool(np.allclose(both["R_x"],both["R_y"]) and (both["why_x"]==both["why_y"]).all())
    res[sym]={"full":len(a),"truncated":len(b),"common_identical":same,"only_in_full":mg.loc[mg._merge=="left_only","opp"].tolist(),"only_in_truncated":mg.loc[mg._merge=="right_only","opp"].tolist()}
    if not a.equals(b):
        mg=a.merge(b,on=["opp","t"],how="outer",indicator=True,suffixes=("_f","_p")); print(mg[mg._merge!="both"].head()); 

open(Path(__file__).resolve().parent.parent/"results"/"strategy_v2_truncation.json","w").write(json.dumps(res,indent=1)+"\n")
