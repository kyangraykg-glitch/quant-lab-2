"""Prospective signal logger for frozen Strategy V2_6 (protocol: docs/strategy_v2_prospective_protocol.md).

Run once per session after the close:  python scripts/strategy_v2_prospective.py
Fetches SPY and QQQ 1-minute bars from 2026-12-07 (never earlier: the legacy window stays locked), rebuilds
bars, runs the frozen engine unchanged and appends new events to results/prospective/v2_events.jsonl.
No trading logic lives here; no orders are sent."""
from __future__ import annotations

import hashlib
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab2.calendar import sessions as xsessions  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from scripts import strategy_v2 as S  # noqa: E402
from strategy import engine as G  # noqa: E402
from strategy import engine_v2 as V  # noqa: E402

ROOT = c5.ROOT
START = pd.Timestamp("2026-12-07")              # first session after the locked legacy window (ends 2026-12-04)
HOLDOUT_END = pd.Timestamp("2026-12-04")
WARMUP_SESSIONS = 20
DIR = ROOT / "results" / "prospective"
EVENTS, RUNS, SUMMARY = DIR / "v2_events.jsonl", DIR / "v2_runs.jsonl", DIR / "v2_summary.json"
PROTOCOL = "docs/strategy_v2_prospective_protocol.md"
TZ = "America/New_York"


def fetch(cfg, sym, start, end):
    """Alpaca SIP minutes in [start, end) UTC. Refuses anything that would touch the locked window."""
    if start.tz_convert(TZ).normalize().tz_localize(None) <= HOLDOUT_END:
        raise SystemExit("Refused: prospective requests must start after 2026-12-04.")
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    import os
    cl = StockHistoricalDataClient(os.environ["ALPACA_API_KEY"], os.environ["ALPACA_API_SECRET"])
    req = StockBarsRequest(symbol_or_symbols=sym, timeframe=TimeFrame(1, TimeFrameUnit.Minute), start=start.to_pydatetime(),
                           end=end.to_pydatetime(), adjustment=Adjustment(cfg["data.adjustment"]), feed=DataFeed(cfg["data.feed"]))
    df = cl.get_stock_bars(req).df
    df = df.xs(sym, level="symbol") if isinstance(df.index, pd.MultiIndex) else df
    df = df[["open", "high", "low", "close", "volume"]].astype(float)
    df.index = pd.DatetimeIndex(df.index).tz_convert("UTC").as_unit("ns")
    return df[~df.index.duplicated()].sort_index()


def pad(m, n_sess=3):
    """Minute arrays plus n_sess flat synthetic sessions after the last real minute, so entries whose holding
    period is incomplete can be simulated; their exits fall in the padding and are discarded (status open).
    Entries need a fill in their own real session, so no entry can come from the padding."""
    last_t, px = int(m["t"][-1]), float(m["close"][-1])
    k = 390
    ts = np.concatenate([last_t + (q + 1) * 86400 * 10**9 + np.arange(k) * 60 * 10**9 for q in range(n_sess)])
    n0, ns = len(m["t"]), len(m["su"])
    su = m["su"].append(pd.DatetimeIndex([m["su"][-1] + pd.Timedelta(days=100 + q) for q in range(n_sess)]))
    out = {"t": np.r_[m["t"], ts], "sid": np.r_[m["sid"], np.repeat(np.arange(ns, ns + n_sess), k)], "su": su,
           "flat": np.r_[m["flat"], n0 + np.arange(n_sess) * k + k - 6]}
    for f in ("open", "high", "low", "close"):
        out[f] = np.r_[m[f], np.full(len(ts), px)]
    return out


def _read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def _append(path, rows):
    with path.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


def _clean(r):
    keep = ("opp", "instrument", "fam", "gradeA", "condition", "area", "area_strength", "setup_note", "target_area", "session",
            "t", "fill", "stop", "risk", "target", "target_R", "atr", "mode", "trigger_close", "T", "I", "duplicate", "j")
    return {k: (r[k].item() if hasattr(r[k], "item") else r[k]) for k in keep if k in r}


