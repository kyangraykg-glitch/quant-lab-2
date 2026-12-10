"""Outcome-blind H2 recognition and feasibility audit on 2016-2021 SPY/QQQ development data.
Reads bars only up to each decision; no arrival, fill, exit, MFE/MAE or P&L is computed."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import h2
import model as F
from reconcile import prepare

HERE = Path(__file__).resolve().parent
EF = HERE.parent / "execution_foundation"


def q(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"n": int(len(s)), "p10": float(s.quantile(.1)), "median": float(s.median()), "p90": float(s.quantile(.9))} if len(s) else {"n": 0}


def chart(X, r, e, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cx = X["cx"]
    t = cx.t.to_numpy()
    first = int(np.searchsorted(t, r["swings"][0][2], "left"))
    e = {**e, "reject_q": int(e["reject_q"]), "start_q": int(e["start_q"])}
    a, b = max(0, first - 4), e["reject_q"]          # nothing after the decision bar is drawn
    w = cx.iloc[a:b + 1]
    fig, ax = plt.subplots(figsize=(12, 5.5))
    for i, bar in enumerate(w.itertuples()):
        col = "#2a7" if bar.C >= bar.O else "#c44"
        ax.plot([i, i], [bar.L, bar.H], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .3, min(bar.O, bar.C)), .6, max(abs(bar.C - bar.O), 1e-3), color=col))
    for k, (ty, price, e_ns, c_ns) in enumerate(r["swings"]):
        xi, xc = np.searchsorted(t, e_ns, "left") - a, np.searchsorted(t, c_ns, "left") - a
        ax.plot(xi, price, "v" if ty == 1 else "^", color="#333", ms=8)
        ax.annotate(f"S{k + 1} {'H' if ty == 1 else 'L'} {price:.2f}\nconfirmed bar {xc}", (xi, price), fontsize=7,
                    xytext=(0, 10 if ty == 1 else -22), textcoords="offset points", ha="center")
    xs = r["q"] - a
    ax.axvline(xs, color="#46c", lw=.8, ls="--")
    ax.text(xs, r["hi"], " range established", color="#46c", fontsize=7, va="bottom")
    for y, lab in [(r["hi"], "upper boundary"), (r["lo"], "lower boundary"), (r["mid"], "midpoint")]:
        ax.plot([xs, len(w)], [y, y], color="#46c", lw=1, ls="-" if lab != "midpoint" else ":")
        ax.text(len(w) - .5, y, f" {lab} {y:.2f}", fontsize=7, va="center")
    for d, colr in ((1, "#2a7"), (-1, "#c44")):
        lo, hi = r["band"][d]
        ax.fill_between([xs, len(w)], lo, hi, color=colr, alpha=.12)
    ax.axvline(e["start_q"] - a, color="k", lw=.6, ls=":")
    ax.axvline(e["reject_q"] - a, color="k", lw=.9)
    ax.text(e["start_q"] - a, r["lo"], "interaction ", fontsize=7, ha="right", va="top")
    ax.text(e["reject_q"] - a, r["lo"], " rejection close = decision", fontsize=7, va="top")
    if e.get("plan_stop") is not None:
        k = e["reject_q"] - a
        ax.plot([k - 1, k + 1], [e["plan_stop"]] * 2, color="#c44", lw=2)
        ax.plot([k - 1, k + 1], [e["plan_target"]] * 2, color="#2a7", lw=2)
        ax.text(k + 1, e["plan_stop"], f" planned stop {e['plan_stop']:.2f}", fontsize=7, va="center")
        ax.text(k + 1, e["plan_target"], f" planned target {e['plan_target']:.2f} ({e['plan_target_source']})", fontsize=7, va="center")
    et = pd.Timestamp(e["reject_t"], tz="UTC").tz_convert("America/New_York")
    ax.set_title(f"{r['instrument']} H2 recognition, decision {et:%Y-%m-%d %H:%M} ET (15m bars; nothing after the decision is shown)", fontsize=9)
    ax.set_xlim(-1, len(w) + 8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    labels, ranges, inter = [], [], []
    for sym, (X, m, _, mask) in P.items():
        lab, rng, it = h2.recognize(R, X, m, mask, sym, C)
        labels += lab
        ranges += rng
        inter += it
    L = pd.DataFrame(labels)
    Rg = pd.DataFrame([{k: v for k, v in r.items() if k not in ("ep", "ready", "swings", "band", "significant")} |
                       {"lower_significant": r["significant"][1], "upper_significant": r["significant"][-1],
                        "lower_band_lo": r["band"][1][0], "lower_band_hi": r["band"][1][1],
                        "upper_band_lo": r["band"][-1][0], "upper_band_hi": r["band"][-1][1],
                        "swings": json.dumps(r["swings"])} for r in ranges])
    I = pd.DataFrame(inter)
    for sym, (X, m, _, _) in P.items():
        sel = Rg.instrument == sym
        su = pd.Index(m["su"])
        t = X["cx"].t.to_numpy()
        end_q = Rg.loc[sel, "end_q"].fillna(len(t) - 1).astype(int)
        Rg.loc[sel, "duration_bars"] = (end_q - Rg.loc[sel, "q"]).to_numpy()
        Rg.loc[sel, "duration_sessions"] = [su.get_loc(pd.Timestamp(X["cx"].session.iat[e])) - su.get_loc(pd.Timestamp(s)) + 1
                                            for e, s in zip(end_q, Rg.loc[sel, "session"])]
    Rg["year"] = pd.DatetimeIndex(Rg.session).year
    Rg["width_atr"] = Rg.width / Rg.atr
    Rg["width_pct"] = Rg.width / Rg.mid * 100
    I["year"] = pd.to_datetime(I.start_t, utc=True).dt.tz_convert("America/New_York").dt.year
    rej = I[I.end == "rejection"].copy()
    lower = I[I.d == 1]
    lrej = rej[rej.d == 1].copy()
    qual = lrej[lrej.qualified == True].copy()
    qual["rho_atr"] = qual.plan_risk / qual.atr
    qual["cost_R"] = C.stress_round_trip_per_share / qual.plan_risk
    pos = lambda s: (s - lrej.range_lo) / lrej.width
    lrej["probe_pos"] = (lrej.probe - lrej.range_lo) / lrej.width
    lrej["close_pos"] = (lrej.close - lrej.range_lo) / lrej.width
    qual["probe_pos"] = (qual.probe - qual.range_lo) / qual.width
    # Interior check against the latest confirmed 1H swing low and nearest significant zone at decision.
    interior = []
    for e in qual.itertuples():
        X = P[e.instrument][0]
        rq = int(e.reject_q)
        z = X["zones"][rq]
        sig = z[z[:, 2] >= R["areas"]["significant_strength"]]
        band = sig[(sig[:, 0] <= e.band_hi) & (sig[:, 1] >= e.band_lo)]
        interior.append({"lo1h_minus_boundary_atr": (X["cx"].lo1h.iat[rq] - e.range_lo) / e.atr,
                         "sig_zone_in_band_at_decision": bool(len(band)),
                         "band_zone_pos": float(((band[:, 0] + band[:, 1]) / 2 - e.range_lo).min() / e.width) if len(band) else np.nan})
    qual = pd.concat([qual.reset_index(drop=True), pd.DataFrame(interior)], axis=1)
    el = lower[lower.eligible]
    elrej = lrej[lrej.eligible]
    attr = {"lower interactions (eligible sessions)": int(len(el)),
            "rejection and recovery": int(len(elrej)),
            **{f"readiness: {k}": int(v) for k, v in elrej.readiness.fillna("ready").value_counts().items()},
            **{f"plan: {k}": int(v) for k, v in elrej.plan_reason.dropna().value_counts().items()},
            "qualified opportunities": int(len(qual))}
    res = {
        "structure_labels_at_swing_confirmations": L.groupby("instrument").label.value_counts().unstack(fill_value=0).to_dict("index"),
        "ranges_established": {"total": int(len(Rg)), "by_instrument_year": {f"{i}|{y}": int(v) for (i, y), v in Rg.groupby(["instrument", "year"]).size().items()},
                               "lower_boundary_significant": int(Rg.lower_significant.sum()), "upper_boundary_significant": int(Rg.upper_significant.sum()),
                               "end_reasons": Rg.end.value_counts().to_dict(),
                               "duration_sessions": q(Rg.duration_sessions), "duration_15m_bars": q(Rg.duration_bars),
                               "width_atr": q(Rg.width_atr), "width_pct": q(Rg.width_pct), "width_usd": q(Rg.width)},
        "interactions_eligible": {"lower": int(len(el)), "upper": int(len(I[(I.d == -1) & I.eligible])),
                                  "by_instrument_year_lower": {f"{i}|{y}": int(v) for (i, y), v in el.groupby(["instrument", "year"]).size().items()},
                                  "end_reasons_lower": el.end.value_counts().to_dict(), "end_reasons_upper": I[(I.d == -1) & I.eligible].end.value_counts().to_dict()},
        "rejections_eligible": {"lower": int(len(elrej)), "upper_recognition_only": int(len(rej[(rej.d == -1) & rej.eligible]))},
        "attrition_lower": attr,
        "qualified": {"total": int(len(qual)), "by_instrument": qual.groupby("instrument").size().to_dict(),
                      "by_instrument_year": {f"{i}|{y}": int(v) for (i, y), v in qual.groupby(["instrument", "year"]).size().items()},
                      "invalidation_distance_atr": q(qual.rho_atr), "invalidation_distance_usd": q(qual.plan_risk),
                      "target_room_R": q(qual.plan_target_R), "target_source": qual.plan_target_source.value_counts().to_dict(),
                      "cost_R": q(qual.cost_R), "cost_bp_of_price": q(C.stress_round_trip_per_share / qual.close * 1e4)},
        "boundary_verification": {"rejections_probe_position_in_range": q(lrej.probe_pos), "rejections_close_position": q(lrej.close_pos),
                                  "qualified_probe_position_in_range": q(qual.probe_pos),
                                  "qualified_probe_within_lower_quarter_plus_tolerance": float((qual.probe_pos <= h2.RESET_FRAC + 1e-9 + qual.atr * h2.BAND_ATR / qual.width).mean()) if len(qual) else None,
                                  "qualified_sig_zone_in_band_at_decision": float(qual.sig_zone_in_band_at_decision.mean()) if len(qual) else None,
                                  "qualified_band_zone_position": q(qual.band_zone_pos),
                                  "qualified_latest_1h_low_minus_boundary_atr": q(qual.lo1h_minus_boundary_atr),
                                  "h1_reference_zone_position_median": 0.50},
        "feasibility_vs_h1_threshold": {"qualified": int(len(qual)), "per_etf": qual.groupby("instrument").size().to_dict(),
                                        "meets_100_and_25": bool(len(qual) >= 100 and all(qual.groupby("instrument").size().get(s, 0) >= 25 for s in ("SPY", "QQQ")))},
    }
    res["source_sha256"] = hashlib.sha256((HERE / "h2.py").read_bytes()).hexdigest()
    res["freeze_sha256"] = hashlib.sha256((HERE / "freeze.json").read_bytes()).hexdigest()
    (out / "charts").mkdir()
    picks = []
    for sym in ("SPY", "QQQ"):
        for y in (2016, 2018, 2020):
            s = qual[(qual.instrument == sym) & (qual.year == y)].sort_values("reject_t")
            if len(s):
                picks.append(s.iloc[0])
    byid = {r["id"]: r for r in ranges}
    for k, e in enumerate(picks):
        chart(P[e.instrument][0], byid[e.range_id], e.to_dict(), out / "charts" / f"example_{k + 1}_{e.instrument}_{e.year}.png")
    res["chart_examples"] = [f"{e.instrument} {pd.Timestamp(e.reject_t, tz='UTC').tz_convert('America/New_York'):%Y-%m-%d %H:%M}" for e in picks]
    L.to_csv(out / "structure_labels.csv.gz", index=False)
    Rg.to_csv(out / "ranges.csv.gz", index=False)
    I.to_csv(out / "interactions.csv.gz", index=False)
    qual.to_csv(out / "qualified_opportunities.csv.gz", index=False)
    (out / "feasibility.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
