"""MPO outcome-blind feasibility (SPY, QQQ, IWM 2016-2021): reproduction of the geometry screen from the committed
interactions.csv and from the implementation, attrition, qualified counts, planned geometry, time-masked charts.
No arrival, fill, exit or P&L is computed. The two excursion shares quoted in the directive are reproduced from the
committed evidence columns (already published; not trade results)."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import model as F
import mpo as M
from load import load, SYMBOLS

HERE = Path(__file__).resolve().parent
CACHE = "/tmp/claude-0/s/735424374163/scratchpad/pbr/cache"


def q(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"n": int(len(s)), **{f"p{int(p * 100)}": round(float(s.quantile(p)), 4) for p in (.1, .25, .5, .75, .9)}} if len(s) else {"n": 0}


def screen_from_csv():
    d = pd.read_csv(HERE.parent / "playbook_review" / "output" / "interactions.csv", low_memory=False)
    risk = (d.T0_dist_from_extreme_atr + 0.05) * d.atr
    ok = (d.T0_dist_above_near_edge_atr > 0) & (risk > 0.40) & (d.T0_dist_next_opposing_area_atr * d.atr >= risk)
    x, r = d[ok], risk[ok]
    rew = x.T0_dist_next_opposing_area_atr * x.atr
    out = {"n": int(len(x)), "by_symbol": x.symbol.value_counts().to_dict(), "by_side": x.side.value_counts().to_dict(),
           "median_structural_reward_R": float((rew / r).median()), "median_planned_risk_usd": float(r.median()),
           "median_risk_atr": float((r / x.atr).median()), "median_stressed_cost_share": float((0.04 / r).median()),
           "same_session_mfe_reaching_1R": float((x.T0_after_mfe_same_session_atr * x.atr >= r).mean()),
           "same_session_mfe_reaching_opposing_area": float((x.T0_after_mfe_same_session_atr >= x.T0_dist_next_opposing_area_atr).mean())}
    return out, set(x.interaction_id), d


def chart(D, e, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cx = D["X"]["cx"]
    d, k = e["d"], int(e["k"])
    a = max(0, k - 30)
    w = cx.iloc[a:k + 1]                                   # time-masked: nothing after the interaction bar
    fig, ax = plt.subplots(figsize=(13, 6))
    for i, b in enumerate(w.itertuples()):
        col = "#2a7" if b.C >= b.O else "#c44"
        ax.plot([i, i], [b.L, b.H], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .3, min(b.O, b.C)), .6, max(abs(b.C - b.O), 1e-3), color=col))
    ax.axhspan(e["area_lo"], e["area_hi"], color="#46c", alpha=.2)
    ax.text(0, e["area_hi"], f" area s{e['area_strength']:.0f}", color="#46c", fontsize=8, va="bottom")
    x = k - a
    ax.axvline(x, color="k", lw=1)
    lv = [("stop", e["stopN"] * d, "#c44"), ("T (A/C)", e["TN"] * d, "#2a7"), ("+1R (B 50%)", e["p1N"] * d, "#7a2"),
          (f"runner B ({e['runner_src']})", e["runnerN"] * d, "#070"), ("cap", e["capN"] * d, "k"), ("floor", e["floorN"] * d, "#888")]
    for lab, y, c in lv:
        ax.plot([x - 1, x + 2], [y, y], color=c, lw=2)
        ax.text(x + 2, y, f" {lab} {y:.2f}", fontsize=7, va="center")
    lo = min(w.L.min(), *(v for _, v, _ in lv)); hi = max(w.H.max(), *(v for _, v, _ in lv))
    ax.set_ylim(lo - .05 * (hi - lo), hi + .05 * (hi - lo))
    ax.set_xlim(-1, len(w) + 10)
    et = pd.Timestamp(int(e["t"]), tz="UTC").tz_convert("America/New_York")
    ax.set_title(f"{e['instrument']} {e['side']} MPO decision {et:%Y-%m-%d %H:%M} ET (15m, time-masked at the interaction close); "
                 f"close_loc {e['close_loc']:.2f}, approach {e['approach_speed_atr_per_bar']:.2f} ATR/bar", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)


def main(dev, out):
    out.mkdir(parents=True, exist_ok=False)
    spec = json.loads((HERE / "freeze.json").read_text())["feasibility"]
    C = F.Contract(**json.loads((HERE.parent / "execution_foundation" / "contract.json").read_text()))
    rows, data = [], {}
    for sym in SYMBOLS:
        D = load(dev, sym, CACHE)
        data[sym] = D
        rows += M.recognize(D["R"], D, sym, C)
    df = pd.DataFrame(rows)
    keep = [c for c in df.columns if c not in ("session",)]
    df[keep + ["session"]].to_csv(out / "decisions.csv.gz", index=False)
    scr, scr_ids, ev = screen_from_csv()
    mine_geo = set(df.loc[df.get("geometry_pass", False).fillna(False).astype(bool), "id"])
    res = {"freeze_sha256": hashlib.sha256((HERE / "freeze.json").read_bytes()).hexdigest(),
           "source_sha256": hashlib.sha256((HERE / "mpo.py").read_bytes()).hexdigest(),
           "screen_from_committed_csv": scr,
           "implementation_vs_csv": {"interaction_ids_identical": set(df.id) == set(ev.interaction_id),
                                     "geometry_pass_identical_to_screen": mine_geo == scr_ids,
                                     "implementation_geometry_pass": len(mine_geo)}}
    att = {"interactions": int(len(df))}
    for st, n in df.stage.value_counts().items():
        att[f"stage: {st}"] = int(n)
    res["attrition"] = att
    qd = df[df.stage == "qualified"].copy()
    res["qualified"] = int(len(qd))
    res["qualified_by_symbol"] = qd.instrument.value_counts().to_dict()
    res["qualified_by_side"] = qd.side.value_counts().to_dict()
    res["qualified_by_symbol_year"] = {f"{a}|{b}": int(v) for (a, b), v in qd.groupby(["instrument", "year"]).size().items()}
    res["qualified_by_symbol_side"] = {f"{a}|{b}": int(v) for (a, b), v in qd.groupby(["instrument", "side"]).size().items()}
    sb = qd.sort_values("t")
    same_bar_opposite = int(sb.duplicated(["instrument", "t"], keep=False).sum())
    res["duplicate_exposure_flags"] = {"same_symbol_same_bar_opposite_sides": same_bar_opposite,
                                       "same_symbol_same_side_within_15min": int(sum(
                                           (g.t.diff() < 15 * F.MIN).sum() for _, g in sb.groupby(["instrument", "side"])))}
    res["planned_geometry"] = {"risk0_usd": q(qd.risk0), "risk0_atr": q(qd.risk0 / qd.atr), "rho_usd": q(qd.rho),
                               "T_R": q(qd.T_R), "runner_R": q(qd.runner_R), "runner_is_area_share": float((qd.runner_src == "area").mean()),
                               "stressed_cost_share_of_rho": q(.04 / qd.rho),
                               "cap_minus_close_usd": q(qd.capN - qd.closeN), "cap_minus_close_R": q((qd.capN - qd.closeN) / qd.rho),
                               "cap_binding": {"0.25 rho": int(((qd.capN - qd.closeN - .25 * qd.rho).abs() < 1e-9).sum()),
                                               "0.25 (T - anchor)": int(((qd.capN - qd.closeN - .25 * (qd.TN - qd.anchorN)).abs() < 1e-9).sum()),
                                               "(T + stop)/2": int(((qd.capN - (qd.TN + qd.stopN) / 2).abs() < 1e-9).sum())},
                               "close_loc": q(qd.close_loc), "approach_speed_atr_per_bar": q(qd.approach_speed_atr_per_bar)}
    res["context_counts"] = {"router": qd.ctx_router.value_counts().to_dict(),
                             "1h_with_side": int(((qd.ctx_1h == "bullish") & (qd.d > 0) | (qd.ctx_1h == "bearish") & (qd.d < 0)).sum())}
    res["feasibility_pass"] = bool(len(qd) >= spec["min_qualified"] and all(res["qualified_by_symbol"].get(s, 0) >= spec["min_per_symbol"] for s in SYMBOLS))
    res["proceed"] = bool(res["feasibility_pass"] and res["implementation_vs_csv"]["interaction_ids_identical"]
                          and res["implementation_vs_csv"]["geometry_pass_identical_to_screen"])
    (out / "charts").mkdir()
    for sym in SYMBOLS:
        for y in (2017, 2020):
            for e in qd[(qd.instrument == sym) & (qd.year == y)].sort_values("t").head(1).to_dict("records"):
                chart(data[sym], e, out / "charts" / f"{sym}_{y}_first_qualified_{e['side']}.png")
    (out / "feasibility.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("screen_from_committed_csv", "implementation_vs_csv", "attrition", "qualified",
                                          "qualified_by_symbol", "qualified_by_side", "feasibility_pass", "proceed")}, indent=1, default=str))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
