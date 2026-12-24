"""ERC (ERC_SPEC.md with amendment 1): events, timing diagnostic, costs, controls. Events and controls share one return
array, so they cannot be treated differently."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ASPS = HERE.parent
AV = ASPS / "dev/data/cache/stocks/earnings"
TZ = "America/New_York"
P = dict(first="2016-01-04", last="2021-12-30", horizons=[0, 1, 2, 3, 4, 5], primary=3, slip=0.02, bps=0.0005,
         buffer=5, r0_tol=0.005, rv_n=20, rv_tol=0.20, x_n=20, x_min=2.0, x_margin=1.5, conflict_share=0.10,
         conflict_n=3, disc_n=60, max_gap_days=120, min_events=50, s1=0.05, s3_years=4)


# ===================================================================== panel (one stock, arrays per session)
def side_cost(p, slip=None, bps=None):
    return (P["slip"] if slip is None else slip) + (P["bps"] if bps is None else bps) * p


def fills(d, entry_open, exit_close, slip=None, bps=None):
    """Adverse for both directions: longs buy higher and sell lower, shorts sell lower and buy back higher."""
    return entry_open + d * side_cost(entry_open, slip, bps), exit_close - d * side_cost(exit_close, slip, bps)


def panel(sess, bars, x_volume, atr, reserved, divs, disc):
    """bars: regular-session 30m bars with s, slot, t0, t1 (ns), open, close, volume. x_volume: extended volume before s."""
    n = len(sess)
    exp = np.ceil((sess["close"] - sess["open"]) / pd.Timedelta(minutes=30)).astype(int).to_numpy()
    so = pd.DatetimeIndex(sess["open"]).as_unit("ns").asi8
    o, c = np.full((n, 13), np.nan), np.full((n, 13), np.nan)
    t0, t1 = np.zeros((n, 13), "int64"), np.zeros((n, 13), "int64")
    b = bars[bars["slot"] < 13]
    ix = (b["s"].to_numpy(), b["slot"].to_numpy())
    o[ix], c[ix], t0[ix], t1[ix] = b["open"], b["close"], b["t0"], b["t1"]
    vol = np.zeros(n)
    np.add.at(vol, bars["s"].to_numpy(), bars["volume"].to_numpy())
    k = np.arange(n)
    dopen, dclose = o[:, 0], c[k, exp - 1]
    full13 = (exp == 13) & np.isfinite(o).all(1) & np.isfinite(c).all(1)
    div = np.zeros(n)
    for s, v in divs.items():
        div[s] = v
    dm = np.zeros(n, bool)
    dm[[s for s in disc if s < n]] = True
    pc = np.r_[np.nan, dclose[:-1]]
    r0 = (c[:, 0] + div - pc) / pc
    lr = np.log((dclose + div) / pc)
    lr[dm] = np.nan
    rv = pd.Series(lr).rolling(P["rv_n"], min_periods=P["rv_n"]).std().shift(1).to_numpy()      # through S-1
    recent = pd.Series(dm.astype(float)).rolling(P["disc_n"], min_periods=1).max().to_numpy() > 0  # in (S-60, S]: ATR recovery
    return dict(sess=sess, n=n, so=so, o=o, c=c, t0=t0, t1=t1, vol=vol, x=np.asarray(x_volume, float), dopen=dopen, dclose=dclose,
                full13=full13, div=div, disc=dm, r0=r0, rv=rv, atr1=np.r_[np.nan, atr[:-1]], recent=recent, reserved=np.asarray(reserved, bool))


def eligible(p):
    """Session-level eligibility shared by events and controls, and the first reason each session fails."""
    checks = [("no_prior_session", np.isnan(np.r_[np.nan, p["dclose"][:-1]])), ("not_13_bars", ~p["full13"]),
              ("reserved_session", p["reserved"]), ("discontinuity", p["recent"]),
              ("warm_up", ~(np.isfinite(p["rv"]) & np.isfinite(p["atr1"]) & (p["rv"] > 0) & (p["atr1"] > 0))),
              ("zero_reaction", ~(np.abs(np.nan_to_num(p["r0"])) > 0))]
    why = np.full(p["n"], "", object)
    for name, bad in checks:
        why[(why == "") & bad] = name
    ok = why == ""
    # causal timing: the 09:30-10:00 observation has ended at or before the entry bar starts
    if not ((p["t1"][ok, 0] <= p["t0"][ok, 1]) & (p["t0"][ok, 1] == p["so"][ok] + 1800 * 10**9)).all():
        raise AssertionError("entry before the first observation is complete")
    return ok, why


def window_ok(p, k):
    """Sessions s whose window s..s+k is inside the data, complete at open and close, and free of discontinuities."""
    n = p["n"]
    out = np.zeros(n, bool)
    good = np.isfinite(p["dopen"]) & np.isfinite(p["dclose"]) & ~p["disc"]
    for s in range(n - k):
        out[s] = np.isfinite(p["dclose"][s]) and good[s + 1:s + k + 1].all()
    return out


def returns(p, k, slip=None, bps=None):
    """Directional R entered at the 10:00 open of s and closed at the close of s+k; NaN where not computable."""
    n = p["n"]
    ok, _ = eligible(p)
    ok = ok & window_ok(p, k)
    s = np.flatnonzero(ok)
    d = np.sign(p["r0"][s])
    e, x = fills(d, p["o"][s, 1], p["dclose"][s + k], slip, bps)
    cd = np.cumsum(p["div"])
    R = np.full(n, np.nan)
    R[s] = d * (x - e + cd[s + k] - cd[s]) / p["atr1"][s]
    return R


# ===================================================================== events
def load_events(sym):
    j = json.loads((AV / f"AV_{sym}.json").read_text())
    if j.get("coverage_gap"):
        return None
    q = pd.DataFrame(j["quarterlyEarnings"])
    q["report"] = pd.to_datetime(q["reportedDate"], errors="coerce")
    q["time"] = q["reportTime"].fillna("") if "reportTime" in q else ""
    q["surprise"] = pd.to_numeric(q["surprise"], errors="coerce")
    return clean(q[["report", "time", "surprise"]])


def clean(q):
    """One row per report date; the same date with different release times is ambiguous."""
    q = q.dropna(subset=["report"]).sort_values("report", kind="stable")
    clash = q.groupby("report")["time"].transform("nunique") > 1
    return q.assign(time=q["time"].mask(clash, "conflicting")).drop_duplicates("report").reset_index(drop=True)


def reaction_index(sess_index, report, time):
    """Session index of the reaction, or -1 if ambiguous or outside the data."""
    if time == "pre-market":
        i = sess_index.searchsorted(report, side="left")
    elif time == "post-market":
        i = sess_index.searchsorted(report, side="right")
    else:
        return -1
    return int(i) if i < len(sess_index) and report >= sess_index[0] else -1


def timing(p, s):
    """Volume-only timing class of reaction session s (amendment A1)."""
    if s < P["x_n"] + 2 or s + 1 >= p["n"]:
        return "not_checkable", [np.nan] * 3, None
    v, x = p["vol"][s - 1:s + 2], p["x"][s - 1:s + 2]
    m = np.median(p["x"][s - 1 - P["x_n"]:s - 1])
    xr = x / m if m > 0 else np.full(3, np.nan)
    a = int(np.argmax(v))
    if a == 1:
        cl = "consistent"
    elif not np.isfinite(xr).all():
        cl = "unresolved"
    elif int(np.argmax(xr)) == 1 and xr[1] >= P["x_min"]:
        cl = "volume_variation"
    elif int(np.argmax(xr)) == a and xr[a] >= P["x_min"] and xr[a] >= P["x_margin"] * xr[1]:
        cl = "timing_conflict"
    else:
        cl = "unresolved"
    return cl, [round(float(z), 2) for z in xr], a - 1


def events(panels, meta):
    rows = []
    for sym, q in meta.items():
        if q is None:
            continue
        p = panels[sym]
        ix = p["sess"].index
        _, why = eligible(p)
        w = q[(q["report"] >= P["first"]) & (q["report"] <= P["last"])]
        for r in w.itertuples():
            s = reaction_index(ix, r.report, r.time)
            z = dict(sym=sym, report=r.report, time=r.time, s=s, surprise=r.surprise)
            if s < 0:
                z.update(status="ambiguous" if r.time not in ("pre-market", "post-market") else "outside_data", timing="", shift=None)
            else:
                cl, xr, sh = timing(p, s)
                z.update(S=ix[s], timing=cl, xr=xr, shift=sh, status=why[s] or "eligible", r0=p["r0"][s], year=ix[s].year)
            rows.append(z)
    E = pd.DataFrame(rows)
    E.loc[(E["s"] >= 0) & E.duplicated(["sym", "s"]), "status"] = "duplicate_session"      # one event per stock and reaction session
    g = E[E["timing"] != ""].groupby("sym")["timing"].agg(n="size", c=lambda t: (t == "timing_conflict").sum())
    bad = g.index[(g["c"] >= P["conflict_n"]) & (g["c"] / g["n"] > P["conflict_share"])]
    E["use"] = (E["status"] == "eligible") & (E["timing"] != "timing_conflict") & ~E["sym"].isin(bad)
    return E, list(bad)


# ===================================================================== matched controls
def control_pool(p, q):
    """Eligible sessions more than `buffer` sessions from every vendor report date and reaction session."""
    ok, _ = eligible(p)
    ix = p["sess"].index
    near = np.zeros(p["n"], bool)
    b = P["buffer"]
    end = ix[-1] + pd.Timedelta(days=30)
    for r in q[(q["report"] >= ix[0] - pd.Timedelta(days=30)) & (q["report"] <= end)].itertuples():
        for s in {int(ix.searchsorted(r.report, side="left")), int(ix.searchsorted(r.report, side="right"))}:
            near[max(0, s - b):max(0, s + b + 1)] = True
    # a longer gap between vendor reports probably hides a missing report: no control is taken from it
    rep = [ix[0] - pd.Timedelta(days=P["max_gap_days"]), *q["report"], pd.Timestamp.max]
    for a, z in zip(rep[:-1], rep[1:]):
        if (min(z, end) - a).days > P["max_gap_days"]:
            near |= np.asarray((ix > a) & (ix < z))
    return ok & ~near


def match(p, pool, s):
    r0, rv = p["r0"], p["rv"]
    with np.errstate(invalid="ignore"):
        m = pool & (np.sign(r0) == np.sign(r0[s])) & (np.abs(r0 - r0[s]) <= P["r0_tol"]) & (np.abs(rv / rv[s] - 1) <= P["rv_tol"])
    return np.flatnonzero(m)


def with_excess(E, panels, meta, k, slip=None, bps=None):
    """Event net R, mean control net R, excess and number of controls at horizon k."""
    R = {s: returns(panels[s], k, slip, bps) for s in E["sym"].unique()}
    pool = {s: control_pool(panels[s], meta[s]) for s in R}
    out = []
    for r in E.itertuples():
        c = match(panels[r.sym], pool[r.sym] & np.isfinite(R[r.sym]), r.s)
        out.append((R[r.sym][r.s], R[r.sym][c].mean() if len(c) else np.nan, len(c)))
    z = pd.DataFrame(out, columns=["R", "ctrl", "n_ctrl"], index=E.index)
    z["excess"] = z["R"] - z["ctrl"]
    return z


def gates(E, z):
    """S1-S4 at the primary horizon."""
    m = z["excess"].notna()
    x, d = z["excess"][m], np.sign(E["r0"][m])
    yr = x.groupby(E["year"][m]).mean()
    bull, bear = float(x[d > 0].mean()), float(x[d < 0].mean())
    g = {"S0_matched_ge_50": int(m.sum()) >= P["min_events"], "S1_excess_ge_005": float(x.mean()) >= P["s1"],
         "S2_same_sign": bool(np.sign(bull) == np.sign(bear)), "S3_years": int((yr > 0).sum()) >= P["s3_years"],
         "S4_net_positive": float(z["R"].mean()) > 0}
    return {k: bool(v) for k, v in g.items()}, dict(excess=float(x.mean()), bull=bull, bear=bear, by_year={int(a): float(b) for a, b in yr.items()})


def boot(x, month, reps=5000, seed=0):
    g = [v.to_numpy() for _, v in x.groupby(month)]
    s, n = np.array([v.sum() for v in g]), np.array([len(v) for v in g])
    pick = np.random.default_rng(seed).integers(0, len(g), (reps, len(g)))
    return [float(q) for q in np.quantile(s[pick].sum(1) / n[pick].sum(1), [0.05, 0.95])]


def overlay(E, k=3, per_week=3):
    """One position at a time, at most 3 entries a week, alphabetical at the same time, held to the close of S+k."""
    keep, busy, wk = [], -1, {}
    for r in E.sort_values(["s", "sym"]).itertuples():
        w = tuple(r.S.isocalendar())[:2]
        if r.s <= busy or wk.get(w, 0) >= per_week:
            continue
        keep.append(r.Index)
        busy, wk[w] = r.s + k, wk.get(w, 0) + 1
    return keep
