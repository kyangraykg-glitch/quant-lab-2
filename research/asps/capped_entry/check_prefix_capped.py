"""Prefix invariance for the capped-entry replay on an actual truncated development prefix."""
import json
from pathlib import Path
import sys

import pandas as pd

from lab5 import config, data
from model import Contract
from capped import replay_capped
from scripts import strategy_v2 as S, strategy_v3 as S3
from strategy import engine as G, engine_v2 as V


def main(root):
    c=config.load()
    c._d["periods"]["dev_end"]="2018-01-31"
    sessions=data.dev_sessions(c)
    R,R3=S.rules(),S3.rules3()
    contract=Contract(**json.loads((Path(__file__).resolve().parent.parent/"execution_foundation"/"contract.json").read_text()))
    cut=pd.Timestamp("2017-11-15 18:00Z")
    last_eligible=pd.Timestamp("2017-11-08")
    reserved=pd.DatetimeIndex(pd.read_csv(root/"replay_reserved_sessions_2016_2021.csv").session)
    raw=pd.concat([pd.read_csv(root/"data/cache/lab5"/f"SPY_sip_split_1m_{y}.csv.gz",
                               index_col="start",float_precision="round_trip") for y in range(2016,2019)])
    raw.index=pd.to_datetime(raw.index,utc=True)
    raw=raw.sort_index()
    result=[]
    for end in [sessions.close.iloc[-1],cut]:
        bars=data.build_bars(c,raw[raw.index<end],sessions)
        X=V.context(R,c,bars,sessions)
        eligible=S.allowed_mask(R,X,[2016,2021],sessions,reserved)
        eligible &= pd.DatetimeIndex(X["cx"].session)<=last_eligible
        P={"SPY":(X,G.minute_arrays(bars,sessions,R),V.opportunities(R,X),eligible)}
        result.append(replay_capped(R,R3,P,contract,portfolio=True))
    cols=["instrument","opp","t","jd","limit","cap","fill_ns","fill","risk","stop","exit_t","R","why"]
    event_cols=["instrument","opp","t","state","submitted_ns","arrival_ns","arrival_open","reason"]
    pd.testing.assert_frame_equal(result[0][0][cols],result[1][0][cols])
    pd.testing.assert_frame_equal(result[0][1][event_cols],result[1][1][event_cols])
    assert len(result[0][0])>0
    print(f"{len(result[0][1])} order-state rows and {len(result[0][0])} fills/exits reconcile after truncation.")

if __name__=="__main__":
    main(Path(sys.argv[1]))
