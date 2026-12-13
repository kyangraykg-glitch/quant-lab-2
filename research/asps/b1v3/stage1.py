"""Revised B1 V3 Stage 1: paired continuation management M0 / M1 / M2 on the identical 40 V2 Setup B fills.
Frozen specification: STAGE1_SPEC.md / stage1_spec.json. Run from research/asps/source with
PYTHONPATH=.:..:../execution_foundation:../capped_entry:../b1v2:../b1v3:../sss_v1"""
import gzip
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
FILLS = ASPS / "b1v2/evidence/run/primary/B_setup/trades.csv.gz"
WEEK = 7 * 86400 * 10**9
MIN = 60 * 10**9


def content_sha(p):
    raw = Path(p).read_bytes()
    return hashlib.sha256(gzip.decompress(raw) if str(p).endswith(".gz") else raw).hexdigest()


# ------------------------------------------------------------------ 1H protected structure (audited primitive)
def swings_1h(major):
    return [SimpleNamespace(id=int(k), side=int(r.type), price=float(r.price), ext_idx=int(r.ext_idx),
                            avail_ns=int(r.c), ext_ns=int(r.e)) for k, r in zip(major.index, major.itertuples())]


def tracker_1h(bars1h, major):
    from sss.structure import track
    tfb = SimpleNamespace(name="1h", C=bars1h["close"].to_numpy(float), end=_ns(bars1h["end"]))
    return track(tfb, swings_1h(major)), tfb


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def invalidation_times(T):
    return np.array(sorted({tr["t"] for tr in T.transitions if tr["kind"] == "protection_invalidated" and tr["d"] == 1}),
                    dtype=np.int64)


def signal(cx_t, times):
    """al15-shaped array: -1 at the 15m bars whose close equals a 1H invalidation close, else 0."""
    a = np.zeros(len(cx_t), int)
    pos = np.searchsorted(cx_t, times)
    ok = (pos < len(cx_t)) & (cx_t[np.minimum(pos, len(cx_t) - 1)] == times)
    if not ok.all():
        raise AssertionError("1H close not aligned with a 15m close")
    a[pos] = -1
    return a


def with_signal(X, al):
    cx = X["cx"].copy()
    cx["al15"] = al
    return {**X, "cx": cx}


# ------------------------------------------------------------------ exits and diagnostics
def exits(R, P, C, tr, Xmod, label):
    import model as F
    rows = []
    for r in tr.itertuples():
        X, m, _, _ = P[r.instrument]
        plan = {"stop": r.stop, "target": r.target}
        xi, px, why = F.evaluate_exit(R, Xmod[r.instrument], m, int(r.e), float(r.fill), plan, C)
        if label == "M2" and why == "ema_open":
            why = "h1_protected_invalidation"
        hi = m["high"][r.e:xi + 1].max()
        lo = m["low"][r.e:xi + 1].min()
        rr = (px - r.fill) / r.risk
        rows.append({"xi": int(xi), "exit_t": int(m["t"][xi]), "exit": float(px), "why": why, "R": rr,
                     "mfe_R": (min(hi, r.target) - r.fill) / r.risk if why.startswith("target") else (hi - r.fill) / r.risk,
                     "mae_R": (r.fill - lo) / r.risk, "overnight": bool(m["sid"][xi] != m["sid"][r.e]),
                     "hold_min": (int(m["t"][xi]) - int(r.fill_ns)) / MIN})
    out = tr.copy()
    for k in rows[0]:
        out[k] = [x[k] for x in rows]
    out["gross_R"] = out.R
    out["base_R"] = out.R - C.base_round_trip_per_share / out.risk
    out["net_R"] = out.R - C.stress_round_trip_per_share / out.risk
    from run_capped import gaps
    out["gap_R"] = gaps(out, P)
    out["model"] = label
    return out


def later_path(P, r, deadline_xi):
    """Ex-post: after a stop exit, did price trade through the original target before the original deadline?"""
    _, m, _, _ = P[r.instrument]
    k0 = int(r.xi) + 1
    if k0 > deadline_xi:
        return False
    return bool((m["high"][k0:deadline_xi + 1] >= r.target + .01).any())


def deadline_index(R, m, e):
    s = int(m["sid"][e])
    last = min(s + R["session"]["swing_sessions"] - 1, len(m["flat"]) - 1)
    return int(m["flat"][last])


