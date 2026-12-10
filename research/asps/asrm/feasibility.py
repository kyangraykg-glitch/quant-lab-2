"""Outcome-blind ASRM recognition and feasibility audit on 2016-2021 SPY/QQQ development data.
Reads bars only up to each decision; no arrival, fill, exit, MFE/MAE or P&L is computed."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import asrm
import model as F
from reconcile import prepare

HERE = Path(__file__).resolve().parent
EF = HERE.parent / "execution_foundation"


def q(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"n": int(len(s)), "p10": float(s.quantile(.1)), "p25": float(s.quantile(.25)), "median": float(s.median()),
            "p75": float(s.quantile(.75)), "p90": float(s.quantile(.9)), "mean": float(s.mean())} if len(s) else {"n": 0}


def verify(R, P, e, refs_cache):
    """Causal and identity checks for one recovered decision. Returns a list of failures."""
    X, m, _, mask = P[e["instrument"]]
    cx = X["cx"]
    H, L, C, A = (cx[c].to_numpy(float) for c in ("H", "L", "C", "A"))
    k, i, h, j = (int(e[c]) for c in ("start_q", "local_i", "lh_i", "decision_q"))   # float after DataFrame round-trip
    e = {**e, "arm_q": int(e["arm_q"])}
    bad = []
    z = X["zones"][k - 1]
    hit = (np.abs(z[:, 0] - e["area_lo"]) < 1e-12) & (np.abs(z[:, 1] - e["area_hi"]) < 1e-12) & (z[:, 2] >= 2)
    if not hit.any():
        bad.append("area not in Z[k-1]")
    if not e["area_hi"] < C[k - 1]:
        bad.append("area not below close[k-1]")
    rp, _ = asrm.refs_at(X, refs_cache[e["instrument"]], k - 1, 1)
    if not ((rp >= e["area_lo"] - 1e-9) & (rp <= e["area_hi"] + 1e-9)).any():
        bad.append("no support reference inside area at k-1")
    if not (e["arm_q"] < k and C[e["arm_q"]] >= e["area_hi"] + asrm.ARM_ATR * A[e["arm_q"]] and e["arm_q"] >= k - asrm.ARM_BARS):
        bad.append("arming")
    if not (L[k] <= e["area_hi"]):
        bad.append("start bar does not enter area")
    if not (k <= i <= j - 2):
        bad.append("local low index")
    if L[i] != L[k:j + 1].min() or L[k:i].min(initial=np.inf) <= L[i]:
        bad.append("local low is not the interaction extreme")
    lo_idx = set(X["frac"][-1][0].tolist())
    hi_idx = np.sort(X["frac"][1][0])
    if i not in lo_idx:
        bad.append("local low not a fractal")
    prior = hi_idx[(hi_idx < i) & (hi_idx >= i - asrm.LH_BARS)]
    if not len(prior) or prior[-1] != h:
        bad.append("lower high is not the latest fractal high before the low")
    if h + 2 > j or i + 2 > j:
        bad.append("confirmation after decision")
    if not C[j] > H[h]:
        bad.append("no close above lower high")
    if (C[max(i + 2, h + 2):j] > H[h]).any():
        bad.append("earlier recovery close missed")
    if e.get("plan_stop") is not None and abs(e["plan_stop"] - (L[i] - 0.05 * A[j])) > 1e-9:
        bad.append("stop not local low - buffer")
    if (C[k:j + 1] < e["area_lo"] - asrm.BREAK_ATR * A[k:j + 1]).any():
        bad.append("area broken before decision")
    return bad


def chart(X, e, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cx = X["cx"]
    j, i, h, k = (int(e[c]) for c in ("decision_q", "local_i", "lh_i", "start_q"))
    e = {**e, "arm_q": int(e["arm_q"])}
    a = max(0, min(e["arm_q"], h) - 12)
    w = cx.iloc[a:j + 1]                         # nothing after the decision bar is drawn
    fig, ax = plt.subplots(figsize=(12, 5.5))
    for x, bar in enumerate(w.itertuples()):
        col = "#2a7" if bar.C >= bar.O else "#c44"
        ax.plot([x, x], [bar.L, bar.H], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((x - .3, min(bar.O, bar.C)), .6, max(abs(bar.C - bar.O), 1e-3), color=col))
    ax.axhspan(e["area_lo"], e["area_hi"], color="#46c", alpha=.15)
    ax.text(0, e["area_hi"], f" area [{e['area_lo']:.2f}, {e['area_hi']:.2f}] s{e['area_strength']:.0f} refs {e['area_refs'][:60]}",
            fontsize=7, va="bottom", color="#46c")
    ax.axvline(e["arm_q"] - a, color="#999", lw=.6, ls=":")
    ax.text(e["arm_q"] - a, w.H.max(), "arming close", fontsize=7, ha="center", va="bottom")
    ax.axvline(k - a, color="k", lw=.6, ls=":")
    ax.text(k - a, w.H.max(), "interaction", fontsize=7, ha="center", va="top")
    ax.plot(i - a, e["local_extreme"], "^", color="#2a7", ms=9)
    ax.annotate(f"local low {e['local_extreme']:.2f}\n(confirmed bar {i + 2 - a})", (i - a, e["local_extreme"]), fontsize=7,
                xytext=(0, -24), textcoords="offset points", ha="center")
    ax.plot(h - a, e["lower_high"], "v", color="#c44", ms=9)
    ax.plot([h - a, j - a + 1], [e["lower_high"]] * 2, color="#c44", lw=.8, ls="--")
    ax.annotate(f"lower high {e['lower_high']:.2f}\n(confirmed bar {h + 2 - a})", (h - a, e["lower_high"]), fontsize=7,
                xytext=(0, 10), textcoords="offset points", ha="center")
    ax.axvline(j - a, color="k", lw=.9)
    if e.get("plan_stop") is not None:
        x = j - a
        ax.plot([x - 1, x + 1], [e["plan_stop"]] * 2, color="#c44", lw=2)
        ax.plot([x - 1, x + 1], [e["plan_target"]] * 2, color="#2a7", lw=2)
        ax.plot([x - 1, x + 1], [e["plan_limit"]] * 2, color="k", lw=1)
        ax.text(x + 1, e["plan_stop"], f" stop {e['plan_stop']:.2f}", fontsize=7, va="center")
        ax.text(x + 1, e["plan_target"], f" target {e['plan_target']:.2f} ({e['plan_target_source']}, {e['plan_target_R']:.2f}R)", fontsize=7, va="center")
        ax.text(x + 1, e["plan_limit"], f" cap {e['plan_limit']:.2f}", fontsize=7, va="center")
    et = pd.Timestamp(e["t"], tz="UTC").tz_convert("America/New_York")
    ax.set_title(f"{e['instrument']} ASRM {e['context']} decision {et:%Y-%m-%d %H:%M} ET (15m; nothing after the decision is shown)", fontsize=9)
    ax.set_xlim(-1, len(w) + 10)
    lo = min(w.L.min(), e.get("plan_stop") or w.L.min())
    hi = max(w.H.max(), e.get("plan_target") or w.H.max())
    ax.set_ylim(lo - .1 * (hi - lo), hi + .1 * (hi - lo))
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    C = F.Contract(**json.loads((EF / "contract.json").read_text()))
    R, R3, P, reserved = prepare(dev)
    rows = asrm.run_recognition(R, P, C)
    refs = {s: asrm.references(R, P[s][0]) for s in P}
    df = pd.DataFrame(rows)
    df["year"] = pd.DatetimeIndex(df.session).year
    df.to_csv(out / "interactions.csv.gz", index=False)
    dec = df[df.end == "recovery"].copy()
    bull = dec[dec.d == 1]
    qual = bull[bull.qualified.astype(bool)].copy()
    qual.to_csv(out / "qualified.csv", index=False)
    fails = {}
    for e in bull.to_dict("records"):
        b = verify(R, P, e, refs)
        if b:
            fails[e["id"]] = b
    res = {"freeze_sha256": hashlib.sha256((HERE / "freeze.json").read_bytes()).hexdigest(),
           "asrm_source_sha256": hashlib.sha256((HERE / "asrm.py").read_bytes()).hexdigest()}
    res["interactions"] = {s: {"n": int((df.side == s).sum()), "by_instrument": df[df.side == s].instrument.value_counts().to_dict(),
                               "end": df[df.side == s].end.value_counts().to_dict(),
                               "start_in_eligible_session": int(df[df.side == s].eligible_start.sum())} for s in ("bullish", "bearish")}
    res["areas"] = {"distinct_frozen_areas_bullish": int(df[df.d == 1].groupby(["instrument", "area_lo", "area_hi"]).ngroups),
                    "area_strength_bullish": df[df.d == 1].area_strength.value_counts().sort_index().to_dict(),
                    "area_kinds_bullish": df[df.d == 1].area_refs.str.replace(r"@\d+", "", regex=True).str.split(";").explode()
                                          .value_counts().to_dict()}
    res["recovery_events"] = {s: int((dec.side == s).sum()) for s in ("bullish", "bearish")}
    res["bearish_mirror_contexts"] = dec[dec.d == -1].groupby(["context", dec[dec.d == -1].context_reason.fillna("eligible")]).size().astype(int).to_dict()
    res["bearish_mirror_contexts"] = {f"{a}|{b}": v for (a, b), v in res["bearish_mirror_contexts"].items()}
    att = {"bullish interactions": int((df.d == 1).sum()),
           "with a confirmed local low": int(df[(df.d == 1)].low_confirm_q.notna().sum()),
           "recovery (decision)": int(len(bull)),
           "context eligible": int(bull.context_reason.isna().sum()),
           "ready (context + readiness)": int((bull.context_reason.isna() & bull.readiness.isna()).sum()),
           "qualified (plan passed)": int(len(qual))}
    res["attrition"] = att
    res["no_lower_high_endings"] = int(df.get("_no_lh", pd.Series(dtype=bool)).fillna(False).astype(bool).sum())
    res["qualification_reasons"] = bull.qualification.value_counts().to_dict()
    res["context_of_decisions"] = bull.groupby(["context", bull.context_reason.fillna("eligible")]).size().astype(int)
    res["context_of_decisions"] = {f"{a}|{b}": v for (a, b), v in res["context_of_decisions"].items()}
    res["qualified"] = {"distinct": int(qual.id.nunique()), "by_instrument": qual.instrument.value_counts().to_dict(),
                        "by_context": qual.context.value_counts().to_dict(),
                        "by_year": {str(k): int(v) for k, v in qual.year.value_counts().sort_index().items()},
                        "by_instrument_year": {f"{a}|{b}": int(v) for (a, b), v in qual.groupby(["instrument", "year"]).size().items()},
                        "by_context_instrument": {f"{a}|{b}": int(v) for (a, b), v in qual.groupby(["context", "instrument"]).size().items()}}
    for name, d_ in (("all_bullish_decisions", bull), ("qualified", qual)):
        res[f"delay_{name}"] = {c: q(d_[c]) for c in ("bars_start_to_low", "bars_low_to_decision", "bars_start_to_decision",
                                                      "minutes_low_to_decision", "bars_lh_to_low")}
        res[f"geometry_{name}"] = {c: q(d_[c]) for c in ("displacement_atr", "close_beyond_lh_atr", "lh_height_atr",
                                                         "close_vs_area_atr", "extreme_vs_area_far_atr")}
    if len(qual):
        qual["close_to_stop_atr"] = (qual.trigger_close - qual.plan_stop) / qual.atr
        qual["rho_atr"] = qual.plan_risk / qual.atr
        qual["cost_share"] = C.stress_round_trip_per_share / qual.plan_risk
        res["risk_target_qualified"] = {"rho_atr": q(qual.rho_atr), "rho_usd": q(qual.plan_risk), "close_to_stop_atr": q(qual.close_to_stop_atr),
                                        "target_R": q(qual.plan_target_R), "target_dist_atr": q(qual.plan_target_dist / qual.atr),
                                        "cost_share_of_rho": q(qual.cost_share), "target_source": qual.plan_target_source.value_counts().to_dict(),
                                        "stop_below_area_lo_atr": q((qual.area_lo - qual.plan_stop) / qual.atr),
                                        "geometric_hit_rate_rho_over_rho_plus_D": float((1 / (1 + qual.plan_target_R)).mean())}
        res["diagnostics_qualified"] = {c: qual[c].value_counts().to_dict() for c in ("ema15", "ema15_at_start", "ema5m", "al15_start", "al15_decision")}
        res["diagnostics_qualified"]["al15_changes"] = q(qual.al15_changes)
        res["diagnostics_qualified"].update({c: q(qual[c]) for c in ("decision_body", "decision_close_loc", "decision_range_atr",
                                                                     "decision_adverse_wick", "low_bar_rejection_wick", "low_bar_close_loc")})
        res["diagnostics_qualified"] = {k: ({str(a): b for a, b in v.items()} if isinstance(v, dict) else v) for k, v in res["diagnostics_qualified"].items()}
    res["causal_verification"] = {"bullish_decisions_checked": int(len(bull)), "failures": fails, "pass": not fails}
    n, per = res["qualified"]["distinct"], res["qualified"]["by_instrument"]
    spec = json.loads((HERE / "freeze.json").read_text())["feasibility"]
    res["feasibility_pass"] = bool(n >= spec["min_distinct_qualified"] and all(per.get(s, 0) >= spec["min_per_etf"] for s in ("SPY", "QQQ")))
    res["proceed_to_profitability"] = bool(res["feasibility_pass"] and res["causal_verification"]["pass"])
    (out / "charts").mkdir()
    for sym in ("SPY", "QQQ"):
        for y in (2016, 2018, 2020):
            pick = qual[(qual.instrument == sym) & (qual.year == y)].sort_values("t").head(1)
            for e in pick.to_dict("records"):
                chart(P[sym][0], e, out / "charts" / f"{sym}_{y}_first_qualified.png")
    (out / "feasibility.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("attrition", "qualified", "feasibility_pass", "proceed_to_profitability")}, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
