"""Candidate B (PMR2_SPEC.md): context-free P1 events, controls without context, context diagnostic,
stage-2 daily series, executable trade list. Measurements come from pmr.table unchanged."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
sys.path.insert(0, str(HERE))
import pmr  # noqa: E402

TZ = "America/New_York"


def events(T):
    c = T["P1"].to_numpy()
    prev = np.r_[False, c[:-1]]
    prev[np.r_[True, T["sym"].to_numpy()[1:] != T["sym"].to_numpy()[:-1]]] = False
    return c & ~prev & ~T["reserved"].to_numpy() & np.isfinite(T["atr"].to_numpy()) & T["complete"].to_numpy()


def with_excess(T):
    ev = events(T)
    base = ~T["reserved"].to_numpy() & T["complete"].to_numpy()
    ctl = base & ~ev
    E = T[ev].copy()
    key = list(zip(E["sym"], E["year"]))
    for H in pmr.HORIZONS:
        cm = T[ctl].groupby(["sym", "year"])[f"fwd{H}"].mean()
        dm = T[base].groupby(["sym", "year"])[f"fwd{H}"].mean()
        E[f"xs{H}"] = E[f"fwd{H}"].to_numpy() - np.array([cm.get(k, np.nan) for k in key])
        E[f"xd{H}"] = E[f"fwd{H}"].to_numpy() - np.array([dm.get(k, np.nan) for k in key])
    return E, int(ctl.sum())


def stage2_inst(sym):
    """Joined 2021-2026 daily series: reference harness through 2024-12-31, recent harness from 2025-01-02."""
    import htc
    import periods as PD
    Ir, _ = PD.htc_inst(sym, "reference")
    In, _ = PD.htc_inst(sym, "recent")
    a = Ir.sess.index <= "2024-12-31"
    b = In.sess.index >= "2025-01-01"
    d = pd.concat([Ir.d[a].reset_index(drop=True), In.d[b].reset_index(drop=True)], ignore_index=True)
    idx = Ir.sess.index[a].append(In.sess.index[b])
    res = np.r_[np.asarray(Ir.reserved)[a], np.asarray(In.reserved)[b]]
    atr = htc.wilder_atr(d["high"].to_numpy(), d["low"].to_numpy(), d["close"].to_numpy(), htc.P["atr_n"])
    pos = {t: i for i, t in enumerate(idx)}
    divs = {}
    Idev = htc.load(sym)
    for s, v in Idev.divs.items():
        t = Idev.sess.index[s]
        if t in pos:
            divs[pos[t]] = divs.get(pos[t], 0.0) + v
    raw = json.loads((ASPS / "dev/data/cache/recent/corporate_actions_2022_2026.json").read_text())
    for r in (raw.get("corporate_actions", raw) or {}).get("cash_dividends", []):
        t = pd.Timestamp(r["ex_date"])
        if r.get("symbol") == sym and t in pos and t.year >= 2022:
            divs[pos[t]] = divs.get(pos[t], 0.0) + float(r["rate"])
    return SimpleNamespace(sym=sym, d=d, sess=pd.DataFrame(index=idx), atr=atr, reserved=res, divs=divs)


def trades(T, I, E):
    """Executable rule (spec section 5): entry open t+1 + 0.02, exit close t+3 - 0.02, dividends ex t+2..t+3."""
    o, c = I.d["open"].to_numpy(float), I.d["close"].to_numpy(float)
    div = np.zeros(len(c))
    for i, v in I.divs.items():
        div[i] += v
    out = []
    for _, e in E[E["sym"] == I.sym].iterrows():
        t = int(e["s"])
        if t + 3 >= len(c):
            continue
        en, ex = o[t + 1] + 0.02, c[t + 3] - 0.02
        dv = div[t + 2] + div[t + 3]
        d_in, d_out = I.sess.index[t + 1], I.sess.index[t + 3]
        out.append({"candidate": "B", "instrument": I.sym, "signal_date": str(I.sess.index[t].date()),
                    "entry_ns": pd.Timestamp(f"{d_in.date()} 09:30", tz=TZ).value,
                    "exit_ns": pd.Timestamp(f"{d_out.date()} 15:59", tz=TZ).value,
                    "fill": en, "exit_px": ex, "div": dv, "ret": (ex + dv - en) / en, "ctx": bool(e["ctx"])})
    return pd.DataFrame(out)