def summary(R, P, C, x):
    from run import summarize
    s = summarize(R, P, x, C)
    win = x.net_R > 0
    rr = (x.target - x.fill) / (x.fill - x.stop)
    out = {"n": int(len(x)), "win_rate": float(win.mean()),
           "exp_gross": float(x.gross_R.mean()), "exp_base": float(x.base_R.mean()), "exp_stress": float(x.net_R.mean()),
           "pf_stress": s["stress"]["profit_factor"], "pf_base": s["base"]["profit_factor"],
           "net_R_stress": float(x.net_R.sum()), "net_R_base": float(x.base_R.sum()), "net_R_gross": float(x.gross_R.sum()),
           "avg_win": float(x.net_R[win].mean()) if win.any() else None, "avg_loss": float(x.net_R[~win].mean()) if (~win).any() else None,
           "realized_rr_mean": float(rr.mean()),
           "breakeven_win_rate": float(-x.net_R[~win].mean() / (x.net_R[win].mean() - x.net_R[~win].mean())) if win.any() and (~win).any() else None,
           "ci95_stress": s["stress"].get("expectancy_ci95"), "longest_losing_streak": s["stress"]["longest_losing_streak"],
           "realized_dd": s["stress"]["realized"], "marked_dd": s["stress"]["marked_RTH_close"],
           "exits": x.why.value_counts().to_dict(),
           "hold_min_median": float(x.hold_min.median()), "hold_min_mean": float(x.hold_min.mean()),
           "overnight_n": int(x.overnight.sum()),
           "same_session": {"n": int((~x.overnight).sum()), "net_R": float(x.net_R[~x.overnight].sum())},
           "overnight": {"n": int(x.overnight.sum()), "net_R": float(x.net_R[x.overnight].sum())},
           "gap_R": float(x.gap_R.sum()),
           "mfe_median": float(x.mfe_R.median()), "mae_median": float(x.mae_R.median()),
           "never_moved_0.25R": int((x.mfe_R < .25).sum()),
           "by_year": {str(k): round(float(v), 4) for k, v in x.groupby(pd.DatetimeIndex(x.session).year).net_R.sum().items()},
           "by_instrument": {k: {"n": int(len(g)), "net_R": round(float(g.net_R.sum()), 4)} for k, g in x.groupby("instrument")}}
    return out


def paired(a, b, seed=7, n=2000):
    d = (b.net_R.to_numpy() - a.net_R.to_numpy())
    wk = a.t.to_numpy() // WEEK
    s = pd.Series(d).groupby(wk).sum().to_numpy()
    rng = np.random.default_rng(seed)
    sims = np.array([s[rng.integers(0, len(s), len(s))].sum() for _ in range(n)])
    return {"delta_net_R": float(d.sum()), "delta_per_trade": float(d.mean()),
            "ci95": [float(np.quantile(sims, .025)), float(np.quantile(sims, .975))], "weeks": int(len(s)),
            "trades_better": int((d > 1e-12).sum()), "trades_worse": int((d < -1e-12).sum())}


def capacity(x):
    ev = sorted([(int(t), 1) for t in x.fill_ns] + [(int(t), -1) for t in x.exit_t], key=lambda z: (z[0], z[1]))
    conc = np.cumsum([d for _, d in ev])
    same = 0
    for _, g in x.groupby("instrument"):
        g = g.sort_values("fill_ns")
        same += int((g.exit_t.to_numpy()[:-1] > g.fill_ns.to_numpy()[1:]).sum())
    return {"max_concurrent": int(conc.max()), "overlapping_same_instrument": same}