def main(now=None) -> int:
    DIR.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now("UTC") if now is None else now
    run = {"run_utc": now.isoformat(), "protocol_sha256": hashlib.sha256((ROOT / PROTOCOL).read_bytes()).hexdigest(), "errors": []}
    if any(S.sha(f) != h.split()[0] for f, h in ((x.split("  ")[1].strip(), x) for x in (ROOT / "results" / "strategy_v2_rules.sha256").read_text().splitlines())):
        run["errors"].append("frozen V2 files changed: refused")
        _append(RUNS, [run])
        return 1
    R, cfg = S.rules(), c5.load()
    fz = S.ledger()["frozen"]
    kc = R["configurations"][fz["config"]]
    sess = xsessions(START, now.tz_convert(TZ).date(), data.base_cfg(cfg)["session"]["calendar"], TZ)
    sess = sess[sess["close"] + pd.Timedelta(minutes=20) <= now.tz_convert(TZ)]          # completed sessions only
    run["last_session"] = str(sess.index[-1].date()) if len(sess) else None
    if len(sess) < 5:                                                    # the Lab 5 classifier needs 5 4h bars
        run["note"] = "insufficient history (< 5 completed sessions): nothing evaluated"
        _append(RUNS, [run])
        return 0
    official = sess.index[WARMUP_SESSIONS] if len(sess) > WARMUP_SESSIONS else None
    seen = {}
    for e in _read(EVENTS):
        seen[(e["opp"], e["t"], e["instrument"])] = e
    new = []
    for sym in R["instruments"]:
        try:
            m = fetch(cfg, sym, sess["open"].iloc[0].tz_convert("UTC") - pd.Timedelta(minutes=1), sess["close"].iloc[-1].tz_convert("UTC"))
            bars = data.build_bars(cfg, m, sess)
            have = set(pd.unique(bars["1m"]["session"]))
            run.setdefault("missing_sessions", {})[sym] = [str(d.date()) for d in sess.index if d not in have]
            run.setdefault("low_coverage_15m", {})[sym] = int(bars["15m"]["low_coverage"].sum())
            X = V.context(R, cfg, bars, sess)
            mm = G.minute_arrays(bars, sess, R)
            real_last = int(mm["t"][-1])
            tr, lg = V.run(R, X, pad(mm), V.opportunities(R, X), kc, np.ones(len(X["cx"]), bool))
            rows = []
            if len(tr):
                tr = tr[(tr["fam"].isin(["A", "B"])) & (tr["d"] == 1)]
                for r in tr.to_dict("records"):                    # an exit in the padding = still open: exit discarded
                    rows.append(("signal_closed" if r["exit_t"] <= real_last else "signal_open", r))
            cx = X["cx"]
            for kind, r in rows:
                r["instrument"] = sym
                key = (r["opp"], int(r["t"]), sym)
                ev = {"event": kind, **_clean(r), "recorded_utc": now.isoformat(),
                      "record_delay_hours": round((now.value - int(r["t"])) / 3.6e12, 1),
                      "warmup": official is None or pd.Timestamp(r["session"]) < official,
                      "ema15_raw_alignment": int(cx["al15"].iat[r["j"]]), "ema15_state": cx["st15"].iat[r["j"]],
                      "ema1h_raw_alignment": int(cx["al1h"].iat[r["j"]]), "ema1h_state": cx["ema1h"].iat[r["j"]],
                      "structure_1h": cx["st1h"].iat[r["j"]], "structure_4h": cx["st4h"].iat[r["j"]],
                      "target_1R": r["fill"] + r["risk"]}
                ev["late_record"] = ev["record_delay_hours"] > 24
                if kind == "signal_closed":
                    net1 = r["R"] - 0.02 / r["risk"]
                    ev.update({"exit": r["exit"], "exit_t": int(r["exit_t"]), "why": r["why"], "R_gross": r["R"], "mfe_R": r["mfe_R"],
                               "mae_R": r["mae_R"], "cost_R_base": 0.02 / r["risk"], "net_R_base": net1, "net_R_2x": r["R"] - 0.04 / r["risk"]})
                prev = seen.get(key)
                if prev is None or (prev["event"] == "signal_open" and kind == "signal_closed"):
                    if prev is not None:                                   # the first record decides lateness
                        ev["late_record"], ev["first_recorded_utc"] = prev["late_record"], prev.get("first_recorded_utc", prev["recorded_utc"])
                    if prev is not None and any(abs(prev[k] - ev[k]) > 1e-6 for k in ("fill", "stop", "target")):
                        ev["event"] = "signal_changed"
                    new.append(ev)
                    seen[key] = ev
                elif any(abs(prev[k] - ev[k]) > 1e-6 for k in ("fill", "stop", "target")) or (kind == "signal_closed" and abs(prev.get("R_gross", 0) - ev["R_gross"]) > 1e-6):
                    new.append({**ev, "event": "signal_changed", "previous": {k: prev.get(k) for k in ("fill", "stop", "target", "R_gross")}})
                    seen[key] = ev
        except Exception as ex:                                    # operational failure: recorded, never hidden
            run["errors"].append(f"{sym}: {ex!r}"[:500])
            run.setdefault("trace", []).append(traceback.format_exc()[-1500:])
    _append(EVENTS, new)
    run["new_events"] = len(new)
    _append(RUNS, [run])
    summarize(R)
    print(json.dumps({k: run.get(k) for k in ("last_session", "new_events", "errors", "missing_sessions")}, default=str))
    return 0 if not run["errors"] else 1


def summarize(R):
    ev = _read(EVENTS)
    last = {}
    for e in ev:
        last[(e["opp"], e["t"], e["instrument"])] = e
    cl = pd.DataFrame([e for e in last.values() if e["event"] in ("signal_closed", "signal_changed") and "R_gross" in e])
    out = {"updated_utc": pd.Timestamp.now("UTC").isoformat(), "open_signals": sum(e["event"] == "signal_open" for e in last.values()),
           "warmup_signals": int(cl["warmup"].sum()) if len(cl) else 0, "changed_events": sum(e["event"] == "signal_changed" for e in ev)}
    if len(cl):
        d = cl[~cl["warmup"] & ~cl["duplicate"].astype(bool)].rename(columns={"R_gross": "R"}).assign(extra_cost=0.0)
        out["distinct_closed_trades"] = int(len(d))
        out["checkpoint"] = ("formal review" if len(d) >= 200 else "checkpoint 50" if len(d) >= 50 else "checkpoint 25" if len(d) >= 25 else "collecting")
        if len(d):
            d["cell"] = d["fam"] + "_long"
            d["grade"] = np.where(d["gradeA"], "A", "acceptable")
            out["setup_level"] = {"base": S.metrics(R, d, 1.0, len(d) >= 10), "x2": S.metrics(R, d, 2.0, len(d) >= 10)}
            out["portfolio_level"] = S.portfolio(R, d) if len(d) >= 2 else None
            out["groups_x2"] = {g: {str(k): S.metrics(R, v, 2.0, False) for k, v in d.groupby(col)}
                                for g, col in (("family", "fam"), ("grade", "grade"), ("condition", "condition"), ("instrument", "instrument"), ("late_record", "late_record"))}
    SUMMARY.write_text(json.dumps(out, indent=1, default=str) + "\n")


if __name__ == "__main__":
    sys.exit(main())
