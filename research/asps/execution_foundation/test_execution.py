import numpy as np
import pandas as pd
import pytest

import model
from model import Contract, MIN, arrival, evaluate_exit, price_plan, terminal
from run import episodes
from scripts.strategy_v2 import rules

C=Contract(1,.02,.02,.02,.01,.02,.04)
D=pd.Timestamp("2020-01-02")


def sample(op, hi, lo, *, sid=None, flat=None):
    n=len(op)
    return dict(t=np.arange(n,dtype=np.int64)*MIN,open=np.array(op),high=np.array(hi),
                low=np.array(lo),sid=np.zeros(n,dtype=int) if sid is None else np.array(sid),
                su=[D,D+pd.Timedelta(days=1)],flat=np.array([n-1] if flat is None else flat))


def context(minute=3,alignment=0):
    return {"cx":pd.DataFrame(dict(t=[minute*MIN],al15=[alignment]))}


def test_terminal_precedence_and_expiry():
    o={"end_j":6,"end":"completed: new leg extreme"}
    assert not terminal(o,5,True)
    assert terminal(o,6,True)
    assert not terminal(o,6,False)
    o["end"]="expired"
    assert not terminal(o,6,True)
    assert terminal(o,7,True)
    o["end"]="invalidated"
    assert terminal(o,6,False)


def test_price_plan_preserves_fixed_stop_and_checks_entire_price_band():
    R=rules()
    z=np.empty((0,4))
    p,why=price_plan(R,z,100,1,98.6,C)
    assert why is None
    assert p["stop"]==pytest.approx(98.55)
    assert p["risk"]==pytest.approx(1.47)
    assert p["target"]==pytest.approx(101.49)
    assert price_plan(R,z,100,1,99.05,C)[0] is None
    assert price_plan(R,z,100,1,97,C)[0] is None
    assert price_plan(R,np.array([[100.01,100.1,3,0]]),100,1,98.6,C)[0] is None
    assert price_plan(R,np.array([[101.49,101.6,3,0]]),100,1,98.6,C)[0] is not None


def test_arrival_uses_open_and_does_not_backfill_or_use_range():
    m=sample([100,100.01,99.9,100],[103,104,101,101],[97,98,99,99])
    assert arrival(m,MIN,D,100.02,.02)[2]=="opening_price_outside_limit"
    m["open"][1]=100
    assert arrival(m,MIN,D,100.02,.02)==(1,100,None)
    m["t"][1]+=1
    assert arrival(m,MIN,D,100.02,.02)[2]=="arrival_minute_missing"


def test_session_and_flat_checks():
    m=sample([100]*5,[101]*5,[99]*5,sid=[0,0,1,1,1],flat=[1,4])
    assert arrival(m,MIN,D,100.02,.02)[2]=="arrival_outside_execution_session"
    assert arrival(m,2*MIN,D,100.02,.02)[2]=="arrival_outside_execution_session"


@pytest.mark.parametrize("open_,expected",[(103,(101,"target_gap_capped")),(97,(96.98,"stop_gap")),
                                         (100,(98.98,"stop"))])
def test_gap_precedence_and_same_minute_stop_first(open_,expected):
    m=sample([100,open_,100,100],[100.5,104,101,101],[99.5,96,99.5,99.5])
    xi,price,why=evaluate_exit(rules(),context(),m,0,100,{"stop":99,"target":101},C)
    assert xi==1
    assert (price,why)==expected


def test_limit_touch_and_entry_minute_target_do_not_credit_a_fill():
    m=sample([100]*4,[103,101,100.8,100.8],[99.5]*4)
    assert evaluate_exit(rules(),context(),m,0,100,{"stop":99,"target":101},C)==(3,99.98,"scheduled_open")


def test_ema_execution_has_latency_and_below_stop_fill_unwinds():
    m=sample([100]*5,[100.5]*5,[99.5]*5)
    assert evaluate_exit(rules(),context(1,-1),m,0,100,{"stop":99,"target":101},C)==(2,99.98,"ema_open")
    assert evaluate_exit(rules(),context(),m,0,98,{"stop":99,"target":101},C)==(1,99.98,"fill_beyond_stop_unwind")


def test_drawdown_through_recovery_and_unrecovered_endpoint():
    dates=np.arange(5)*86400*10**9
    recovered=episodes(dates,[0,1,-1,0,2])
    assert recovered["max_R"]==2 and recovered["underwater_days"]==3 and recovered["duration_recovered"]
    open_=episodes(dates,[0,1,-1,0,0])
    assert open_["underwater_days"]==3 and not open_["duration_recovered"]


def test_canceled_order_still_blocks_same_time_rival(monkeypatch):
    R=rules()
    t=pd.Timestamp("2020-01-02 15:00",tz="UTC").value
    m=sample([100,100.01,100,100],[101]*4,[99.5]*4)
    m["t"]=m["t"]+t
    X={"zones":[np.empty((0,4))]}
    rows=[dict(instrument="SPY",opp=k,t=t,jd=0,last_bar=False,session=D,T=99.8,I=98.6,
               atr=1,arm_atr=1,trigger_close=100,fam=f) for k,f in [("B:1","B"),("A:1","A")]]
    monkeypatch.setattr(model,"confirmed",lambda *args: rows)
    tr,log=model.replay(R,{},{"SPY":(X,m,[],[])},C,True)
    assert tr.empty
    assert log.state.tolist()==["order_canceled","submission_duplicate"]
    assert int(log.submitted_ns.iloc[0])==t+1 and pd.isna(log.submitted_ns.iloc[1])
