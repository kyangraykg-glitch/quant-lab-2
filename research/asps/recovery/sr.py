"""Structural Recovery (SR_SPEC.md): daily control, recovery trigger, significant areas, plan. Execution is the frozen
htc.simulate engine. Written for the bullish side; the bearish side runs on the price mirror (mirror())."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd

import htc

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "sr_contract.json").read_text())
F = P["fractal"]


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def mirror(I):
    """Price-negated instrument: a short in I is a long in mirror(I). Dividends are paid, not received."""
    def neg(x):
        return x.assign(open=-x["open"], high=-x["low"], low=-x["high"], close=-x["close"])
    return dataclasses.replace(I, b30=neg(I.b30), tf={k: neg(v) for k, v in I.tf.items()}, d=neg(I.d), divs={k: -v for k, v in I.divs.items()})


# ===================================================================== daily control
def control(d, disc):
    """State after each daily close: st (+1 bullish, -1 bearish, 0 unknown), the protected extreme (session, price), the
    level whose break confirmed the current leg, and the first session of the current discontinuity-free segment."""
    h, l, c = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    n = len(c)
    st, ps, pp, bl, seg = np.zeros(n, int), np.full(n, -1), np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, int)
    cuts = set(disc)
    x0, state, p, brk, b0, SH, SL = 0, 0, None, np.nan, 0, [], []
    for i in range(n):
        if i in cuts:
            x0, state, p, brk, SH, SL = i, 0, None, np.nan, [], []
        seg[i] = x0
        k = i - F                                                   # the swing confirmed by this close
        if k - F >= x0 and np.isfinite(h[k - F:i + 1]).all():
            if h[k] > h[k - F:k].max() and h[k] >= h[k + 1:i + 1].max():
                SH.append(k)
            if l[k] < l[k - F:k].min() and l[k] <= l[k + 1:i + 1].min():
                SL.append(k)
        if np.isfinite(c[i]):
            lo = lambda a: a + int(np.nanargmin(l[a:i + 1]))        # noqa: E731
            hi = lambda a: a + int(np.nanargmax(h[a:i + 1]))        # noqa: E731
            if state == 0:
                if SL and c[i] < l[SL[-1]]:
                    state, brk, p, b0 = -1, l[SL[-1]], hi(SL[-1] + 1), i
                elif SH and c[i] > h[SH[-1]]:
                    state, brk, p, b0 = 1, h[SH[-1]], lo(SH[-1] + 1), i
            elif state == -1:
                ref = [k for k in SL if k >= b0]
                if c[i] > h[p]:                                     # change of control
                    state, brk, p, b0 = 1, h[p], lo(p), i
                elif ref:
                    r = min(ref, key=lambda k: l[k])
                    if c[i] < l[r]:                                 # trend-aligned break
                        brk, p, b0 = l[r], hi(r + 1), i
            else:
                ref = [k for k in SH if k >= b0]
                if c[i] < l[p]:
                    state, brk, p, b0 = -1, l[p], hi(p), i
                elif ref:
                    r = max(ref, key=lambda k: h[k])
                    if c[i] > h[r]:
                        brk, p, b0 = h[r], lo(r + 1), i
        st[i] = state
        if state:
            ps[i], pp[i], bl[i] = p, (h[p] if state == -1 else l[p]), brk
    return dict(st=st, ps=ps, pp=pp, brk=bl, seg=seg)


# ===================================================================== significant areas
def areas(I, sw, dd, x0, ph, brk, A):
    """Significant areas known at the close of session dd: (low edge, high edge). sw = (swing highs, swing lows)."""
    h, l = I._dh, I._dl
    a0 = max(dd - P["area_lookback_sessions"] + 1, x0 + F)
    pts = [(h[k], 1) for k in sw[0] if a0 <= k <= dd - F] + [(l[k], 1) for k in sw[1] if a0 <= k <= dd - F]
    pts = sorted(pts + [(ph, P["area_min_swings"]), (brk, P["area_min_swings"])])
    out, cur, w = [], [], 0
    for x, m in pts:
        if cur and x - cur[0] > P["area_merge_atr"] * A:
            if w >= P["area_min_swings"]:
                out.append((cur[0], cur[-1]))
            cur, w = [], 0
        cur.append(x)
        w += m
    if w >= P["area_min_swings"]:
        out.append((cur[0], cur[-1]))
    return out


# ===================================================================== scan
def prepare(I):
    I._dh, I._dl = I.d["high"].to_numpy(float), I.d["low"].to_numpy(float)
    I._ctl = control(I.d, I.disc)
    I._dsw = tuple(np.flatnonzero(x) for x in htc.fractals(np.nan_to_num(I._dh, nan=-np.inf), np.nan_to_num(I._dl, nan=np.inf), F))
    I._d20 = ema(I.d["close"].ffill().to_numpy(float), 20)
    c = I.b30["close"].to_numpy(float)
    I._e30 = tuple(ema(c, n) for n in (5, 9, 20))
    b = I.b30
    I._sw30 = tuple(np.flatnonzero(x) for x in htc.fractals(b["high"].to_numpy(float), b["low"].to_numpy(float), F))
    return I


def scan(I):
    """Walk completed 30m bars in bearish control. Everything in a row is known when bar j closes.
      events  first close above the structural lower high K for each decline low (kind 'recovery'); first close above an
              ordinary lower high while K is unbroken (kind 'bounce')
      ready   every bar with a K that no close has broken since L (controls only)
    Also counts bars of declines without a K (single leg)."""
    b = I.b30
    h, l, c, s_, t1 = (b[k].to_numpy() for k in ("high", "low", "close", "s", "t1"))
    sh = I._sw30[0]
    ctl, atr = I._ctl, I.atr
    first = {}
    for j, s in enumerate(s_):
        first.setdefault(int(s), j)
    ev, rd = [], []
    key, PHj, L, Lj, done, bounced, attempt, nok = None, -1, np.inf, -1, False, False, 0, set()
    hadk = set()
    for j in range(len(b)):
        s = int(s_[j])
        dd = s - 1
        if dd < 0 or ctl["st"][dd] != -1:
            key = None
            continue
        A, PH = atr[dd], float(ctl["pp"][dd])
        if key != (int(ctl["ps"][dd]), PH):                         # new decline, or PH moved down
            key = (int(ctl["ps"][dd]), PH)
            a = first[key[0]]
            PHj = a + int(np.argmax(h[a:j] == PH))
            L, Lj, done, bounced, attempt = np.inf, -1, False, False, 0
            if j > PHj + 1:                                         # the decline so far sets the low only
                Lj = PHj + 1 + int(np.argmin(l[PHj + 1:j]))
                L = l[Lj]
        if l[j] < L:
            L, Lj, done, bounced = l[j], j, False, False
        if done or j == Lj or not np.isfinite(A):                   # the trigger bar comes after the low bar
            continue
        q = sh[np.searchsorted(sh, PHj, "right"):np.searchsorted(sh, j - F, "right")]
        q = q[h[q] < PH]
        pre = q[(q < Lj) & (h[q] - L >= P["leg_min_atr"] * A)]
        if len(pre) == 0:
            if key not in hadk:
                nok.add(key)
            continue
        nok.discard(key)
        hadk.add(key)
        k = int(pre[-1])
        K = h[k]
        if j - 1 > Lj and c[Lj + 1:j].max() > K:                    # already broken since L (e.g. before control turned)
            done = True
            continue
        rec = dict(j=j, trig_end=int(t1[j]), s=s, PH=PH, PH_s=key[0], PHj=PHj, L=float(L), Lj=Lj, K=float(K), Kj=k, brk=float(ctl["brk"][dd]),
                   seg=int(ctl["seg"][dd]), atr=float(A), close=float(c[j]), stop=float(L - P["stop_buf_atr"] * A), attempt=attempt,
                   bounce=(c[j] - L) / A, depth=(PH - L) / A, since_low=s - int(s_[Lj]), vol=A / abs(c[j]), d20=(c[j] - I._d20[dd]) / A,
                   leg=(K - L) / A)
        if c[j] > K:
            done = True
            attempt += 1
            ev.append({**rec, "kind": "recovery"})
            continue
        if not bounced and len(q) and q[-1] != k and c[j] > h[q[-1]]:
            bounced = True
            ev.append({**rec, "kind": "bounce"})
        rd.append(rec)
    I._single_leg = len(nok)
    return pd.DataFrame(ev), pd.DataFrame(rd)


def blocked(I, r):
    """Reasons a bar cannot give a signal (trades and controls alike), before any price check."""
    s = int(r["s"])
    if I.reserved[s]:
        return "reserved_session"
    if s < P["warmup_sessions"]:
        return "warm_up"
    if any(s - P["disc_quiet_sessions"] < x <= s for x in I.disc):
        return "discontinuity"
    return ""


def plan(I, r, late=0):
    """Entry checks and targets. Areas come from swings confirmed by the prior session; the fill is the next bar's open."""
    b = I.b30
    e = int(r["j"]) + 1 + late
    out = dict(r)
    if e >= len(b):
        return {**out, "status": "no_entry_bar"}
    es, o = int(b["s"].iat[e]), float(b["open"].iat[e])
    fill = o + htc.P["entry_slip"]
    risk = fill - r["stop"]
    out.update(e=e, es=es, fill=fill, risk=risk, risk_atr=risk / r["atr"])
    if es in I.disc:
        return {**out, "status": "discontinuity_at_entry"}
    if o <= r["stop"]:
        return {**out, "status": "gap_below_stop"}
    if o >= r["PH"]:
        return {**out, "status": "gap_above_PH"}
    ar = areas(I, I._dsw, int(r["s"]) - 1, int(r["seg"]), r["PH"], r["brk"], r["atr"])
    near = [a for a, _ in ar if fill < a <= r["PH"]]
    ok = [a for a in near + [r["PH"]] if a - fill >= P["reward_min_R"] * risk]
    if not ok:
        return {**out, "status": "reward_below_1R"}
    t1 = min(ok)
    T2 = r["PH"] + (r["PH"] - r["L"])
    out.update(status="ok", T1=t1, T1_R=(t1 - fill) / risk, T2=T2, T2_R=(T2 - fill) / risk, t1_is_PH=t1 == r["PH"], obstacle=min(near + [np.inf]) < t1)
    return out


