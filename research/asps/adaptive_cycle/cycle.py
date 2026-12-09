"""One bounded development replay. Frozen source is imported without modification."""
from copy import deepcopy
from dataclasses import asdict
from functools import partial
import hashlib
import json
from pathlib import Path
import sys
from types import FunctionType

import numpy as np
import pandas as pd

import model as F
from run import summarize
from reconcile import prepare
from scripts import strategy_v2 as S, strategy_v4 as V4

HERE=Path(__file__).resolve().parent
PATHS=("immediate","retest","continuation")


def recognized(R,P,row):
    cx,_,opps,_=P[row["instrument"]]
    bar=cx["cx"].iloc[row["jd"]]
    path=row["setup_note"] if row["fam"]=="A" else "continuation"
    if path=="immediate":
        ready=bar.st1h=="bullish" and bar.st4h!="bearish"
    elif path=="retest":
        origin=float(row["opp"].split(":")[-1])
        # Engine identifiers are rounded. Call with the exact originating edge.
        edge=row.get("boundary",origin)
        arm=cx["cx"].iloc[row["j"]]
        ready=(arm.L<=edge+R["families"]["A"]["retest"]["touch_atr"]*arm.A
               and arm.C>edge and arm.H==row["T"]
               and not (bar.st1h==bar.st4h=="bearish"))
    else:
        ready=bar.st1h=="bullish"
    return {**row,"path":path,"ready":bool(ready),"structure_1h":bar.st1h,"structure_4h":bar.st4h,
            "ema5":bar.e5,"ema9":bar.e9,"ema20":bar.e20,"close":bar.C}


def observer(R,P):
    evidence=[]
    for symbol,(X,_,opps,mask) in P.items():
        cx=X["cx"]
        for o in opps:
            birth=o["j0"]
            if not mask[birth] or (o["d"]>0 and o["fam"]!="C"):
                continue
            completed,broke=False,False
            side="bullish" if o["d"]==1 else "bearish"
            opposite="bearish" if o["d"]==1 else "bullish"
            level=cx.hi1h.iat[birth] if o["d"]==1 else cx.lo1h.iat[birth]
            for j,T,I,note in o["rows"]:
                q=j+1
                if q>=len(cx) or F.terminal(o,q,True):
                    break
                if not mask[q] or (cx.C.iat[q]-T)*o["d"]<=0:
                    continue
                if o["fam"]=="C":
                    if cx.st1h.iat[birth]==opposite and np.isfinite(level):
                        # Use all completed closes after birth, including bars
                        # where the inherited zone detector did not arm.
                        broke=bool(((cx.C.iloc[birth+1:q+1]-level)*o["d"]>0).any())
                        label=("reversal" if broke and cx.st1h.iat[q]==side else
                               "countertrend_correction" if not broke and cx.st1h.iat[q]==opposite else "transition")
                    else:
                        label="unclassified_zone_rejection"
                else:
                    label="bearish_"+("continuation" if o["fam"]=="B" else note)
                evidence.append(dict(instrument=symbol,opp=o["id"],path=label,d=o["d"],q=q,
                                     trigger=T,invalidation=I,t=int(cx.t.iat[q]),executed=False))
                # Keep sequential label progress; do not replace the original label.
                if o["fam"]!="C":
                    break
    return pd.DataFrame(evidence)


def replay(R,R3,P,C,signals,paths,portfolio):
    priority={"continuation":0,"retest":1,"immediate":2}
    eligible=sorted((r for r in signals if r["ready"] and r["path"] in paths),
                    key=lambda r:(r["t"],priority[r["path"]],r["instrument"],r["opp"]))
    def intents(R,R3,P,corrected,log):
        return eligible
    scope=deepcopy(R)
    if not portfolio:
        scope["entry"]["duplicate_minutes"]=0
    engine=FunctionType(F.replay.__code__,{**F.replay.__globals__,"confirmed":intents},argdefs=F.replay.__defaults__)
    return engine(scope,R3,P,C,True,portfolio)


def carry_allowed(X,m,k,target):
    # The mark and EMA are known at the scheduled market exit open.
    q=np.searchsorted(X["cx"].t,m["t"][k]-F.MIN,side="right")-1
    return bool(q>=0 and X["cx"].e5.iat[q]>X["cx"].e9.iat[q] and m["close"][k-1]<target)


