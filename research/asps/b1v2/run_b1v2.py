"""Revised B1 V2 historical evaluation runner (frozen spec: spec.json / FROZEN_SPEC.md).

  python run_b1v2.py run OUTROOT          preflight, 6 isolated jobs (A|B|C x setup|portfolio), charts,
                                          determinism re-run, aggregation; resumable (sealed jobs are kept)
  python run_b1v2.py job CFG BOOK OUTDIR  one job (called by `run` in a credential-free subprocess)
  python run_b1v2.py charts OUTROOT       chart evidence from the sealed ledgers
Jobs write into OUTDIR.tmp and rename on completion; job.json records input and output sha256 and job.seal the
sha256 of job.json. ATTEMPTS.jsonl is hash-chained. Diagnostic definitions in this file are fixed before outcomes."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
SRC = ASPS / "source"
for p in (SRC, ASPS, ASPS / "execution_foundation", ASPS / "capped_entry", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np
import pandas as pd

DEV = ASPS / "dev"
CONFIGS = {"A": ("A",), "B": ("B",), "C": ("A", "B")}
BOOKS = {"setup": False, "portfolio": True}
JOBS = [(c, b) for c in CONFIGS for b in BOOKS]
DATA_MANIFEST = ASPS / "adaptive_playbook_v1/data_verification/REDOWNLOAD_GZ_SHA256SUMS"
RESERVED = DEV / "replay_reserved_sessions_2016_2021.csv"
RESERVED_SHA = "441175a1c531dee50a2e64e7d5936ab458d872e132ad4c57811075ca7f682d30"   # dev/SHA256SUMS line 16
PYPATH = ".:..:../execution_foundation:../capped_entry:../b1v2"
NEVER_MOVED_R = 0.25       # diagnostic: MFE below this = never moved in favour
SUPPORT_TOL_ATR = 0.25     # diagnostic: EMA20 / trendline / 1h-swing proximity of the correction extreme


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def content_sha(path):
    import gzip
    raw = Path(path).read_bytes()
    return hashlib.sha256(gzip.decompress(raw) if str(path).endswith(".gz") else raw).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ASPS, capture_output=True, text=True, check=True).stdout.strip()


# ===================================================================== guards
def preflight(require_clean=True):
    out = {}
    lines = (HERE / "spec.sha256").read_text().split("\n")
    rec = dict(reversed(l.split()) for l in lines if l.strip())
    out["spec"] = {k: sha(HERE / k) == v for k, v in rec.items()}
    want = {}
    for l in DATA_MANIFEST.read_text().splitlines():
        h, name = l.split()
        name = Path(name).name
        if name.startswith(("SPY_", "QQQ_")):           # other instruments are never opened
            want[name] = h
    files = sorted(p.name for p in (DEV / "data/cache/lab5").glob("*_sip_split_1m_*.csv.gz") if p.name.startswith(("SPY_", "QQQ_")))
    out["data_files"] = files == sorted(want) and len(files) == 12
    out["data_sha256"] = all(sha(DEV / "data/cache/lab5" / n) == h for n, h in want.items())
    out["reserved_sha256"] = sha(RESERVED) == RESERVED_SHA
    out["no_credentials_in_env"] = not any(k.upper().startswith(("ALPACA", "APCA")) for k in os.environ)
    out["head"] = git("rev-parse", "HEAD")
    tracked_dirty = git("status", "--porcelain", "--untracked-files=no")
    out["tracked_clean"] = tracked_dirty == ""
    if require_clean:
        out["untracked_clean"] = git("status", "--porcelain", "--", ".") == ""
    ok = all(v for k, v in out.items() if k not in ("head",) and not isinstance(v, dict)) and all(out["spec"].values())
    out["ok"] = bool(ok)
    return out


class Attempts:
    def __init__(self, root):
        self.path = root / "ATTEMPTS.jsonl"

    def last(self):
        if not self.path.exists() or not self.path.read_text().strip():
            return "0" * 64
        return hashlib.sha256(self.path.read_text().strip().split("\n")[-1].encode()).hexdigest()

    def log(self, **ev):
        line = json.dumps({"prev": self.last(), "utc": pd.Timestamp.now(tz="UTC").isoformat(), **ev}, sort_keys=True, default=str)
        with self.path.open("a") as fh:
            fh.write(line + "\n")
            fh.flush()
            os.fsync(fh.fileno())


def verify_chain(path):
    prev = "0" * 64
    for line in Path(path).read_text().strip().split("\n"):
        if json.loads(line)["prev"] != prev:
            return False
        prev = hashlib.sha256(line.encode()).hexdigest()
    return True


def sealed(d):
    d = Path(d)
    if not (d / "job.json").exists() or not (d / "job.seal").exists():
        return False
    if (d / "job.seal").read_text().strip() != sha(d / "job.json"):
        return False
    meta = json.loads((d / "job.json").read_text())
    return all(sha(d / f) == h for f, h in meta["outputs"].items())


# ===================================================================== per-trade diagnostics
def trade_diagnostics(tr, P, C):
    from run_capped import gaps
    if not len(tr):
        return tr
    mfe, mae, ovn = [], [], []
    for r in tr.itertuples():
        _, m, _, _ = P[r.instrument]
        hi = m["high"][r.e:r.xi + 1].max()
        lo = m["low"][r.e:r.xi + 1].min()
        mfe.append((min(hi, r.target) - r.fill) / r.risk if r.why.startswith("target") else (hi - r.fill) / r.risk)
        mae.append((r.fill - lo) / r.risk)
        ovn.append(bool(m["sid"][r.xi] != m["sid"][r.e]))
    anchor = tr.trigger_close + C.entry_limit_tolerance_per_share
    return tr.assign(
        gross_R=tr.R, base_R=tr.R - C.base_round_trip_per_share / tr.risk, net_R=tr.R - C.stress_round_trip_per_share / tr.risk,
        mfe_R=mfe, mae_R=mae, overnight=ovn, gap_R=gaps(tr, P),
        sacrifice_usd=tr.fill - tr.trigger_close, sacrifice_vs_anchor_R=(tr.fill - anchor) / tr.risk,
        realized_rr=(tr.target - tr.fill) / (tr.fill - tr.stop),
        year=pd.DatetimeIndex(tr.session).year)


def b_features(rows, P, FIVE, R):
    """Setup B decision features (diagnostics only), for intents/orders/trades rows of setup B."""
    import b1v2 as B
    tol_area = R["families"]["B"]["area_touch_atr"]
    out = []
    cache = {}
    for r in rows.itertuples():
        X, _, _, mask = P[r.instrument]
        if r.instrument not in cache:
            cache[r.instrument] = B.arrays15(X, mask)
        a, f = cache[r.instrument], FIVE[r.instrument]
        q, b, v, i0 = int(r.j), int(r.b), int(r.v), int(r.i0)
        A = a["A"][q]
        p_bar, _ = B.p_bar_of(f, a, i0, r.P0)
        rho = r.trigger_close + .02 - (r.I - R["risk"]["stop_buffer_atr"] * A)
        weak = (a["al15"] != 1) | ((a["st15"] == "weakening") & (a["dir15"] == 1))
        Z = X["zones"][q]
        hit = ((r.I >= Z[:, 0] - tol_area * A) & (r.I <= Z[:, 1] + tol_area * A)
               & ((r.P0 - (Z[:, 0] + Z[:, 1]) / 2) >= .5 * A)) if len(Z) else np.array([], bool)
        tl = a["tl_rise"][q]
        o5, h5, l5, c5 = f["O5"][b], f["H5"][b], f["L5"][b], f["C5"][b]
        rng = h5 - l5
        e5, e9, e20 = f["e5"][b], f["e9"][b], f["e20"][b]
        out.append({
            "impulse_atr": (r.P0 - r.O_low) / A, "impulse_15m_bars": i0 - (i0 - B.LOOKBACK + int(np.argmin(a["L"][i0 - B.LOOKBACK:i0 + 1]))),
            "depth_atr": (r.P0 - r.I) / A, "retrace_frac": (r.P0 - r.I) / (r.P0 - r.O_low),
            "correction_5m_bars": b - p_bar, "correction_15m_bars": q - i0,
            "correction_weakening": bool(weak[i0 + 1:q + 1].any()),
            "st15_at_decision": a["st15"][q], "al15_at_decision": int(a["al15"][q]),
            "ref_height_atr": (r.T - r.I) / A, "ref_age_5m_bars": b - v, "ref_candidates": int(r.n_candidates),
            "ext_to_trigger_5m_bars": b - int(r.ext_b),
            "entry_from_extreme_atr": (r.trigger_close - r.I) / A,
            "entry_position_in_correction": (r.trigger_close - r.I) / (r.P0 - r.I),
            "room_to_P0_R": (r.P0 - (r.trigger_close + .02)) / rho, "rho_atr": rho / A,
            "support_area": bool(hit.any()), "support_area_strength": float(Z[hit, 2].max()) if hit.any() else 0.,
            "support_ema20_15m": bool(abs(r.I - a["e20_15"][q]) <= SUPPORT_TOL_ATR * A),
            "support_trendline_1h": bool(np.isfinite(tl) and abs(r.I - tl) <= SUPPORT_TOL_ATR * A),
            "lo1h_gap_atr": (r.I - a["lo1h"][q]) / A if np.isfinite(a["lo1h"][q]) else np.nan,
            "ema5m_stacked": bool(e5 > e9 > e20) if not f["warm5"][b] else None,
            "close_above_ema20_5m": bool(c5 > e20) if not f["warm5"][b] else None,
            "ema15m_aligned": bool(a["al15"][q] == 1), "close15_above_ema20": bool(a["C"][q] > a["e20_15"][q]),
            "trigger_body_frac": abs(c5 - o5) / rng if rng > 0 else 0., "trigger_close_loc": (c5 - l5) / rng if rng > 0 else 1.,
            "trigger_bullish": bool(c5 > o5)})
    return pd.DataFrame(out, index=rows.index)


def minor_breaks(a, f, opps):
    """Diagnostic: fresh crossings of the latest (any-size) candidate pivot while no meaningful reference exists
    (decisions the 0.5 ATR rule suppressed as minor 5m noise). Counted per opportunity, inside its lifecycle."""
    import b1v2 as B
    res = {}
    for o in opps:
        p_bar = o["p_bar"]
        stop_t = a["t15"][o["end_j"]] if o["end_j"] is not None else np.iinfo(np.int64).max
        hi_t, b0 = a["t15"][o["last_j"]], int(np.searchsorted(f["end5"], a["t15"][o["c0"]], "left"))
        cl, ext_b, n = np.inf, None, 0
        for b in range(p_bar + 1, len(f["end5"])):
            if f["end5"][b] > hi_t or f["end5"][b] >= stop_t:
                break
            if f["L5"][b] <= cl:
                cl, ext_b = f["L5"][b], b
            lo1h = a["lo1h"][f["q5"][b]]
            if f["L5"][b] <= o["O_low"] or (np.isfinite(lo1h) and f["L5"][b] <= lo1h):
                break
            if b < b0:
                continue
            v, _ = B._reference(f, a, o, b, ext_b, cl, int(f["q5"][b]))
            if v is not None:
                continue
            hi5 = f["hi5"]
            k = int(np.searchsorted(hi5, ext_b, "left"))
            cands = [int(x) for x in hi5[max(0, k - 50):k] if x > p_bar and x + 2 <= b and f["H5"][x] < o["P0"]]
            if cands and f["C5"][b] > f["H5"][cands[-1]] >= f["C5"][b - 1]:
                n += 1
        res[f"B+1:{o['i0']}"] = n
    return res


# ===================================================================== one job
def job(cfg, book, outdir):
    import b1v2 as B
    import model as F
    from run import summarize
    from run_capped import checks
    t0 = time.time()
    outdir = Path(outdir)
    tmp = outdir.with_name(outdir.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    pf = preflight(require_clean=False)
    if not pf["ok"]:
        raise SystemExit(f"preflight failed: {json.dumps(pf)}")
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    R, R3, P, FIVE, reserved = B.prepare(DEV)
    intents, pre = [], []
    opp_rows, cross_rows, minor = [], [], {}
    if "A" in CONFIGS[cfg]:
        ia, pre = B.intents_a(R, R3, P)
        intents += ia
    if "B" in CONFIGS[cfg]:
        for sym, (X, _, _, mask) in P.items():
            a = B.arrays15(X, mask)
            opps = B.recognize_b(a)
            ib, cr, led = B.decide_b(a, FIVE[sym], opps, sym)
            intents += ib
            cross_rows += cr
            opp_rows += led
            minor.update({(sym, k): v for k, v in minor_breaks(a, FIVE[sym], opps).items()})
    tr, orders = B.replay(R, P, C, intents, pre, BOOKS[book])
    integrity = {}
    if cfg == "C":
        neutral = [{**r, "P0": -np.inf} if r["setup"] == "B" else r for r in intents]
        f1, l1 = B.replay(R, P, C, neutral, pre, BOOKS[book])
        pri = {f: i for i, f in enumerate(R["entry"]["duplicate_priority"])}
        srt = sorted(neutral, key=lambda r: (r["t"], pri[r["fam"]], r["instrument"], r["opp"]))
        f2, l2 = B.frozen_replay_with(R, R3, P, C, srt, pre, BOOKS[book])
        integrity["mixed_replay_identical_to_frozen_engine"] = bool(f1.equals(f2) and l1.equals(l2))
    if len(tr):
        checks(tr, C, reserved, BOOKS[book], True)
        assert (tr.setup.isin(CONFIGS[cfg])).all()
    integrity["checks_passed"] = True
    tr = trade_diagnostics(tr, P, C)
    if len(tr) and (tr.setup == "B").any():
        fb = b_features(tr[tr.setup == "B"], P, FIVE, R)
        tr = tr.join(fb)
    if (orders.get("setup") == "B").any():
        ob = orders[orders.setup == "B"]
        orders = orders.join(b_features(ob, P, FIVE, R).add_prefix("f_"))
    # counterfactuals: first decision of every opportunity that never filled (diagnostic only)
    cf = []
    filled = set(zip(tr.instrument, tr.opp)) if len(tr) else set()
    for (sym, opp), g in orders[orders.state.isin(["qualification_rejected", "order_canceled", "submission_duplicate",
                                                     "submission_capacity_blocked", "stale_arm_no_material_rearm",
                                                     "signal_outside_decision_window"])].groupby(["instrument", "opp"]):
        if (sym, opp) in filled:
            continue
        r = g.sort_values("t").iloc[0].to_dict()
        x = B.counterfactual(R, P, C, r)
        cf.append({"instrument": sym, "opp": opp, "setup": r["setup"], "t": r["t"], "state": r["state"],
                   "reason": r.get("reason"), **(x or {"cf_R": np.nan})})
    cf = pd.DataFrame(cf)
    metrics = summarize(R, P, tr, C) if len(tr) else {}
    files = {"trades.csv.gz": tr, "orders.csv.gz": orders, "counterfactual.csv.gz": cf}
    if "B" in CONFIGS[cfg]:
        ol = pd.DataFrame(opp_rows)
        ol["minor_breaks_suppressed"] = [minor.get((r.instrument, r.opp), 0) for r in ol.itertuples()]
        files["b_opportunities.csv.gz"] = ol
        files["b_crossings.csv.gz"] = pd.DataFrame(cross_rows)
    for name, df in files.items():
        df.to_csv(tmp / name, index=False)
    (tmp / "metrics.json").write_text(json.dumps(metrics, indent=1, sort_keys=True, default=str) + "\n")
    meta = {"config": cfg, "book": book, "head": pf["head"], "preflight": pf, "integrity": integrity,
            "spec_sha256": sha(HERE / "spec.json"), "engine_sha256": sha(HERE / "b1v2.py"), "runner_sha256": sha(__file__),
            "intents": len(intents), "trades": len(tr), "seconds": round(time.time() - t0, 1),
            "outputs": {p.name: sha(p) for p in sorted(tmp.iterdir()) if p.name not in ("job.json", "job.seal")}}
    (tmp / "job.json").write_text(json.dumps(meta, indent=1, sort_keys=True, default=str) + "\n")
    (tmp / "job.seal").write_text(sha(tmp / "job.json") + "\n")
    if outdir.exists():
        shutil.rmtree(outdir)
    os.replace(tmp, outdir)
    return meta


# ===================================================================== orchestration
def subprocess_job(cfg, book, outdir):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("B1V2_HOME", "/tmp"), "PYTHONHASHSEED": "0",
           "PYTHONPATH": PYPATH, "MPLBACKEND": "Agg"}
    p = subprocess.run([sys.executable, str(Path(__file__)), "job", cfg, book, str(outdir)], cwd=SRC, env=env,
                       capture_output=True, text=True)
    return p.returncode, p.stdout[-4000:], p.stderr[-4000:]


def run(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    att = Attempts(root)
    pf = preflight(require_clean=not (root / "ATTEMPTS.jsonl").exists())
    att.log(event="preflight", result=pf)
    if not pf["ok"]:
        raise SystemExit("preflight failed")
    for tag in ("primary", "rerun"):
        for cfg, book in JOBS:
            d = root / tag / f"{cfg}_{book}"
            if sealed(d):
                att.log(event="job_skipped_sealed", tag=tag, job=f"{cfg}_{book}")
                continue
            att.log(event="job_start", tag=tag, job=f"{cfg}_{book}")
            rc, so, se = subprocess_job(cfg, book, d)
            att.log(event="job_end", tag=tag, job=f"{cfg}_{book}", rc=rc, sealed=sealed(d), stderr_tail=se[-600:])
            if rc != 0 or not sealed(d):
                raise SystemExit(f"job {tag} {cfg}_{book} failed: {se[-2000:]}")
    det = {}
    for cfg, book in JOBS:
        # content hashes: gzip headers carry a write timestamp, so compressed bytes differ between identical runs
        a = {f: content_sha(root / "primary" / f"{cfg}_{book}" / f) for f in json.loads((root / "primary" / f"{cfg}_{book}" / "job.json").read_text())["outputs"]}
        b = {f: content_sha(root / "rerun" / f"{cfg}_{book}" / f) for f in json.loads((root / "rerun" / f"{cfg}_{book}" / "job.json").read_text())["outputs"]}
        det[f"{cfg}_{book}"] = a == b
    att.log(event="determinism", result=det)
    (root / "determinism.json").write_text(json.dumps(det, indent=1) + "\n")
    if not all(det.values()):
        raise SystemExit("determinism check failed")
    att.log(event="chain_verified", ok=verify_chain(root / "ATTEMPTS.jsonl"))
    return det


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "job":
        meta = job(sys.argv[2], sys.argv[3], sys.argv[4])
        print(json.dumps({k: meta[k] for k in ("config", "book", "intents", "trades", "seconds")}))
    elif cmd == "run":
        print(json.dumps(run(sys.argv[2])))
    elif cmd == "preflight":
        print(json.dumps(preflight(), indent=1))
    else:
        raise SystemExit(f"unknown command {cmd}")
