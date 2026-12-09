"""Strategy V4 engine (rules: strategy/rules_v4.yaml) over frozen V2 (engine_v2) and V3 (engine_v3) code.

run() is engine_v2.run with three additions, all switchable:
  * an optional early entry pathway at the close of the breakout bar (early_break, V4_A);
  * an optional 1h context re-check at every breakout entry attempt (context_recheck, V4_B);
  * observational instrumentation: every entry attempt (a 15m close beyond the active trigger) with all
    checks evaluated independently, decision-time features, and the hypothetical outcome of attempts that
    were not executed but had a computable entry.
With no V4 change, run() returns exactly the trades and opportunity log of engine_v2.run (tested and
reconciled). V3 changes are applied with engine_v3.applied() around it, as in strategy_v3.
Every feature uses bars closed at or before the decision bar."""
from __future__ import annotations

import numpy as np
import pandas as pd

from strategy import engine as G
from strategy import engine_v2 as V
from strategy import engine_v3 as E3
from strategy import pa

TREND = V.TREND


def against_1h(cx, q, d):
    """Family A's identification rule, unchanged semantics: 1h structure and 1h EMA loose alignment both against."""
    return bool(cx["st1h"].iat[q] == TREND[-d] and cx["al1h"].iat[q] == -d)


def features(cx, q, d, prefix):
    C, A = cx["C"].iat[q], cx["A"].iat[q]
    f = {"t": int(cx["t"].iat[q]), "atr": float(A), "dist_e20_atr": float((C - cx["e20"].iat[q]) * d / A),
         "ema_spread_atr": float((cx["e5"].iat[q] - cx["e9"].iat[q]) * d / A), "ema_warm": bool(cx["warm"].iat[q]),
         "st15": cx["st15"].iat[q], "dir15": int(cx["dir15"].iat[q]), "al15": int(cx["al15"].iat[q]),
         "st1h": cx["st1h"].iat[q], "al1h": int(cx["al1h"].iat[q]), "ema1h": cx["ema1h"].iat[q], "st4h": cx["st4h"].iat[q],
         "condition": G.condition(cx, q), "tod": int(cx["tod"].iat[q]), "against_1h": against_1h(cx, q, d),
         **{f"candle_{k}": v for k, v in pa.candle(cx, q, d).items()}}
    return {f"{prefix}{k}": v for k, v in f.items()}


def setup_features(cx, o, q):
    """Family-specific pre-entry measures at bar q (acceptance / retest for A, correction for B)."""
    d = o["d"]
    H, L, C, A = cx["H"].to_numpy(), cx["L"].to_numpy(), cx["C"].to_numpy(), cx["A"].to_numpy()
    if o["fam"] == "A":
        k, E = int(o["j0"]), float(o["level"])
        a = pa.acceptance(cx, o, q)
        ext = (L[k:q + 1].min() if d > 0 else H[k:q + 1].max())
        return {"break_size_atr": float((C[k] - E) * d / A[k]), **{f"break_{x}": v for x, v in a["break_bar"].items()},
                "acc_bars_since_break": a["bars_since_break"], "acc_closes_back_inside": a["closes_back_inside"],
                "acc_min_close_beyond_atr": a["min_close_beyond_atr"],
                "retest_depth_atr": float((ext - E) * d / A[q]), "retest_recovery_atr": float((C[q] - ext) * d / A[q]),
                "ext_from_area_atr": float((C[q] - E) * d / A[q])}
    c = pa.correction(cx, o, q) or {}
    out = {f"corr_{x}": v for x, v in c.items()}
    i0 = int(o["leg_i"])
    seg = L[i0 + 1:q + 1] if d > 0 else H[i0 + 1:q + 1]
    if len(seg):
        cl = seg.min() if d > 0 else seg.max()
        out["ext_from_area_atr"] = float((C[q] - cl) * d / A[q])
    return out


def _checks(R, R3, R4, X, o, q, T, d, early):
    """All entry checks at bar q, evaluated independently (overlaps visible)."""
    cx = X["cx"]
    C, A = cx["C"].iat[q], cx["A"].iat[q]
    c = pa.candle(cx, q, d)
    p = R4["changes"]["early_break"]
    ok = {"beyond_trigger": bool((C - T) * d > 0),
          "momentum": bool(not cx["warm"].iat[q] and V._mom(cx["e5"].iat[q], cx["e9"].iat[q], cx["e20"].iat[q], d)),
          "extension": bool((C - T) * d <= R["entry"]["max_extension_atr"] * A),
          "e20_displacement": bool((C - cx["e20"].iat[q]) * d >= R3["changes"]["displacement"]["min_e20_atr"] * A),
          "not_consolidation": bool(cx["st15"].iat[q] != "consolidation"),
          "trigger_close_half": bool(c["close_loc"] > R3["changes_cycle2"]["acceptance"]["min_close_loc"]),
          "context_1h": not against_1h(cx, q, d)}
    if o["fam"] == "A":
        b = pa.candle(cx, int(o["j0"]), d)
        acc = R3["changes_cycle2"]["acceptance"]
        ok["break_bar_accepted"] = bool(b["body"] >= acc["min_body"] and b["close_loc"] > acc["min_close_loc"])
    if early:
        ok["early_candle"] = bool(c["body"] >= p["min_body"] and c["close_loc"] > p["min_close_loc"])
    return ok


