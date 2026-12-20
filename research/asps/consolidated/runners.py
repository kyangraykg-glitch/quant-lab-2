"""Candidate runners for the consolidated evaluation (protocol.json). No strategy logic lives here: every candidate is its
frozen implementation; this module only calls it on period inputs from periods.py and returns one standardized trade
table per candidate x book.

Standard columns: candidate, book, instrument, year, entry_ns, exit_ns, gross_R, base_R, stress_R, overnight_R,
intraday_R (gross price R split at session boundaries), mfe_R, mae_R, hold_min, exit_reason, risk, data_end,
div_R (HTC only), fill_vs_plan_R (V3 corrected only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
MIN = 60 * 10**9
YEARS = {"development": list(range(2016, 2022)), "reference": [2022, 2023, 2024], "recent": [2025, 2026]}
STD = ["candidate", "book", "instrument", "year", "entry_ns", "exit_ns", "gross_R", "base_R", "stress_R", "overnight_R",
       "intraday_R", "mfe_R", "mae_R", "hold_min", "exit_reason", "risk", "fill", "data_end", "div_R", "fill_vs_plan_R"]


def _std(df, **cols):
    out = pd.DataFrame({k: v for k, v in cols.items()})
    for c in STD:
        if c not in out:
            out[c] = np.nan
    return out[STD].reset_index(drop=True)


def _year(ns):
    return pd.DatetimeIndex(pd.to_datetime(np.asarray(ns, dtype="int64"), utc=True)).tz_convert("America/New_York").year


# ===================================================================== V3_D / V3_E
V3_CHANGES = {"V3_D": ["displacement", "structural_stop", "exit_opposing_only"],
              "V3_E": ["displacement", "structural_stop", "exit_opposing_only", "acceptance"]}


def v3_trades(R, R3, P, name, X_exec):
    """Setup book (distinct trades) under v3x execution X_exec (None = original engine, raw engine columns)."""
    import v3x
    return v3x.run(R, R3, P, V3_CHANGES[name], X_exec)


def v3_std(R, tr, name, book, P):
    c = R["costs"]["per_share_side"]
    if len(tr) == 0:
        return _std(tr)
    tf = {s: P[s][1]["t"] for s in P}
    ent = np.array([int(tf[s][e]) for s, e in zip(tr["instrument"], tr["e"])], dtype="int64")
    risk = tr["risk"].to_numpy()
    gross = tr["R"].to_numpy()
    return _std(tr, candidate=name, book=book, instrument=tr["instrument"].to_numpy(), year=_year(ent), entry_ns=ent,
                exit_ns=tr["exit_t"].to_numpy(dtype="int64"), gross_R=gross,
                base_R=gross - (2 * c + tr["extra_cost"].to_numpy()) * 1.0 / risk,
                stress_R=gross - (2 * c + tr["extra_cost"].to_numpy()) * 2.0 / risk,
                overnight_R=tr["overnight_R"].to_numpy() if "overnight_R" in tr else np.nan,
                intraday_R=tr["intraday_R"].to_numpy() if "intraday_R" in tr else np.nan,
                mfe_R=tr["mfe_R"].to_numpy(), mae_R=tr["mae_R"].to_numpy(),
                hold_min=((tr["exit_t"].to_numpy(dtype="int64") - ent) // MIN), exit_reason=tr["why"].to_numpy(), risk=risk,
                fill=(tr["fill_exec"] if "fill_exec" in tr else tr["fill"]).to_numpy(),
                data_end=False, fill_vs_plan_R=tr["fill_vs_plan_R"].to_numpy() if "fill_vs_plan_R" in tr else np.nan)


def v3_books(R, R3, P, name, X_exec):
    import v3x
    st = v3_trades(R, R3, P, name, X_exec)
    pf = v3x.portfolio(R, st) if len(st) else st
    return {"setup": st, "portfolio": pf}


# ===================================================================== B1 R3 / B1 T
def b1_books(R, R3, P, FIVE, reserved, years, which):
    """b1r_eval.run_period / b1t_eval.main body (frozen path) on prepared inputs. which: 'R3' (A0 intents) or 'T'."""
    sys.path.insert(0, str(ASPS / "b1v3"))
    import b1v2 as B
    import model as F
    import b1d5_eval as E5
    import b1t as T
    import phase1 as P1
    import rev
    from cont import lows5
    from rev_run import attach
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    refs = {s: rev.Refs(P[s][0], FIVE[s], lows5(FIVE[s])) for s in P}
    sym_of = {id(P[s][1]): s for s in P}
    LV = E5.levels(P)
    if which == "R3":
        it, pre = B.intents_a(R, R3, P)
    else:
        it, pre, _, _ = T.intents_t(R, R3, P)
    books, chk = {}, {}
    for bk in ("setup", "portfolio"):
        legs = {}
        with rev.managed("R3", legs, sym_of, refs):
            tr, _ = B.replay(R, P, C, it, pre, bk == "portfolio")
        x = attach(P1.diagnostics(tr, P, C), legs, P, R)
        if len(x):
            chk[f"{bk}_no_reserved_entry"] = bool(not pd.DatetimeIndex(x.session).isin(reserved).any())
            chk[f"{bk}_unique_latency_limit"] = bool(not x.duplicated(["instrument", "opp"]).any()
                                                     and ((x.fill_ns - x.t) == rev.MIN).all() and (x.fill <= x.limit + 1e-10).all())
            chk[f"{bk}_in_period"] = bool(((x.year >= years[0]) & (x.year <= years[-1])).all())
            chk.update({f"{bk}_{k}": v for k, v in E5.runner_integrity(x, legs, P).items() if isinstance(v, (bool, np.bool_))})
            x = E5.enrich(x, P, R, C, LV, "A0" if which == "R3" else "T")
        books[bk] = x
    return books, chk


def b1_std(x, name, book):
    if len(x) == 0:
        return _std(x)
    risk = x["risk"].to_numpy()
    gap = x["gap_R"].fillna(0.0).to_numpy()
    return _std(x, candidate=name, book=book, instrument=x["instrument"].to_numpy(), year=x["year"].to_numpy(),
                entry_ns=x["fill_ns"].to_numpy(dtype="int64"), exit_ns=x["exit_t"].to_numpy(dtype="int64"),
                gross_R=x["gross_R"].to_numpy(), base_R=x["base_R"].to_numpy(), stress_R=x["net_R"].to_numpy(),
                overnight_R=gap, intraday_R=x["gross_R"].to_numpy() - gap, mfe_R=x["mfe_R"].to_numpy(),
                mae_R=x["mae_R"].to_numpy(), hold_min=x["hold_min"].to_numpy(), exit_reason=x["why"].to_numpy(), risk=risk,
                fill=x["fill"].to_numpy(),
                data_end=False)


# ===================================================================== HTC-A / HTC-B
def htc_books(insts, mg, years):
    sys.path.insert(0, str(ASPS / "htc"))
    import htc
    import htc2_eval as H2
    T, status = H2.run_trades(insts, mg, years)
    PB = htc.portfolio(T) if len(T) else T
    return {"setup": T, "portfolio": PB}, status


def htc_std(T, name, book):
    if len(T) == 0:
        return _std(T)
    ent = T["entry_time"].to_numpy(dtype="int64")          # htc stores UTC epoch ns
    ext = T["exit_time"].to_numpy(dtype="int64")
    return _std(T, candidate=name, book=book, instrument=T["sym"].to_numpy(), year=T["year"].to_numpy(), entry_ns=ent,
                exit_ns=ext, gross_R=T["R_gross"].to_numpy() + T["div_R"].to_numpy(), base_R=T["R_base"].to_numpy(),
                stress_R=T["R"].to_numpy(), overnight_R=T["overnight_R"].to_numpy(), intraday_R=T["intraday_R"].to_numpy(),
                mfe_R=T["mfe_R"].to_numpy(), mae_R=T["mae_R"].to_numpy(), hold_min=(ext - ent) // MIN,
                exit_reason=T["exit_reason"].astype(str).to_numpy(), risk=T["risk"].to_numpy(), fill=T["fill"].to_numpy(),
                data_end=T["exit_reason"].astype(str).str.contains("data_end").to_numpy(), div_R=T["div_R"].to_numpy())


def htc_latency(T, minute_open):
    """Sensitivity (protocol: not used for classification): entry at the open of the minute starting 1 minute after the
    decision + 0.02 instead of the 30m bar open + 0.02; stop, targets, exits and costs unchanged; R on the new risk.
    minute_open(sym, ts_utc_ns) -> open price or nan. The first minute's path is not re-simulated (approximation)."""
    if len(T) == 0:
        return T.assign(R_lat=[])
    slip = 0.02
    ent = T["entry_time"].to_numpy(dtype="int64")
    f1 = np.array([minute_open(s, e + MIN) for s, e in zip(T["sym"], ent)]) + slip
    f0 = T["fill"].to_numpy()
    risk = T["risk"].to_numpy()
    pnl = T["R"].to_numpy() * risk - (f1 - f0)
    r1 = risk + (f1 - f0)
    lat = np.where(np.isfinite(f1) & (r1 > 0), pnl / np.where(r1 > 0, r1, np.nan), np.nan)
    return T.assign(R_lat=lat, lat_shift=f1 - f0)
