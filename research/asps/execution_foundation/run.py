"""Reproduce B1 and evaluate the predeclared execution bridges."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from continue_strategy import pathway
from model import Contract, replay
from reconcile import prepare
from root_audit.run_audit import corrected_opportunities, execution
from scripts import strategy_v2 as S, strategy_v3 as S3, strategy_v4 as F

CORE=("A1","A2","B1")
COLS=["instrument","opp","setup_note","t","exit_t","fill","stop","target","risk","R","why"]


def episodes(times,values):
    """Scan highest equity and peak-to-recovery episodes with open censoring."""
    peak=values[0]
    peak_at=int(times[0])
    deepest=0.
    worst=(peak_at,peak_at)
    longest=(peak_at,peak_at,False)
    underwater=False
    for t,value in zip(times[1:],values[1:]):
        t=int(t)
        loss=peak-value
        if loss>deepest:
            deepest=float(loss)
            worst=(peak_at,t)
        if loss>1e-10:
            underwater=True
            continue
        if underwater and t-peak_at>longest[1]-longest[0]:
            longest=(peak_at,t,True)
        underwater=False
        peak,peak_at=max(peak,value),t
    if underwater and int(times[-1])-peak_at>longest[1]-longest[0]:
        longest=(peak_at,int(times[-1]),False)
    date=lambda t:pd.Timestamp(t,tz="UTC").isoformat()
    return {"max_R":deepest,"worst_peak":date(worst[0]),"worst_trough":date(worst[1]),
            "underwater_days":(longest[1]-longest[0])/86400e9,
            "duration_peak":date(longest[0]),"duration_end":date(longest[1]),
            "duration_recovered":longest[2]}


def equity(R,P,tr,cost):
    legs=[]
    for sym,g in tr.groupby("instrument"):
        _,m,_,_=P[sym]
        u=np.zeros(len(m["t"]))
        r=np.zeros_like(u)
        for trade in g.itertuples():
            # Adjusted fill is explicit in causal runs. The old ad-valorem
            # haircut has respective entry/exit components in its bridge only.
            haircut=getattr(trade,"mark_entry_slip",0.)
            u[trade.e:trade.xi]+=(m["close"][trade.e:trade.xi]-trade.fill-haircut-cost)/trade.risk
            r[trade.xi]+=trade.R-cost/trade.risk
        cum=r.cumsum()
        legs.append(pd.DataFrame({sym:cum+u},index=m["t"]))
    if not legs:
        return {}
    mark=pd.concat(legs,axis=1).sort_index().ffill().fillna(0.).sum(axis=1)
    first=int(min(P[r.instrument][1]["t"][r.e] for r in tr.itertuples()))
    end=int(tr.exit_t.max())
    mark=mark.loc[first:end]
    realized=(tr.assign(net=tr.R-cost/tr.risk).groupby("exit_t").net.sum().sort_index().cumsum())
    dates=np.r_[first-1,realized.index.to_numpy()]
    return {"realized":episodes(dates,np.r_[0.,realized.to_numpy()]),
            "marked_RTH_close":episodes(np.r_[first-1,mark.index.to_numpy()],np.r_[0.,mark.to_numpy()])}


def summarize(R,P,tr,contract):
    result={}
    for label,cost in [("base",contract.base_round_trip_per_share),("stress",contract.stress_round_trip_per_share)]:
        x=S.metrics(R,tr,cost/(2*R["costs"]["per_share_side"]),boot=True)
        x.update(gross_R=float(tr.R.sum()),
                 net_R_exact=float((tr.R-cost/tr.risk).sum()),
                 friction_R=float((cost/tr.risk).sum()),**equity(R,P,tr,cost))
        result[label]=x
    return result


def main(dev, prior, out):
    out.mkdir(exist_ok=False)
    contract_path=Path(__file__).with_name("contract.json")
    contract=Contract(**json.loads(contract_path.read_text()))
    F.check_frozen()
    R,R3,P,reserved=prepare(dev)
    frozen,_,_=pathway(R,R3,P,CORE,1,"swing")
    frozen=S.distinct(frozen).reset_index(drop=True)
    expected=pd.read_csv(prior/"final_development_trades.csv.gz",float_precision="round_trip")
    pd.testing.assert_frame_equal(frozen[COLS],expected[COLS])
    print("B1 reconciled",len(frozen),flush=True)
    corrected={s:(X,m,list(corrected_opportunities(o)),mask) for s,(X,m,o,mask) in P.items()}
    terminal,_,_=pathway(R,R3,corrected,CORE,1,"swing")
    terminal=S.distinct(terminal).reset_index(drop=True)
    capped=execution(frozen,cap=True)
    conservative=execution(frozen,cap=True,slip=contract.entry_slippage_per_share)
    conservative["mark_entry_slip"]=contract.entry_slippage_per_share
    models={}
    events={}
    for n,frame in [("frozen_B1",frozen),("terminal_only",terminal),("target_cap_only",capped),
                    ("fixed_trade_conservative",conservative)]:
        models[n]=(frame,F.port_taken(R,frame))
    for n,fix in [("causal_execution_legacy_lifecycle",False),("corrected_execution_foundation",True)]:
        setup,log=replay(R,R3,P,contract,fix,portfolio=False)
        port,orders=replay(R,R3,P,contract,fix,portfolio=True)
        models[n]=(setup,port)
        events[n]=(log,orders)
        print(n,len(setup),len(port),flush=True)
    results={}
    for n,(setup,port) in models.items():
        for mode,tr in [("setup",setup),("portfolio",port)]:
            assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
            assert not tr.duplicated(["instrument","opp"]).any()
            if "fill_ns" in tr:
                assert ((tr.fill_ns-tr.t)==contract.entry_latency_minutes*60*10**9).all()
                assert (tr.fill<=tr.limit+1e-10).all()
                assert (tr.exit_t>=tr.fill_ns).all()
                assert (tr.loc[tr.why.str.startswith("target"),"exit"]==tr.loc[tr.why.str.startswith("target"),"target"]).all()
                if mode=="portfolio":
                    for _,g in tr.groupby("instrument"):
                        g=g.sort_values("fill_ns")
                        assert (g.exit_t.to_numpy()[:-1]<=g.fill_ns.to_numpy()[1:]).all()
            tr.to_csv(out/f"{n}_{mode}_trades.csv.gz",index=False)
        results[n]={"setup":summarize(R,P,setup,contract),"portfolio":summarize(R,P,port,contract)}
        if n!="frozen_B1":
            for mode,base,new in [("setup",frozen,setup),("portfolio",models["frozen_B1"][1],port)]:
                matched=F.match(R,base,new,"frozen_B1",n)
                matched.to_csv(out/f"{n}_{mode}_matched.csv.gz",index=False)
                results[n][f"{mode}_matched"]=matched.category.value_counts().to_dict()
        if n in events:
            for mode,frame in zip(("setup","portfolio"),events[n]):
                frame.to_csv(out/f"{n}_{mode}_orders.csv.gz",index=False)
                results[n][f"{mode}_order_states"]=frame.state.value_counts().to_dict()
                results[n][f"{mode}_reasons"]=frame.reason.value_counts().to_dict()
    final=models["corrected_execution_foundation"][1]
    final.assign(net_stress=final.R-contract.stress_round_trip_per_share/final.risk).groupby(
        [pd.DatetimeIndex(final.session).year,"fam","instrument"]).agg(
            trades=("R","size"),gross_R=("R","sum"),net_R=("net_stress","sum")).to_csv(out/"final_portfolio_slices.csv")
    results["provenance"]={"frozen_rows_reconciled":len(expected),"period":[2016,2021],
                           "contract_hash":hashlib.sha256(contract_path.read_bytes()).hexdigest(),
                           "legacy_duration_days":S3.dd_duration_days(R,models["frozen_B1"][1])}
    results["corrected_fill_exceptions"]={"actual_risk_under_or_equal_one_ATR":int(final.actual_risk_below_1atr.sum()),
                                           "actual_room_exception":int(final.actual_room_exception.notna().sum()),
                                           "opening_beyond_stop":int((final.actual_risk<=0).sum())}
    (out/"results.json").write_text(json.dumps(results,indent=2,default=str))

if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
