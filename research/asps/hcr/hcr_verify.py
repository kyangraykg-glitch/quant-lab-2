"""HCR real-data verification (outcome-blind: no exit, R or P&L). Writes evidence/verify/verification.json.
  1. context oracle: HCR's daily context (1m-derived 30m bars, both directions) equals HTC-A's frozen definitions applied to
     HTC's own native-30m instruments (htc.load), every session 2016-2021: D1 flag, H, H's session, PL and full context
     (C1 with HTC's ATR, C2, C3); ATR_d equality;
  2. prefix invariance: every HCR trigger 2016-2024 (both directions) is reproduced from the 1m bars up to the decision
     time only (trigger session rescanned; eligibility of that session held fixed as an ex-post data-quality mask);
  3. stop identity: stop = Lc - 0.05 ATR_d with Lc = lowest 5m low after P's bar through the trigger bar; K < P; close > K;
  4. single use: at most one trigger per (session, direction, P bar);
  5. causality: levels at the decision only (OR levels only from 10:00; daily H only in context sessions); decision
     before entry."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import hcr

HERE = Path(__file__).resolve().parent
OUT = HERE / "evidence/verify"
FIELDS = ("j", "P", "Pj", "Lc", "K", "stop", "Rp", "status", "T1", "T2", "t1_kind", "t2_kind", "ref")


def same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 1e-9
    return a == b


def oracle(insts):
    res = {"sessions": 0, "d1_mismatch": 0, "H_mismatch": 0, "PL_mismatch": 0, "context_mismatch": 0, "atr_max_abs_diff": 0.0}
    for sym, I in insts.items():
        X = hcr.htc.load(sym)                                   # HTC's own native 30m instrument (2016-2021)
        n = len(X.sess)
        idx = I.sess.index.get_indexer(X.sess.index)
        res["atr_max_abs_diff"] = max(res["atr_max_abs_diff"], float(np.nanmax(np.abs(I.atr_d[idx] - X.atr))))
        b = X.b30
        for mirrored in (False, True):
            sg = -1.0 if mirrored else 1.0
            h30 = (-b["low"] if mirrored else b["high"]).to_numpy()
            l30 = (-b["high"] if mirrored else b["low"]).to_numpy()
            s30 = b["s"].to_numpy()
            dh = (-X.d["low"] if mirrored else X.d["high"]).to_numpy()
            dl = (-X.d["high"] if mirrored else X.d["low"]).to_numpy()
            dc = (sg * X.d["close"]).to_numpy()
            dsh, dsl = hcr.htc.fractals(np.nan_to_num(dh, nan=-np.inf), np.nan_to_num(dl, nan=np.inf), 2)
            first30 = np.full(n + 1, len(s30))
            u, ix = np.unique(s30, return_index=True)
            first30[u] = ix
            for i in range(n - 1, -1, -1):
                first30[i] = min(first30[i], first30[i + 1])
            mine = hcr.daily_context(hcr.fbr.mirror(I) if mirrored else I)
            for s in range(1, n):
                dd = s - 1
                if dd < 19:
                    continue
                res["sessions"] += 1
                c = hcr.htc.context(dd, dh, dl, dsh, dsl, h30, s30, first30)
                k = idx[s]
                d1 = c is not None
                res["d1_mismatch"] += int(d1 != bool(mine["d1"][k]))
                ok = False
                if d1:
                    H, h30i, Hs, PL, _ = c
                    res["H_mismatch"] += int(abs(H - mine["H"][k]) > 1e-9 or idx[Hs] != mine["Hs"][k])
                    res["PL_mismatch"] += int(abs(PL - mine["PL"][k]) > 1e-9)
                    z = first30[dd + 1]
                    L_d = l30[h30i + 1:z].min() if z > h30i + 1 else np.inf
                    A = X.atr[dd]
                    ok = bool(np.all(dc[Hs:dd + 1] >= PL) and 1 <= s - Hs <= 20 and np.isfinite(L_d) and H - L_d >= 1.0 * A)
                res["context_mismatch"] += int(ok != bool(mine["ok"][k]))
    return res


def main():
    insts, n_ref = hcr.load_all()
    out = {"oracle": oracle(insts), "prefix": {"checked": 0, "mismatch": 0}, "stop_identity_violations": 0,
           "single_use_violations": 0, "causality_violations": 0}
    sess = insts["SPY"].sess
    res_dates, _ = hcr.reserved_sessions()
    for sym, I in insts.items():
        mins = hcr.minutes(sym, sorted(set(sess.index.year)))
        sigs = hcr.all_signals({sym: I})
        seen = set()
        for g in sigs:
            J = hcr.fbr.mirror(I) if g["_m"] else I
            b = J.b5
            Lc = b["l"][g["Pj"] + 1:g["j"] + 1].min()
            if abs(g["Lc"] - Lc) > 1e-9 or abs(g["stop"] - (Lc - 0.05 * g["atr_d"])) > 1e-9 or not (g["K"] < g["P"] and g["close"] > g["K"]):
                out["stop_identity_violations"] += 1
            key = (g["s"], g["direction"], g["Pj"])
            out["single_use_violations"] += int(key in seen)
            seen.add(key)
            lv = g["levels"]
            or_ok = g["trig_end"] >= J.t_open[g["s"]] + 30 * hcr.NS_MIN
            if (("ORH" in lv) != or_ok) or ("DH" in lv and not g["ctx_aligned"]):
                out["causality_violations"] += 1
            cut = pd.Timestamp(g["trig_end"], unit="ns", tz="UTC")
            Ic = hcr.fbr.make_inst(sym, sess, mins[mins.index < cut], res_dates, warmup=hcr.P["warmup_sessions"])
            Ic.eligible = I.eligible & (np.arange(len(sess)) == g["s"])
            again = [x for x in hcr.all_signals({sym: Ic}, only=[g["s"]]) if x["trig_end"] == g["trig_end"] and x["_m"] == g["_m"]]
            out["prefix"]["checked"] += 1
            ok = len(again) == 1 and all(same(again[0].get(f), g.get(f)) for f in FIELDS)
            out["prefix"]["mismatch"] += int(not ok)
    o = out["oracle"]
    out["pass"] = (o["d1_mismatch"] == 0 and o["H_mismatch"] == 0 and o["PL_mismatch"] == 0 and o["context_mismatch"] == 0
                   and o["atr_max_abs_diff"] < 1e-6 and out["prefix"]["mismatch"] == 0 and out["stop_identity_violations"] == 0
                   and out["single_use_violations"] == 0 and out["causality_violations"] == 0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "verification.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
