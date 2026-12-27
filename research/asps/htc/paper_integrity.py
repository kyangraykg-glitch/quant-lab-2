"""Recording-integrity checks for the HTC paper observation (owner decision A-13, 2026-12-27).

It never changes a strategy rule, a saved bar or a recorded observation.

  incomplete bar     never saved: fetch_paper.py keeps only bars of sessions that closed at least settle_minutes ago; what is
                     left out is requested again on the next run
  missing bar        recording is refused and logged
  saved bar changed  each session's saved prices have a committed fingerprint (bar_digests.csv, no prices). If the saved bars
                     no longer match it, recording is refused and logged. The fingerprint is never replaced
  provider revision  fetch_paper.py --recheck asks again for recent sessions (allocation_amendment_10) and compares. The bars first saved stay in use;
                     the difference is logged and shown on every run until the owner resolves it

An owner decision on a logged discrepancy goes in integrity_resolutions.json as {"id": ..., "decision": ..., "date": ...}.
Whether the provider ever returns incomplete or later-revised bars is not known; these checks do not assume that it does not."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import htc

HERE = Path(__file__).resolve().parent
B = htc.B
CFG = json.loads((HERE / "paper_integrity.json").read_text())
BAR = pd.Timedelta(minutes=CFG["bar_minutes"])
SETTLE = pd.Timedelta(minutes=CFG["settle_minutes"])
OHLC = ["open", "high", "low", "close"]
DATA = htc.ASPS / "dev/data/cache/paper"
EV = HERE / "evidence/paper"
FREEZES = (HERE / "htc2_freeze.sha256", HERE / "paper_tools.sha256")


class IntegrityError(RuntimeError):
    pass


# ---------------------------------------------------------------- final bars only
def settled_cutoff(now):
    """Close of the latest session that closed at least SETTLE ago."""
    now = pd.Timestamp(now).tz_convert(B.TZ)
    s = B.sessions((now - pd.Timedelta(days=14)).date(), now.date())
    done = s["close"][s["close"] + SETTLE <= now]
    if len(done) == 0:
        raise IntegrityError("no settled session")
    return done.iloc[-1]


def keep_final(df, now):
    """Drop every bar that had not ended by the last settled close."""
    return df[df.index + BAR <= settled_cutoff(now)]


# ---------------------------------------------------------------- saved bars
def load_saved(sym, data=None):
    files = sorted((data or DATA).glob(f"{sym}_sip_raw_30m_*.parquet"))
    if not files:
        raise IntegrityError(f"no paper bars for {sym}")
    x = pd.concat([pd.read_parquet(p) for p in files]).sort_index()
    x.index = pd.DatetimeIndex(x.index).tz_convert(B.TZ)
    if x.index.duplicated().any():
        raise IntegrityError(f"{sym}: overlapping paper bar files")
    return x


def digest(g):
    """Fingerprint of one session's prices, by bar start. Holds no price."""
    t = pd.DatetimeIndex(g.index).tz_convert("UTC").as_unit("ns").asi8
    txt = ";".join(f"{a}:" + ",".join(f"{v:.6f}" for v in row) for a, row in zip(t, g[OHLC].to_numpy(float)))
    return hashlib.sha256(txt.encode()).hexdigest()


def scan_saved(sym, x, sess):
    """(issues, digests by session) for every session in sess."""
    r = B.rth30(x, sess)
    want = B.expected_slots(sess)
    issues, dig = [], {}
    by = dict(list(r.groupby("session")))
    for d in sess.index:
        day, g = str(d.date()), by.get(d)
        have = 0 if g is None else int(g.loc[g["aligned"], "slot"].nunique())
        if have != int(want[d]) or len(g) != have:
            issues.append(dict(id=f"missing_bars:{sym}:{day}:{have}of{int(want[d])}", kind="missing_bars", sym=sym, session=day))
            continue
        v = g[OHLC].to_numpy(float)
        if not (np.isfinite(v).all() and (v > 0).all() and (v[:, 1] >= v.max(1)).all() and (v[:, 2] <= v.min(1)).all()):
            issues.append(dict(id=f"bad_prices:{sym}:{day}", kind="bad_prices", sym=sym, session=day))
            continue
        dig[day] = digest(g)
    return issues, dig