def tags(I, r):
    """Descriptive market reading at the trigger; never used to accept or reject."""
    b = I.b30
    h, l, c, s_ = (b[k].to_numpy() for k in ("high", "low", "close", "s"))
    j, Lj, Kj, PHj, L, A = int(r["j"]), int(r["Lj"]), int(r["Kj"]), int(r["PHj"]), r["L"], r["atr"]
    Ls = int(s_[Lj])
    ar = areas(I, I._dsw, Ls - 1, int(r["seg"]), r["PH"], r["brk"], A)             # areas known before the low formed
    sl = I._sw30[1]
    sl = sl[(sl > Lj) & (sl + F <= j)]
    line = r["PH"] + (r["K"] - r["PH"]) * (np.arange(Lj + 1, j + 1) - PHj) / (Kj - PHj)
    above = np.flatnonzero(c[Lj + 1:j + 1] > line)
    L2 = PHj + int(np.argmin(l[PHj:Kj + 1]))                                      # low before K; its own leg starts at the prior swing
    sh = I._sw30[0]
    pre = sh[(sh > PHj) & (sh < L2)]
    prior = (h[pre[-1]] if len(pre) else r["PH"]) - l[L2]
    e5, e9, e20 = (x[j] for x in I._e30)
    return dict(at_area=any(lo - 0.5 * A <= L <= hi + 0.5 * A for lo, hi in ar), higher_low=bool(len(sl)), leg_shrink=bool(r["K"] - L < prior),
                ema_up=bool(e5 > e9 > e20), ema_d20=r["d20"], tl_lead=int(j - (Lj + 1 + above[0])) if len(above) else 0, ext_atr=(r["close"] - r["K"]) / A)


# ===================================================================== execution (frozen engine)
def run(I, r, geo=None, stock=True):
    """One trade or control through htc.simulate. geo = (risk in ATR, T1 in R, T2 in R); a real trade uses its own levels."""
    g = geo or (r["risk_atr"], r["T1_R"], r["T2_R"])
    t = htc.simulate(I, dict(sym=I.sym, trig_end=int(r["entry_after"]), atr=float(r["atr"])), control=g)
    if t["status"] != "trade":
        return None
    x = P["stock_extra_cost_round_trip"] * abs(t["fill"]) / t["risk"] if stock else 0.0
    t["R"] -= x
    t["cost_R"] += x
    return t