def main(out):
    import b1v2 as B
    import model as F
    from lab5 import data
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    spec = json.loads((HERE / "stage1_spec.json").read_text())
    assert content_sha(FILLS) == spec["fills_content_sha256"], "fills changed"
    store = []
    orig = data.build_bars
    data.build_bars = lambda *a, **k: (store.append(orig(*a, **k)) or store[-1])
    R, R3, P, FIVE, reserved = B.prepare(ASPS / "dev")
    data.build_bars = orig
    C = F.Contract(**json.loads((ASPS / "execution_foundation/contract.json").read_text()))
    tr = pd.read_csv(FILLS, float_precision="round_trip")
    base_cols = ["instrument", "opp", "t", "session", "trigger_close", "atr", "I", "T", "P0", "e", "fill", "fill_ns", "stop",
                 "target", "risk", "limit", "cap", "al15_at_decision", "setup", "target_R", "extra_cost"]
    tr0 = tr[base_cols].copy()
    checks = {}
    X0, X1, X2, prot = {}, {}, {}, {}
    for sym, bars in zip(P, store):
        X = P[sym][0]
        T, tfb = tracker_1h(bars["1h"], X["raw"]["major"])
        # prefix invariance of the tracker at three cuts
        for frac in (.3, .6, .9):
            k = int(len(tfb.C) * frac)
            Tk, _ = tracker_1h(bars["1h"].iloc[:k], X["raw"]["major"][X["raw"]["major"].c <= tfb.end[k - 1]])
            same = all(Tk.prot_id[1][i] == T.prot_id[1][i] for i in range(k))
            checks[f"prefix_{sym}_{frac}"] = bool(same)
        t15 = X["cx"]["t"].to_numpy()
        X0[sym] = X
        X1[sym] = with_signal(X, np.zeros(len(t15), int))
        X2[sym] = with_signal(X, signal(t15, invalidation_times(T)))
        prot[sym] = (T, tfb)
    m0 = exits(R, P, C, tr0, X0, "M0")
    checks["M0_reproduces_V2"] = bool((m0.xi.to_numpy() == tr.xi.to_numpy()).all() and np.array_equal(m0.exit.to_numpy(), tr.exit.to_numpy())
                                      and (m0.why.to_numpy() == tr.why.to_numpy()).all()
                                      and np.allclose(m0.R.to_numpy(), tr.R.to_numpy(), rtol=0, atol=1e-12)
                                      and np.allclose(m0.net_R.to_numpy(), tr.net_R.to_numpy(), rtol=0, atol=1e-12))
    if not checks["M0_reproduces_V2"]:
        (out / "checks.json").write_text(json.dumps(checks, indent=1))
        raise SystemExit("M0 does not reproduce the V2 ledger: stage stopped")
    m1 = exits(R, P, C, tr0, X1, "M1")
    m2 = exits(R, P, C, tr0, X2, "M2")
    # protection at entry (diagnostic)
    pe = []
    for r in tr0.itertuples():
        T, tfb = prot[r.instrument]
        i = int(np.searchsorted(tfb.end, r.fill_ns, "right")) - 1
        p = T.protection(1, i)
        pe.append({"prot_at_entry": p is not None, "prot_price": p["price"] if p else np.nan,
                   "prot_status": p["status"] if p else None,
                   "prot_minus_stop_atr": (p["price"] - r.stop) / r.atr if p else np.nan})
    pe = pd.DataFrame(pe)
    for x in (m0, m1, m2):
        for c in pe:
            x[c] = pe[c].to_numpy()
    res = {"spec_sha256": hashlib.sha256((HERE / "stage1_spec.json").read_bytes()).hexdigest(), "checks": checks,
           "models": {k: summary(R, P, C, x) for k, x in (("M0", m0), ("M1", m1), ("M2", m2))},
           "paired": {"M1-M0": paired(m0, m1), "M2-M0": paired(m0, m2), "M2-M1": paired(m1, m2)},
           "capacity": {k: capacity(x) for k, x in (("M0", m0), ("M1", m1), ("M2", m2))},
           "protection_at_entry": {"n_with": int(pe.prot_at_entry.sum()),
                                   "prot_minus_stop_atr": pe.prot_minus_stop_atr.describe().round(4).to_dict()}}
    # transitions and reconciliation
    trans = pd.DataFrame({"M0": m0.why, "M1": m1.why, "M2": m2.why})
    res["transitions_M0_to_M1"] = {f"{a}->{b}": int(n) for (a, b), n in trans.groupby(["M0", "M1"]).size().items()}
    res["transitions_M0_to_M2"] = {f"{a}->{b}": int(n) for (a, b), n in trans.groupby(["M0", "M2"]).size().items()}
    for k, x in (("M1", m1), ("M2", m2)):
        st = x[x.why.isin(["stop", "stop_gap", "fill_beyond_stop_unwind"])]
        later = [later_path(P, r, deadline_index(R, P[r.instrument][1], int(r.e))) for r in st.itertuples()]
        res[f"stopouts_{k}"] = {"n": int(len(st)), "target_price_regained_before_deadline_expost": int(sum(later))}
    ema = m0.why == "ema_open"
    rec = pd.DataFrame({
        "instrument": m0.instrument, "opp": m0.opp,
        "decision_et": pd.to_datetime(m0.t, utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d %H:%M"),
        "al15_at_decision": m0.al15_at_decision, "prot_at_entry": m0.prot_at_entry,
        "M0_why": m0.why, "M0_net_R": m0.net_R, "M0_hold_min": m0.hold_min, "M0_mfe": m0.mfe_R,
        "M1_why": m1.why, "M1_net_R": m1.net_R, "M1_hold_min": m1.hold_min, "M1_mfe": m1.mfe_R, "M1_mae": m1.mae_R,
        "M2_why": m2.why, "M2_net_R": m2.net_R, "M2_hold_min": m2.hold_min, "M2_mfe": m2.mfe_R, "M2_mae": m2.mae_R})[ema]
    res["ema_reconciliation"] = {"n": int(ema.sum()), "M0_net_R": float(m0.net_R[ema].sum()),
                                 "M1_net_R": float(m1.net_R[ema].sum()), "M2_net_R": float(m2.net_R[ema].sum()),
                                 "M1_exits": m1.why[ema].value_counts().to_dict(), "M2_exits": m2.why[ema].value_counts().to_dict()}
    res["non_ema_unchanged_M1"] = bool(np.allclose(m1.net_R[~ema], m0.net_R[~ema]))
    for k, x in (("M0", m0), ("M1", m1), ("M2", m2)):
        x.to_csv(out / f"trades_{k}.csv.gz", index=False)
    rec.round(4).to_csv(out / "ema_reconciliation.csv", index=False)
    (out / "results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    charts(out, P, FIVE, prot, m0, m1, m2, ema)
    return res


def charts(out, P, FIVE, prot, m0, m1, m2, ema):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cd = out / "charts"
    cd.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    for x, c in ((m0, "#7f7f7f"), (m1, "#1f77b4"), (m2, "#d62728")):
        s = x.sort_values("exit_t")
        ax.plot(pd.to_datetime(s.exit_t, utc=True), s.net_R.cumsum(), color=c, label=f"{x.model.iat[0]}: {x.net_R.sum():+.2f} R")
    ax.axhline(0, color="#999", lw=.7)
    ax.set_title("Setup B, identical 40 fills: cumulative stressed net R by management model")
    ax.legend()
    fig.tight_layout()
    fig.savefig(cd / "equity_M0_M1_M2.png", dpi=110)
    plt.close(fig)
    for i in np.flatnonzero(ema.to_numpy()):
        r0, r1, r2 = m0.iloc[i], m1.iloc[i], m2.iloc[i]
        f = FIVE[r0.instrument]
        e5 = int(np.searchsorted(f["end5"], r0.fill_ns, "left"))
        x5 = int(np.searchsorted(f["end5"], max(r1.exit_t, r2.exit_t), "left"))
        lo, hi = max(0, e5 - 30), min(len(f["end5"]) - 1, x5 + 6)
        idx = np.arange(lo, hi + 1)
        fig, ax = plt.subplots(figsize=(12, 5))
        for k, j in enumerate(idx):
            col = "#2ca02c" if f["C5"][j] >= f["O5"][j] else "#d62728"
            ax.vlines(k, f["L5"][j], f["H5"][j], color=col, lw=.7)
            ax.vlines(k, min(f["O5"][j], f["C5"][j]), max(f["O5"][j], f["C5"][j]), color=col, lw=2.5)
        T, tfb = prot[r0.instrument]
        pl = [T.protection(1, int(np.searchsorted(tfb.end, f["end5"][j], "right")) - 1) for j in idx]
        ax.step(range(len(idx)), [p["price"] if p else np.nan for p in pl], where="post", color="#9467bd", lw=1.2,
                label="1H bullish protected level")
        for y, c, lab in ((r0.stop, "#d62728", "stop"), (r0.target, "#2ca02c", "target"), (r0.fill, "#000", "fill")):
            ax.axhline(y, color=c, ls="--", lw=.9, label=f"{lab} {y:.2f}")
        for r, c, lab in ((r0, "#7f7f7f", "M0"), (r1, "#1f77b4", "M1"), (r2, "#d62728", "M2")):
            k = int(np.searchsorted(f["end5"], r.exit_t, "left")) - lo
            ax.axvline(k, color=c, lw=1.2, ls=":", label=f"{lab} exit {r.why} {r.net_R:+.2f}R")
        ax.axvline(e5 - lo, color="#000", lw=.6)
        et = pd.Timestamp(r0.t, tz="UTC").tz_convert("America/New_York")
        ax.set_title(f"{r0.instrument} {r0.opp} entry {et:%Y-%m-%d %H:%M} ET (al15 at decision {int(r0.al15_at_decision)})")
        ax.legend(fontsize=7, loc="best")
        ax.set_xlabel("5m bars")
        fig.tight_layout()
        fig.savefig(cd / f"ema_exit_{r0.instrument}_{et:%Y%m%d_%H%M}.png", dpi=90)
        plt.close(fig)


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else HERE / "evidence/stage1")
    print(json.dumps(r["checks"]))
