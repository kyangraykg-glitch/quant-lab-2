"""Outcome-blind qualification-rejection audit (definitions frozen in freeze.json["audit"]).

Reads only decision-time columns and lifecycle states of the control order
ledger. No R, exit, fill, arrival price or later market data is loaded.
"""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from reconcile import prepare

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / "execution_foundation/release_evidence/corrected_execution_foundation_portfolio_orders.csv.gz"
DECISION = ["instrument", "opp", "t", "state", "fam", "setup_note", "jd", "T", "I", "session", "trigger_close", "atr", "reason"]
ORDER = ["Poor", "Overextended", "Premature", "Close_target", "Tight_but_valid_stop"]
TOL = 1e-10


def features(R, P, r):
    X = P[r.instrument][0]
    jd = int(r.jd)
    C, A, I, T = r.trigger_close, r.atr, r.I, r.T
    s = I - R["risk"]["stop_buffer_atr"] * A
    L = C + 0.02
    rho = L - s
    z = X["zones"][jd]
    sig = z[(z[:, 0] > C) & (z[:, 2] >= R["areas"]["significant_strength"])]
    Z = float(sig[:, 0].min()) if len(sig) else np.inf
    floor = max(R["risk"]["stop_floor_atr"] * A, R["risk"]["stop_floor_usd"])
    f = {"nat_atr": (C - s) / A, "ext_atr": (C - T) / A, "trigger_risk_atr": (T + 0.02 - s) / A,
         "inv_depth_atr": (T - I) / A, "room_R": (Z - L) / rho, "room_atr": (Z - C) / A,
         "cost_R": 0.04 / rho, "risk_atr": rho / A, "risk_usd": rho, "atr_pct": A / C,
         "fail_min": bool(C - s <= A or C - s < floor), "fail_cap": bool(rho > R["risk"]["stop_cap_atr"]["swing"] * A + TOL)}
    # Engine semantics for the zone test: any significant edge with (edge - L) < rho.
    f["fail_zone"] = bool(len(sig) and ((sig[:, 0] - L) < rho).any())
    cx = X["cx"]
    f.update(st1h=cx.st1h.iat[jd], st4h=cx.st4h.iat[jd], al1h=int(cx.al1h.iat[jd]), al15=int(cx.al15.iat[jd]))
    n = f["fail_min"] + f["fail_cap"] + f["fail_zone"]
    f["n_fail"] = int(n)
    f["Poor"] = bool(I >= T or f["nat_atr"] < 0.5 or f["cost_R"] >= 0.10
                     or (f["fail_cap"] and f["trigger_risk_atr"] > 2.5) or n >= 2)
    f["Overextended"] = bool(f["fail_cap"] and f["trigger_risk_atr"] <= 2.5)
    f["Premature"] = bool(f["ext_atr"] < 0.10)
    f["Close_target"] = f["fail_zone"]
    f["Tight_but_valid_stop"] = bool(f["fail_min"] and I < T and f["nat_atr"] >= 0.5 and C - s >= floor)
    f["primary"] = next((k for k in ORDER if f[k]), "Unclassified")
    return f


def engine_reason(f):
    if f["fail_min"]:
        return "decision risk at or under natural minimum"
    if f["fail_cap"]:
        return "limit risk exceeds swing cap"
    return "significant opposing area inside planned 1R"


def tab(s):
    return {str(k): int(v) for k, v in s.value_counts().items()}


