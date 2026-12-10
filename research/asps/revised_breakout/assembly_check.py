"""Limited development-data ASSEMBLY CHECK for the revised breakout (prepared; NOT executed in this cycle).

Purpose: confirm that the read-only adapter assembles valid rb.py contexts from the development data, before any
historical test is authorized. It produces NO opportunities, decisions, orders, fills, trades or P&L: it calls
adapter.build_ctx (which itself asserts the 1H structure mirror, the al1h-vs-canonical-EMA agreement and the
session index mapping) and then checks structural invariants. Output: a JSON of counts and booleans only.

Scope: SPY, QQQ, IWM development sessions 2016-2021 (reserved sessions masked by playbook_review.load). It never
reads reserved validation instruments, 2022-2024 reference data, 2025-2026 holdout data or sealed chart-review
material, and it writes no market data.

Guard: refuses unless spec.json is re-frozen with "assembly_check_authorized": true AND --authorized-by is given.
Usage (only once authorized): assembly_check.py DEV_DIR CACHE_DIR OUT_JSON --authorized-by NAME"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SYMS = ("SPY", "QQQ", "IWM")
LAST_DEV = np.datetime64("2022-01-01T00:00:00", "ns").astype("int64")


class NotAuthorized(SystemExit):
    pass


def guard(authorized_by):
    sp = json.loads((HERE / "spec.json").read_text())
    if not sp.get("assembly_check_authorized") or not authorized_by:
        raise NotAuthorized("The development-data assembly check is not authorized "
                            "(spec.json assembly_check_authorized and --authorized-by required).")


def ctx_checks(X):
    """Structural invariants of one assembled context (no decision logic)."""
    n = len(X["C"])
    t15 = X["t15"]
    c = {"n15": int(n)}
    c["lengths_ok"] = all(len(X[k]) == n for k in ("O", "H", "L", "C", "A", "mask", "last15", "sid15", "st1h", "st4h",
                                                   "al1h", "al15", "prot", "prot_id", "et_min", "close_ns", "tl_self",
                                                   "tl_proj")) and len(X["zones"]) == n
    c["t15_strictly_increasing"] = bool(np.all(np.diff(t15) > 0))
    c["no_post_2021_bar"] = bool(t15.max() <= LAST_DEV)
    c["ohlc_consistent"] = bool(np.all((X["H"] >= np.maximum(X["O"], X["C"]) - 1e-9) &
                                       (X["L"] <= np.minimum(X["O"], X["C"]) + 1e-9)))
    c["atr_finite_share"] = float(np.isfinite(X["A"]).mean())
    c["masked_share"] = float(1 - X["mask"].mean())
    sid = X["sid15"]
    c["sid15_monotone"] = bool(np.all(np.diff(sid) >= 0))
    ok = np.ones(len(X["sess_ok"]), bool)
    np.logical_and.at(ok, sid, X["mask"])
    c["sess_ok_matches_mask"] = bool(np.array_equal(ok, X["sess_ok"]))
    m = X["m"]
    c["minute_sessions"] = int(len(m["su"]))
    c["flat_before_close_ok"] = bool(np.all(m["t"][np.minimum(m["flat"], len(m["t"]) - 1)] < X["close_ns"].max() + 1))
    c["bar_close_within_session"] = bool(np.all(t15 <= X["close_ns"]))
    for tf in ("1h", "4h"):
        e = X["ema"][tf]
        c[f"ema{tf}_causal"] = bool(np.all(e["src_end"][e["avail"]] <= t15[e["avail"]]))
        c[f"ema{tf}_available_share"] = float(e["avail"].mean())
        c[f"ema{tf}_cross_events"] = int(e["new_event"].sum())
    c["h1_causal_order"] = bool(np.all(X["h1_end"] > X["h1_start"]))
    c["protected_level_share"] = float(np.isfinite(X["prot"]).mean())
    c["protected_ids_consistent"] = bool(np.all((X["prot_id"] >= 0) == np.isfinite(X["prot"])))
    ext, conf, px = X["sup"]
    c["fractal_confirmation_after_extreme"] = bool(np.all(conf > ext))
    c["zones_significant_bars"] = int(sum(int((z[:, 2] >= 2).any()) for z in X["zones"] if len(z)))
    c["trendline_known_bars"] = int(np.isfinite(X["tl_proj"]).sum())
    return c


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dev")
    ap.add_argument("cache")
    ap.add_argument("out")
    ap.add_argument("--authorized-by", default=None)
    a = ap.parse_args(argv)
    guard(a.authorized_by)
    from adapter import build_ctx                                     # imports the frozen engine read-only
    from lab5 import config, data
    from load import load
    from run_apv1 import verify_data
    dev = Path(a.dev)
    res = {"spec_sha256": hashlib.sha256((HERE / "spec.json").read_bytes()).hexdigest(),
           "authorized_by": a.authorized_by, "data_files_verified": verify_data(dev), "contexts": {}}
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c5)
    for s in SYMS:
        D = load(dev, s, a.cache)
        for d in (1, -1):
            X = build_ctx(D, sess, c5, d, s)                          # raises on any adapter assertion
            res["contexts"][f"{s}_{d:+d}"] = ctx_checks(X)
        print(s, "assembled", flush=True)
    flags = [v for c in res["contexts"].values() for k, v in c.items() if isinstance(v, bool)]
    res["all_checks_pass"] = bool(all(flags))
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("RESULT:", "PASS" if res["all_checks_pass"] else "FAIL")
    return 0 if res["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
