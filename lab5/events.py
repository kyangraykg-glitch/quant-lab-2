"""Amendment A2 causal event generation (docs/rules_lab5.md section 16). Outcome-blind: no price
after an event's own time is read, except the structural-transition window of H3, whose decision
time t1 is the end of that window (features known at t1 only).

structure_pass(): the 15m walk of state.timeline (same alternation, breaks, BOS, CHoCH and protected
level; equality is tested) plus what A2 needs: every first break of the last known swing high or
low (BRK), near-misses of BOS and CHoCH (closes within near_miss_atr short of the break), and the
last known swing high and low per 15m close (the external range).

level_events(): first touches of live swing levels and zones (family SW) and of previous-day and
previous-week highs and lows (family REF), and of their placebo levels (controls)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab2.config import ns
from lab5.structure.state import TAIL, trend_arrays


# ------------------------------------------------------------------ structure
def structure_pass(raw: pd.DataFrame, bars15: pd.DataFrame, buffer_atr: float, near_atr: float,
                   reading: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    end, start = ns(bars15["end"]), ns(bars15.index)
    close, atr = bars15["close"].to_numpy(float), bars15["atr"].to_numpy(float)
    c, typ = raw["c"].to_numpy(), raw["type"].to_numpy()
    price, e = raw["price"].to_numpy(float), raw["e"].to_numpy()
    alt: list[int] = []
    broken: set[int] = set()
    near_done: set[tuple] = set()
    state, prot, last_h, last_l, p = "neutral", None, None, None, 0
    rows, ev = [], []

    def emit(j, kind, d, lvl, i):
        ev.append({"j": j, "end": int(end[j]), "kind": kind, "dir": d, "level": float(lvl), "id": int(i), "state": state})

    for j in range(len(end)):
        changed = False
        while p < len(c) and c[p] <= end[j]:
            if alt and typ[alt[-1]] == typ[p]:
                q = alt[-1]
                if (price[p] > price[q]) if typ[p] == 1 else (price[p] < price[q]):
                    alt[-1] = p
                    changed = True
            else:
                alt.append(p)
                changed = True
            p += 1
        if changed:
            tail = alt[-TAIL:]
            state = trend_arrays(typ[tail], price[tail], reading)
            last_h = next((k for k in reversed(tail) if typ[k] == 1), None)
            last_l = next((k for k in reversed(tail) if typ[k] == -1), None)
        if prot is not None and ((prot[0] == -1 and state != "bullish") or (prot[0] == 1 and state != "bearish")):
            prot = None
        a = atr[j]
        if not np.isnan(a):
            buf, near = buffer_atr * a, near_atr * a
            if prot is not None and prot[2] not in broken:
                if prot[0] == -1 and close[j] <= prot[1] - buf:
                    broken.add(prot[2]); emit(j, "CHoCH", -1, prot[1], prot[2]); prot = None
                elif prot[0] == 1 and close[j] >= prot[1] + buf:
                    broken.add(prot[2]); emit(j, "CHoCH", 1, prot[1], prot[2]); prot = None
                elif ("CH", prot[2]) not in near_done:
                    dch = prot[0]                       # a broken protected low is a CHoCH down
                    th = prot[1] + dch * buf
                    if 0 < (th - close[j]) * dch <= near:
                        near_done.add(("CH", prot[2])); emit(j, "CHoCH_near", dch, prot[1], prot[2])
            for k, d in ((last_h, 1), (last_l, -1)):
                if k is None or k in broken:
                    continue
                th = price[k] + d * buf
                if (close[j] - th) * d >= 0:
                    broken.add(k)
                    emit(j, "BRK", d, price[k], k)
                    if state == ("bullish" if d == 1 else "bearish"):
                        emit(j, "BOS", d, price[k], k)
                        q = next((q for q in reversed(alt) if typ[q] == -d and e[q] < start[j]), None)
                        prot = (-d, price[q], q) if q is not None else None
                elif 0 < (th - close[j]) * d <= near and ("BOS", k) not in near_done \
                        and state == ("bullish" if d == 1 else "bearish"):
                    near_done.add(("BOS", k)); emit(j, "BOS_near", d, price[k], k)
        rows.append((int(end[j]), state, *(prot if prot is not None else (0, np.nan, -1)),
                     price[last_h] if last_h is not None else np.nan, price[last_l] if last_l is not None else np.nan))
    tl = pd.DataFrame(rows, columns=["end", "state", "prot_type", "prot_price", "prot_id", "last_high", "last_low"])
    return tl, pd.DataFrame(ev, columns=["j", "end", "kind", "dir", "level", "id", "state"])


# ------------------------------------------------------------------ sessions, regime, gaps
def session_frame(cfg, bars: dict) -> pd.DataFrame:
    """Per session, known at its open: previous day and week high/low, regime (previous close vs
    its 200-session SMA), opening gap in daily ATR, daily ATR."""
    m = bars["1m"]
    d = m.groupby("session").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
    d.index = pd.DatetimeIndex(d.index)
    wk = d.index.to_period("W")
    w = d.groupby(wk).agg(wh=("high", "max"), wl=("low", "min"))
    pw = w.shift(1)
    out = pd.DataFrame(index=d.index)
    out["PDH"], out["PDL"] = d["high"].shift(1), d["low"].shift(1)
    out["PWH"], out["PWL"] = pw.loc[wk, "wh"].to_numpy(), pw.loc[wk, "wl"].to_numpy()
    sma = d["close"].rolling(cfg["regime.daily_sma_sessions"]).mean()
    out["regime"] = np.sign(d["close"] - sma).shift(1).fillna(0).astype(int)
    pc = d["close"].shift(1)
    tr = np.maximum(d["high"] - d["low"], np.maximum((d["high"] - pc).abs(), (d["low"] - pc).abs()))
    n = cfg["controls.gap.atrd_length"]
    atrd = tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean().shift(1)
    g = (d["open"] - pc) / atrd
    th = cfg["controls.gap.threshold_atrd"]
    out["gap_state"] = np.where(g >= th, 1, np.where(g <= -th, -1, 0))
    out["sidx"] = np.arange(len(out))
    return out


# ------------------------------------------------------------------ levels
def _touch(side_px, pc, lo, hi, tol):
    """+1 support touched from above, -1 resistance touched from below, 0 none."""
    if pc > side_px + tol and lo <= side_px + tol:
        return 1
    if pc < side_px - tol and hi >= side_px - tol:
        return -1
    return 0


def level_events(cfg, bars: dict, raw: dict, sf: pd.DataFrame) -> pd.DataFrame:
    """Touch events of live levels (real and placebo), one row each, known at the 15m close."""
    a2 = cfg["a2.levels"]
    b = bars["15m"]
    end, close, atr = ns(b["end"]), b["close"].to_numpy(float), b["atr"].to_numpy(float)
    hi, lo = b["high"].to_numpy(float), b["low"].to_numpy(float)
    sess = pd.DatetimeIndex(b["session"])
    sidx = sf["sidx"].reindex(sess).to_numpy()
    sw = pd.concat([raw[r] for r in a2["swing_roles"]], ignore_index=True).sort_values("c", kind="stable")
    sw_c, sw_p, sw_tf = sw["c"].to_numpy(), sw["price"].to_numpy(float), sw["tf"].to_numpy()
    sw_sidx = sf["sidx"].reindex(pd.DatetimeIndex(pd.to_datetime(sw_c, utc=True).tz_convert(
        cfg["lock.tz"]).normalize().tz_localize(None))).to_numpy()
    age, look = a2["min_age_bars"], a2["lookback_sessions"]
    tolk, off, clear = a2["touch_tolerance_atr15"], a2["placebo_offset_atr15"], a2["placebo_clear_atr15"]
    live: list[dict] = []          # each: px, fam, kind, tf, src, placebo, born_sidx, born_j
    rows = []
    q = 0
    cur_s = None
    for j in range(1, len(end)):
        a = atr[j]
        s = sidx[j]
        if s != cur_s:                                   # new session: reference levels for it
            cur_s = s
            live = [L for L in live if L["fam"] != "REF"]
            r = sf.iloc[int(s)]
            if np.isfinite(a):
                for k in a2["reference"]:
                    if np.isfinite(r[k]):
                        live.append({"px": float(r[k]), "fam": "REF", "kind": k, "tf": "1d" if k[1] == "D" else "1w",
                                     "placebo": False, "born_j": j})
                        for sgn in (1, -1):
                            live.append({"px": float(r[k]) + sgn * off * a, "fam": "REF", "kind": k, "tf": "",
                                         "placebo": True, "born_j": j})
        if j >= age:
            while q < len(sw_c) and sw_c[q] <= end[j - age]:
                if np.isfinite(a):
                    live.append({"px": float(sw_p[q]), "fam": "SW", "kind": "swing", "tf": sw_tf[q],
                                 "placebo": False, "born_j": j, "born_sidx": sw_sidx[q]})
                    for sgn in (1, -1):
                        live.append({"px": float(sw_p[q]) + sgn * off * a, "fam": "SW", "kind": "swing", "tf": "",
                                     "placebo": True, "born_j": j, "born_sidx": sw_sidx[q]})
                q += 1
        live = [L for L in live if L["fam"] == "REF" or s - L["born_sidx"] < look]
        if not np.isfinite(a):
            continue
        tol = tolk * a
        pc = close[j - 1]
        hit = [(L, _touch(L["px"], pc, lo[j], hi[j], tol)) for L in live]
        hit = [(L, sd) for L, sd in hit if sd]
        if not hit:
            continue
        used = set()
        reals = [L["px"] for L in live if not L["placebo"]]
        for L, sd in hit:
            if id(L) in used:
                continue
            fam_mates = [M for M in live if M["fam"] == L["fam"] and M["placebo"] == L["placebo"]
                         and abs(M["px"] - L["px"]) <= a2["zone_merge_atr15"] * a]
            for M in fam_mates:
                used.add(id(M))
            if L["placebo"] and any(abs(L["px"] - x) <= clear * a for x in reals):
                continue
            px = float(np.mean([M["px"] for M in fam_mates]))
            rows.append({"j": j, "end": int(end[j]), "fam": L["fam"], "placebo": L["placebo"], "d": sd,
                         "level": px, "zone_size": len(fam_mates), "kinds": ",".join(sorted({M["kind"] for M in fam_mates})),
                         "tfs": ",".join(sorted({M["tf"] for M in fam_mates if M["tf"]})),
                         "age_bars": j - min(M["born_j"] for M in fam_mates), "atr15": a, "close": close[j],
                         "gap_through": bool((b["open"].iat[j] - px) * sd < 0)})
        live = [L for L in live if id(L) not in used]
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ context and plans
def annotate(cfg, ev: pd.DataFrame, bars: dict, tl1h: pd.DataFrame, tl4h: pd.DataFrame, s1h: pd.DataFrame,
             sint: pd.DataFrame, sf: pd.DataFrame, raw: dict, tz: str) -> pd.DataFrame:
    """Context labels at t (the touch close), H3 transition window to t1, Ledger B plan from t."""
    if ev.empty:
        return ev
    b = bars["15m"]
    j = ev["j"].to_numpy()
    ev = ev.copy()
    st1, st4 = tl1h["state"].to_numpy()[j], tl4h["state"].to_numpy()[j]
    dirn = {"bullish": 1, "bearish": -1, "neutral": 0}
    s1 = np.array([dirn[x] for x in st1]); s4 = np.array([dirn[x] for x in st4])
    ev["state_1h"], ev["state_4h"] = s1, s4
    ev["ctx_1h"] = np.where(s1 == 0, "neutral", np.where(s1 == ev["d"], "with", "counter"))
    ev["ctx_4h"] = np.where(s4 == 0, "neutral", np.where(s4 == ev["d"], "with", "counter"))
    w = cfg["a2.context.reversal_window_bars_1h"] * 4
    ch = np.sort(s1h.loc[s1h["kind"] == "CHoCH", "j"].to_numpy())
    ev["reversal_1h"] = (np.searchsorted(ch, j, "right") - np.searchsorted(ch, j - w, "right")) > 0
    tol = cfg["a2.levels.touch_tolerance_atr15"] * ev["atr15"].to_numpy()
    lh, ll = tl1h["last_high"].to_numpy()[j], tl1h["last_low"].to_numpy()[j]
    ev["external"] = (np.abs(ev["level"] - lh) <= tol) | (np.abs(ev["level"] - ll) <= tol)
    pp = tl1h["prot_price"].to_numpy()[j]
    ev["protected"] = np.abs(ev["level"] - pp) <= tol
    # H3: lower-timeframe structural transition (15m internal break in direction d) within the window;
    # `sint` is the structure_pass of the a2.transition.ltf_definition internal swings
    k = cfg["a2.transition.ltf_window_bars_15m"]
    ev["j1"] = j + k
    ib = sint[sint["kind"] == cfg["a2.transition.ltf_kind"]]
    by_dir = {d: np.sort(ib.loc[ib["dir"] == d, "j"].to_numpy()) for d in (1, -1)}
    ev["ltf_break"] = [bool(np.any((by_dir[d] > a) & (by_dir[d] <= a + k))) for a, d in zip(j, ev["d"])]
    sess = b["session"].to_numpy()
    jj = np.minimum(j + k, len(b) - 1)
    ev["t1_same_session"] = (sess[jj] == sess[j]) & (j + k < len(b))
    ev["end1"] = ns(b["end"])[jj]
    # matching keys
    t = pd.to_datetime(ev["end"].to_numpy(), utc=True).tz_convert(tz)
    s = pd.DatetimeIndex(sess[j])
    ev["session"] = s
    ev["year"], ev["weekday"] = t.year, t.weekday
    ev["year_band"] = (t.year - cfg["a2.matching.first_year"]) // cfg["a2.matching.year_band"]
    ev["tod_bucket"] = ((t.hour * 60 + t.minute) - (9 * 60 + 30)) // cfg["controls.tod_bucket_min"]
    ev["regime"] = sf["regime"].reindex(s).to_numpy()
    ev["gap_state"] = sf["gap_state"].reindex(s).to_numpy()
    atr = b["atr"].to_numpy(float)
    nlb = cfg["controls.atr_pct_lookback_sessions"] * 26
    ev["atr_pct"] = [float((atr[max(0, a - nlb):a] < atr[a]).mean() * 100) if a > 0 else np.nan for a in j]
    ev["atr_bin"] = (ev["atr_pct"] // cfg["controls.atr_pct_bin"]).clip(upper=100 // cfg["controls.atr_pct_bin"] - 1)
    # Ledger B plan from the close at t: invalidation beyond the level, target the nearest opposing real level >= 1R
    buf = cfg["a2.levels.stop_buffer_atr15"] * ev["atr15"].to_numpy()
    d = ev["d"].to_numpy()
    stop = ev["level"].to_numpy() - d * buf
    risk = np.abs(ev["close"].to_numpy() - stop)
    rr = cfg["a2.levels.min_reward_risk"]
    end15 = ns(b["end"])
    sw = pd.concat([raw[r] for r in cfg["a2.levels.swing_roles"]], ignore_index=True)
    sw_j = np.searchsorted(end15, sw["c"].to_numpy(), "left")          # first 15m close at or after c
    sw_px = sw["price"].to_numpy(float)
    look = 26 * cfg["a2.levels.lookback_sessions"]
    refs = sf[cfg["a2.levels.reference"]].reindex(ev["session"]).to_numpy(float)
    tg, fb = [], []
    cl = ev["close"].to_numpy(float)
    for i in range(len(ev)):
        cand = np.r_[sw_px[(sw_j <= j[i]) & (sw_j > j[i] - look)], refs[i][np.isfinite(refs[i])]]
        ahead = cand[(cand - cl[i]) * d[i] >= rr * risk[i]]
        if len(ahead):
            tg.append(float(ahead[np.argmin(np.abs(ahead - cl[i]))])); fb.append(False)
        else:
            tg.append(float(cl[i] + d[i] * rr * risk[i])); fb.append(True)
    ev["stop"], ev["target"], ev["target_fallback_1r"] = stop, tg, fb
    ev["risk_atr15"] = risk / ev["atr15"].to_numpy()
    ev["invalid_at_t"] = (ev["close"].to_numpy() - ev["level"].to_numpy()) * d < 0   # closed beyond the level: no Ledger B entry
    return ev
