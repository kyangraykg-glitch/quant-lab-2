"""Trace regular-session opening gaps into the supplied extended-hours minute prints."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd


def main(dev, evidence):
    allrows=[]
    for sym in ("SPY","QQQ"):
        raw=pd.concat([pd.read_csv(dev/"data/cache/lab5"/f"{sym}_sip_split_1m_{y}.csv.gz",
                                  index_col="start",float_precision="round_trip") for y in range(2016,2022)])
        raw.index=pd.to_datetime(raw.index,utc=True)
        raw=raw.sort_index()
        raw=raw.loc[~raw.index.duplicated()]
        t=raw.index.asi8
        for name in ("B1","F1","F2","cap_only","duration_only","G1"):
            df=pd.read_csv(evidence/f"{name}_chronology.csv.gz",float_precision="round_trip")
            g=df[(df.instrument==sym)&df.gap_type.eq("overnight")]
            for r in g.itertuples():
                start=r.exit_t-int(r.minute_step*60e9)
                i,j=np.searchsorted(t,[start+int(60e9),r.exit_t])
                prior=raw.iloc[i:j]
                threshold=r.fill+r.d*r.risk if r.why in ("early_gap","target_gap") else r.stop
                last=float(prior.close.iloc[-1]) if len(prior) else np.nan
                hit=(prior.high>=threshold if r.d>0 else prior.low<=threshold) if "target" in r.why or "early" in r.why else (prior.low<=threshold if r.d>0 else prior.high>=threshold)
                row=raw.loc[pd.Timestamp(r.exit_t,tz="UTC")]
                assert np.isclose(row.open,r.exit_open,atol=1e-10)
                allrows.append({"configuration":name,"instrument":sym,"opp":r.opp,"exit_t":r.exit_t,"exit_et":str(pd.Timestamp(r.exit_t,tz="UTC").tz_convert("America/New_York")),
                                "reason":r.why,"net_R":r.net,"prior_rth_close":r.previous_close,
                                "open":r.exit_open,"rth_open_minute_volume":row.volume,
                                "limit_or_stop":threshold,"overnight_minutes_with_print":len(prior),
                                "threshold_printed_before_rth":bool(hit.any()),"last_extended_close":last,
                                "last_extended_age_min":(r.exit_t-prior.index.asi8[-1])/60e9 if len(prior) else np.nan,
                                "open_minus_last_extended":r.exit_open-last})
    df=pd.DataFrame(allrows)
    df.to_csv(evidence/"extended_hours_trace.csv",index=False)
    summary=df.groupby(["configuration","reason"]).agg(n=("opp","size"),threshold_already_printed=("threshold_printed_before_rth","sum"),
        median_printed_minutes=("overnight_minutes_with_print","median"),median_last_print_age=("last_extended_age_min","median"),
        median_open_minute_volume=("rth_open_minute_volume","median"),
        median_abs_open_vs_last=("open_minus_last_extended",lambda s:s.abs().median()))
    summary.to_csv(evidence/"extended_hours_summary.csv")
    print(summary.to_string())

if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
