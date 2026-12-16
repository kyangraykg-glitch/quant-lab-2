"""Evaluate the independent blind chart review against the sealed key and the existing outcome ledgers (read-only;
no historical evaluation). Executed A0 x R3 trades (categories 1-7) are the primary evidence; EMA-excluded winners
(executed only in the earlier EMA-free arm, R1 management) are reported apart; natural-rejected examples were never
executed and are reported on their subsequent path only (MFE in planned R), never as trade results.
Usage (any directory): python review_eval.py <answers.csv> <out_dir>"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
EXEC = {"successful", "fast_failure", "ordinary_stop", "failure_2016", "bearish_1h", "delayed_entry", "early_entry"}
NORM = {"expected_quality": {"high": "high", "medium": "medium", "med": "medium", "low": "low"},
        "entry_timing": {"early expansion": "early", "early": "early", "mid": "mid", "mid-expansion": "mid", "mid expansion": "mid",
                         "extended": "extended"},
        "meaningful_structural_progression": {"yes": "yes", "no": "no", "unclear": "unclear"},
        "confidence": {"high": "high", "medium": "medium", "med": "medium", "low": "low"}}
SCORE = {"high": 2, "medium": 1, "low": 0}


def norm(s, col):
    v = str(s).strip().lower().replace("_", " ")
    return NORM.get(col, {}).get(v, v if v not in ("nan", "") else None)


def stats(d):
    if not len(d):
        return {"n": 0}
    return {"n": int(len(d)), "net_R": round(float(d.net_R.sum()), 2), "exp": round(float(d.net_R.mean()), 3),
            "win_pct": round(float((d.net_R > 0).mean()), 3)}


def main(answers, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    a = pd.read_csv(answers)
    a.columns = [c.strip().lower() for c in a.columns]
    for c in NORM:
        if c in a:
            a[c] = a[c].map(lambda s, c=c: norm(s, c))
    if "boundary_type" in a:
        a["boundary_type"] = a["boundary_type"].map(lambda s: norm(s, "boundary_type"))
    key = pd.read_csv(EV / "chart_review_key/KEY.csv")
    oc = pd.read_csv(EV / "chart_package/outcome_ledger.csv")
    info = pd.read_csv(EV / "chart_review_blind/decision_info.csv")
    m = key.merge(oc[["example", "executed", "net_R", "mfe_R", "why"]], on="example").merge(
        info[["blind_id", "st1h", "st4h", "trigger_close_above_edge_atr", "close_minus_e20_atr", "planned_risk_atr", "bars_after_breakout"]], on="blind_id")
    m = m.merge(a, on="blind_id", how="left", validate="1:1")
    assert len(m) == 45, len(m)
    missing = m.expected_quality.isna().sum()
    st = pd.read_csv(EV / "concentration/trades_setup.csv.gz")[["instrument", "opp", "cohort_internal", "cohort_fresh", "polarity", "runner15", "category"]]
    m = m.merge(st.rename(columns={"category": "outcome_category"}), on=["instrument", "opp"], how="left")
    m["evidence"] = np.where(m.category.isin(EXEC), "executed A0xR3", np.where(m.category == "ema_excluded_win", "executed, other arm (R1, EMA-free)",
                                                                            "not executed (path only)"))
    m.to_csv(out / "review_joined.csv", index=False)
    R, txt = {"answers_missing": int(missing)}, []
    say = lambda *x: (txt.append(" ".join(str(v) for v in x)), print(*x))
    say("rows:", len(m), "| unanswered:", int(missing), "| evidence groups:", m.evidence.value_counts().to_dict())
    ex = m[m.evidence == "executed A0xR3"]
    # 1. outcome by each label, executed trades only (primary)
    for c in ("expected_quality", "entry_timing", "meaningful_structural_progression", "boundary_type", "confidence"):
        if c not in m:
            continue
        R[c] = {grp: {str(k): stats(g) for k, g in d.groupby(c)} for grp, d in m[m.evidence != "not executed (path only)"].groupby("evidence")}
        say(f"\n{c} (executed):", json.dumps(R[c]))
    # non-executed: path only
    ne = m[m.evidence == "not executed (path only)"]
    R["not_executed_path"] = ne[["blind_id", "expected_quality", "entry_timing", "meaningful_structural_progression", "mfe_R"]].to_dict("records")
    say("\nnot executed (natural-rejected), subsequent path MFE in planned R:", R["not_executed_path"])
    # 2. classification errors on executed A0xR3 trades
    win, loss = ex[ex.net_R > 0], ex[ex.net_R <= 0]
    R["errors"] = {"losers_rated_low (correctly flagged)": f"{int((loss.expected_quality == 'low').sum())}/{len(loss)}",
                   "losers_rated_high (accepted losers)": f"{int((loss.expected_quality == 'high').sum())}/{len(loss)}",
                   "winners_rated_low (missed winners)": f"{int((win.expected_quality == 'low').sum())}/{len(win)}",
                   "winners_rated_high": f"{int((win.expected_quality == 'high').sum())}/{len(win)}",
                   "accepted_losers": loss[loss.expected_quality == "high"][["blind_id", "category", "net_R"]].to_dict("records"),
                   "missed_winners": win[win.expected_quality == "low"][["blind_id", "category", "net_R"]].to_dict("records")}
    say("\nerrors:", json.dumps(R["errors"], default=str))
    # 3. confidence vs accuracy (high/low ratings only)
    d = ex[ex.expected_quality.isin(["high", "low"])].copy()
    d["correct"] = ((d.expected_quality == "high") & (d.net_R > 0)) | ((d.expected_quality == "low") & (d.net_R <= 0))
    R["confidence_accuracy"] = {str(k): {"n": int(len(g)), "correct": int(g.correct.sum())} for k, g in d.groupby("confidence")}
    say("confidence vs accuracy (high/low calls on executed trades):", R["confidence_accuracy"])
    # 4. discrimination: rank successful vs failure categories; score vs net R
    sc = ex.expected_quality.map(SCORE)
    R["spearman_quality_netR_executed"] = round(float(pd.Series(sc).corr(ex.net_R, method="spearman")), 3) if sc.notna().sum() > 2 else None
    def pairwise(a_, b_):
        a_, b_ = a_.dropna().to_numpy(), b_.dropna().to_numpy()
        if not len(a_) or not len(b_):
            return None
        return round(float(np.mean([(x > y) + 0.5 * (x == y) for x in a_ for y in b_])), 3)
    sc_by = lambda cats: m[m.category.isin(cats)].expected_quality.map(SCORE)
    R["P(successful rated above failure)"] = {"vs fast_failure": pairwise(sc_by(["successful"]), sc_by(["fast_failure"])),
                                              "vs failure_2016": pairwise(sc_by(["successful"]), sc_by(["failure_2016"])),
                                              "vs ordinary_stop": pairwise(sc_by(["successful"]), sc_by(["ordinary_stop"]))}
    R["mean_score_by_category"] = m.assign(s=m.expected_quality.map(SCORE)).groupby("category").s.mean().round(2).to_dict()
    say("spearman(score, net R) executed:", R["spearman_quality_netR_executed"], "| pairwise:", R["P(successful rated above failure)"])
    say("mean quality score by category (0 low .. 2 high):", R["mean_score_by_category"])
    # 5. bearish-1H bias: ratings for st1h bearish vs others (all 45), and outcomes (executed)
    m["bear"] = m.st1h == "bearish"
    R["bearish_1h"] = {"ratings": pd.crosstab(m.bear, m.expected_quality).to_dict(), "executed_outcome_by_rating":
                       {f"bear={k[0]} rating={k[1]}": stats(g) for k, g in ex.assign(bear=ex.st1h == "bearish").groupby(["bear", "expected_quality"])}}
    say("bearish-1H rating crosstab:", R["bearish_1h"]["ratings"])
    # 6. agreement with mechanical measures
    if "entry_timing" in m:
        R["timing_vs_mechanics"] = m.groupby("entry_timing")[["trigger_close_above_edge_atr", "close_minus_e20_atr", "bars_after_breakout"]].median().round(2).to_dict("index")
        say("entry timing vs mechanical distances (median):", R["timing_vs_mechanics"])
    if "boundary_type" in m:
        R["boundary_vs_audit"] = {str(k): {"n": int(len(g)), "internal_audit": int(g.cohort_internal.eq(True).sum()),
                                           "fresh_audit": int(g.cohort_fresh.eq(True).sum())} for k, g in ex.groupby("boundary_type")}
        say("boundary type vs audit classes (executed):", R["boundary_vs_audit"])
    (out / "review_eval.json").write_text(json.dumps(R, indent=1, default=str))
    (out / "review_eval.txt").write_text("\n".join(txt) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
