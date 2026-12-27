"""HTC-B comparison record (HTC_B_OBSERVATION_PROTOCOL.md; owner decision A-11, 2026-12-27).

For each trade in HTC-A's observation ledger it records what the frozen HTC-B management (htc.simulate_full) does from the same
entry. It reads HTC-A's bars and ledger and writes only to evidence/paper_b/. It makes no data request and places no order.
HTC-B is a comparison record, not a candidate; a pair is one observation, not two."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import htc
import paper_observe as PO

HERE = Path(__file__).resolve().parent
CFG = HERE / "paper_observation_b.json"
AMENDMENT = htc.ASPS / "data_expansion/allocation_amendment_9.json"
EV_B = HERE / "evidence/paper_b"


def check_permission():
    cfg = json.loads(CFG.read_text())
    want = AMENDMENT.with_suffix(".sha256").read_text().split()[0]
    if not cfg.get("approved") or hashlib.sha256(AMENDMENT.read_bytes()).hexdigest() != want:
        raise RuntimeError("HTC-B record not approved, or its data amendment changed; nothing recorded")
    return cfg


def read_a(asof, ev_a):
    """HTC-A's ledger, only if it is intact and was updated for this session."""
    f, lg = ev_a / "observations.csv", ev_a / "run_log.jsonl"
    if not f.exists() or not lg.exists():
        raise RuntimeError("HTC-A has not recorded this session yet; run it first")
    last = json.loads(lg.read_text().splitlines()[-1])
    if last["asof"] != str(asof):
        raise RuntimeError("HTC-A's last run is for another session; run it first")
    if last["ledger_sha256"] != hashlib.sha256(f.read_bytes()).hexdigest():
        raise RuntimeError("HTC-A's ledger does not match its run log; nothing recorded")
    return pd.read_csv(f)


def record(a_rows, inst):
    """HTC-B rows for one instrument's HTC-A rows. Any entry mismatch stops the recording."""
    out = []
    if len(a_rows) == 0:
        return out
    sig = htc.scan(inst, "30m")
    sig = {int(r["trig_end"]): r.to_dict() for _, r in sig[sig["status"] == "signal"].iterrows()} if len(sig) else {}
    for _, a in a_rows.iterrows():
        s = sig.get(int(a["trig_end"]))
        t = htc.simulate_full(inst, s) if s else {"status": "no_signal"}
        if t["status"] != "trade":
            raise RuntimeError("an HTC-A trade has no matching HTC-B entry; integrity stop")
        row = {"sym": a["sym"], "trig_end": int(t["trig_end"]), "trigger_session": str(inst.sess.index[int(s["s"])].date()),
               "entry_time": int(t["entry_time"]), "fill": t["fill"], "stop0": float(s["stop"]), "H": float(s["H"]),
               "T2": t["T2"], "risk": t["risk"]}
        for c in PO.FIXED:
            same = abs(a[c] - row[c]) < 1e-9 if isinstance(row[c], float) else a[c] == row[c]
            if not same:
                raise RuntimeError(f"HTC-B entry differs from HTC-A ({c}); integrity stop")
        open_ = t["exit_reason"] == "data_end"
        row.update(state="open" if open_ else "closed", exit_time=np.nan if open_ else t["exit_time"],
                   exit_reason="" if open_ else t["exit_reason"], R=np.nan if open_ else t["R"],
                   R_base=np.nan if open_ else t["R_base"], t1_hit=bool(t["t1_hit"]), mfe_R=t["mfe_R"], mae_R=t["mae_R"],
                   hold_sessions=t["hold_sessions"])
        out.append(row)
    return out


def run(asof, ev_a=None, ev_b=None, build=None):
    check_permission()
    PO.verify_freeze()
    ev_a, ev_b, build = ev_a or PO.EV, ev_b or EV_B, build or PO.build
    cfg = json.loads(PO.CFG.read_text())
    a = read_a(asof, ev_a)
    rows = [r for sym in cfg["instruments"] if (a["sym"] == sym).any()
            for r in record(a[a["sym"] == sym], build(sym, cfg, asof))]
    f = ev_b / "observations_b.csv"
    led = PO.merge(pd.read_csv(f) if f.exists() else None, pd.DataFrame(rows, columns=PO.COLS))
    ev_b.mkdir(parents=True, exist_ok=True)
    led.to_csv(f, index=False)
    both = int(((led["state"] == "closed").to_numpy() & led.merge(a[PO.KEY + ["state"]], on=PO.KEY)["state_y"].eq("closed")
                .to_numpy()).sum())
    line = {"asof": str(asof), "pairs": int(len(led)), "closed_pairs": both,
            "ledger_sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    with open(ev_b / "run_log.jsonl", "a") as fh:
        fh.write(json.dumps(line) + "\n")
    print("HTC-B", json.dumps(line))
    return line


# ---------------------------------------------------------------- the paired comparison, used at the review
def entry_clusters(entry_ns, days):
    """Label entries that fall within `days` of a cluster's first entry, across both instruments."""
    t = np.asarray(entry_ns, dtype="int64")
    lab, first, k = np.empty(len(t), int), None, -1
    for i in np.argsort(t, kind="stable"):
        if first is None or t[i] - first > days * 86_400 * 10**9:
            first, k = t[i], k + 1
        lab[i] = k
    return lab


def pair_report(a, b, cfg=None):
    """B minus A on pairs closed under both rules. The 90% range resamples whole entry clusters, not single trades."""
    cfg = cfg or json.loads(CFG.read_text())
    m = a.merge(b, on=PO.KEY, suffixes=("_a", "_b"), validate="1:1")
    c = m[(m["state_a"] == "closed") & (m["state_b"] == "closed")]
    out = {"pairs": int(len(c)), "unpaired": int(len(m) - len(c)), "under_100": bool(len(c) < cfg["pairs_warning_below"])}
    if len(c) == 0:
        return out
    d = (c["R_b"] - c["R_a"]).to_numpy()
    lab = entry_clusters(c["entry_time_a"], cfg["cluster_days"])
    k = lab.max() + 1
    out.update(clusters=int(k), mean_difference_R=float(d.mean()), better=int((d > 1e-9).sum()), worse=int((d < -1e-9).sum()),
               same=int((np.abs(d) <= 1e-9).sum()))
    if k >= cfg["range_needs_clusters"]:
        tot, n = np.bincount(lab, d), np.bincount(lab)
        pick = np.random.default_rng(cfg["bootstrap_seed"]).integers(k, size=(cfg["bootstrap_draws"], k))
        out["range_90"] = [float(v) for v in np.quantile(tot[pick].sum(1) / n[pick].sum(1), [.05, .95])]
    return out


if __name__ == "__main__":
    run(sys.argv[1])
