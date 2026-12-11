"""Historical-evaluation data safeguards for SSS C2 (protocol hist/protocol.json).

Nothing in this module runs unless the evaluation is authorized: `guard()` refuses while
hist/protocol.json carries `historical_evaluation_authorized: false` (the frozen state), when no written
authorization record is present, or when --authorized-by is missing. `preflight()` then applies every
established safeguard BEFORE any market data is opened:

  * instrument scope exactly SPY, QQQ, IWM; years exactly 2016-2021;
  * the exact 18 development files {SYM}_sip_split_1m_{2016..2021}.csv.gz and nothing else in the data
    directory, each verified against the pinned checksums (revised_breakout.assembly_check.preflight ->
    adaptive_playbook_v1.run_apv1.verify_data, reused unchanged);
  * the reserved-session list replay_reserved_sessions_2016_2021.csv present;
  * a clean git working tree; the frozen implementation record hist/FROZEN_H0_SHA256SUMS verified (strategy
    config identical to C2 commit 3a21ff9, every engine/runner source file, the protocol itself);
  * the saved benchmark records verified against their pinned sha256 (never recomputed);
  * a new, non-existent output directory.

The loader reads only those 18 files (no glob beyond the exact names), refuses any timestamp outside
[2016-01-01, 2022-01-01) UTC, and never writes market data or market-derived caches. Reserved sessions and
the last `swing_sessions` sessions of 2021 are masked for ENTRIES (book.run `allowed`); their bars remain
available as structural context and to positions already open (documented in PROTOCOL.md section 2).

It never reads reserved validation instruments, 2022-2024 reference data, 2025-2026 holdout data or the
sealed chart-review material (results/lab5_chartreview is never opened)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import inherited as INH

PKG = INH.PKG
ASPS = INH.ASPS
HIST = PKG / "hist"
SYMS = ("SPY", "QQQ", "IWM")
PRIMARY = ("SPY", "QQQ")
SECONDARY = ("IWM",)
YEARS = tuple(range(2016, 2022))
DEV_LO = pd.Timestamp("2016-01-01", tz="UTC")
DEV_HI = pd.Timestamp("2022-01-01", tz="UTC")
RESERVED_LIST = "replay_reserved_sessions_2016_2021.csv"
FORBIDDEN_PARTS = ("lab5_chartreview", "holdout", "validation")
for p in (ASPS / "revised_breakout", ASPS / "adaptive_playbook_v1", ASPS / "playbook_review"):
    if str(p) not in sys.path:
        sys.path.append(str(p))


class NotAuthorized(SystemExit):
    pass


class SafeguardError(SystemExit):
    pass


def data_files(sym):
    return [f"{sym}_sip_split_1m_{y}.csv.gz" for y in YEARS]


# ------------------------------------------------------------------ protocol and authorization
def load_protocol(hist=None):
    return json.loads((Path(hist or HIST) / "protocol.json").read_text())


def guard(authorized_by, hist=None):
    """Refuse unless the protocol is re-frozen with an explicit written authorization AND --authorized-by."""
    pr = load_protocol(hist)
    if pr.get("historical_evaluation_authorized") is not True or not pr.get("authorization") or not authorized_by:
        raise NotAuthorized("SSS C2 historical evaluation is not authorized (hist/protocol.json "
                            "historical_evaluation_authorized + authorization record, and --authorized-by, required)")
    return pr


def verify_frozen_record(hist=None, root=None):
    """Every file listed in hist/FROZEN_H0_SHA256SUMS must match; the strategy config must equal the C2
    record (SHA256SUMS_C2) byte for byte."""
    hist, root = Path(hist or HIST), Path(root or PKG)
    rec = hist / "FROZEN_H0_SHA256SUMS"
    if not rec.is_file():
        raise SafeguardError("frozen implementation record hist/FROZEN_H0_SHA256SUMS missing")
    bad = []
    n = 0
    for line in rec.read_text().splitlines():
        if not line.strip():
            continue
        h, f = line.split(maxsplit=1)
        n += 1
        p = root / f
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            bad.append(f)
    if bad:
        raise SafeguardError(f"frozen implementation files changed: {bad[:8]}")
    c2 = dict(line.split()[::-1] for line in (root / "SHA256SUMS_C2").read_text().splitlines() if line.strip())
    cfg_sha = hashlib.sha256((root / "config/sss_v1.json").read_bytes()).hexdigest()
    if c2.get("config/sss_v1.json") != cfg_sha:
        raise SafeguardError("strategy configuration differs from the frozen C2 record")
    return {"record": rec.name, "files_verified": n,
            "record_sha256": hashlib.sha256(rec.read_bytes()).hexdigest(), "config_sha256": cfg_sha,
            "config_equals_c2": True}


def git_state(path=None):
    path = str(path or PKG)
    head = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    st = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True, text=True,
                        check=True).stdout
    return head, [ln for ln in st.splitlines() if ln.strip()]


class BenchmarkError(Exception):
    pass


def load_benchmark(path, expected_sha256, required_keys=()):
    """A saved benchmark record, verified against its pinned checksum (and required keys); verbatim."""
    path = Path(path)
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != expected_sha256:
        raise BenchmarkError(f"benchmark checksum mismatch: {path.name} sha256 {got} != {expected_sha256}")
    d = json.loads(raw)
    missing = [k for k in required_keys if k not in d]
    if missing:
        raise BenchmarkError(f"benchmark record missing keys: {missing}")
    return {"source": str(path.relative_to(ASPS)) if path.is_relative_to(ASPS) else str(path), "sha256": got,
            "sha256_verified": True, "data": d}


def load_benchmarks(protocol):
    out = {}
    for name, b in protocol["benchmarks"].items():
        out[name] = {**load_benchmark(ASPS / b["path"], b["sha256"], b.get("required_keys", ())),
                     "differences": b["differences"]}
    return out


def check_scope_path(p):
    s = str(p)
    if any(x in s for x in FORBIDDEN_PARTS):
        raise SafeguardError(f"refused path outside the authorized scope: {p}")


def preflight(dev, out, authorized_by, hist=None):
    """All safeguards, before any market data is opened. Returns the provenance record."""
    pr = guard(authorized_by, hist)
    if not dev or not out:
        raise SafeguardError("--historical OUT and --dev DIR are both required")
    dev, out = Path(dev), Path(out)
    check_scope_path(dev)
    if out.exists():
        raise SafeguardError(f"output directory {out} already exists: a new directory is required")
    frozen = verify_frozen_record(hist)
    try:
        bench = load_benchmarks(pr)
    except BenchmarkError as ex:
        raise SafeguardError(str(ex))
    head, dirty = git_state()
    if dirty:
        raise SafeguardError(f"working tree not clean: {dirty[:5]}")
    import assembly_check as AC                          # established preflight, reused unchanged
    with tempfile.TemporaryDirectory() as tmp:
        pre = AC.preflight(dev, Path(tmp) / "unused_cache", SYMS)
    sums = dict(line.split()[::-1] for line in (ASPS / "adaptive_playbook_v1/data_verification/"
                                                 "REDOWNLOAD_GZ_SHA256SUMS").read_text().splitlines() if line.strip())
    return {"authorized_by": authorized_by, "authorization": pr.get("authorization"), "implementation_commit": head,
            "frozen_candidate_commit": pr["frozen_candidate"]["commit"], "frozen_record": frozen,
            "benchmarks_verified": {k: v["sha256"] for k, v in bench.items()}, "preflight": pre,
            "input_sha256": {f: sums[f] for f in sorted(sums) if f.split("_")[0] in SYMS},
            "date_bounds_utc": [str(DEV_LO), str(DEV_HI)], "output": str(out)}


# ------------------------------------------------------------------ sessions, loader, mask
def sessions():
    """Development sessions 2016-01-04 .. 2021-12-31 (lab5 dev_sessions with dev_end 2021-12-31, the same
    calendar function the synthetic fixtures use)."""
    from lab5 import config, data
    c5 = config.load()
    c5._d["periods"]["dev_end"] = "2021-12-31"
    s = data.dev_sessions(c5)
    assert s.index.min().year == 2016 and s.index.max().year == 2021
    return s


def reserved_sessions(dev):
    p = Path(dev) / RESERVED_LIST
    return pd.DatetimeIndex(pd.read_csv(p).session)


def read_minutes(dev, sym, sess):  # requires market data; called only after preflight
    """The six yearly files of one instrument (exact names), as in playbook_review.load: UTC index, sorted,
    duplicates dropped, trimmed at the last session close. Refuses any timestamp outside the bounds."""
    if sym not in SYMS:
        raise SafeguardError(f"unauthorized instrument {sym}")
    root = Path(dev) / "data/cache/lab5"
    parts = []
    for f in data_files(sym):
        p = root / f
        check_scope_path(p)
        parts.append(pd.read_csv(p, index_col="start", float_precision="round_trip"))
    x = pd.concat(parts)
    x.index = pd.to_datetime(x.index, utc=True)
    x = x.sort_index()
    dup = int(x.index.duplicated().sum())
    x = x[~x.index.duplicated()]
    enforce_bounds(x.index)
    x = x[x.index + pd.Timedelta(minutes=1) <= sess.close.iloc[-1]]
    return x, {"rows_read": int(len(x) + dup), "duplicates_dropped": dup}


def enforce_bounds(idx):
    idx = pd.DatetimeIndex(idx)
    if len(idx) and (idx.min() < DEV_LO or idx.max() >= DEV_HI):
        raise SafeguardError(f"timestamps outside the authorized period: {idx.min()} .. {idx.max()}")


def allowed_sessions(sess, reserved, swing_sessions, years=YEARS):
    """Entry mask over session ordinals: year within 2016-2021, not a reserved session, and not among the
    last `swing_sessions` sessions of the period (so a swing position's deadline lies inside the data, the
    same intent as strategy_v2.allowed_mask). Masks entries only."""
    s = pd.DatetimeIndex(sess.index)
    keep = (s.year >= years[0]) & (s.year <= years[-1]) & ~s.isin(pd.DatetimeIndex(reserved))
    keep &= np.arange(len(s)) < len(s) - swing_sessions
    return np.asarray(keep, bool)


def coverage(M, minutes, sess):
    """Data provenance and coverage of one built market (counts only; no prices)."""
    t = pd.DatetimeIndex(minutes.index)
    m1 = M.m1
    sid = m1["sid"]
    expect = ((sess["close"] - sess["open"]) // pd.Timedelta(minutes=1)).to_numpy(int)
    have = np.bincount(sid[sid >= 0], minlength=len(sess))
    out = {"minutes_raw": int(len(t)), "minutes_rth": int(len(m1["t"])),
           "first_minute": str(t.min()) if len(t) else None, "last_minute": str(t.max()) if len(t) else None,
           "sessions": int(len(sess)), "sessions_without_minutes": int((have == 0).sum()),
           "early_close_sessions": int((expect < 390).sum()),
           "rth_minutes_expected": int(expect.sum()), "rth_minutes_missing": int(np.clip(expect - have, 0, None).sum()),
           "sessions_missing_gt_5pct": int(((expect - have) > 0.05 * expect).sum())}
    for name, b in M.tf.items():
        out[f"tf_{name}"] = {"bars": int(len(b.end)), "low_coverage": int((~b.valid).sum()),
                             "short_final_bars": int(b.short.sum()),
                             "gap_before": int(np.sum(b.gap_before)) if b.gap_before is not None else None}
    return out


def causal_checks(M, lo=DEV_LO, hi=DEV_HI):
    """Causal-availability invariants of a built market (assertions, listed when false)."""
    c = {}
    lo_ns, hi_ns = lo.value, hi.value
    for name, b in M.tf.items():
        c[f"{name}_start_before_end"] = bool(np.all(b.start < b.end))
        c[f"{name}_end_increasing"] = bool(np.all(np.diff(b.end) > 0))
        c[f"{name}_within_bounds"] = bool(len(b.end) == 0 or (b.start.min() >= lo_ns and b.end.max() <= hi_ns))
    for tf, sw in M.swings.items():
        c[f"swings_{tf}_available_after_extreme"] = all(s.avail_ns >= s.ext_ns for s in sw)
    c["minutes_increasing"] = bool(np.all(np.diff(M.m1["t"]) > 0))
    c["minutes_within_bounds"] = bool(len(M.m1["t"]) == 0 or (M.m1["t"].min() >= lo_ns and M.m1["t"].max() < hi_ns))
    c["failures"] = sorted(k for k, v in c.items() if v is False)
    return c


def build_markets(dev, syms, sess, cfg):  # pragma: no cover - requires market data
    from . import perception as P
    markets, prov = {}, {}
    for s in syms:
        x, rd = read_minutes(dev, s, sess)
        M = P.build(s, x, sess, cfg)
        cc = causal_checks(M)
        if cc["failures"]:
            raise SafeguardError(f"{s}: causal checks failed {cc['failures']}")
        markets[s] = M
        prov[s] = {**rd, "coverage": coverage(M, x, sess), "causal_checks": cc}
        del x
    return markets, prov


FROZEN_FILES = ("config/sss_v1.json", "sss/*.py", "hist/protocol.json", "hist/SCHEMAS.json", "hist/PROTOCOL.md")


def frozen_listing(root=None):
    root = Path(root or PKG)
    files = []
    for pat in FROZEN_FILES:
        files += sorted(p for p in root.glob(pat) if p.is_file())
    return [(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(root).as_posix()) for p in files]


def write_frozen_record(root=None):
    """Writes hist/FROZEN_H0_SHA256SUMS (new file; existing checksum records are never touched)."""
    root = Path(root or PKG)
    rec = root / "hist/FROZEN_H0_SHA256SUMS"
    rec.write_text("".join(f"{h}  {f}\n" for h, f in frozen_listing(root)))
    return rec