def partial_trade(R,P,C,row,overnight=False):
    X,m,_,_=P[row.instrument]
    zones=X["zones"][row.jd]
    feasible=zones[(zones[:,0]>row.target) & (zones[:,2]>=R["areas"]["significant_strength"])]
    if not len(feasible):
        return dict(row._asdict(),partial=False,runner_eligible=False)
    target=float(feasible[:,0].min())
    first=None
    e=row.e
    sid=int(m["sid"][e])
    end=int(m["flat"][min(sid+R["session"]["swing_sessions"]-1,len(m["flat"])-1)])
    times=X["cx"].t.to_numpy()
    if row.why=="fill_beyond_stop_unwind":
        return dict(row._asdict(),partial=False,runner_eligible=True)
    a=np.searchsorted(times,m["t"][e],side="right")
    b=np.searchsorted(times,m["t"][end],side="left")
    adverse=np.flatnonzero(X["cx"].al15.to_numpy()[a:b]==-1)
    if len(adverse):
        end=min(end,int(np.searchsorted(m["t"],times[a+adverse[0]]+F.MIN)))
    delay=C.market_exit_slippage_per_share
    price=row.target
    why="time"
    for k in range(e,end+1):
        op=m["open"][k]
        active=row.target if first is None else target
        # At the open a previously active stop or limit has priority.
        if k>e and op<=row.stop:
            price,why=op-delay,"stop_gap"
            break
        opening=k>e and op>=active+C.target_trade_through_per_share
        if first is not None and opening:
            price,why=target,"runner_target"
            break
        if first is None and opening:
            first=k
        if k==end or (overnight and k==m["flat"][m["sid"][k]] and not carry_allowed(X,m,k,target if first is not None else row.target)):
            price,why=op-delay,"time" if k==end else "overnight_flat"
            break
        if m["low"][k]<=row.stop:
            price,why=row.stop-delay,"stop"
            break
        if k>e and not opening and m["high"][k]>=active+C.target_trade_through_per_share:
            if first is None:
                first=k
            else:
                price,why=target,"runner_target"
                break
    effective=price if first is None else (price+row.target)/2
    return {**row._asdict(),"R":(effective-row.fill)/row.risk,"exit":price,"exit_t":int(m["t"][k]),
            "xi":k,"why":why,"partial":first is not None,"runner_eligible":True,
            "first_exit_t":int(m["t"][first]) if first is not None else None,
            "first_exit":row.target if first is not None else None}


def gates(R,tr,m,limits,integrated=False):
    yearly=tr.assign(net=S.net_R(R,tr,2),year=S._et(tr.t).year).groupby("year").net.sum()
    inst=tr.assign(net=S.net_R(R,tr,2)).groupby("instrument").net.agg(["size","mean"])
    criteria={"sample":len(tr)>=limits["min_trades"],
              "both_samples":all(s in inst.index and inst.at[s,"size"]>=limits["min_per_instrument"] for s in ("SPY","QQQ")),
              "both_positive":all(s in inst.index and inst.at[s,"mean"]>0 for s in ("SPY","QQQ")),
              "positive_expectancy":m["net_R_exact"]>0,
              "profit_factor":(m["profit_factor"] or 0)>=limits["min_pf"],
              "positive_years":int((yearly>0).sum())>=limits["min_positive_years"]}
    if integrated:
        criteria.update(positive_interval=m["expectancy_ci95"][0]>0,
                        realized_dd=m["realized"]["max_R"]<=limits["max_realized_drawdown"],
                        marked_dd=m["marked_RTH_close"]["max_R"]<=limits["max_marked_drawdown"])
    return criteria