def main(dev, out):
    out.mkdir(exist_ok=False)
    freeze = (HERE / "freeze.json").read_bytes()
    R, R3, P, reserved = prepare(dev)
    led = pd.read_csv(LEDGER, usecols=DECISION, float_precision="round_trip")
    led["key"] = led.instrument + "|" + led.opp
    rej = led[led.state == "qualification_rejected"].copy()
    assert len(rej) == 820
    F = pd.DataFrame([features(R, P, r) for r in rej.itertuples()], index=rej.index)
    assert (F.apply(engine_reason, axis=1) == rej.reason).all(), "recomputed qualification disagrees with engine"
    rej = pd.concat([rej, F], axis=1)
    rej["year"] = pd.DatetimeIndex(rej.session).year
    et = pd.to_datetime(rej.t, utc=True).dt.tz_convert("America/New_York")
    rej["half_hour"] = et.dt.strftime("%H:") + np.where(et.dt.minute < 30, "00", "30")
    rej.drop(columns=["state"]).to_csv(out / "rejection_features.csv.gz", index=False)
    res = {"freeze_sha256": hashlib.sha256(freeze).hexdigest(), "rows": len(rej),
           "opportunities": int(rej.key.nunique()),
           "by_reason": {k: {"rows": int(len(g)), "opportunities": int(g.key.nunique())} for k, g in rej.groupby("reason")}}
    flags = ORDER
    res["flag_rows"] = {k: int(rej[k].sum()) for k in flags}
    res["primary_rows"] = tab(rej.primary)
    res["primary_by_reason"] = {k: tab(g.primary) for k, g in rej.groupby("reason")}
    combo = rej[flags].apply(lambda r: "+".join(k for k in flags if r[k]) or "none", axis=1)
    res["flag_combinations_rows"] = tab(combo)
    res["reason_overlap_rows"] = {"recomputed_fail_count": tab(rej.n_fail),
                                  "min+zone": int((rej.fail_min & rej.fail_zone).sum()),
                                  "cap+zone": int((rej.fail_cap & rej.fail_zone).sum())}
    # Opportunity level: first rejection row; mixed if rows disagree.
    first = rej.sort_values("t").groupby("key").first()
    mixed = rej.groupby("key").primary.nunique() > 1
    res["opportunity_primary_first_row"] = tab(first.primary)
    res["opportunities_mixed_primary"] = int(mixed.sum())
    res["opportunities_multi_reason"] = int((rej.groupby("key").reason.nunique() > 1).sum())
    res["opportunity_reason_sets"] = tab(rej.groupby("key").reason.agg(lambda s: " & ".join(sorted(set(s)))))
    num = ["nat_atr", "ext_atr", "trigger_risk_atr", "inv_depth_atr", "room_R", "cost_R", "risk_atr", "atr_pct"]
    q = lambda s: {"n": int(s.size), "median": float(s.median()), "p10": float(s.quantile(.1)), "p90": float(s.quantile(.9))}
    res["features_by_primary"] = {k: {c: q(g[c].replace(np.inf, np.nan).dropna()) for c in num}
                                  for k, g in rej.groupby("primary")}
    res["features_by_reason"] = {k: {c: q(g[c].replace(np.inf, np.nan).dropna()) for c in num}
                                 for k, g in rej.groupby("reason")}
    res["no_significant_zone_rows"] = int(np.isinf(rej.room_R).sum())
    res["cost_R_bands"] = tab(pd.cut(rej.cost_R, [0, .02, .04, .06, .10, 1], right=False).astype(str))
    for c in ["instrument", "fam", "setup_note", "year", "half_hour", "st1h", "st4h", "al1h", "al15"]:
        res[f"context_{c}"] = {str(k): tab(g.primary) for k, g in rej.groupby(c)}
    # Base rates of the same context among all decision rows that reached qualification.
    # Lifecycle of rejected opportunities across all attempts (states only).
    life = led[led.key.isin(set(rej.key))].sort_values("t")
    states = life.groupby("key").state.agg(list)
    t_rej = rej.groupby("key").t.min()
    later = life.merge(t_rej.rename("t0"), left_on="key", right_index=True)
    later = later[later.t > later.t0]
    filled_later = set(later.key[later.state == "order_filled"])
    canceled_later = set(later.key[later.state == "order_canceled"])
    res["lifecycle"] = {"rejected_opportunities": int(len(states)),
                        "later_filled": len(filled_later), "later_canceled": len(canceled_later),
                        "later_canceled_and_filled": len(filled_later & canceled_later),
                        "submitted_before_first_rejection": int(life.merge(t_rej.rename("t0"), left_on="key", right_index=True)
                                                                .query("t < t0").state.isin(["order_filled", "order_canceled"]).sum()),
                        "ever_filled": int(states.map(lambda s: "order_filled" in s).sum()),
                        "ever_canceled": int(states.map(lambda s: "order_canceled" in s).sum()),
                        "final_state": tab(states.map(lambda s: s[-1])),
                        "later_filled_by_first_primary": tab(first.loc[sorted(filled_later), "primary"]),
                        "later_canceled_by_first_primary": tab(first.loc[sorted(canceled_later), "primary"]),
                        "rejections_per_opportunity": tab(rej.groupby("key").size())}
    pd.DataFrame({"key": states.index, "states": states.map(" > ".join).values}).to_csv(out / "rejected_lifecycle.csv.gz", index=False)
    (out / "audit.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ["rows", "opportunities", "by_reason", "primary_rows", "lifecycle"]}, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
