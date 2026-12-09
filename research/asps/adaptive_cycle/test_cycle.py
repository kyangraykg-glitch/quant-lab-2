from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from cycle import F, carry_allowed, partial_trade, recognized


def fixture(high=106.,low=98.,last_open=102.):
    C=F.Contract(1,.02,.02,.02,.01,.02,.04)
    t=np.arange(4)*F.MIN
    X={"cx":pd.DataFrame({"t":t,"al15":[1]*4,"e5":[2.]*4,"e9":[1.]*4}),
       "zones":[np.array([[104.,105.,2.,0.]])]}
    m=dict(t=t,open=np.array([100.,100.,last_open,102.]),high=np.array([100.,102.,high,102.]),
           low=np.array([100.,99.5,low,102.]),close=np.array([100.,101.,102.,102.]),
           sid=np.array([0,0,0,0]),flat=np.array([3]))
    R={"session":{"swing_sessions":1},"areas":{"significant_strength":2}}
    row=SimpleNamespace(instrument="SPY",jd=0,target=101.,stop=99.,e=0,risk=1.,fill=100.,why="target")
    row._asdict=lambda:{k:v for k,v in vars(row).items() if k!="_asdict"}
    return R,{"SPY":(X,m,[],[])},C,row


def test_partial_then_stop_first_and_original_stop():
    r=partial_trade(*fixture())
    assert r["partial"] and r["first_exit_t"]==F.MIN
    assert r["why"]=="stop"
    assert r["R"]==pytest.approx(-.01)


def test_positive_open_runner_cap_ignores_later_low():
    r=partial_trade(*fixture(last_open=105.))
    assert r["partial"] and r["why"]=="runner_target"
    assert r["exit"]==104.
    assert r["R"]==2.5


def test_no_runner_falls_back_and_no_stop_movement():
    R,P,C,row=fixture()
    P["SPY"][0]["zones"][0]=np.empty((0,4))
    assert partial_trade(R,P,C,row)["why"]==row.why


def test_daily_review_excludes_current_bar_and_current_open():
    _,P,_,_=fixture()
    X,m,_,_=P["SPY"]
    X["cx"].loc[2,"e5"]=.5
    assert carry_allowed(X,m,2,105.)
    assert not carry_allowed(X,m,3,105.)


def test_retest_requires_new_touch_not_old_trigger_relabel():
    cx=pd.DataFrame({"st1h":["neutral"]*2,"st4h":["neutral"]*2,"e5":[2]*2,"e9":[1]*2,"e20":[1]*2,
                     "C":[100.5,101.2],"L":[100.2,100.9],"H":[101.,101.4],"A":[1.,1.]})
    row=dict(instrument="SPY",jd=1,j=0,fam="A",setup_note="retest",opp="A+1:0:100",
             boundary=100.,T=101.)
    R={"families":{"A":{"retest":{"touch_atr":.25}}}}
    P={"SPY":({"cx":cx},None,None,None)}
    assert recognized(R,P,row)["ready"]
    cx.loc[0,"L"]=100.3
    assert not recognized(R,P,row)["ready"]
