"""Development-only causal long-swing execution adapter over frozen B1 signals."""
from collections import defaultdict
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from reconcile import CHANGES
from strategy import engine_v2 as V, engine_v3 as E3, pa

MIN = 60 * 10**9


@dataclass(frozen=True)
class Contract:
    entry_latency_minutes: int
    entry_limit_tolerance_per_share: float
    entry_slippage_per_share: float
    market_exit_slippage_per_share: float
    target_trade_through_per_share: float
    base_round_trip_per_share: float
    stress_round_trip_per_share: float

    def __post_init__(self):
        if type(self.entry_latency_minutes) is not int or self.entry_latency_minutes != 1:
            raise ValueError("This replay uses one minute of modeled signal latency")
        if any(not math.isfinite(v) or v < 0 for v in vars(self).values()):
            raise ValueError("Execution assumptions must be finite and nonnegative")
        if self.entry_slippage_per_share > self.entry_limit_tolerance_per_share:
            raise ValueError("Entry costs at the anchor must fit inside the limit")


def terminal(o, q, corrected):
    end = o["end_j"]
    if end is None or not o["end"]:
        return False
    return ((o["end"].startswith("invalid") and q >= end)
            or (corrected and o["end"].startswith("completed:") and q >= end)
            or (corrected and o["end"] == "expired" and q > end))


def price_plan(R, zones, close, atr, invalidation, contract):
    """Build a fixed order and bracket from decision inputs alone."""
    limit = close + contract.entry_limit_tolerance_per_share
    stop = invalidation - R["risk"]["stop_buffer_atr"] * atr
    risk = limit - stop
    minimum = max(R["risk"]["stop_floor_atr"] * atr, R["risk"]["stop_floor_usd"])
    if close - stop <= atr or close - stop < minimum:
        return None, "decision risk at or under natural minimum"
    if risk > R["risk"]["stop_cap_atr"]["swing"] * atr:
        return None, "limit risk exceeds swing cap"
    significant = zones[(zones[:,0]>close) & (zones[:,2]>=R["areas"]["significant_strength"])]
    # A zone whose leading edge is crossed between the anchor and limit must
    # also pass. Checking only endpoints can lose it inside the merged zone.
    if len(significant) and ((significant[:,0]-limit) < risk).any():
        return None, "significant opposing area inside planned 1R"
    return {"limit":limit,"stop":stop,"risk":risk,"target":limit+risk,"anchor":close}, None


def arrival(m, due, session, limit, slip):
    """Exactly one arrival minute. No use of its high, low or close for entry."""
    e = int(np.searchsorted(m["t"], due, "left"))
    if e >= len(m["t"]) or m["t"][e] != due:
        return None, None, "arrival_minute_missing"
    if m["su"][m["sid"][e]] != session or e >= m["flat"][m["sid"][e]]:
        return None, None, "arrival_outside_execution_session"
    raw = float(m["open"][e])
    price = raw + slip
    if price > limit + 1e-10:
        return None, raw, "opening_price_outside_limit"
    return e, raw, None


def evaluate_exit(R, X, m, e, fill, plan, contract):
    """Fixed RTH bracket with executable-open precedence and conservative target fills."""
    stop,target=plan["stop"],plan["target"]
    session=int(m["sid"][e])
    last=min(session+R["session"]["swing_sessions"]-1,len(m["flat"])-1)
    end=int(m["flat"][last])
    if end<=e or end>=len(m["t"]):
        raise ValueError("No observable liquidation bar for a submitted order")
    if fill <= stop:
        # A buy limit can receive this improvement. Record the fill and unwind
        # at the next observed open; do not retroactively reject a filled order.
        k=e+1
        return k,float(m["open"][k])-contract.market_exit_slippage_per_share,"fill_beyond_stop_unwind"
    t15=X["cx"]["t"].to_numpy()
    first=int(np.searchsorted(t15,m["t"][e],"right"))
    last=int(np.searchsorted(t15,m["t"][end],"left"))
    adverse=np.flatnonzero(X["cx"]["al15"].to_numpy()[first:last]==-1)
    ema_due=t15[first+adverse[0]]+contract.entry_latency_minutes*MIN if len(adverse) else m["t"][end]
    end_eff=min(end,int(np.searchsorted(m["t"],ema_due,"left")))
    through=target+contract.target_trade_through_per_share
    for k in range(e,end_eff+1):
        op=float(m["open"][k])
        if k>e and op<=stop:
            return k,op-contract.market_exit_slippage_per_share,"stop_gap"
        if k>e and op>=through:
            return k,target,"target_gap_capped"
        if k==end_eff:
            return k,op-contract.market_exit_slippage_per_share,("ema_open" if end_eff<end else "scheduled_open")
        if m["low"][k]<=stop:
            return k,stop-contract.market_exit_slippage_per_share,"stop"
        if k>e and m["high"][k]>=through:
            return k,target,"target"
    raise AssertionError("Unreachable")


