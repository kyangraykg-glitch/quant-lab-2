"""Limited development-data ASSEMBLY CHECK for the revised breakout (rev. 3).

Purpose: confirm that the read-only adapter assembles valid rb.py contexts from the development data, before any
historical test is authorized. It produces NO opportunities, decisions, orders, fills, trades or P&L: it calls
adapter.build_ctx (which itself asserts the 1H structure mirror, the al1h-vs-canonical-EMA agreement and the
session index mapping) and then checks structural invariants (ctx_checks). It stops at the first failing context.
Preflight (before any market data is opened): instrument scope, exact 2016-2021 file set with verified checksums,
reserved-session list, fresh cache. Output: a JSON of counts, shares and booleans only.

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
import pandas as pd

HERE = Path(__file__).resolve().parent
SYMS = ("SPY", "QQQ", "IWM")
MIN = 60 * 10**9
APPROVED_FLAT_MINUTES = 5                       # inherited execution contract: flat 5 minutes before the close
DEV_LO = int(np.datetime64("2016-01-01T00:00:00", "ns").astype("int64"))
DEV_HI = int(np.datetime64("2022-01-01T00:00:00", "ns").astype("int64"))
DEV_YEARS = tuple(range(2016, 2022))


class NotAuthorized(SystemExit):
    pass


class PreflightError(SystemExit):
    pass


def guard(authorized_by):
    sp = json.loads((HERE / "spec.json").read_text())
    if not sp.get("assembly_check_authorized") or not authorized_by:
        raise NotAuthorized("The development-data assembly check is not authorized "
                            "(spec.json assembly_check_authorized and --authorized-by required).")


def _ordered(x):
    x = np.asarray(x)
    return bool(np.all(np.diff(x) > 0))


def _in(x, lo, hi):
    x = np.asarray(x)
    return bool(len(x) == 0 or (x.min() >= lo and x.max() < hi))


def ctx_checks(X, lo=DEV_LO, hi=DEV_HI):
    """Structural invariants of one assembled context (no decision logic). Booleans are assertions; integers and
    shares are descriptive counts (counts are not proof). `failures` lists every false assertion."""
    V = X["verify"]
    d = int(X["d"])
    n = len(X["C"])
    t15, s15, sid15 = X["t15"], X["start15"], X["sid15"]
    m = X["m"]
    c = {"n15": int(n)}
    c["lengths_ok"] = all(len(X[k]) == n for k in ("O", "H", "L", "C", "A", "mask", "last15", "sid15", "st1h", "st4h",
                                                   "al1h", "al15", "prot", "prot_id", "et_min", "close_ns", "tl_self",
                                                   "tl_proj", "start15", "sess15")) and len(X["zones"]) == n \
        and len(V["tl_snapshot_time"]) == n
    # ---- strict timestamp ordering
    c["t15_strictly_increasing"] = _ordered(t15)
    c["start15_before_t15"] = bool(np.all(s15 < t15))
    c["minutes_strictly_increasing"] = _ordered(m["t"])
    c["h1_strictly_increasing"] = _ordered(X["h1_end"]) and bool(np.all(X["h1_start"] < X["h1_end"]))
    c["timeframes_strictly_increasing"] = all(_ordered(e) for e in V["tf_end"].values()) and all(
        bool(np.all(V["tf_start"][tf] < V["tf_end"][tf])) for tf in V["tf_end"])
    # ---- OHLC and ATR
    ohlc = lambda H, L, O, C: bool(np.all((H >= np.maximum(O, C) - 1e-9) & (L <= np.minimum(O, C) + 1e-9)))
    c["ohlc_15m_consistent"] = ohlc(X["H"], X["L"], X["O"], X["C"])
    c["ohlc_minutes_consistent"] = ohlc(m["high"], m["low"], m["open"], m["close"])
    c["ohlc_mt_consistent"] = all(ohlc(b["H"], b["L"], b["O"], b["C"]) for b in X["MT"].values())
    A = X["A"]
    fa = np.isfinite(A)
    c["atr_positive_where_finite"] = bool(np.all(A[fa] > 0))
    c["atr_finite_share"] = float(fa.mean()) if n else 0.0
    c["atr_missing_unmasked_bars"] = int((~fa & X["mask"]).sum())
    # ---- sessions and mappings
    close_s = np.asarray(V["session_close"])
    ns_ = len(m["su"])
    c["minute_sessions"] = int(ns_)
    c["sid15_monotone"] = bool(np.all(np.diff(sid15) >= 0)) and bool(np.all((sid15 >= 0) & (sid15 < ns_)))
    c["sess15_maps_to_minute_session"] = bool(np.array_equal(
        pd.Index(m["su"]).get_indexer(pd.Index(X["sess15"])), sid15))   # same lookup as adapter.build_ctx
    c["close_ns_is_own_session_close"] = bool(np.array_equal(X["close_ns"], close_s[sid15]))
    c["bar_close_within_own_session"] = bool(np.all(t15 <= close_s[sid15]))
    msid = np.asarray(m["sid"])
    c["minute_sid_monotone"] = bool(np.all(np.diff(msid) >= 0)) and bool(np.all((msid >= 0) & (msid < ns_)))
    c["minutes_before_own_close"] = bool(np.all(m["t"] < close_s[msid]))
    prev_close = np.r_[np.iinfo(np.int64).min, close_s[:-1]]
    c["minutes_after_previous_session_close"] = bool(np.all(m["t"] >= prev_close[msid]))
    c["bars_after_previous_session_close"] = bool(np.all(s15 >= prev_close[sid15]))
    # ---- liquidation deadline per own session
    first = np.searchsorted(msid, np.arange(ns_), "left")
    last = np.searchsorted(msid, np.arange(ns_), "right") - 1
    has = last >= first
    flat = np.asarray(m["flat"])
    target = close_s - V["flat_minutes"] * MIN
    c["flat_offset_is_approved"] = bool(V["flat_minutes"] == APPROVED_FLAT_MINUTES)
    c["flat_len_matches_sessions"] = bool(len(flat) == ns_)
    ok = np.zeros(ns_, bool)
    if len(flat) == ns_:
        fi = np.clip(flat, 0, max(len(m["t"]) - 1, 0))
        inb = (flat >= first) & (flat <= last)
        ok = has & inb & (m["t"][fi] >= target) & (msid[fi] == np.arange(ns_)) & \
            ((flat == first) | (m["t"][np.maximum(fi - 1, 0)] < target))
    c["flat_index_within_own_session"] = bool(np.all(ok[has]))
    c["flat_failures"] = int((~ok & has).sum())
    dur = np.where(has, close_s - m["t"][np.clip(first, 0, max(len(m["t"]) - 1, 0))], 0)
    short = has & (dur < 389 * MIN)
    c["shortened_sessions"] = int(short.sum())
    c["shortened_sessions_flat_ok"] = bool(np.all(ok[short]))
    # ---- fractal confirmation delay
    fn = V["fractal_n"]
    for name, (e, cf, px), ref in (("sup", X["sup"], X["L"]), ("fav", X["fav"], X["H"])):
        e, cf = np.asarray(e, int), np.asarray(cf, int)
        c[f"fractal_{name}_delay_exact"] = bool(np.all(cf == e + fn))
        c[f"fractal_{name}_price_is_extreme"] = bool(np.allclose(np.asarray(px, float), ref[e])) if len(e) else True
        c[f"fractal_{name}_count"] = int(len(e))
    # ---- protected 1H level: origin, activation, id
    pid, prot = np.asarray(X["prot_id"], int), np.asarray(X["prot"], float)
    F = np.isfinite(prot)
    c["protected_ids_consistent"] = bool(np.array_equal(pid >= 0, F))
    mj = V["major"]
    okp = bool(np.all(pid[F] < len(mj["type"])))
    runs = 0
    if okp and F.any():
        q = pid[F]
        okp &= bool(np.all(mj["type"][q] == -d))
        okp &= bool(np.allclose(d * mj["price"][q], prot[F]))
        okp &= bool(np.all(mj["c"][q] <= t15[F]))
        start = F & np.r_[True, (pid[1:] != pid[:-1]) | ~F[:-1]]
        sj = np.flatnonzero(start)
        runs = len(sj)
        okp &= bool(np.all(np.isin(sj, V["bos_bars"])))
        okp &= bool(np.all(mj["e"][pid[sj]] < s15[sj]))
        rid = np.cumsum(start) - 1
        okp &= bool(np.allclose(prot[F], prot[sj][rid[F]]))
    c["protected_origin_activation_consistent"] = okp
    c["protected_runs"] = int(runs)
    c["protected_level_share"] = float(F.mean()) if n else 0.0
    # ---- prior-bar trendline causality
    tl = np.isfinite(X["tl_proj"])
    snap = np.asarray(V["tl_snapshot_time"])
    prev = np.r_[np.iinfo(np.int64).min, t15[:-1]] if n else t15
    c["trendline_prior_bar_causal"] = bool((n == 0 or not tl[0]) and np.all((snap[tl] >= 0) & (snap[tl] <= prev[tl])))
    c["trendline_known_bars"] = int(tl.sum())
    # ---- EMA canonical source, alignment, completed candles, unique crossovers
    for tf in ("1h", "4h"):
        e = X["ema"][tf]
        av = np.asarray(e["avail"], bool)
        se = np.asarray(e["src_end"])
        okc = bool(np.all((se[av] > 0) & (se[av] <= t15[av])))
        if av.any():
            ends = V["tf_end"].get(tf)
            okc &= ends is not None and bool(np.all(se[av] == ends[np.searchsorted(ends, t15[av], "right") - 1]))
        c[f"ema{tf}_completed_canonical_source"] = okc
        ne = np.asarray(e["new_event"], bool)
        chg = np.r_[True, se[1:] != se[:-1]] if n else ne
        c[f"ema{tf}_events_consistent"] = bool(np.all((np.asarray(e["cross"])[ne] != 0) & chg[ne]))
        cts = np.asarray(e["cross_ts"])[ne]
        c[f"ema{tf}_crossovers_unique"] = bool(len(np.unique(cts)) == len(cts))
        c[f"ema{tf}_available_share"] = float(av.mean()) if n else 0.0
        c[f"ema{tf}_cross_events"] = int(ne.sum())
    c["al1h_equals_canonical_1h_ema"] = bool(np.array_equal(np.asarray(X["al1h"], int),
                                                            np.asarray(X["ema"]["1h"]["loose"], int)))
    # ---- zones
    zok, zsig = True, 0
    for z in X["zones"]:
        if len(z):
            zok &= bool(np.all(np.isfinite(z)) and np.all(z[:, 0] <= z[:, 1]) and np.all(z[:, 2] >= 0)
                        and np.all(z[:, 2] == np.round(z[:, 2])) and np.all(z[:, 3] > 0)
                        and np.all(z[:, 3] == np.round(z[:, 3])))
            zsig += int((z[:, 2] >= 2).any())
    c["zones_well_formed"] = zok
    c["zones_significant_bars"] = int(zsig)
    # ---- masks
    inside = t15 <= close_s[sid15]
    mk = np.asarray(X["mask"], bool)
    c["mask_outside_session_false"] = bool(not np.any(mk & ~inside))
    lo_m = np.ones(ns_, bool)
    hi_m = np.zeros(ns_, bool)
    np.logical_and.at(lo_m, sid15[inside], mk[inside])
    np.logical_or.at(hi_m, sid15[inside], mk[inside])
    c["mask_constant_within_session"] = bool(np.array_equal(lo_m[np.unique(sid15[inside])], hi_m[np.unique(sid15[inside])]))
    okm = np.ones(len(X["sess_ok"]), bool)
    np.logical_and.at(okm, sid15, mk)
    c["sess_ok_matches_mask"] = bool(np.array_equal(okm, X["sess_ok"]))
    c["masked_share"] = float(1 - mk.mean()) if n else 0.0
    # ---- authorized date bounds on every timeframe
    srcs = {"15m": t15, "15m_start": s15, "minutes": m["t"], "1h_end": X["h1_end"], "1h_start": X["h1_start"],
            "session_close": close_s, "major_confirmation": mj["c"]}
    srcs.update({f"tf_{k}_end": v for k, v in V["tf_end"].items()})
    srcs.update({f"tf_{k}_start": v for k, v in V["tf_start"].items()})
    srcs.update({f"ema{tf}_src_end": np.asarray(X["ema"][tf]["src_end"])[np.asarray(X["ema"][tf]["avail"], bool)]
                 for tf in ("1h", "4h")})
    bad = sorted(k for k, v in srcs.items() if not _in(v, lo, hi))
    c["within_authorized_dates"] = not bad
    c["outside_authorized_dates"] = bad
    c["failures"] = sorted(k for k, v in c.items() if v is False)
    return c


def preflight(dev, cache, syms):
    """Before any market data is read: authorized instruments only, the exact development file set (2016-2021) with
    verified checksums, the reserved-session list present, and a fresh (empty or absent) cache so that no
    unverified pickle is loaded."""
    from run_apv1 import verify_data
    dev, cache = Path(dev), Path(cache)
    if tuple(syms) != ("SPY", "QQQ", "IWM"):
        raise PreflightError(f"unauthorized instrument scope {syms}")
    files = sorted(p.name for p in (dev / "data/cache/lab5").glob("*"))
    want = sorted(f"{s}_sip_split_1m_{y}.csv.gz" for s in syms for y in DEV_YEARS)
    if files != want:
        raise PreflightError(f"development data directory holds unexpected files: {sorted(set(files) ^ set(want))}")
    if cache.exists() and any(cache.iterdir()):
        raise PreflightError(f"cache {cache} is not empty: a fresh cache is required")
    if not (dev / "replay_reserved_sessions_2016_2021.csv").is_file():
        raise PreflightError("reserved-session list missing")
    n = verify_data(dev)                                              # checksums of exactly the authorized files
    return {"instruments": list(syms), "years": list(DEV_YEARS), "files_verified": n, "file_set_exact": True,
            "reserved_sessions_masked_by": "playbook_review.load (S.allowed_mask)", "cache_fresh": True,
            "loader_scope": "playbook_review.load requires exactly 2016-2021 per instrument"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dev")
    ap.add_argument("cache")
    ap.add_argument("out")
    ap.add_argument("--authorized-by", default=None)
    a = ap.parse_args(argv)
    guard(a.authorized_by)
    pre = preflight(a.dev, a.cache, SYMS)                             # before any market data is opened
    from adapter import build_ctx                                     # imports the frozen engine read-only
    from lab5 import config, data
    from load import load
    dev = Path(a.dev)
    res = {"spec_sha256": hashlib.sha256((HERE / "spec.json").read_bytes()).hexdigest(),
           "authorized_by": a.authorized_by, "preflight": pre, "date_bounds_utc": ["2016-01-01", "2022-01-01"],
           "contexts": {}}
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    sess = data.dev_sessions(c5)
    for s in SYMS:
        D = load(dev, s, a.cache)
        for d in (1, -1):
            try:
                X = build_ctx(D, sess, c5, d, s)                      # raises on any adapter assertion
            except AssertionError as ex:
                res["contexts"][f"{s}_{d:+d}"] = {"failures": ["adapter_assertion"], "error": str(ex)}
                break
            res["contexts"][f"{s}_{d:+d}"] = ctx_checks(X)
            if res["contexts"][f"{s}_{d:+d}"]["failures"]:
                break                                                 # stop at the first failing context
        print(s, "assembled", flush=True)
        if any(c["failures"] for c in res["contexts"].values()):
            res["stopped_early"] = True
            break
    res["all_checks_pass"] = bool(all(not c["failures"] for c in res["contexts"].values()))
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("RESULT:", "PASS" if res["all_checks_pass"] else "FAIL")
    return 0 if res["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
