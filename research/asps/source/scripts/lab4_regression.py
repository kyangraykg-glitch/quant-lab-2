"""Lab 4 regression check (rules_lab4 section 6) on SPY, QQQ, IWM, DIA: the Lab 4 pipeline (Lab 3's
15m code and Lab 3b's 5m code, exit A, cost 1 cent per real share via the split factor) must
reproduce Lab 3's and Lab 3b's exit-A trade lists exactly, on their own window 2016-01-04 to
2020-12-04 (plan revision 2 keeps the regression on that window). Prints PASS or FAIL and counts only: no
R number is printed (these trades were published in Labs 3 and 3b). Writes
results/lab4_regression.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from lab2 import backtest as l2bt
from lab2.calendar import sessions
from lab2.config import ROOT
from lab3 import backtest as bt3
from lab3 import detector as d3
from lab3b import detector5m as d5
from lab3b.backtest import make_book5, run_setup5
from lab3b.bars5 import build_all5
from lab4 import config as c4
from lab4 import costs
from lab4.data import load_daily, load_minutes

TOL = 1e-9
COLS = {"15m": ["setup", "symbol", "direction", "signal_time", "entry_time", "entry", "stop", "target",
                "exit_time", "exit_reason"],
        "5m": ["setup", "symbol", "direction", "signal_time", "entry_time", "entry", "stop", "target",
               "exit_time", "exit_reason"]}


def net_r_lab4(t: pd.DataFrame, F: dict, c: float) -> np.ndarray:
    """Lab 4 net R: gross R minus (c / F at entry + c / F at exit) / 1R."""
    fe = np.concatenate([costs.factor_at(F[s], g["entry_time"]) for s, g in t.groupby("symbol", sort=False)])
    fx = np.concatenate([costs.factor_at(F[s], g["exit_time"]) for s, g in t.groupby("symbol", sort=False)])
    order = np.concatenate([g.index.to_numpy() for _, g in t.groupby("symbol", sort=False)])
    out = np.empty(len(t))
    out[order] = t.loc[order, "gross_r"].to_numpy() - (costs.cost_per_adj_share(c, fe) + costs.cost_per_adj_share(c, fx)) / t.loc[order, "risk_usd"].to_numpy()
    return out


def compare(new: pd.DataFrame, old: pd.DataFrame, cols: list) -> dict:
    key = ["setup", "symbol", "direction", "signal_time"]
    for df in (new, old):
        for k in ("signal_time", "entry_time", "exit_time"):
            df[k] = pd.to_datetime(df[k], utc=True)
    m = new.merge(old, on=key, how="outer", suffixes=("_new", "_old"), indicator=True)
    only_new, only_old = int((m._merge == "left_only").sum()), int((m._merge == "right_only").sum())
    b = m[m._merge == "both"]
    bad = {}
    for c in cols + ["net_r"]:
        if c in key:
            continue
        a, o = b[f"{c}_new"], b[f"{c}_old"]
        if a.dtype.kind in "fc":
            n_bad = int((~np.isclose(a.astype(float), o.astype(float), atol=TOL, rtol=0)).sum())
        else:
            n_bad = int((a.astype(str) != o.astype(str)).sum())
        if n_bad:
            bad[c] = n_bad
    return {"trades_new": len(new), "trades_old": len(old), "matched": len(b), "only_new": only_new,
            "only_old": only_old, "field_mismatches": bad,
            "pass": only_new == 0 and only_old == 0 and not bad}


def main() -> None:
    c4.check_rules_hash()
    cfg = c4.load_regression()          # Lab 2's original window 2016-01-04 to 2020-12-04 (plan revision 2)
    sess = sessions(cfg["periods.train_start"], cfg["periods.train_end"], cfg["session.calendar"], cfg["session.tz"])
    old_syms = cfg["lab4.lab4.symbols_old"]
    c = cfg["lab4.stage3.cost_per_side"]
    F = {s: costs.split_factors(load_daily(cfg, s, "raw"), load_daily(cfg, s, "split")) for s in old_syms}
    bars = {s: build_all5(load_minutes(cfg, s), sess, cfg) for s in old_syms}
    q = d5.Params5.from_cfg(cfg)
    t15, t5 = [], []
    for setup in ("B", "C"):
        p = d3.Params.from_cfg(cfg, setup)
        for s in old_syms:
            for d in ("long", "short"):
                bk = l2bt.make_book(bars[s], s, d, cfg["lab3.setups.time_stop_sessions"], cfg["atr.length"])
                t15 += bt3.run_setup(bk, p, "A", c)[0]
                bk5 = make_book5(bars[s], s, d, cfg["lab3b.trigger5m.time_stop_sessions"], cfg["atr.length"])
                t5 += run_setup5(bk5, p, q, "A", c)[0]
    out = {"symbols": old_syms, "split_factor_constant_1": {s: bool((F[s] == 1).all()) for s in old_syms}}
    for name, tr, path in (("15m", t15, "lab3_trades_train.csv"), ("5m", t5, "lab3b_trades_train.csv")):
        new = pd.DataFrame(tr).reset_index(drop=True)
        new["net_r_engine"] = new["net_r"]
        new["net_r"] = net_r_lab4(new, F, c)
        engine_same = bool(np.allclose(new["net_r"], new["net_r_engine"], atol=TOL, rtol=0))
        old = pd.read_csv(ROOT / "results" / path)
        old = old[old.exit_variant == "A"].reset_index(drop=True)
        if "entry" not in old:
            old["entry"] = old["entry_open"]
        r = compare(new[COLS[name] + ["net_r"]].copy(), old[COLS[name] + ["net_r"]].copy(), COLS[name])
        r["lab4_cost_equals_flat_1c"] = engine_same
        r["pass"] = r["pass"] and engine_same
        out[f"trigger_{name}_vs_{path}"] = r
        print(name, "PASS" if r["pass"] else "FAIL", {k: v for k, v in r.items() if k != "pass"}, flush=True)
    out["pass"] = all(v["pass"] for k, v in out.items() if k.startswith("trigger_")) and all(out["split_factor_constant_1"].values())
    (ROOT / "results" / "lab4_regression.json").write_text(json.dumps(out, indent=1, default=str))
    print("REGRESSION", "PASS" if out["pass"] else "FAIL")


if __name__ == "__main__":
    main()