def management_metrics(R,tr):
    """Matched-entry score with booked partial and remainder realized separately."""
    scores={}
    for label,mult in (("base",1),("stress",2)):
        metrics=S.metrics(R,tr,mult,boot=True)
        cost=2*R["costs"]["per_share_side"]*mult
        cash=[]
        for r in tr.itertuples():
            if r.partial:
                first=.5*(r.first_exit-r.fill-cost)/r.risk
                cash.extend([(int(r.first_exit_t),first),(r.exit_t,r.R-cost/r.risk-first)])
            else:
                cash.append((r.exit_t,r.R-cost/r.risk))
        curve=pd.DataFrame(cash,columns=["t","net"]).groupby("t").net.sum().sort_index().cumsum()
        eq=np.r_[0,curve.to_numpy()]
        metrics["realized_drawdown_R"]=float(np.max(np.maximum.accumulate(eq)-eq))
        metrics.pop("max_drawdown_R",None)
        scores[label]=metrics
    return scores


def main(dev,out,baseline):
    out.mkdir(exist_ok=False)
    raw=(HERE/"freeze.json").read_bytes()
    spec=json.loads(raw)
    C=F.Contract(**json.loads((HERE.parent/"execution_foundation/contract.json").read_text()))
    R,R3,P,reserved=prepare(dev)
    frozen,_=F.replay(R,R3,P,C,True,True)
    orig=pd.read_csv(baseline,float_precision="round_trip")
    cols=["instrument","opp","t","fill","exit_t","risk","R"]
    pd.testing.assert_frame_equal(frozen[cols],orig[cols])
    print("Corrected control matched",len(frozen),flush=True)
    edges={(sym,o["id"]):o.get("level") for sym,(_,_,os,_) in P.items() for o in os}
    rows=F.confirmed(R,R3,P,True,[])
    signals=[recognized(R,P,{**r,"boundary":edges[r["instrument"],r["opp"]]}) for r in rows]
    pd.DataFrame(signals).to_csv(out/"recognition.csv.gz",index=False)
    observations=observer(R,P)
    observations.to_csv(out/"observations.csv.gz",index=False)
    result={"baseline_matched":len(frozen),"freeze_sha256":hashlib.sha256(raw).hexdigest(),
            "observations":observations.groupby("path").opp.size().to_dict(),"paths":{}}
    eligible=[]
    for path in PATHS:
        tr,orders=replay(R,R3,P,C,signals,[path],False)
        assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
        scores=summarize(R,P,tr,C)
        g=gates(R,tr,scores["stress"],spec["standalone"])
        if all(g.values()):
            eligible.append(path)
        tr.to_csv(out/f"{path}_setup.csv.gz",index=False)
        orders.to_csv(out/f"{path}_orders.csv.gz",index=False)
        result["paths"][path]={"metrics":scores,"standalone_gates":g}
        print(path,len(tr),scores["stress"]["net_R_exact"],g,flush=True)
    tr,orders=replay(R,R3,P,C,signals,eligible or PATHS,True)
    assert not tr.duplicated(["instrument","opp"]).any()
    assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
    assert (tr.fill_ns-tr.t==F.MIN).all()
    for _,g in tr.groupby("instrument"):
        assert (g.fill_ns.to_numpy()[1:]>=g.exit_t.to_numpy()[:-1]).all()
    tr.to_csv(out/"integrated_trades.csv.gz",index=False)
    orders.to_csv(out/"integrated_orders.csv.gz",index=False)
    scores=summarize(R,P,tr,C)
    g=gates(R,tr,scores["stress"],spec["promotion"],True)
    g["all_pathways_eligible"]=bool(eligible)
    result["integrated"]={"used":eligible or list(PATHS),"metrics":scores,"gates":g,"promoted":all(g.values())}
    for label,overnight in (("partial",False),("overnight",True)):
        records=[partial_trade(R,P,C,r,overnight) for r in tr.itertuples(index=False)]
        paired=pd.DataFrame(records)
        paired["first_exit_t"]=pd.array([r.get("first_exit_t") for r in records],dtype="Int64")
        paired.to_csv(out/f"{label}_matched.csv.gz",index=False)
        result[label]={"metrics":management_metrics(R,paired),
                       "n_eligible":int(paired.runner_eligible.sum()),"n_partials":int(paired.partial.sum()),
                       "exits":paired.why.value_counts().to_dict()}
    (out/"results.json").write_text(json.dumps(result,indent=2,default=str))
    print("Promotion",result["integrated"]["promoted"],flush=True)

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
