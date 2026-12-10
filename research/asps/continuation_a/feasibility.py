"""Outcome-blind feasibility for Strategy A (SPY, QQQ, IWM 2016-2021): attrition, qualified counts by symbol,
side and year, plan geometry, consistency with the committed playbook-review interactions, time-masked charts.
No arrival, fill, exit, excursion or P&L is computed."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import model as F
import strategy_a as A
from load import load, SYMBOLS

HERE = Path(__file__).resolve().parent
CACHE = "/tmp/claude-0/s/735424374163/scratchpad/pbr/cache"


def q(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"n": int(len(s)), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in (.1, .25, .5, .75, .9)}} if len(s) else {"n": 0}


def chart(D, e, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cx = D["X"]["cx"]
    d, j, k = e["d"], int(e["decision_q"]), int(e["k"])
    a = max(0, min(int(e["pivot_q"]), k) - 25)
    w = cx.iloc[a:j + 1]                                   # time-masked: nothing after the decision bar
    fig, ax = plt.subplots(figsize=(13, 6))
    for i, b in enumerate(w.itertuples()):
        col = "#2a7" if b.C >= b.O else "#c44"
        ax.plot([i, i], [b.L, b.H], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .3, min(b.O, b.C)), .6, max(abs(b.C - b.O), 1e-3), color=col))
    ax.axhspan(e["area_lo"], e["area_hi"], color="#46c", alpha=.2)
    ax.text(0, e["area_hi"], f" area s{e['area_strength']:.0f}", color="#46c", fontsize=8, va="bottom")
    ax.axvline(k - a, color="k", ls=":", lw=.7)
    ax.text(k - a, w.H.max(), " interaction", fontsize=8, va="top")
    ext, piv = e["extremeN"] * d, e["pivotN"] * d
    ax.plot(int(e["extreme_q"]) - a, ext, "^" if d > 0 else "v", color="#2a7", ms=9)
    ax.plot(int(e["pivot_q"]) - a, piv, "v" if d > 0 else "^", color="#c44", ms=9)
    ax.plot([int(e["pivot_q"]) - a, j - a + 1], [piv, piv], color="#c44", ls="--", lw=.8)
    ax.text(int(e["pivot_q"]) - a, piv, f" pivot {piv:.2f} (confirmed bar {int(e['pivot_q']) + 2 - a})", fontsize=7)
    ax.text(int(e["extreme_q"]) - a, ext, f" extreme {ext:.2f}", fontsize=7, va="top" if d > 0 else "bottom")
    ax.axvline(j - a, color="k", lw=1)
    x = j - a
    lv = [("stop", e["stopN"] * d, "#c44"), ("TP1 (50%)", e["tp1N"] * d, "#2a7"), ("cap", e["capN"] * d, "k")]
    if e.get("runnerN") is not None and np.isfinite(e["runnerN"]):
        lv.append(("runner", e["runnerN"] * d, "#070"))
    for lab, y, c in lv:
        ax.plot([x - 1, x + 2], [y, y], color=c, lw=2)
        ax.text(x + 2, y, f" {lab} {y:.2f}", fontsize=7, va="center")
    et = pd.Timestamp(int(e["t"]), tz="UTC").tz_convert("America/New_York")
    ax.set_title(f"{e['instrument']} {e['side']} continuation decision {et:%Y-%m-%d %H:%M} ET (15m, time-masked at the decision); "
                 f"context {e['ctx_router']}/1H {e['ctx_1h']}", fontsize=9)
    ys = [y for _, y, _ in lv] + [w.L.min(), w.H.max()]
    ax.set_ylim(min(ys) - .05 * (max(ys) - min(ys)), max(ys) + .05 * (max(ys) - min(ys)))
    ax.set_xlim(-1, len(w) + 10)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    C = F.Contract(**json.loads((HERE.parent / "execution_foundation" / "contract.json").read_text()))
    rows, data = [], {}
    for sym in SYMBOLS:
        D = load(dev, sym, CACHE)
        data[sym] = D
        rows += A.recognize(D["R"], D, sym, C)
    df = pd.DataFrame(rows)
    df.to_csv(out / "decisions.csv.gz", index=False)
    res = {"freeze_sha256": hashlib.sha256((HERE / "freeze.json").read_bytes()).hexdigest(),
           "source_sha256": hashlib.sha256((HERE / "strategy_a.py").read_bytes()).hexdigest()}
    # consistency with the committed evidence (identical interactions; T3 identical unless acceptance
    # after a rejection ended this module's search earlier, which is the only definitional difference)
    ev = pd.read_csv(HERE.parent / "playbook_review" / "output" / "interactions.csv", low_memory=False,
                     usecols=["interaction_id", "T3_fired", "T3_t", "label"])
    mine = df.set_index("id")
    ev = ev.set_index("interaction_id")
    same_ids = set(mine.index) == set(ev.index)
    j = ev.join(mine[["t", "accepted_q", "decision_q"]], how="inner")
    fired_mine = j.decision_q.notna()
    t3_equal = (~fired_mine | (j.T3_fired & (j.T3_t == j.t))).all()
    extra_ev = j[j.T3_fired & ~fired_mine]
    res["consistency_with_playbook_review"] = {"interaction_ids_identical": bool(same_ids), "n_interactions": int(len(mine)),
                                               "T3_identical_where_fired_here": bool(t3_equal),
                                               "evidence_T3_not_fired_here": int(len(extra_ev)),
                                               "of_which_label_rejected_then_accepted": int((extra_ev.label == "rejected").sum())}
    wt = df[df.with_trend]
    att = {"interactions": int(len(df)), "with-trend interactions": int(len(wt)),
           "with-trend T3 decisions": int(wt.decision_q.notna().sum())}
    for st, n in wt.stage.value_counts().items():
        att[f"stage: {st}"] = int(n)
    res["attrition"] = att
    qual = df[df.stage == "qualified"].copy()
    dup = qual.duplicated(["instrument", "d", "decision_q"])
    res["duplicate_signals_same_bar"] = int(dup.sum())
    qd = qual[~dup]
    res["qualified_distinct"] = int(len(qd))
    res["qualified_by_symbol"] = qd.instrument.value_counts().to_dict()
    res["qualified_by_side"] = qd.side.value_counts().to_dict()
    res["qualified_by_symbol_year"] = {f"{a}|{b}": int(v) for (a, b), v in qd.groupby(["instrument", "year"]).size().items()}
    res["qualified_by_symbol_side"] = {f"{a}|{b}": int(v) for (a, b), v in qd.groupby(["instrument", "side"]).size().items()}
    res["geometry"] = {"rho_atr": q(qd.rho / qd.atr), "rho_usd": q(qd.rho), "tp1_R": q(qd.tp1_R), "runner_R": q(qd.runner_R),
                       "runner_missing_share": float(qd.runnerN.isna().mean()), "cost_share_of_rho": q(.04 / qd.rho),
                       "cap_minus_close_R": q((qd.capN - qd.trigger_closeN) / qd.rho), "bars_interaction_to_decision": q(qd.bars_k_to_decision)}
    spec = json.loads((HERE / "freeze.json").read_text())["feasibility"]
    res["feasibility_pass"] = bool(len(qd) >= spec["min_qualified"] and all(res["qualified_by_symbol"].get(s, 0) >= spec["min_per_symbol"] for s in SYMBOLS))
    res["proceed"] = bool(res["feasibility_pass"] and same_ids and t3_equal)
    (out / "charts").mkdir()
    for sym in SYMBOLS:
        for y in (2017, 2020):
            pick = qd[(qd.instrument == sym) & (qd.year == y)].sort_values("t").head(1)
            for e in pick.to_dict("records"):
                chart(data[sym], e, out / "charts" / f"{sym}_{y}_first_qualified_{e['side']}.png")
    (out / "feasibility.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("consistency_with_playbook_review", "attrition", "qualified_distinct", "qualified_by_symbol",
                                          "qualified_by_side", "feasibility_pass", "proceed")}, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
