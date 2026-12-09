import pandas as pd
from strategy import engine_v2 as V, pa, engine as G
from strategy.engine_v2 import classify_cd, grade, flag_duplicates
def run(R, X, m, opps, cfg, allowed, changes):
    """Setup level: every opportunity evaluated on its own. allowed: per 15m bar, the decision session
    is in the period and not replay-reserved. Returns (trades, opportunity log)."""
    cx = X["cx"]
    method, mode, mgmt = cfg["entry"], cfg["mode"], cfg["management"]
    chg = R["entry"]["rearm_change_atr"]
    A = cx["A"].to_numpy()
    trades, log = [], []
    for o in opps:
        rec = {"id": o["id"], "fam": o["fam"], "d": o["d"], "j0": o["j0"], "end": o["end"], "armed": len(o["rows"]) > 0,
               "entries": 0, "rejections": [], "incomplete": None, "in_period": bool(allowed[o["j0"]])}
        if not rec["in_period"]:
            continue
        used, busy = [], -1
        for (j, T, I, note) in o["rows"]:
            if j + 1 >= len(cx) or (method == "15m" and o["end_j"] is not None and j + 1 >= o["end_j"] and o["end"].startswith("invalid")):
                break
            if cx["t"].iat[j] < busy or not allowed[j]:
                continue
            if any(abs(T - u[0]) <= chg * A[j] and abs(I - u[1]) <= chg * A[j] for u in used):
                continue
            trig, why = V._trigger(R, X, j, T, o["d"], method)
            if trig is None:
                if why:
                    rec["incomplete"] = why
                continue
            if not allowed[trig[4]]:
                continue
            fam = classify_cd(cx, trig[4], o["d"]) if o["fam"] == "C" else o["fam"]
            q = trig[4]
            if o["fam"] == "A" and note == "immediate" and "A1" in changes:
                if pa.candle(cx, q, o["d"])["close_loc"] <= .5:
                    rec["incomplete"] = "adverse immediate trigger close"
                    continue
                if "A2" in changes:
                    c = pa.candle(cx, o["j0"], o["d"])
                    if c["body"] < .3 or c["close_loc"] <= .5:
                        rec["incomplete"] = "weak original break; immediate disallowed"
                        continue
            if "B2" in changes and o["fam"] in ("A", "B"):
                ref = o["level"] if o["fam"] == "A" else (cx["L"].iloc[o["leg_i"]+1:q+1].min() if o["d"] > 0 else cx["H"].iloc[o["leg_i"]+1:q+1].max())
                if (trig[1]-ref)*o["d"] > 2*trig[2]:
                    used.append((T,I))
                    rec["rejections"].append("original reference extension")
                    continue
            used.append((T, I))
            ent, rej = V.qualify(R, X, m, {**o, "fam": fam}, trig, I, mode, allowed)
            if ent is None:
                rec["rejections"].append(rej)
                rec.setdefault("rej_detail", []).append({"t": trig[0], "j": j, "q": trig[4], "T": T, "I": I, "fam": fam, "reason": rej})
                continue
            if "B1" in changes and (ent["fill"] - (I-o["d"]*R["risk"]["stop_buffer_atr"]*ent["atr"]))*o["d"] <= ent["atr"]:
                rec["rejections"].append("natural risk <= ATR")
                continue
            sim = V.simulate(R, X, m, ent, o["d"], mgmt)
            if sim is None:
                rec["rejections"].append("rejected: horizon beyond the data")
                continue
            busy = sim["exit_t"]
            rec["entries"] += 1
            jd = trig[4]
            trades.append({"opp": o["id"], "fam": fam, "d": o["d"], "setup_note": note, "entry_no": rec["entries"],
                           "j": j, "jd": jd, "T": T, "I": I, "gradeA": grade(o, cx, j, fam),
                           "session": cx["session"].iat[jd], "condition": G.condition(cx, j),
                           "area": o.get("area") or ("zone" if "zone" in o else "correction"),
                           "area_strength": o.get("strength"), **ent, **sim})
            if rec["entries"] >= cfg.get("max_entries", R["entry"]["max_entries_per_opportunity"]):
                break
        log.append(rec)
    tr = pd.DataFrame(trades)
    if len(tr):
        tr = flag_duplicates(R, tr)
    return tr, pd.DataFrame(log)