def confirmed(R,R3,P,corrected,log):
    """Freeze price action and EMA decisions before consulting any minute entry price."""
    rows=[]
    with E3.applied(R3,CHANGES):
        for sym,(X,_,opps,mask) in P.items():
            cx=X["cx"]
            for o in opps:
                if o["d"]!=1 or o["fam"] not in ("A","B") or not mask[o["j0"]]:
                    continue
                for j,T,I,note in o["rows"]:
                    q=j+1
                    if q>=len(cx) or not mask[q] or not mask[j]:
                        continue
                    if terminal(o,q,corrected):
                        if (cx.C.iat[q]>T and corrected and not terminal(o,q,False)):
                            log.append({"instrument":sym,"opp":o["id"],"t":int(cx.t.iat[q]),"state":"terminal_signal_block","fam":o["fam"]})
                        break
                    trig,_=V._trigger(R,X,j,T,1,"15m")
                    if trig is None:
                        continue
                    if o["fam"]=="A" and note=="immediate":
                        c=pa.candle(cx,o["j0"],1)
                        if c["body"]<.3 or c["close_loc"]<=.5 or pa.candle(cx,q,1)["close_loc"]<=.5:
                            continue
                    rows.append({"instrument":sym,"opp":o["id"],"fam":o["fam"],"setup_note":note,
                                 "j":j,"jd":q,"T":T,"I":I,"t":trig[0],"session":cx.session.iat[q],
                                 "trigger_close":trig[1],"atr":trig[2],"arm_atr":cx.A.iat[j],"last_bar":bool(cx["last"].iat[q])})
    priority={f:i for i,f in enumerate(R["entry"]["duplicate_priority"])}
    return sorted(rows,key=lambda r:(r["t"],priority[r["fam"]],r["instrument"],r["opp"]))


def unsettled_submission(r, m, plan, contract):
    due=r["t"]+contract.entry_latency_minutes*MIN
    e,raw,reason=arrival(m,due,r["session"],plan["limit"],contract.entry_slippage_per_share)
    return due,e,raw,reason


def replay(R,R3,P,contract,corrected,portfolio=True):
    """Resolve one-minute orders and chronological reservations; no fill-based entry veto."""
    events=[]
    intents=confirmed(R,R3,P,corrected,events)
    fills=[]
    used=defaultdict(list)
    entered=set()
    active={}
    repeated={}
    duplicate_window=R["entry"]["duplicate_minutes"]*MIN
    h0,m0=map(int,R["session"]["decision_window"][0].split(":"))
    h1,m1=map(int,R["session"]["decision_window"][1].split(":"))
    for r in intents:
        sym,t=r["instrument"],r["t"]
        key=(sym,r["opp"])
        active={s:end for s,end in active.items() if end>t}
        X,m,_,_=P[sym]
        row={**r,"corrected_terminal":corrected,"portfolio_limit":portfolio}
        et=pd.Timestamp(t,tz="UTC").tz_convert("America/New_York")
        tod=et.hour*60+et.minute
        if key in entered:
            row["state"]="opportunity_already_filled"
        elif not h0*60+m0<=tod<=h1*60+m1 or r["last_bar"]:
            row["state"]="signal_outside_decision_window"
        elif any(abs(r["T"]-T)<=R["entry"]["rearm_change_atr"]*r["arm_atr"]
                 and abs(r["I"]-I)<=R["entry"]["rearm_change_atr"]*r["arm_atr"] for T,I in used[key]):
            row["state"]="stale_arm_no_material_rearm"
        else:
            plan,reason=price_plan(R,X["zones"][r["jd"]],r["trigger_close"],r["atr"],r["I"],contract)
            if reason:
                row["state"]="qualification_rejected"
                row["reason"]=reason
                used[key].append((r["T"],r["I"]))
            elif t-repeated.get(sym,-duplicate_window)<duplicate_window:
                row["state"]="submission_duplicate"
            elif portfolio and (sym in active or len(active)>=R["portfolio"]["max_total"]):
                row["state"]="submission_capacity_blocked"
            else:
                # One reserved submission per instrument/window, including canceled
                # IOC approximations. Outcome is never used to select its rival.
                repeated[sym]=t
                used[key].append((r["T"],r["I"]))
                due,e,raw,reason=unsettled_submission(r,m,plan,contract)
                row.update(plan,submitted_ns=t+1,arrival_ns=due,arrival_open=raw,
                           state="order_canceled" if reason else "order_filled",reason=reason)
                if e is not None:
                    fill=min(plan["limit"],raw+contract.entry_slippage_per_share)
                    xi,exit_price,why=evaluate_exit(R,X,m,e,fill,plan,contract)
                    exit_t=int(m["t"][xi])
                    active[sym]=exit_t
                    entered.add(key)
                    risk_at_fill=fill-plan["stop"]
                    zones=X["zones"][r["jd"]]
                    significant=(zones[:,2]>=R["areas"]["significant_strength"])
                    intervening=significant & (zones[:,0]>fill) & (zones[:,0]<plan["target"])
                    actual_room_reason="significant zone before locked target" if intervening.any() else None
                    row.update(fill_ns=int(m["t"][e]),fill=fill,exit_ns=exit_t,
                               actual_risk=risk_at_fill,actual_room_exception=actual_room_reason,
                               actual_risk_below_1atr=risk_at_fill<=r["atr"])
                    fills.append({**r,**plan,"d":1,"mode":"swing","e":e,"xi":xi,"fill":fill,
                                  "fill_ns":int(m["t"][e]),"exit_t":exit_t,"exit":exit_price,
                                  "R":(exit_price-fill)/plan["risk"],"extra_cost":0.,
                                  "why":why,"actual_risk":risk_at_fill,
                                  "actual_risk_below_1atr":risk_at_fill<=r["atr"],
                                  "actual_room_exception":actual_room_reason,"target_R":1.})
        events.append(row)
    ledger=pd.DataFrame(events)
    for col in ("submitted_ns","arrival_ns","fill_ns","exit_ns"):
        if col in ledger:
            # Construct from the original integer records, never the nullable
            # inferred float series, which loses precision at epoch ns.
            ledger[col]=pd.array([event.get(col) for event in events],dtype="Int64")
    return pd.DataFrame(fills),ledger
