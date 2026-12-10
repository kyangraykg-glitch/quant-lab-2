"""Quantify audit issues 1, 2 and 9 from the saved APv1 ledgers (results commit 6e8712a).
Reads existing ledgers only: no market data, no simulation, no new trades.
Usage: python ledger_checks.py   (from this directory)"""
from pathlib import Path
import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parent.parent / "adaptive_playbook_v1/evidence/run"
MIN = 60 * 10**9

for f in ("portfolio_ABC_trades.csv.gz", "setup_ABC_trades.csv.gz"):
    t = pd.read_csv(RUN / f)
    print(f"== {f}: {len(t)} trades")
    # Issue 1: 'deterioration_failed_expansion' label on exits with no deterioration signal before the horizon end
    fe = t.why == "deterioration_failed_expansion"
    mis = fe & (t.t_det.isna() | (t.x == t.end))
    print(f"issue1 labelled_failed_expansion={fe.sum()} no_signal_or_exit_at_horizon_end={mis.sum()} "
          f"(t_det missing={int((fe & t.t_det.isna()).sum())}) liquidation/horizon labels in ledger="
          f"{int(t.why.isin(['liquidation', 'horizon']).sum())}")
    w = t.why.where(~mis, np.where(t.horizon == "intraday", "liquidation", "horizon"))
    g = t.assign(corrected_why=w).groupby("corrected_why").agg(n=("net", "size"), net_mean=("net", "mean"),
                                                                mfe_mean=("mfe_R", "mean")).round(3)
    print(g.to_string())
    det = w.str.startswith("deterioration")
    print(f"issue1 corrected deterioration exits={det.sum()} share={det.mean():.3f} "
          f"with_mfe>=0.5R={int((det & (t.mfe_R >= 0.5)).sum())}")
    # Issue 2: B fills whose decision tau is a 15m bar close (labelled '5m' in the ledger)
    b = t[t.pathway == "B"]
    at15 = ((b.tau // MIN) % 15 == 0)
    print(f"issue2 B fills={len(b)} at_15m_close={int(at15.sum())} trigger_labels={b.trigger.value_counts().to_dict()}")
    # Issue 9: planned vs fill-based risk and reward
    fr, room = t.fillN - t.stopN, t.targetN - t.fillN
    st = t.why.isin(["stop", "stop_gap"])
    print(f"issue9 fill_risk>planned_rho share={(fr / t.rho > 1 + 1e-9).mean():.3f} max_fill_risk/rho={(fr / t.rho).max():.3f} "
          f"fill_based_RR min={(room / fr).min():.3f} median={(room / fr).median():.3f} planned_RR median={t.rr.median():.3f} "
          f"stop_exit_R min={t.R[st].min():.3f}")
    # Issue 10 exposure: exits executed at a minute open (exit-minute range lies after the exit)
    op = t.why.isin(["deterioration_failed_expansion", "deterioration_protected_break", "liquidation", "horizon",
                     "stop_gap", "target_gap_capped"])
    print(f"issue10 exits_at_open={int(op.sum())} intrabar_stop_first={int((t.why == 'stop').sum())}")