# ---------------------------------------------------------------- log and owner decisions
def read_log(ev=None):
    p = (ev or EV) / "integrity_log.jsonl"
    return [json.loads(ln) for ln in p.read_text().splitlines()] if p.exists() else []


def log_issues(issues, ev=None):
    """Append issues not yet logged. The log is append-only."""
    ev = ev or EV
    ev.mkdir(parents=True, exist_ok=True)
    seen = {r["id"] for r in read_log(ev)}
    with open(ev / "integrity_log.jsonl", "a") as f:
        for i in issues:
            if i["id"] not in seen:
                f.write(json.dumps({**i, "utc": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")}) + "\n")
                seen.add(i["id"])


def resolved(ev=None):
    p = (ev or EV) / "integrity_resolutions.json"
    rows = json.loads(p.read_text()) if p.exists() else []
    return {r["id"] for r in rows if r.get("decision") and r.get("date")}


def open_revisions(ev=None):
    done = resolved(ev)
    return [r["id"] for r in read_log(ev) if r["kind"] == "provider_revision" and r["id"] not in done]


def verify_files(lists=FREEZES):
    for lst in lists:
        for ln in lst.read_text().splitlines():
            want, name = ln.split()
            if hashlib.sha256((lst.parent / name).read_bytes()).hexdigest() != want:
                raise IntegrityError(f"{name} differs from {lst.name}; recording refused")


# ---------------------------------------------------------------- before every run
def preflight(asof, cfg, now=None, data=None, ev=None, lists=FREEZES):
    """Refuse to record unless code, bars and fingerprints are intact through asof. Returns unresolved provider revisions."""
    ev = ev or EV
    verify_files(lists)
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    sess = B.sessions(cfg["warmup_first_session"], asof)
    if len(sess) == 0 or sess.index[-1] != pd.Timestamp(asof):
        raise IntegrityError(f"{asof} is not a trading session")
    if sess["close"].iloc[-1] + SETTLE > now:
        raise IntegrityError(f"{asof} closed less than {CFG['settle_minutes']} minutes ago; nothing recorded")
    f = ev / "bar_digests.csv"
    old = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["sym", "session", "sha256"])
    known = {(a, b): c for a, b, c in old.itertuples(index=False)}
    issues, new = [], []
    for sym in cfg["instruments"]:
        bad, dig = scan_saved(sym, load_saved(sym, data), sess)
        issues += bad
        for day, h in dig.items():
            k = known.get((sym, day))
            if k is None:
                new.append((sym, day, h))
            elif k != h:
                issues.append(dict(id=f"saved_bar_changed:{sym}:{day}:{h[:12]}", kind="saved_bar_changed", sym=sym, session=day))
    log_issues(issues, ev)
    left = [i["id"] for i in issues if i["id"] not in resolved(ev)]
    if left:
        raise IntegrityError(f"{len(left)} unresolved bar problem(s), nothing recorded: {', '.join(left[:5])}")
    if new:
        ev.mkdir(parents=True, exist_ok=True)
        pd.concat([old, pd.DataFrame(new, columns=old.columns)]).to_csv(f, index=False)
    return open_revisions(ev)


# ---------------------------------------------------------------- provider revisions
def compare(sym, saved, again, sess):
    """Issues where a repeated request differs from the saved regular-session prices. Saved bars are never changed."""
    a, b = B.rth30(saved, sess), B.rth30(again, sess)
    out = []
    for d in sess.index:
        x, y = a.loc[a["session"] == d, OHLC], b.loc[b["session"] == d, OHLC]
        if len(x) == 0:
            continue                                    # nothing saved to compare; preflight reports missing bars
        if digest(x) == digest(y):
            continue
        j = x.join(y, how="outer", rsuffix="_again")
        diff = j[OHLC].to_numpy(float) - j[[c + "_again" for c in OHLC]].to_numpy(float)
        n = int((~(np.abs(diff) < 5e-7)).any(axis=1).sum())
        big = None if np.isnan(diff).all() else float(np.nanmax(np.abs(diff)))
        out.append(dict(id=f"provider_revision:{sym}:{d.date()}:{digest(y)[:12]}", kind="provider_revision", sym=sym,
                        session=str(d.date()), bars_differing=n, largest_price_difference=big))
    return out
