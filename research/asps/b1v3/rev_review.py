"""B1 V3 breakout revisions: corrective review evidence (no new strategy outcomes are computed).

(a) Decision-level, outcome-blind: which A0 entry gates are EMA-based, how often each binds, and how many
    opportunities a price-only gate set would admit (also counted through the decision-time capped plan).
(b) Existing-evidence breakout-quality profile of the Phase 2 G0 (A0) setup ledger: TP1 reached vs not, 2016 vs other years.
(c) Existing stop-out classes (focused cycle, A0).
(d) Feasibility of the proposed post-TP1 structural stop: the 15m protected low at the TP1 execution minute of the
    Phase 2 trades that reached TP1, against the profit-protection floor. Uses the path only up to TP1.
Run from research/asps/source with the usual PYTHONPATH; writes evidence/revisions_review/."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
OUT = HERE / "evidence/revisions_review"


def tracker15(X, fn):
    from sss.structure import track
    cx = X["cx"]
    t = cx["t"].to_numpy()
    sw = []
    for side, key in ((1, 1), (-1, -1)):
        idx, conf, px = X["frac"][key]
        for i, c, p in zip(idx, conf, px):
            if c < len(t):
                sw.append(SimpleNamespace(id=int(i) * 2 + (side > 0), side=side, price=float(p), ext_idx=int(i),
                                          avail_ns=int(t[int(c)]), ext_ns=int(t[int(i)])))
    tfb = SimpleNamespace(name="15m", C=cx["C"].to_numpy(float), end=t)
    return track(tfb, sw)


def gate_funnel(R, R3, P, C):
    import b1v2 as B
    import model as F
    from strategy import pa
    rows = []
    for sym, (X, _, opps, mask) in P.items():
        cx = X["cx"]
        Cc, A, e5, e9, e20 = (cx[k].to_numpy() for k in ("C", "A", "e5", "e9", "e20"))
        warm, st15, fh = cx["warm"].to_numpy(), cx["st15"].to_numpy(), cx["fh_px"].to_numpy()
        st1h, al1h = cx["st1h"].to_numpy(), cx["al1h"].to_numpy()
        for o in opps:
            if o["d"] != 1 or o["fam"] != "A" or not mask[o["j0"]]:
                continue
            k = int(o["j0"])
            rec = {"instrument": sym, "opp": o["id"], "k": k, "year": pd.Timestamp(cx["session"].iat[k]).year,
                   "rejected_1h_ema": str(o["end"]).startswith("rejected: 1h"), "st1h_bearish": st1h[k] == "bearish",
                   "al1h": int(al1h[k]), "st4h": cx["st4h"].iat[k]}
            first = {"A0": None, "noEMA": None, "noEMA_struct": None}
            bind = []
            for j, T, I, note in o["rows"]:
                if note != "immediate":
                    continue
                q = j + 1
                if q >= len(cx) or not mask[q] or not mask[j]:
                    continue
                if F.terminal(o, q, True):
                    break
                if not Cc[q] > T:
                    continue
                c0, c1 = pa.candle(cx, k, 1), pa.candle(cx, q, 1)
                accept = not (c0["body"] < .3 or c0["close_loc"] <= .5 or c1["close_loc"] <= .5)
                ext_ok = (Cc[q] - T) <= R["entry"]["max_extension_atr"] * A[q]
                mom = (not warm[q]) and e5[q] > e9[q]
                disp = (Cc[q] - e20[q]) >= R3["changes"]["displacement"]["min_e20_atr"] * A[q]
                cons = st15[q] == "consolidation"
                price_ok = accept and ext_ok
                if first["A0"] is None and price_ok and mom and disp and not cons:
                    first["A0"] = (q, T, I)
                if price_ok and first["A0"] is None:
                    bind.append(("momentum" if not mom else "") + ("|displacement" if not disp else "") + ("|st15_consolidation" if cons else ""))
                if first["noEMA"] is None and price_ok:
                    first["noEMA"] = (q, T, I)
                if first["noEMA_struct"] is None and price_ok and Cc[q] > fh[q]:
                    first["noEMA_struct"] = (q, T, I)
            for key, v in first.items():
                rec[f"{key}_q"] = v[0] if v else None
                if v:
                    q, T, I = v
                    r = {"trigger_close": Cc[q], "atr": A[q], "I": I, "setup": "A", "P0": np.nan}
                    plan, why = B.plan_for(r, R, X["zones"][q], C)
                    rec[f"{key}_plan"] = why or "qualified"
            rec["ema_binding"] = bind[0] if bind else ""
            rows.append(rec)
    return pd.DataFrame(rows)


def quality(P, R):
    from strategy import pa
    g = pd.read_csv(HERE / "evidence/phase2/G0_setup_trades.csv.gz", float_precision="round_trip")
    f = []
    for r in g.itertuples():
        X = P[r.instrument][0]
        cx = X["cx"]
        k = int(str(r.opp).split(":")[1])
        q = int(r.jd)
        c0 = pa.candle(cx, k, 1)
        H, L, A = cx["H"].to_numpy(), cx["L"].to_numpy(), cx["A"].to_numpy()
        lvl = float(str(r.opp).split(":")[2])
        et = pd.Timestamp(r.t, tz="UTC").tz_convert("America/New_York")
        f.append({"tp1": str(r.why).startswith("target"), "net_R": r.net_R, "y2016": et.year == 2016, "year": et.year,
                  "break_body": c0["body"], "break_close_loc": c0["close_loc"], "break_range_atr": c0["range_atr"],
                  "entry_above_T_atr": r.entry_above_T_atr, "entry_above_level_atr": (r.fill - lvl) / r.atr,
                  "stop_atr": r.stop_atr, "compress16_atr": (H[k - 16:k].max() - L[k - 16:k].min()) / A[k],
                  "atr_pct": 100 * r.atr / r.fill, "trendline": "trendline" in str(r.opp) or False,
                  "st1h": cx["st1h"].iat[q], "al1h": int(cx["al1h"].iat[q]), "st4h": cx["st4h"].iat[q],
                  "st15": cx["st15"].iat[q], "tod_min": et.hour * 60 + et.minute, "mfe_R": r.mfe_R, "mae_R": r.mae_R,
                  "overnight": bool(r.overnight)})
    return pd.DataFrame(f)


def runner_stop_feasibility(P, R, C, FIVE):
    import phase2 as P2
    from cont import lows5
    LO5 = {s: lows5(FIVE[s]) for s in P}
    t = pd.read_csv(HERE / "evidence/phase2/T_setup_trades.csv.gz", float_precision="round_trip")
    t = t[t.tp1_why.astype(str).str.startswith("target")]
    ss = R["areas"]["significant_strength"]
    trk = {s: tracker15(P[s][0], R["internal"]["fractal_n"]) for s in P}
    rows = []
    for r in t.itertuples():
        X, m = P[r.instrument][0], P[r.instrument][1]
        t15 = X["cx"]["t"].to_numpy()
        k1 = int(r.tp1_xi)
        i = int(np.searchsorted(t15, m["t"][k1], "right")) - 1          # last 15m bar closed at or before the TP1 minute
        p = trk[r.instrument].protection(1, i)
        Z = X["zones"][int(r.jd)]
        tp2 = P2.tp2_for(Z, r.target, ss)
        tp3 = None
        if tp2 is not None:
            hi2 = Z[(Z[:, 0] == tp2)][:, 1].max()
            ok = (Z[:, 2] >= ss) & (Z[:, 0] > hi2)
            tp3 = float(Z[ok, 0].min()) if ok.any() else None
        n_t = 1 + (tp2 is not None) + (tp3 is not None)
        w1 = 1 / n_t
        cost = C.stress_round_trip_per_share / r.risk
        tp1R = (r.target - r.fill) / r.risk
        rec = {"instrument": r.instrument, "opp": r.opp, "n_targets": n_t, "has_prot": p is not None, "tp1R": tp1R}
        if p is not None and n_t > 1:
            ns = p["price"] - R["risk"]["stop_buffer_atr"] * r.atr
            worst = w1 * tp1R + (1 - w1) * (ns - C.market_exit_slippage_per_share - r.fill) / r.risk - cost
            rec.update(new_stop_R=(ns - r.fill) / r.risk, tighter=ns > r.stop, below_price=ns < r.target,
                       room_atr=(r.target - ns) / r.atr, worst_net_R=worst, protects=worst > 0,
                       floor_R=((0 - w1 * tp1R + cost) / (1 - w1)) + C.market_exit_slippage_per_share / r.risk)
        idx, conf, px = X["frac"][-1]
        kb = int(str(r.opp).split(":")[1])
        for tag, lo_bound in (("postbreak", kb), ("postentry", int(r.jd))):
            ok = (idx >= lo_bound) & (conf <= i)
            if ok.any() and n_t > 1:
                j = np.flatnonzero(ok)[np.argmax(idx[ok])]          # latest confirmed swing low in the window
                ns = px[j] - R["risk"]["stop_buffer_atr"] * r.atr
                worst = w1 * tp1R + (1 - w1) * (ns - C.market_exit_slippage_per_share - r.fill) / r.risk - cost
                rec.update({f"{tag}_exists": True, f"{tag}_stop_R": (ns - r.fill) / r.risk, f"{tag}_tighter": ns > r.stop,
                            f"{tag}_protects": worst > 0, f"{tag}_room_atr": (r.target - ns) / r.atr,
                            f"{tag}_feasible": bool(ns > r.stop and ns < r.target and worst > 0)})
            else:
                rec.update({f"{tag}_exists": False, f"{tag}_feasible": False})
        f5 = FIVE[r.instrument]
        lo5 = LO5[r.instrument]
        tk = X["cx"]["t"].iat[kb]
        ok5 = (f5["end5"][lo5] > tk - 15 * 60 * 10**9) & (lo5 + 2 < len(f5["end5"]))
        ok5 &= np.where(lo5 + 2 < len(f5["end5"]), f5["end5"][np.minimum(lo5 + 2, len(f5["end5"]) - 1)] <= m["t"][k1], False)
        if ok5.any() and n_t > 1:
            v = lo5[ok5].max()
            ns = f5["L5"][v] - R["risk"]["stop_buffer_atr"] * r.atr
            worst = w1 * tp1R + (1 - w1) * (ns - C.market_exit_slippage_per_share - r.fill) / r.risk - cost
            rec.update(m5_exists=True, m5_stop_R=(ns - r.fill) / r.risk, m5_tighter=ns > r.stop, m5_protects=worst > 0,
                       m5_room_atr=(r.target - ns) / r.atr, m5_feasible=bool(ns > r.stop and ns < r.target and worst > 0))
        else:
            rec.update(m5_exists=False, m5_feasible=False)
        rows.append(rec)
    d = pd.DataFrame(rows)
    d = d[d.n_targets > 1].copy()
    d["feasible"] = d.has_prot & d.get("tighter", False).fillna(False) & d.get("below_price", False).fillna(False) & d.get("protects", False).fillna(False)
    return d


def main():
    import b1v2 as B
    import model as F
    OUT.mkdir(parents=True, exist_ok=True)
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    L = []
    g = gate_funnel(R, R3, P, C)
    g.to_csv(OUT / "gate_funnel.csv.gz", index=False)
    L += ["== (a) A breakout opportunities (long, unmasked recognition bar): %d" % len(g),
          f"rejected at recognition by '1h structure AND EMA against': {int(g.rejected_1h_ema.sum())}",
          f"admitted opportunities with 1H structure bearish (al1h not against): {int((~g.rejected_1h_ema & g.st1h_bearish).sum())}"]
    for key in ("A0", "noEMA", "noEMA_struct"):
        q = g[f"{key}_q"].notna()
        L.append(f"{key}: opportunities with a decision {int(q.sum())}; plan outcome {g.loc[q, f'{key}_plan'].value_counts().to_dict()}")
    newly = g["noEMA_q"].notna() & g["A0_q"].isna()
    L.append(f"no-EMA admits {int(newly.sum())} new decision opportunities; binding EMA gate(s) at their first price-valid bar: "
             f"{g.loc[newly, 'ema_binding'].value_counts().to_dict()}")
    L.append(f"no-EMA decides at an earlier bar than A0 in {int((g['noEMA_q'] < g['A0_q']).sum())} of {int(g['A0_q'].notna().sum())} A0 opportunities")
    L.append(f"price-structure consolidation proxy (close > latest confirmed 15m swing high) removes "
             f"{int((g['noEMA_q'].notna() & g['noEMA_struct_q'].isna()).sum())} of the no-EMA decisions")
    qd = quality(P, R)
    qd.to_csv(OUT / "quality_A0.csv.gz", index=False)
    num = ["break_body", "break_close_loc", "break_range_atr", "entry_above_T_atr", "entry_above_level_atr", "stop_atr",
           "compress16_atr", "atr_pct", "tod_min", "mfe_R", "mae_R"]
    L += ["", "== (b) A0 setup trades (Phase 2 G0 ledger, existing outcomes): medians by TP1 reached",
          qd.groupby("tp1")[num].median().round(3).to_string(),
          "", "medians, 2016 vs other years", qd.groupby("y2016")[num + ["net_R"]].median().round(3).to_string(),
          "", f"TP1 rate by year: {qd.groupby('year').tp1.mean().round(2).to_dict()}",
          f"trades by year: {qd.groupby('year').size().to_dict()}",
          f"TP1 rate by 1H state: {qd.groupby('st1h').tp1.agg(['size','mean']).round(2).to_dict('index')}",
          f"TP1 rate by 1H EMA alignment: {qd.groupby('al1h').tp1.agg(['size','mean']).round(2).to_dict('index')}",
          f"TP1 rate by 4H state: {qd.groupby('st4h').tp1.agg(['size','mean']).round(2).to_dict('index')}",
          f"TP1 rate by 15m EMA state: {qd.groupby('st15').tp1.agg(['size','mean']).round(2).to_dict('index')}",
          f"TP1 rate by entry-extension tercile: {qd.groupby(pd.qcut(qd.entry_above_T_atr, 3)).tp1.mean().round(2).to_dict()}",
          f"TP1 rate by compression tercile: {qd.groupby(pd.qcut(qd.compress16_atr, 3)).tp1.mean().round(2).to_dict()}",
          f"TP1 rate by stop-distance tercile: {qd.groupby(pd.qcut(qd.stop_atr, 3)).tp1.mean().round(2).to_dict()}",
          f"TP1 rate by break-candle range tercile: {qd.groupby(pd.qcut(qd.break_range_atr, 3)).tp1.mean().round(2).to_dict()}",
          f"never moved 0.25R in favour: {int((qd.mfe_R < .25).sum())}; of those reaching TP1: 0 by definition; "
          f"stopped trades with MFE < 0.5R: {int(((~qd.tp1) & (qd.mfe_R < .5)).sum())} of {int((~qd.tp1).sum())}",
          f"2016 by 1H state: {qd[qd.y2016].groupby('st1h').tp1.agg(['size','mean']).round(2).to_dict('index')}",
          f"2016 by 4H state: {qd[qd.y2016].groupby('st4h').tp1.agg(['size','mean']).round(2).to_dict('index')}"]
    so = pd.read_csv(HERE / "evidence/focused/stopouts_A0.csv")
    L += ["", "== (c) A0 stop-outs (focused cycle classes)", so["class"].value_counts().to_string()]
    if "stop_atr" in so:
        L.append(so.groupby("class").stop_atr.median().round(2).to_string())
    rs = runner_stop_feasibility(P, R, C, FIVE)
    rs.to_csv(OUT / "runner_stop_feasibility.csv.gz", index=False)
    L += ["", "== (d) Post-TP1 structural stop feasibility (Phase 2 trades that reached TP1; path up to TP1 only)",
          f"trades with at least TP2: {len(rs)}; targets available (1/2/3): {rs.n_targets.value_counts().sort_index().to_dict()}",
          f"15m bullish protection exists at TP1: {int(rs.has_prot.sum())}",
          f"protected low - buffer above the original stop: {int(rs.get('tighter', pd.Series(dtype=bool)).fillna(False).sum())}",
          f"satisfies the profit floor (worst normal-execution net > 0): {int(rs.get('protects', pd.Series(dtype=bool)).fillna(False).sum())}",
          f"all conditions (feasible): {int(rs.feasible.sum())}",
          f"new stop vs fill (R), quartiles: {np.round(rs.new_stop_R.quantile([.25, .5, .75]).to_numpy(), 2).tolist()}",
          *[f"latest confirmed {"5m" if t == "m5" else "15m"} swing low since the {"breakout" if t == "m5" else t} bar: exists {int(rs[t+'_exists'].sum())}, tighter than the original "
            f"stop {int(rs[t+'_tighter'].fillna(False).sum())}, protects {int(rs[t+'_protects'].fillna(False).sum())}, feasible "
            f"{int(rs[t+'_feasible'].sum())}; stop vs fill (R) median {rs[t+'_stop_R'].median():.2f}; room below TP1 (ATR) median "
            f"{rs[t+'_room_atr'].median():.2f}" for t in ("postbreak", "postentry", "m5")],
          f"profit floor vs fill (R), median: {rs.floor_R.median():.2f}; room TP1 - new stop (ATR) median {rs.room_atr.median():.2f}"]
    text = "\n".join(L) + "\n"
    (OUT / "review.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
