import pandas as pd
from strategy.continuation_policy import entry_rows, protect
from strategy.engine_v4 import setup_features
from strategy import engine_v2 as V, pa, engine as G
from strategy.engine_v2 import classify_cd, grade, flag_duplicates
def run(R, X, m, opps, cfg, allowed, changes, cost_multiplier=2.0):
    """Setup level: every opportunity evaluated on its own. allowed: per 15m bar, the decision session
    is in the period and not replay-reserved. Returns (trades, opportunity log)."""
    cx = X["cx"]
    method, mode, mgmt = cfg["entry"], cfg["mode"], cfg["management"]
    chg = R["entry"]["rearm_change_atr"]
    A = cx["A"].to_numpy()
    trades, log, attempts = [], [], []
    for o in opps:
        rec = {"id": o["id"], "fam": o["fam"], "d": o["d"], "j0": o["j0"], "end": o["end"], "armed": len(o["rows"]) > 0,
               "entries": 0, "rejections": [], "incomplete": None, "in_period": bool(allowed[o["j0"]])}
        if not rec["in_period"]:
            continue
        used, busy = [], -1
        for j, T, I, note, depth, block in entry_rows(X, o, changes):
            if j + 1 >= len(cx) or (method == "15m" and o["end_j"] is not None and j + 1 >= o["end_j"] and o["end"].startswith("invalid")):
                break
            if cx["t"].iat[j] < busy or not allowed[j]:
                continue
            if any(abs(T - u[0]) <= chg * A[j] and abs(I - u[1]) <= chg * A[j] for u in used):
                continue
            if not allowed[j + 1]:
                continue
            attempt = {"opp": o["id"], "j": j, "q": j + 1, "T": T, "I": I,
                       "fam": o["fam"], "d": o["d"], "path": note,
                       "t": int(cx["t"].iat[j + 1]), "active_retest_atr": depth,
                       **(setup_features(cx, o, j + 1) if o["fam"] in ("A", "B") else {}), "state": "forming"}
            attempts.append(attempt)
            if block and block != "active penetration > 0.50 ATR":
                attempt.update(state="incomplete", reason=block)
                continue
            trig, why = V._trigger(R, X, j, T, o["d"], method)
            if trig is None:
                attempt.update(state="incomplete", reason=why or "trigger not crossed")
                if why:
                    rec["incomplete"] = why
                continue
            if not allowed[trig[4]]:
                continue
            fam = classify_cd(cx, trig[4], o["d"]) if o["fam"] == "C" else o["fam"]
            q = trig[4]
            if o["fam"] == "A" and note == "immediate" and "A1" in changes:
                if pa.candle(cx, q, o["d"])["close_loc"] <= .5:
                    attempt.update(state="incomplete", reason="adverse immediate trigger close")
                    rec["incomplete"] = "adverse immediate trigger close"
                    continue
                if "A2" in changes:
                    c = pa.candle(cx, o["j0"], o["d"])
                    if c["body"] < .3 or c["close_loc"] <= .5:
                        attempt.update(state="incomplete", reason="weak original break")
                        rec["incomplete"] = "weak original break; immediate disallowed"
                        continue
            if "B2" in changes and o["fam"] in ("A", "B"):
                ref = o["level"] if o["fam"] == "A" else (cx["L"].iloc[o["leg_i"]+1:q+1].min() if o["d"] > 0 else cx["H"].iloc[o["leg_i"]+1:q+1].max())
                if (trig[1]-ref)*o["d"] > 2*trig[2]:
                    used.append((T,I))
                    rec["rejections"].append("original reference extension")
                    continue
            used.append((T, I))
            if block:
                attempt.update(state="incomplete", reason=block)
                continue
            ent, rej = V.qualify(R, X, m, {**o, "fam": fam}, trig, I, mode, allowed)
            if ent is None:
                attempt.update(state="incomplete", reason=rej)
                rec["rejections"].append(rej)
                rec.setdefault("rej_detail", []).append({"t": trig[0], "j": j, "q": trig[4], "T": T, "I": I, "fam": fam, "reason": rej})
                continue
            if "B1" in changes and (ent["fill"] - (I-o["d"]*R["risk"]["stop_buffer_atr"]*ent["atr"]))*o["d"] <= ent["atr"]:
                attempt.update(state="incomplete", reason="natural risk <= ATR")
                rec["rejections"].append("natural risk <= ATR")
                continue
            attempt.update(state="qualified", natural_risk_atr=ent["risk"] / ent["atr"],
                           target_room_R=ent["target_R"])
            if mode == "intraday" and ent["e"] >= m["flat"][m["sid"][ent["e"]]]:
                attempt.update(state="stale", reason="entry at or after session liquidation")
                continue
            sim = V.simulate(R, X, m, ent, o["d"], mgmt)
            if sim is None:
                rec["rejections"].append("rejected: horizon beyond the data")
                continue
            management = [x for x in changes if x in ("D1", "D2")]
            if management:
                sim = protect(R, X, m, ent, o["d"], I, management[0], cost_multiplier, sim)
            attempt.update(state="executed", reason=None)
            busy = sim["exit_t"]
            rec["entries"] += 1
            jd = trig[4]
            trades.append({"opp": o["id"], "fam": fam, "d": o["d"], "setup_note": note, "entry_no": rec["entries"],
                           "j": j, "jd": jd, "T": T, "I": I, "gradeA": grade(o, cx, j, fam),
                           "session": cx["session"].iat[jd], "condition": G.condition(cx, j),
                           "area": o.get("area") or ("zone" if "zone" in o else "correction"),
                           "area_strength": o.get("strength"), "active_retest_atr": depth, **ent, **sim})
            if rec["entries"] >= cfg.get("max_entries", R["entry"]["max_entries_per_opportunity"]):
                break
        end = o["end"] or ""
        rec["state"] = ("executed" if rec["entries"] else "invalidated" if end.startswith("invalid")
                        else "expired" if end == "expired" else "incomplete")
        log.append(rec)
    tr = pd.DataFrame(trades)
    if len(tr):
        tr = flag_duplicates(R, tr)
    return tr, pd.DataFrame(log), pd.DataFrame(attempts)

