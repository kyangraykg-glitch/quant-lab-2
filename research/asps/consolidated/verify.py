"""Pre-evaluation identity checks (protocol.json defect_handling). Compares the consolidated harness with the frozen
implementations and committed ledgers on periods whose outcomes are already known. Prints booleans and previously
published counts only; nothing about corrected V3, HTC-B 2022-2024 or 2025-2026 is computed here.
  python ../consolidated/verify.py {v3dev|v3ref|b1dev|b1ref|htc} OUT.json      (run from research/asps/source)"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
REPO = ASPS.parent.parent
sys.path.insert(0, str(HERE))
import periods as PD  # noqa: E402
import runners as RN  # noqa: E402

TCOLS = ["instrument", "opp", "t", "e", "xi", "exit_t", "fill", "stop", "risk", "target", "R", "why"]


def frozen_v3():
    o = json.loads((REPO / "results/strategy_v3.json").read_text())["periods"]
    d = json.loads((REPO / "results/strategy_v3_design.json").read_text())
    return {("development", "V3_D"): (o["design_2016_2021"]["V3_D"]["key"], o["design_2016_2021"]["V3_D"]["portfolio"]["taken_at_2x"]),
            ("reference", "V3_D"): (o["reference_2022_2024"]["V3_D"]["key"], o["reference_2022_2024"]["V3_D"]["portfolio"]["taken_at_2x"]),
            ("development", "V3_E"): (d["cycle2"]["configs"]["V3_E"]["key"], None)}


def same(a, b):
    a = a.sort_values(["instrument", "t", "opp"]).reset_index(drop=True)
    b = b.sort_values(["instrument", "t", "opp"]).reset_index(drop=True)
    if len(a) != len(b):
        return False
    for c in TCOLS:
        x, y = a[c].to_numpy(), b[c].to_numpy()
        if x.dtype.kind in "fc":
            if not np.allclose(x, y, atol=1e-9, rtol=0, equal_nan=True):
                return False
        elif not (x == y).all():
            return False
    return True


def v3(period):
    from scripts import strategy_v2 as S
    from scripts import strategy_v3 as S3
    import v3x
    R, R3, P, *_ = PD.prepare(period, v3_mask=(period != "development"))
    out = {}
    for name in ("V3_D", "V3_E"):
        orig = RN.v3_trades(R, R3, P, name, None)
        hist = RN.v3_trades(R, R3, P, name, v3x.HIST)
        out[f"{period}_{name}_hist_equals_original_trade_for_trade"] = same(orig, hist)
        fz = frozen_v3().get((period, name))
        if fz:
            k = S3.key(R, orig)
            out[f"{period}_{name}_original_key_equals_frozen"] = k == fz[0]
            out[f"{period}_{name}_n"] = k["n"]
            if fz[1]:
                pt = v3x.portfolio(R, orig)
                m = S.metrics(R, pt, 2.0)
                out[f"{period}_{name}_portfolio_equals_frozen"] = (m["n"] == fz[1]["n"] and abs(m["total_R"] - fz[1]["total_R"]) < 0.006)
                out[f"{period}_{name}_portfolio_n"] = m["n"]
    return out


def b1(period):
    R, R3, P, FIVE, reserved, sess, n_res = PD.prepare(period)
    years = RN.YEARS[period]
    out = {}
    K = ["instrument", "opp"]
    refs = {"development": {"R3": "evidence/d5_eval/A0_{bk}_trades.csv.gz", "T": "evidence/t_dev/T_{bk}_trades.csv.gz"},
            "reference": {"R3": "evidence/r_run/R_ref_{bk}_trades.csv.gz", "T": "evidence/t_ref_attempt2/T_{bk}_trades.csv.gz"}}[period]
    for which in ("R3", "T"):
        books, chk = RN.b1_books(R, R3, P, FIVE, reserved, years, which)
        out.update({f"{period}_{which}_{k}": v for k, v in chk.items()})
        for bk, x in books.items():
            ref = pd.read_csv(ASPS / "b1v3" / refs[which].format(bk=bk), float_precision="round_trip")
            a, b = x.sort_values(K).reset_index(drop=True), ref.sort_values(K).reset_index(drop=True)
            ok = len(a) == len(b) and (a[K].values == b[K].values).all()
            ok = ok and all(np.allclose(a[c], b[c], atol=1e-9, rtol=0) for c in ("gross_R", "base_R", "net_R", "fill", "exit"))
            out[f"{period}_{which}_{bk}_equals_committed_ledger"] = bool(ok)
            out[f"{period}_{which}_{bk}_n"] = int(len(a))
    return out


def htc():
    sys.path.insert(0, str(ASPS / "htc"))
    out = {}
    H = ASPS / "htc/evidence/htc2"
    dev = {s: PD.htc_inst(s, "development")[0] for s in PD.SYMS}
    for mg in ("A", "B"):
        books, _ = RN.htc_books(dev, mg, RN.YEARS["development"])
        for bk, f in (("setup", f"dev_{mg}_trades"), ("portfolio", f"dev_{mg}_portfolio")):
            if bk == "setup" and mg == "B":
                f = "dev_B_trades"
            ref = pd.read_csv(H / f"{f}.csv.gz")
            x = books[bk]
            ok = len(x) == len(ref) and np.allclose(np.sort(x["R"].to_numpy()), np.sort(ref["R"].to_numpy()), atol=1e-9, rtol=0)
            out[f"development_HTC-{mg}_{bk}_equals_committed"] = bool(ok)
            out[f"development_HTC-{mg}_{bk}_n"] = int(len(x))
    ref_insts = {}
    for s in PD.SYMS:
        ref_insts[s], integ = PD.htc_inst(s, "reference")
    books, _ = RN.htc_books(ref_insts, "A", RN.YEARS["reference"])
    for bk, f in (("setup", "ref_A_trades"), ("portfolio", "ref_A_portfolio")):
        ref = pd.read_csv(H / f"{f}.csv.gz")
        x = books[bk]
        out[f"reference_HTC-A_{bk}_equals_committed"] = bool(len(x) == len(ref) and np.allclose(np.sort(x["R"].to_numpy()), np.sort(ref["R"].to_numpy()), atol=1e-9, rtol=0))
        out[f"reference_HTC-A_{bk}_n"] = int(len(x))
    return out


if __name__ == "__main__":
    what, dst = sys.argv[1], Path(sys.argv[2])
    res = {"v3dev": lambda: v3("development"), "v3ref": lambda: v3("reference"), "b1dev": lambda: b1("development"),
           "b1ref": lambda: b1("reference"), "htc": htc}[what]()
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))