def run(R, R3, R4, X, m, opps, cfg, allowed, v4=(), sym="", log_attempts=False, cells=("A", "B"), dirs=(1,)):
    """engine_v2.run plus the V4 options. Attempts are logged only for the families/directions in cells/dirs."""
    cx = X["cx"]
    method, mode, mgmt = cfg["entry"], cfg["mode"], cfg["management"]
    chg = R["entry"]["rearm_change_atr"]
    A, C, H, L = (cx[k].to_numpy() for k in ("A", "C", "H", "L"))
    early_on, ctx_on = "early_break" in v4, "context_recheck" in v4
    trades, log, attempts = [], [], []

    def hypothetical(o, trig, I, fam):
        ent, why = V.qualify(R, X, m, {**o, "fam": fam}, trig, I, mode, allowed)     # the configuration's own qualification
        if ent is None:
            return {"hyp_status": "unavailable", "hyp_reason": why}
        s = V.simulate(R, X, m, ent, o["d"], mgmt)
        if s is None:
            return {"hyp_status": "unavailable", "hyp_reason": "horizon beyond the data"}
        net = lambda k: s["R"] - (2 * R["costs"]["per_share_side"] + s["extra_cost"]) * k / ent["risk"]
        return {"hyp_status": "hypothetical", "hyp_fill": ent["fill"], "hyp_risk": ent["risk"], "hyp_R": s["R"],
                "hyp_net_base": net(1.0), "hyp_net_2x": net(2.0), "hyp_why": s["why"], "hyp_mfe_R": s["mfe_R"], "hyp_mae_R": s["mae_R"]}

    def record(o, j, q, T, I, note, path, result, reason, trig=None, ent=None, fam=None):
        if not log_attempts or o["fam"] not in cells or o["d"] not in dirs or not allowed[q]:
            return                                       # never log a bar outside the period or in a reserved session
        d = o["d"]
        ok = _checks(R, R3, R4, X, o, q, T, d, path == "early")
        a = {"instrument": sym, "opp": o["id"], "fam": o["fam"], "path": path, "row_j": j, "q": q, "T": T, "I": I, "note": note,
             "result": result, "reason": reason, "ext_from_trigger_atr": float((C[q] - T) * d / A[q]),
             **{f"ok_{k}": v for k, v in ok.items()}, **features(cx, q, d, "dec_"), **setup_features(cx, o, q)}
        if ent is not None:
            a.update({"fill": ent["fill"], "stop": ent["stop"], "risk": ent["risk"], "target": ent["target"], "target_R": ent["target_R"],
                      "risk_atr": ent["risk"] / ent["atr"],
                      "structural_risk_atr": (ent["fill"] - (I - d * R["risk"]["stop_buffer_atr"] * ent["atr"])) * d / ent["atr"]})
        if result != "executed":
            tt = trig
            if tt is None and ok["beyond_trigger"] and ok["momentum"] and ok["extension"]:
                tt = (int(cx["t"].iat[q]), C[q], A[q], q, q)
            a.update(hypothetical(o, tt, I, fam or o["fam"]) if tt is not None else {"hyp_status": "unavailable", "hyp_reason": "no V2 trigger (momentum or extension)"})
        attempts.append(a)

    for o in opps:
        d = o["d"]
        rec = {"id": o["id"], "fam": o["fam"], "d": d, "j0": o["j0"], "end": o["end"], "armed": len(o["rows"]) > 0,
               "entries": 0, "rejections": [], "incomplete": None, "in_period": bool(allowed[o["j0"]])}
        if not rec["in_period"]:
            continue
        used, busy, blocked_x = [], -1, None
        # ---------------------------------------------------------------- V4_A: early pathway at the break bar
        if early_on and o["fam"] == "A" and o["rows"] and o["rows"][0][3] == "immediate" and allowed[int(o["j0"])]:
            k = int(o["j0"])
            E, I = float(o["level"]), o["rows"][0][2]
            ok = _checks(R, R3, R4, X, o, k, E, d, True)
            need = ("beyond_trigger", "momentum", "extension", "e20_displacement", "not_consolidation", "early_candle")
            fail = [x for x in need if not ok[x]]
            if fail:
                record(o, k, k, E, I, "early_break", "early", "incomplete", "early: " + "+".join(fail))
            elif ctx_on and not ok["context_1h"]:
                blocked_x = H[k] if d > 0 else L[k]
                record(o, k, k, E, I, "early_break", "early", "blocked", "blocked: 1h structure and EMA against at decision")
            else:
                trig = (int(cx["t"].iat[k]), C[k], A[k], k, k)
                ent, rej = V.qualify(R, X, m, o, trig, I, mode, allowed)
                if ent is None:
                    record(o, k, k, E, I, "early_break", "early", "rejected", rej, trig=trig)
                else:
                    sim = V.simulate(R, X, m, ent, d, mgmt)
                    if sim is None:
                        record(o, k, k, E, I, "early_break", "early", "rejected", "rejected: horizon beyond the data", trig=trig)
                    else:
                        busy = sim["exit_t"]
                        rec["entries"] += 1
                        trades.append({"opp": o["id"], "fam": "A", "d": d, "setup_note": "early_break", "entry_no": rec["entries"],
                                       "j": k, "jd": k, "T": E, "I": I, "gradeA": V.grade(o, cx, k, "A"),
                                       "session": cx["session"].iat[k], "condition": G.condition(cx, k),
                                       "area": o.get("area"), "area_strength": o.get("strength"), **ent, **sim})
                        record(o, k, k, E, I, "early_break", "early", "executed", None, trig=trig, ent=ent)
        # ---------------------------------------------------------------- original lifecycle (engine_v2.run)
        for (j, T, I, note) in o["rows"]:
            if rec["entries"] >= cfg.get("max_entries", R["entry"]["max_entries_per_opportunity"]):
                break
            if j + 1 >= len(cx) or (method == "15m" and o["end_j"] is not None and j + 1 >= o["end_j"] and o["end"].startswith("invalid")):
                break
            if cx["t"].iat[j] < busy or not allowed[j]:
                continue
            if any(abs(T - u[0]) <= chg * A[j] and abs(I - u[1]) <= chg * A[j] for u in used):
                continue
            q = j + 1
            beyond = (C[q] - T) * d > 0
            trig, why = V._trigger(R, X, j, T, d, method)
            if trig is None:
                if why:
                    rec["incomplete"] = why
                    if beyond:
                        record(o, j, q, T, I, note, "original", "overextended" if "extended" in why else "incomplete", why)
                continue
            if not allowed[trig[4]]:
                continue
            fam = V.classify_cd(cx, trig[4], d) if o["fam"] == "C" else o["fam"]
            if ctx_on and fam == "A":
                qq = trig[4]
                if blocked_x is not None and (C[qq] - blocked_x) * d <= 0:
                    rec["incomplete"] = "incomplete: no fresh confirmation after a context block"
                    record(o, j, qq, T, I, note, "original", "incomplete", rec["incomplete"], trig=trig, fam=fam)
                    continue
                if against_1h(cx, qq, d):
                    blocked_x = H[qq] if d > 0 else L[qq]
                    rec["incomplete"] = "blocked: 1h structure and EMA against at decision"
                    record(o, j, qq, T, I, note, "original", "blocked", rec["incomplete"], trig=trig, fam=fam)
                    continue
            used.append((T, I))
            ent, rej = V.qualify(R, X, m, {**o, "fam": fam}, trig, I, mode, allowed)
            if ent is None:
                rec["rejections"].append(rej)
                rec.setdefault("rej_detail", []).append({"t": trig[0], "j": j, "q": trig[4], "T": T, "I": I, "fam": fam, "reason": rej})
                record(o, j, trig[4], T, I, note, "original", "rejected", rej, trig=trig, fam=fam)
                continue
            sim = V.simulate(R, X, m, ent, d, mgmt)
            if sim is None:
                rec["rejections"].append("rejected: horizon beyond the data")
                record(o, j, trig[4], T, I, note, "original", "rejected", "rejected: horizon beyond the data", trig=trig, fam=fam)
                continue
            busy = sim["exit_t"]
            rec["entries"] += 1
            jd = trig[4]
            trades.append({"opp": o["id"], "fam": fam, "d": d, "setup_note": note, "entry_no": rec["entries"],
                           "j": j, "jd": jd, "T": T, "I": I, "gradeA": V.grade(o, cx, j, fam),
                           "session": cx["session"].iat[jd], "condition": G.condition(cx, j),
                           "area": o.get("area") or ("zone" if "zone" in o else "correction"),
                           "area_strength": o.get("strength"), **ent, **sim})
            record(o, j, jd, T, I, note, "original", "executed", None, trig=trig, ent=ent, fam=fam)
        log.append(rec)
    tr = pd.DataFrame(trades)
    if len(tr):
        tr = V.flag_duplicates(R, tr)
    return tr, pd.DataFrame(log), pd.DataFrame(attempts)
