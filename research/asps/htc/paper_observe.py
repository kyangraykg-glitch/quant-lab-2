"""HTC-A prospective paper observation runner (PAPER_OBSERVATION_PROTOCOL.md, paper_observation.json).

Approved 2026-12-20 (allocation amendment 2, restricted warm-up). It refuses any as-of date before the observation
start. It never downloads: it reads the local 30m SIP bars that data_expansion/fetch_paper.py stores in
dev/data/cache/paper/ (gitignored).

Each run, as of the last completed session:
  - verifies the frozen HTC code (htc.py) against htc2_freeze.sha256;
  - rebuilds recognition from the bars (warm-up bars before the start feed recognition state only: no warm-up signal
    or outcome is recorded or printed);
  - records every V30 signal whose trigger session is on or after the start, managed by A (htc.simulate), unchanged;
  - appends to evidence/paper/observations.csv; a trade recorded as closed may never change (the run stops if a
    recomputation differs), open trades are updated; each run appends a line with the ledger hash to run_log.jsonl.
No live orders; no parameter may change during observation.

Correction (owner, 2026-12-27; HTC_RECORDER_CORRECTION_1.md): an instrument without any candidate correction no longer stops
the run, and run_log.jsonl lists the instruments with no recorded setup. No strategy rule or recorded field changed."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import htc

HERE = Path(__file__).resolve().parent
CFG = HERE / "paper_observation.json"
DATA = htc.ASPS / "dev/data/cache/paper"
EV = HERE / "evidence/paper"
KEY = ["sym", "trig_end"]
FIXED = ["sym", "trig_end", "trigger_session", "entry_time", "fill", "stop0", "H", "T2", "risk"]
COLS = FIXED + ["state", "exit_time", "exit_reason", "R", "R_base", "t1_hit", "mfe_R", "mae_R", "hold_sessions"]


def verify_freeze():
    want = {ln.split()[1]: ln.split()[0] for ln in (HERE / "htc2_freeze.sha256").read_text().splitlines()}
    got = hashlib.sha256((HERE / "htc.py").read_bytes()).hexdigest()
    if got != want["htc.py"]:
        raise RuntimeError("htc.py differs from the frozen version; observation refused")


def in_window(trigger_sessions: pd.Series, start, asof) -> np.ndarray:
    """Signals counted by the observation: trigger session within [start, asof]."""
    t = pd.DatetimeIndex(trigger_sessions)
    return np.asarray((t >= pd.Timestamp(start)) & (t <= pd.Timestamp(asof)))


def merge(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Append-only merge: rows recorded closed must recompute identically; fixed fields never change."""
    if old is None or len(old) == 0:
        return new[COLS].reset_index(drop=True)
    o = old.set_index(KEY)
    n = new.set_index(KEY)
    gone = o.index.difference(n.index)
    if len(gone):
        raise RuntimeError(f"{len(gone)} recorded observation(s) no longer recognised; integrity stop")
    for k, row in o.iterrows():
        r = n.loc[k]
        for c in FIXED[2:] + (["exit_time", "exit_reason", "R"] if row["state"] == "closed" else []):
            a, b = row[c], r[c]
            same = (a == b) or (isinstance(a, float) and isinstance(b, float) and abs(a - b) < 1e-9)
            if not same:
                raise RuntimeError(f"recorded observation changed ({c}); integrity stop")
    return n.reset_index()[COLS]


def build(sym, cfg, asof):
    sess = htc.B.sessions(cfg["warmup_first_session"], asof)
    files = sorted(DATA.glob(f"{sym}_sip_raw_30m_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no paper bars for {sym}")
    x = pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    if x.index.duplicated().any():
        raise RuntimeError("overlapping paper bar files; integrity stop")
    x.index = pd.DatetimeIndex(x.index).tz_convert(htc.B.TZ)
    r = htc.B.rth30(x, sess)
    sidx = pd.Series(np.arange(len(sess)), index=sess.index)
    b30 = pd.DataFrame({"start": r.index, "end": r["end"].to_numpy(), "open": r["open"].to_numpy(),
                        "high": r["high"].to_numpy(), "low": r["low"].to_numpy(), "close": r["close"].to_numpy(),
                        "s": sidx.reindex(r["session"]).to_numpy()})
    return htc.make_inst(sym, sess, b30, reserved_dates=pd.DatetimeIndex([]), divs={}, disc=[])


def run(asof):
    cfg = json.loads(CFG.read_text())
    if not cfg.get("approved"):
        sys.exit("paper observation not approved (paper_observation.json); nothing run")
    if pd.Timestamp(asof) < pd.Timestamp(cfg["start_session"]):
        sys.exit("as-of date precedes the observation start; nothing run (warm-up bars are never evaluated)")
    verify_freeze()
    rows = []
    for sym in cfg["instruments"]:
        I = build(sym, cfg, asof)
        sig = htc.scan(I, "30m")
        if len(sig) == 0:       # no candidate correction yet: the scan returns a table without columns
            continue
        sig = sig[sig["status"] == "signal"]
        sig = sig[in_window(I.sess.index[sig["s"].astype(int)].to_series(), cfg["start_session"], asof)]
        for _, r in sig.iterrows():
            t = htc.simulate(I, r.to_dict())
            if t["status"] != "trade":
                continue
            open_ = t["exit_reason"] == "data_end"
            rows.append({"sym": sym, "trig_end": int(t["trig_end"]), "trigger_session": str(I.sess.index[int(r["s"])].date()),
                         "entry_time": int(t["entry_time"]), "fill": t["fill"], "stop0": float(r["stop"]), "H": float(r["H"]),
                         "T2": t["T2"], "risk": t["risk"], "state": "open" if open_ else "closed",
                         "exit_time": np.nan if open_ else t["exit_time"], "exit_reason": "" if open_ else t["exit_reason"],
                         "R": np.nan if open_ else t["R"], "R_base": np.nan if open_ else t["R_base"],
                         "t1_hit": bool(t["t1_hit"]), "mfe_R": t["mfe_R"], "mae_R": t["mae_R"], "hold_sessions": t["hold_sessions"]})
    new = pd.DataFrame(rows, columns=COLS)
    EV.mkdir(parents=True, exist_ok=True)
    f = EV / "observations.csv"
    old = pd.read_csv(f) if f.exists() else None
    led = merge(old, new)
    led.to_csv(f, index=False)
    closed = led[led["state"] == "closed"]
    log = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "asof": str(asof),
           "observations": int(len(led)), "closed": int(len(closed)), "open": int((led["state"] == "open").sum()),
           "no_opportunity": [s for s in cfg["instruments"] if not (led["sym"] == s).any()],
           "ledger_sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    with open(EV / "run_log.jsonl", "a") as fh:
        fh.write(json.dumps(log) + "\n")
    print(json.dumps(log))
    if len(closed) >= cfg["target_closed_trades"]:
        print("target reached: observation review due (owner)")


if __name__ == "__main__":
    run(sys.argv[1])
