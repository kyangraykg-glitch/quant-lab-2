from scripts import strategy_v2 as S, strategy_v3 as V3
from lab5 import config as c5, data
from strategy import engine as G, engine_v2 as V
import pandas as pd
from pathlib import Path
R=S.rules(); R3=V3.rules3(); c=c5.load(); c._d['periods']['dev_end']='2021-12-31'
sess=data.dev_sessions(c); reserved=pd.DatetimeIndex(pd.read_csv('/tmp/csvdev/replay_reserved_sessions_2016_2021.csv').session)
P={}
for sym in R['instruments']:
 parts=[]
 for f in sorted(Path('/tmp/csvdev/data/cache/lab5').glob(sym+'*.csv.gz')):
  x=pd.read_csv(f,index_col='start',float_precision='round_trip'); x.index=pd.to_datetime(x.index,utc=True); parts.append(x)
 x=pd.concat(parts).sort_index(); x=x[~x.index.duplicated()]; x=x[x.index+pd.Timedelta(minutes=1)<=sess.close.iloc[-1]]
 print(sym,len(x),flush=True)
 bars=data.build_bars(c,x,sess); print('bars ready',flush=True)
 X=V.context(R,c,bars,sess); print('context ready',flush=True)
 P[sym]={'bars':bars,'X':X,'opps':V.opportunities(R,X),'m':G.minute_arrays(bars,sess,R)}
 print('opps ready',flush=True)
original_mask=S.allowed_mask
def offline_mask(R,X,years,sess,reserved):
 s=pd.DatetimeIndex(X["cx"]["session"]); return original_mask(R,X,years,sess,reserved) & ~s.isin(sess.index[-R["session"]["swing_sessions"]:])
S.allowed_mask=offline_mask
from strategy import master_engine as M, engine_v3 as E3
from scripts import strategy_v4 as F
import json
out=Path('/mnt/data/master_work'); changes=['displacement','structural_stop','exit_opposing_only']; cfg=R['configurations']['V2_6']
base=pd.read_csv(out/'A2_trades.csv.gz'); b=F.exact(R,base); ledger=json.loads((out/'ledger.json').read_text())
for name,flags in [('B1',['A1','A2','B1']),('B2',['A1','A2','B2'])]:
 ts=[]; ls=[]
 with E3.applied(R3,changes):
  for sym,p in P.items():
   tr,lg=M.run(R,p['X'],p['m'],p['opps'],cfg,S.allowed_mask(R,p['X'],[2016,2021],sess,reserved),flags)
   tr['instrument']=sym; lg['instrument']=sym; ts.append(tr);ls.append(lg)
 tr=S.distinct(pd.concat(ts,ignore_index=True)); tr=tr[(tr.d>0)&tr.fam.isin(['A','B'])].copy(); tr['cell']=tr.fam+'_long';tr['grade']=tr.gradeA.map({True:'A',False:'acceptable'})
 tr.to_csv(out/(name+'_trades.csv.gz'),index=False);pd.concat(ls).to_csv(out/(name+'_states.csv.gz'),index=False)
 m=F.exact(R,tr); ledger['candidates'][name]={'metrics':m,'promotion':F.promotion(m,b)}; (out/'ledger.json').write_text(json.dumps(ledger,indent=2));print(name,m,flush=True)
