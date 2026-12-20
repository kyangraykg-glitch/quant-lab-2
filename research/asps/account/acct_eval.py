"""Single run of the account-growth simulation (ACCOUNT_SIM_SPEC.md). Run from research/asps/account."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import acct  # noqa: E402

OUT = HERE / "evidence"
OPT = ASPS / "dev/data/cache/options"
TZ = "America/New_York"


def load_trades():
    a = pd.concat([pd.read_csv(ASPS / f"consolidated/evidence/trades_HTC-A_frozen_portfolio_{p}.csv.gz") for p in ("P1", "P2", "P3")], ignore_index=True)
    a = pd.DataFrame({"candidate": "HTC-A", "instrument": a["instrument"], "entry_ns": a["entry_ns"].astype("int64"),
                      "exit_ns": a["exit_ns"].astype("int64"), "fill": a["fill"],
                      "ret": a["stress_R"] * a["risk"] / a["fill"], "prio": 0})
    out = {"HTC-A": a}
    pb = ASPS / "pmr/evidence2/trades_B.csv"
    if pb.exists():
        b = pd.read_csv(pb)
        out["B"] = pd.DataFrame({"candidate": "B", "instrument": b["instrument"], "entry_ns": b["entry_ns"].astype("int64"),
                                 "exit_ns": b["exit_ns"].astype("int64"), "fill": b["fill"], "ret": b["ret"], "prio": 1})
    for k in out:
        out[k] = out[k].reset_index(drop=True)
    for v in out.values():
        v["win"] = v["ret"] > 0
    if "B" in out:
        out["A+B"] = pd.concat([out["HTC-A"], out["B"]], ignore_index=True)
    return out


def attach_options(T):
    T = T.copy()
    T["opt_E"], T["opt_X"], T["opt_reason"] = np.nan, np.nan, "before_option_coverage"
    for i, t in T.iterrows():
        if pd.Timestamp(t.entry_ns, tz="UTC") < pd.Timestamp("2024-01-01", tz=TZ):
            continue
        p = OPT / f"{t.candidate}_{t.instrument}_{int(t.entry_ns)}.parquet"
        if not p.exists():
            T.at[i, "opt_reason"] = "no_option_data"
            continue
        bars = pd.read_parquet(p)
        bars.index = pd.DatetimeIndex(bars.index).asi8
        ex = pd.Timestamp(int(t.exit_ns), tz="UTC").tz_convert(TZ)
        send = pd.Timestamp(f"{ex.date()} 16:00", tz=TZ).value
        E, X, why = acct.option_exit(bars, int(t.entry_ns), int(t.exit_ns), send)
        T.at[i, "opt_reason"] = why
        if E is not None:
            T.at[i, "opt_E"], T.at[i, "opt_X"] = E, X
    return T


def trade_summary(T, version):
    if version == "O":
        g = T[np.isfinite(T["opt_E"])]
        r = g["opt_X"] / g["opt_E"] - 1
        return {"n": int(len(g)), "win_rate": round(float((r > 0).mean()), 4) if len(g) else None,
                "mean_premium_return": round(float(r.mean()), 4) if len(g) else None,
                "exit_reasons": g["opt_reason"].value_counts().to_dict(),
                "min_entry_premium_x100": round(float((g["opt_E"] * 100).min()), 2) if len(g) else None,
                "median_entry_premium_x100": round(float((g["opt_E"] * 100).median()), 2) if len(g) else None,
                "unavailable": T.loc[~np.isfinite(T["opt_E"]) & (T["opt_reason"] != "before_option_coverage"), "opt_reason"].value_counts().to_dict()}
    return {"n": int(len(T)), "win_rate": round(float(T["win"].mean()), 4), "mean_net_return": round(float(T["ret"].mean()), 5),
            "median_net_return": round(float(T["ret"].median()), 5),
            "trades_per_year": round(float(len(T) / ((T.entry_ns.max() - T.entry_ns.min()) / (365.25 * 86400e9))), 2)}


def git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)


def integrity():
    chk = {}
    for line in (HERE / "acct_freeze.sha256").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            h, p = line.split()
            chk[p] = hashlib.sha256((ASPS / p).read_bytes()).hexdigest() == h
    chk["committed_unmodified"] = git("status", "--porcelain", "--", ".").stdout.strip() == ""
    return chk


def main():
    OUT.mkdir(exist_ok=True)
    if (OUT / "results.json").exists():
        sys.exit("refused: account simulation already run")
    head, chk = git("rev-parse", "HEAD").stdout.strip(), integrity()
    if not all(chk.values()):
        sys.exit("integrity failed: " + json.dumps(chk))
    start = dt.datetime.now(dt.timezone.utc).isoformat()
    trades = load_trades()
    b_end = None
    if "B" in trades:
        b_end = pd.Timestamp(trades["B"]["entry_ns"].max(), tz="UTC").tz_convert(TZ)
    out = {"head": head, "integrity": chk, "schedule": {"capital": acct.CAPITAL, "weekly": acct.WEEKLY, "monthly": acct.MONTHLY},
           "required_return_per_trade_on_capital": {"2_trades_week": 0.30, "3_trades_week": 0.20,
                                                    "note": "weekly goal = 60% of capital; every trade must earn this"},
           "candidates": {}}
    for name, T in trades.items():
        T = attach_options(T)
        T.to_csv(OUT / f"trades_{name}.csv", index=False)
        last = "2025-12" if (name == "HTC-A" or (b_end is not None and b_end.year >= 2026)) else "2021-01"
        res = {"trade_level": {"U": trade_summary(T, "U"), "O": trade_summary(T, "O")}}
        for v in ("U", "H"):
            R = [acct.simulate(T, w, v) for w in acct.windows("2016-01", last)]
            res[v] = acct.summarize(R)
        if last == "2025-12":
            R = [acct.simulate(T, w, "O") for w in acct.windows("2024-01", "2025-12")]
            res["O"] = acct.summarize(R)
            res["O_note"] = "windows 2024-01..2025-12 only (option data coverage)"
        out["candidates"][name] = res
    (OUT / "results.json").write_text(json.dumps(out, indent=1, default=str))
    (OUT / "execution_record.jsonl").open("a").write(json.dumps({"start_utc": start, "head": head, "result": "completed"}) + "\n")
    print(json.dumps({k: {v: out["candidates"][k].get(v, {}).get("end_equity_min_q25_median_q75_max") for v in ("U", "H", "O")}
                      for k in out["candidates"]}, indent=1))


if __name__ == "__main__":
    main()
