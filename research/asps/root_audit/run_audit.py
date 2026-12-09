"""Development-only execution and attribution audit. Run from the frozen source root."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

from reconcile import prepare
from continue_strategy import pathway
from scripts import strategy_v2 as S, strategy_v4 as F

MIN = 60 * 10**9
CORE = ("A1", "A2", "B1")


def corrected_opportunities(opps):
    """A 'completed: new leg extreme' B opportunity cannot enter on that terminal bar."""
    for o in opps:
        if o["fam"] == "B" and o["end"] == "completed: new leg extreme":
            yield {**o, "rows": [row for row in o["rows"] if row[0] + 1 < o["end_j"]]}
        else:
            yield o


def execution(tr, cap=False, slip=0.0):
    """Fixed intent, original risk and timing. Slippage is an additive execution debit."""
    tr = tr.copy()
    favorable = tr.why.isin(["early_gap", "target_gap"])
    target = np.minimum(tr.target_R, 1.)
    if cap:
        tr.loc[favorable, "R"] = target[favorable]
    market_exit = tr.why.isin(["stop", "stop_gap", "time", "deterioration"])
    tr["R"] -= slip * (1 + market_exit.astype(float)) / tr.risk
    return tr


def portfolio(R, tr):
    # F.port_taken uses the existing decision/exit ordering and unique row indices.
    return F.port_taken(R, tr.reset_index(drop=True))


def features(R, P, tr):
    result = []
    for sym, g in tr.groupby("instrument", sort=False):
        X, m, opps, _ = P[sym]
        cx = X["cx"]
        by_id = {o["id"]:o for o in opps}
        for r in g.itertuples():
            o = by_id[r.opp]
            q = r.jd
            x = cx.iloc[q]
            e, xi, d = r.e, r.xi, r.d
            cap = m["flat"][m["sid"][e]]
            gap = r.why.endswith("_gap")
            dt = (m["t"][xi] - m["t"][xi-1])/MIN
            before = np.arange(e,xi)
            favor = m["high" if d>0 else "low"][before]
            opened = m["open"][xi]
            adverse = m["low" if d>0 else "high"][before]
            z = X["zones"][q]
            dist = ((z[:,0] if d>0 else z[:,1])-r.fill)*d
            significant = dist[(dist>0)&(z[:,2]>=R["areas"]["significant_strength"])]
            edge = o.get("level")
            opens = np.r_[favor,r.exit]
            hits = {}
            for label, th in (("half",.5),("one",1.)):
                idx = np.flatnonzero((opens-r.fill)*d >= th*r.risk-1e-10)
                hits[label+"_minutes"] = float((m["t"][e+idx[0]]-m["t"][e])/MIN) if len(idx) else np.nan
                hits[label+"_same_session"] = bool(len(idx) and m["sid"][e+idx[0]]==m["sid"][e])
            cut = min(len(cx), q+5)
            future = cx.C.iloc[q+1:cut].to_numpy()
            seg = cx.iloc[o["j0"]:q+1]
            gap_type = ("overnight" if m["sid"][xi] != m["sid"][xi-1]
                        else "intraday_missing" if dt>1 else "intraday_adjacent") if gap else "none"
            result.append({**r._asdict(), "st1h":x.st1h, "st4h":x.st4h, "st15":x.st15,"align1h":x.al1h,
                           "risk_atr":r.risk/r.atr,"atr_pct":r.atr/r.fill,
                           "trigger_extension_atr":(r.trigger_close-r.T)*d/r.atr,
                           "ema5_9_atr":(x.e5-x.e9)*d/r.atr,"ema20_displacement":(x.C-x.e20)*d/r.atr,
                           "boundary_extension_atr":(x.C-edge)*d/r.atr if edge is not None else np.nan,
                           "boundary":edge,"j0":o["j0"],"end_j":o["end_j"],"terminal":o["end"],
                           "path":"continuation" if r.fam=="B" else r.setup_note,
                           "retest_adverse_atr":max(0,(edge-seg.L.min())/r.atr if d>0 else (seg.H.max()-edge)/r.atr) if edge is not None else np.nan,
                           "inside_closes":int(((seg.C-edge)*d<=0).sum()) if edge is not None else np.nan,
                           "failed_boundary_next4":bool(((future-edge)*d<=-.15*r.atr).any()) if edge is not None else None,
                           "nearest_significant_room_R":float(significant.min()/r.risk) if len(significant) else np.nan,
                           "remaining_session_min":(m["t"][cap]-m["t"][e])/MIN if cap<len(m["t"]) else np.nan,
                           "confirmation_min":(r.t-cx.t.iat[o["j0"]])/MIN,
                           "confirmation_bars":q-o["j0"],"hold_min":(r.exit_t-r.t)/MIN,
                           "entry_delay_min":(m["t"][e]-r.t)/MIN,"exit_open":opened,"previous_close":m["close"][xi-1],
                           "minute_step":dt,"gap_type":gap_type,
                           "real_mfe":float(max(0,((opens-r.fill)*d).max())/r.risk),
                           "real_mae":float(max(0,((r.fill-np.r_[adverse,r.exit])*d).max())/r.risk),**hits})
    df = pd.DataFrame(result).drop(columns="Index")
    df["entry_et"] = S._et(df.t)
    df["year"] = df.entry_et.dt.year
    df["period"] = np.where(df.year<=2018,"2016–2018","2019–2021")
    df["net"] = S.net_R(R,df,2)
    df["win"] = df.net>0
    return df


def metrics(R, tr):
    n = S.net_R(R,tr,2)
    x = S.metrics(R,tr,2,boot=False)
    x.update(gross_R=float(tr.R.sum()), net_exact=float(n.sum()), cost_R=float((tr.R-n).sum()),
             exit_counts=tr.why.value_counts().to_dict())
    return x


def group(R, tr, cols):
    records=[]
    fields=["risk_atr","target_R","nearest_significant_room_R","atr_pct","trigger_extension_atr","ema5_9_atr",
            "ema20_displacement","boundary_extension_atr","inside_closes","retest_adverse_atr","remaining_session_min",
            "confirmation_bars","hold_min","half_minutes","one_minutes","real_mfe","real_mae"]
    for key,g in tr.groupby(cols,dropna=False):
        key = key if isinstance(key,tuple) else (key,)
        row={**dict(zip(cols,key)),**metrics(R,g)}
        row.update({"median_"+k:float(g[k].median()) if g[k].notna().any() else None for k in fields})
        row.update(both_bear=int(((g.st1h=="bearish")&(g.st4h=="bearish")).sum()),
                   both_bull=int(((g.st1h=="bullish")&(g.st4h=="bullish")).sum()),
                   one_bear=int((g.st1h=="bearish").sum()),
                   failed_boundary=int(g.failed_boundary_next4.eq(True).sum()),
                   eligible_boundary=int(g.boundary.notna().sum()),
                   half_same=int(g.half_same_session.sum()),one_same=int(g.one_same_session.sum()),
                   gap_net=float(g.loc[g.gap_type!="none","net"].sum()))
        records.append(row)
    return records


def longest_underwater(eq, times):
    """Use recovery timestamp, or the observation endpoint for an open drawdown."""
    high = 0
    episodes = []
    for i in range(1, len(eq)):
        if eq[i] >= eq[high]:
            if i > high + 1:
                episodes.append((times[high], times[i]))
            high = i
    if high < len(eq) - 1:
        episodes.append((times[high], times[-1]))
    return max(episodes, key=lambda pair: pair[1] - pair[0], default=(times[0], times[0]))


def equity(R, P, trades):
    # Mark each concurrent position at observed RTH minute closes. Carry the most
    # recent mark for the other instrument across missing timestamps; zero exposure
    # before entry and after each observed exit.
    legs=[]
    for sym,g in trades.groupby("instrument"):
        m=P[sym][1]
        marks=np.zeros(len(m["t"]))
        booked=np.zeros_like(marks)
        for r in g.itertuples():
            marks[r.e:r.xi]=(m["close"][r.e:r.xi]-r.fill)*r.d/r.risk-.04/r.risk
            booked[r.xi]+=r.net
        legs.append(pd.DataFrame({sym:marks+np.cumsum(booked)},index=m["t"]))
    curve=pd.concat(legs,axis=1).sort_index().ffill().fillna(0).sum(axis=1)
    dd=curve.cummax()-curve
    trough=dd.idxmax()
    peak=curve.loc[:trough].idxmax()
    recovery=curve.loc[trough:][curve.loc[trough:]>=curve.loc[peak]]
    order=trades.sort_values("exit_t",kind="stable")
    eq=np.r_[0,order.net.cumsum()]
    loss=np.maximum.accumulate(eq)-eq
    times=np.r_[order.t.min(),order.exit_t.to_numpy()]
    a,b=longest_underwater(eq,times)
    timestamps=lambda vals:[str(pd.Timestamp(int(v),tz="UTC")) if v is not None else None for v in vals]
    return {"marked_max_dd":float(dd.max()),"marked_peak_trough_recovery":timestamps([peak,trough,recovery.index[0] if len(recovery) else None]),
            "realized_max_dd":float(loss.max()),"realized_underwater_longest":timestamps([a,b]),
            "realized_duration_days":(b-a)/86400e9},curve.iloc[::30]


def render(P, samples, file):
    colors={"e5":"#007b78","e9":"#a65c00","e20":"#6c54a3"}
    with PdfPages(file) as pdf:
        for title,r in samples:
            X,m,_,_=P[r.instrument]
            cx=X["cx"]
            exit_q=int(np.searchsorted(cx.t,r.exit_t,side="left"))
            left=max(0,min(r.j0,r.jd-12)-4)
            right=min(len(cx),max(exit_q+5,r.jd+8))
            g=cx.iloc[left:right]
            xx=np.arange(left,right)
            fig,(ax,bx)=plt.subplots(2,1,figsize=(12,7),sharex=True,gridspec_kw={"height_ratios":[4,1]})
            for i,x in zip(xx,g.itertuples()):
                col="#168364" if x.C>=x.O else "#c44c42"
                ax.vlines(i,x.L,x.H,color=col,lw=.7)
                ax.add_patch(Rectangle((i-.31,min(x.O,x.C)),.62,max(abs(x.O-x.C),.003),fc=col,ec="none"))
            for ema,col in colors.items():
                ax.plot(xx,g[ema],lw=1,color=col,label=ema.upper())
            if pd.notna(r.boundary):
                ax.axhline(r.boundary,color="#476b87",ls=":",label="Broken boundary")
            for price,label,c in [(r.stop,"Stop","#ae2929"),(r.fill+r.d*r.risk,"+1R","#16744c"),(r["T"],"Trigger","#995c18")]:
                ax.hlines(price,r.jd,min(right-1,max(exit_q,r.jd+1)),color=c,linestyles="--",label=label)
            ax.axvline(r.j0,color="#476b87",alpha=.6,ls=":",label="Opportunity confirmed")
            if r.path=="retest":
                ax.axvline(r.j,color="#a67a41",alpha=.7,ls=":",label="Retest trigger source")
            z=X["zones"][r.jd]
            for lo,hi,strength,_ in sorted(z,key=lambda row:abs((row[0]+row[1])/2-r.fill))[:4]:
                if strength>=2:
                    ax.fill_between([r.jd,right-1],lo,max(hi,lo+.006),color="#537da4",alpha=.13)
            ax.scatter([r.jd,r.jd,exit_q],[cx.C.iat[r.jd],r.fill,r.exit],marker="o",
                       facecolors=["gold","white","black"],edgecolors="black",zorder=5,label="Decision / fill / exit")
            for i in xx[1:]:
                if cx.session.iat[i] != cx.session.iat[i-1]:
                    ax.axvline(i-.5,lw=.7,color=".8")
            for col,y in [("st1h",0),("st4h",1)]:
                palette={"bullish":"#168364","bearish":"#c44c42","transition":"#d49a31"}
                bx.scatter(xx,np.full(len(xx),y),marker="s",s=16,c=[palette.get(x,"#929aa4") for x in g[col]])
            bx.set_yticks([0,1],["1H state","4H state"])
            bx.set_ylim(-.5,1.5)
            ticks=xx[np.linspace(0,len(xx)-1,min(8,len(xx))).astype(int)]
            bx.set_xticks(ticks,[pd.Timestamp(int(cx.t.iat[i]),tz="UTC").tz_convert("America/New_York").strftime("%m/%d %H:%M") for i in ticks],rotation=24)
            ax.set_title(f"{title} · {r.instrument} · {r.path} · {r.entry_et:%Y-%m-%d} · {r.net:+.2f}R",loc="left")
            ax.set_ylabel("Split-adjusted USD")
            ax.set_xlim(left-.8,right-.2)
            ax.legend(ncol=4,loc="best",fontsize=7)
            fig.text(.08,.015,f"Exit {r.why} | 1H {r.st1h}, 4H {r.st4h} | risk {r.risk_atr:.2f} ATR | gray separators mark session boundaries (ET)",fontsize=9)
            fig.tight_layout(rect=(0,.04,1,1))
            pdf.savefig(fig)
            plt.close(fig)


def main(dev, out, original):
    out.mkdir(exist_ok=True)
    F.check_frozen()
    R,R3,P,reserved=prepare(dev)
    assert all(pd.DatetimeIndex(p[0]["cx"].session).year.max()==2021 for p in P.values())
    results={}
    configs={"B1":("swing",2.5,CORE),"duration_only":("intraday",2.5,CORE),
             "cap_only":("swing",1.5,CORE),"G1":("intraday",1.5,CORE),
             "F1":("swing",2.5,CORE+("F1",)),"F2":("swing",2.5,CORE+("F2",)),
             "terminal_fix":("swing",2.5,CORE)}
    for name,(mode,cap,flags) in configs.items():
        if (out/f"{name}_chronology.csv.gz").exists():
            df = pd.read_csv(out/f"{name}_chronology.csv.gz",float_precision="round_trip")
            df["entry_et"] = pd.to_datetime(df.entry_et,utc=True).dt.tz_convert("America/New_York")
            results[name] = df
            continue
        rules=deepcopy(R)
        rules["risk"]["stop_cap_atr"][mode]=cap
        Q={sym:(x,m,list(corrected_opportunities(o)),mask) for sym,(x,m,o,mask) in P.items()} if name=="terminal_fix" else P
        tr,states,attempts=pathway(rules,R3,Q,flags,-1 if name.startswith("F") else 1,mode,export=name.startswith("F"))
        tr=S.distinct(tr)
        if name in {"B1","G1","F1","F2"}:
            p=original/("final_development_trades.csv.gz" if name=="B1" else f"{name}_trades_2x.csv.gz")
            frozen=pd.read_csv(p,float_precision="round_trip")
            cols=["opp","instrument","t","exit_t","fill","stop","risk","R","why"]
            pd.testing.assert_frame_equal(tr[cols].reset_index(drop=True),frozen[cols].reset_index(drop=True))
        assert not pd.DatetimeIndex(tr.session).isin(reserved).any()
        data=features(R,P,tr)
        results[name]=data
        data.to_csv(out/f"{name}_chronology.csv.gz",index=False)
        if attempts:
            pd.concat(attempts).groupby(["instrument","path","state","reason"],dropna=False).size().rename("n").reset_index().to_csv(out/f"{name}_attempt_funnel.csv",index=False)
        print(name,len(data),flush=True)
    b=results["B1"]
    bp=portfolio(R,b)
    report={"configuration":{},"sensitivity":{},"coverage":{},"breakdowns":{}}
    for name,tr in results.items():
        pp=portfolio(R,tr)
        report["configuration"][name]={"setup":metrics(R,tr),"portfolio":metrics(R,pp)}
        report["breakdowns"][name]=group(R,tr,["path","win"]) if name.startswith("F") else group(R,tr,["period","path"])
        if name not in ("B1","F1","F2"):
            F.match(R,b,tr,"B1",name).to_csv(out/f"{name}_matched.csv",index=False)
    for name,tr in [("B1",b),("F1",results["F1"]),("F2",results["F2"]),("G1",results["G1"])]:
        report["sensitivity"][name]={}
        for label,cap,slip in [("original",False,0),("target_cap",True,0),("cap_plus_2c_open_and_stop",True,.02)]:
            a=execution(tr,cap,slip)
            report["sensitivity"][name][label]={"setup":metrics(R,a),"portfolio":metrics(R,portfolio(R,a))}
    report["gap"]=group(R,b,["gap_type","why"])
    report["portfolio_gap"]=group(R,bp,["gap_type","why"])
    report["regime"]=group(R,b,["period","st1h","st4h"])
    report["regime_portfolio"]=group(R,bp,["period"])
    report["regime_instrument"]=group(R,b,["period","instrument"])
    for sym,(x,m,_,_) in P.items():
        diff=np.diff(m["t"])/MIN
        same=np.diff(m["sid"])==0
        report["coverage"][sym]={"minute_rows":len(m["t"]),"intraday_discontinuities":int((same&(diff>1)).sum()),
                                 "interior_missing_minutes":int((diff[same]-1).sum()),"max_intraday_step":float(diff[same].max()),
                                 "not_0930_first_open":0}
        first=np.r_[True,~same]
        loc=pd.to_datetime(m["t"][first],utc=True).tz_convert("America/New_York")
        report["coverage"][sym]["not_0930_first_open"]=int(((loc.hour*60+loc.minute)!=570).sum())
    state_counts=[]
    for sym,(x,_,_,mask) in P.items():
        cx=x["cx"].loc[mask].copy()
        cx["period"]=np.where(pd.DatetimeIndex(cx.session).year<=2018,"2016–2018","2019–2021")
        state_counts.append(cx.groupby(["period","st1h","st4h"]).size().rename("completed_bars").reset_index().assign(instrument=sym))
    pd.concat(state_counts).to_csv(out/"regime_exposure.csv",index=False)
    daily={}
    for sym,(_,m,_,_) in P.items():
        daily[sym]=pd.Series(m["close"]).groupby(m["sid"]).last().set_axis(m["su"]).pct_change()
    daily=pd.DataFrame(daily)
    report["daily_correlation"]={str(period):float(daily.loc[period].corr().iloc[0,1]) for period in (slice("2016","2018"),slice("2019","2021"))}
    report["drawdown"], curve=equity(R,P,bp)
    curve.rename("marked_R").to_csv(out/"marked_equity_sample.csv")
    report["portfolio_overlap"]={}
    for label,g in bp.groupby("period"):
        opposite={s:g[g.instrument!=s] for s in R["instruments"]}
        report["portfolio_overlap"][label]=int(sum(((opposite[r.instrument].t<r.exit_t)&(opposite[r.instrument].exit_t>r.t)).any() for r in g.itertuples()))
    samples=[]
    strata=[("Bear breakdown",results["F2"].query("path == 'immediate'")),
            ("Bear retest",results["F2"].query("path == 'retest'")),
            ("Bear continuation",results["F2"].query("path == 'continuation'")),
            ("Intraday",results["G1"]),("Early regime",bp.query("year <= 2018")),
            ("Overnight exit",bp.query("gap_type == 'overnight'"))]
    for label,g in strata:
        for win in (True,False):
            sub=g[g.win==win].sort_values(["net","t"])
            if len(sub):
                samples.append((label+(" winner" if win else " loss"),sub.iloc[len(sub)//2]))
    pd.DataFrame([{"stratum":label,**r.to_dict()} for label,r in samples]).to_csv(out/"chart_selection.csv",index=False)
    (out/"results.json").write_text(json.dumps(report,indent=2,default=str))
    render(P,samples,out/"annotated_trade_charts.pdf")

if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
