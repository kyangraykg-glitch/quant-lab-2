"""Outcome-blind diagnostics for the H2 recognition assessment. Reads H2 evidence and decision-time
structure only (swings, bars up to each decision). No fills, exits or P&L."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from reconcile import prepare

EV = Path(__file__).resolve().parent.parent / "evidence/feasibility"


def q(s):
    s = pd.Series(s, dtype=float).replace([np.inf, -np.inf], np.nan).dropna()
    return {"n": int(len(s)), "p10": round(float(s.quantile(.1)), 3), "median": round(float(s.median()), 3), "p90": round(float(s.quantile(.9)), 3)} if len(s) else {"n": 0}


def main(dev, out):
    R, R3, P, reserved = prepare(dev)
    res = {}
    # 1. swing cadence, confirmation lag and the shape behind 'transition' labels
    shapes, lag, spacing = [], [], []
    for sym, (X, m, _, mask) in P.items():
        cx = X["cx"]
        t = cx.t.to_numpy()
        A = cx.A.to_numpy()
        mj = X["raw"]["major"].sort_values("c", kind="stable")
        typ, px, ext, conf = (mj[k].to_numpy() for k in ("type", "price", "e", "c"))
        lag += list((np.searchsorted(t, conf, "left") - np.searchsorted(t, ext, "left")))
        alt = []
        for p in range(len(conf)):
            if alt and typ[alt[-1]] == typ[p]:
                if (px[p] > px[alt[-1]]) if typ[p] == 1 else (px[p] < px[alt[-1]]):
                    alt[-1] = p
                else:
                    continue
            else:
                alt.append(p)
            if len(alt) < 4:
                continue
            sw = alt[-4:]
            hi = [px[i] for i in sw if typ[i] == 1]
            lo = [px[i] for i in sw if typ[i] == -1]
            W = max(hi) - min(lo)
            qb = min(np.searchsorted(t, conf[p], "left"), len(t) - 1)
            a = A[qb]
            span = np.searchsorted(t, ext[sw[-1]], "left") - np.searchsorted(t, ext[sw[0]], "left")
            dH, dL = (hi[-1] - hi[0]) / W, (lo[-1] - lo[0]) / W
            tol = .25
            eqH, eqL = abs(dH) <= tol, abs(dL) <= tol
            shape = ("equal_both" if eqH and eqL else "trend_up" if dH > tol and dL > tol else "trend_down" if dH < -tol and dL < -tol
                     else "contracting" if dH < -tol and dL > tol else "expanding" if dH > tol and dL < -tol
                     else "one_side_equal_rising" if (eqH and dL > tol) or (eqL and dH > tol)
                     else "one_side_equal_falling")
            shapes.append({"instrument": sym, "shape": shape, "dH": dH, "dL": dL, "W_atr": W / a if np.isfinite(a) else np.nan,
                           "span_bars": span, "session": cx.session.iat[qb]})
        sess = pd.DatetimeIndex(cx.session[np.searchsorted(t, conf, "left").clip(0, len(t) - 1)])
        spacing.append(len(conf) / sess.nunique())
    S = pd.DataFrame(shapes)
    res["swing_confirmation_lag_15m_bars"] = q(lag)
    res["confirmed_1h_swings_per_session"] = [round(float(x), 3) for x in spacing]
    res["four_swing_span_15m_bars"] = q(S.span_bars)
    res["four_swing_span_sessions_approx"] = round(float(S.span_bars.median()) / 26, 2)
    res["shape_of_non_range_labels"] = S["shape"].value_counts().to_dict()
    tr = S[S["shape"] != "equal_both"]
    res["transition_near_misses"] = {"min(|dH|,|dL|) <= 0.25 and max <= 0.40": int(((tr[["dH", "dL"]].abs().min(axis=1) <= .25) & (tr[["dH", "dL"]].abs().max(axis=1) <= .40)).sum()),
                                     "share_of_non_equal": round(float(((tr[["dH", "dL"]].abs().min(axis=1) <= .25) & (tr[["dH", "dL"]].abs().max(axis=1) <= .40)).mean()), 3)}
    # 2. range life spent before establishment
    Rg = pd.read_csv(EV / "ranges.csv.gz")
    first_e = Rg.swings.map(lambda s: json.loads(s)[0][2])
    pre = []
    for r, fe in zip(Rg.itertuples(), first_e):
        t = P[r.instrument][0]["cx"].t.to_numpy()
        pre.append(r.q - np.searchsorted(t, fe, "left"))
    Rg["bars_before_establishment"] = pre
    Rg["share_of_life_before_establishment"] = Rg.bars_before_establishment / (Rg.bars_before_establishment + Rg.duration_bars)
    res["range_bars_before_establishment"] = q(Rg.bars_before_establishment)
    res["range_bars_after_establishment"] = q(Rg.duration_bars)
    res["share_of_observed_range_life_before_establishment"] = q(Rg.share_of_life_before_establishment)
    res["ranges_ending_within_26_bars_of_establishment"] = round(float((Rg.duration_bars <= 26).mean()), 3)
    res["lower_band_height_atr"] = q((Rg.lower_band_hi - Rg.lower_band_lo) / Rg.atr)
    res["lower_band_height_share_of_width"] = q((Rg.lower_band_hi - Rg.lower_band_lo) / Rg.width)
    # 3. stop decomposition and rejection timing for ready decisions (decision-time only)
    I = pd.read_csv(EV / "interactions.csv.gz")
    rd = I[(I.d == 1) & (I.end == "rejection") & I.readiness.isna()].copy()
    stop = np.minimum(rd.range_lo, rd.probe) - .05 * rd.atr
    rd["rho_atr"] = (rd.close + .02 - stop) / rd.atr
    rd["close_above_band_top_atr"] = (rd.close - rd.band_hi) / rd.atr
    rd["band_top_to_boundary_atr"] = (rd.band_hi - rd.range_lo) / rd.atr
    rd["undercut_atr"] = (rd.range_lo - np.minimum(rd.range_lo, rd.probe)) / rd.atr
    rd["probe_to_close_atr"] = (rd.close - rd.probe) / rd.atr
    rd["bars_to_rejection"] = rd.reject_q - rd.start_q
    rd["room_to_mid_atr"] = (rd.mid - rd.close - .02) / rd.atr
    rd["room_to_mid_R"] = rd.room_to_mid_atr / rd.rho_atr
    rd["cap_fail"] = rd.rho_atr > 2.5
    res["ready_decisions"] = int(len(rd))
    for c in ["rho_atr", "close_above_band_top_atr", "band_top_to_boundary_atr", "undercut_atr", "probe_to_close_atr", "bars_to_rejection", "room_to_mid_atr", "room_to_mid_R"]:
        res[f"ready_{c}"] = q(rd[c])
        res[f"cap_failures_{c}"] = q(rd.loc[rd.cap_fail, c])
    res["ready_bars_to_rejection_counts"] = rd.bars_to_rejection.value_counts().sort_index().to_dict()
    res["cap_fail_width_atr"] = q(rd.loc[rd.cap_fail, "width"] / rd.loc[rd.cap_fail, "atr"])
    res["cap_pass_width_atr"] = q(rd.loc[~rd.cap_fail, "width"] / rd.loc[~rd.cap_fail, "atr"])
    # 4. 15m local structure available at ready decisions (existing features)
    loc = []
    for r in rd.itertuples():
        cx = P[r.instrument][0]["cx"]
        k = int(r.reject_q)
        loc.append({"st15": cx.st15.iat[k], "dir15": int(cx.dir15.iat[k]), "al15": int(cx.al15.iat[k]),
                    "frac_low_age_bars": k - int(cx.fl_i.iat[k]), "frac_low_minus_probe_atr": (cx.fl_px.iat[k] - r.probe) / r.atr,
                    "st1h": cx.st1h.iat[k], "st4h": cx.st4h.iat[k]})
    L = pd.DataFrame(loc)
    res["ready_15m_state"] = L.st15.value_counts().to_dict()
    res["ready_15m_alignment"] = L.al15.value_counts().to_dict()
    res["ready_1h_4h_structure"] = {f"{a}|{b}": int(v) for (a, b), v in L.groupby(["st1h", "st4h"]).size().items()}
    res["ready_latest_15m_fractal_low_age_bars"] = q(L.frac_low_age_bars)
    res["ready_latest_15m_fractal_low_minus_probe_atr"] = q(L.frac_low_minus_probe_atr)
    res["internal_swing_frames"] = {k: (v["tf"].value_counts().to_dict() if "tf" in v else len(v)) for k, v in P["SPY"][0]["raw"].items()}
    out.mkdir(parents=True, exist_ok=True)
    (out / "diagnostics.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
