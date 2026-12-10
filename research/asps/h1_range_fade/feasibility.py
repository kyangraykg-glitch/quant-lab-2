"""Outcome-blind feasibility: qualifying H1 opportunities by year and ETF from decision-time
information only (context, location, trigger, timing and plan). No arrival price, fill or exit is read."""
import json
from pathlib import Path
import sys

import pandas as pd

import h1
import model as F
from reconcile import prepare

EF = Path(__file__).resolve().parent.parent / "execution_foundation"


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    h0, m0 = map(int, R["session"]["decision_window"][0].split(":"))
    h1_, m1 = map(int, R["session"]["decision_window"][1].split(":"))
    opps = pd.DataFrame([{"instrument": s, "opp": o["id"], "j0": o["j0"], "session": X["cx"].session.iat[o["j0"]]}
                         for s, (X, m, os, mask) in P.items() for o in os if o["fam"] == "C" and o["d"] == 1 and mask[o["j0"]]])
    sig = pd.DataFrame(h1.h1_signals(R, P, 1))
    et = pd.to_datetime(sig.t, utc=True).dt.tz_convert("America/New_York")
    tod = et.dt.hour * 60 + et.dt.minute
    sig["window_ok"] = (tod >= h0 * 60 + m0) & (tod <= h1_ * 60 + m1) & ~sig.last_bar & ~sig.late
    sig["plan_reason"] = [h1.plan(R, P[r.instrument][0], r._asdict(), C)[1] if r.context_reason is None and r.window_ok else None
                          for r in sig.itertuples()]
    sig["qualifies"] = sig.context_reason.isna() & sig.window_ok & sig.plan_reason.isna()
    sig["year"] = pd.DatetimeIndex(sig.session).year
    sig["key"] = sig.instrument + "|" + sig.opp
    q = sig[sig.qualifies]
    stages = {"bullish C rejection opportunities (eligible sessions)": [len(opps), len(opps)],
              "completed 15m triggers": [len(sig), sig.key.nunique()]}
    s = sig
    for label, keep in [("market state range", s.market_state == "range"),
                        ("4h not strongly bearish", ~s.context_reason.fillna("").str.startswith("4h")),
                        ("active 1h range", ~s.context_reason.fillna("").eq("no active 1h range")),
                        ("zone at lower boundary", ~s.context_reason.fillna("").str.startswith("zone not")),
                        ("close inside range", s.context_reason.isna()),
                        ("decision window and final-60-min rule", s.context_reason.isna() & s.window_ok),
                        ("plan qualifies (floor, cap, cost<10%, target>=0.5R)", s.qualifies)]:
        s = s[keep.loc[s.index]]
        stages[label] = [len(s), s.key.nunique()]
    res = {"attrition_rows_opportunities": stages,
           "context_reasons": sig.context_reason.fillna("pass").value_counts().to_dict(),
           "plan_reasons": sig.plan_reason.dropna().value_counts().to_dict(),
           "qualifying_opportunities": int(q.key.nunique()),
           "by_instrument": q.groupby("instrument").key.nunique().to_dict(),
           "by_year_instrument": {f"{y}|{i}": int(v) for (y, i), v in q.groupby(["year", "instrument"]).key.nunique().items()},
           "target_source": q.drop_duplicates("key").apply(lambda r: h1.plan(R, P[r.instrument][0], r.to_dict(), C)[0]["target_source"], axis=1).value_counts().to_dict()}
    bear = pd.DataFrame(h1.h1_signals(R, P, -1))
    res["bearish_mirror_recognition_only"] = {"triggers": len(bear), "context_pass_rows": int(bear.context_reason.isna().sum()),
                                              "context_pass_opportunities": int(bear[bear.context_reason.isna()].pipe(lambda b: (b.instrument + "|" + b.opp).nunique()))}
    feasible = res["qualifying_opportunities"] >= 100 and all(res["by_instrument"].get(s, 0) >= 25 for s in ("SPY", "QQQ"))
    res["feasible"] = bool(feasible)
    sig.drop(columns=["j"]).to_csv(out / "signals.csv.gz", index=False)
    (out / "feasibility.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
