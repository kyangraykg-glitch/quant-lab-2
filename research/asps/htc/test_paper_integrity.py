"""Recording-integrity tests. Every bar here is invented; nothing is requested and no real evidence folder is touched."""
import json
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import htc
import paper_integrity as PI

sys.path.insert(0, str(htc.ASPS / "data_expansion"))
import fetch_paper as FP  # noqa: E402
import gate  # noqa: E402

TZ = htc.B.TZ
PRE = PI.preflight
CFG = {"instruments": ["SPY", "QQQ"], "warmup_first_session": "2027-01-04"}


def ts(x):
    return pd.Timestamp(x, tz=TZ)


def bars(first, last, bump=None):
    """Invented 30-minute bars, 04:00-20:00 New York time on every session, including outside regular hours."""
    idx = [ts(f"{d.date()} 04:00") + pd.Timedelta(minutes=30 * k) for d in htc.B.sessions(first, last).index for k in range(32)]
    p = 100 + 0.01 * np.arange(len(idx))
    df = pd.DataFrame({"open": p, "high": p + .2, "low": p - .2, "close": p + .1, "volume": 1e3, "trade_count": 9., "vwap": p},
                      index=pd.DatetimeIndex(idx).as_unit("ns"))
    df.index.name = "start"
    if bump:
        df.loc[ts(bump), ["high", "close"]] += .5
    return df


class Client:
    """Stands in for the data provider: gives every bar that has STARTED by the requested end, so the last may be unfinished."""
    def __init__(self, df):
        self.df, self.calls = df, []

    def get_stock_bars(self, r):
        lo, hi = (pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t) for t in (r.start, r.end))
        self.calls.append((r.symbol_or_symbols, lo.tz_convert(TZ), hi.tz_convert(TZ)))
        g = self.df[(self.df.index >= lo) & (self.df.index <= hi)]
        return types.SimpleNamespace(df=pd.concat({r.symbol_or_symbols: g}, names=["symbol", "timestamp"]) if len(g) else g)


@pytest.fixture
def box(tmp_path, monkeypatch):
    monkeypatch.setattr(FP, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(PI, "DATA", tmp_path / "cache")
    monkeypatch.setattr(PI, "EV", tmp_path / "ev")
    monkeypatch.setattr(FP, "log", lambda **k: None)
    monkeypatch.setattr(FP.time, "sleep", lambda s: None)
    return tmp_path


def saved(box, first="2027-01-04", last="2027-01-06", drop=None, bump=None):
    (box / "cache").mkdir(exist_ok=True)
    x = bars(first, last, bump)
    if drop:
        x = x.drop(ts(drop))
    for s in ("SPY", "QQQ"):
        x.to_parquet(box / f"cache/{s}_sip_raw_30m_test.parquet")


def pre(asof="2027-01-06", now="2027-01-06 17:00", lists=()):
    return PI.preflight(asof, CFG, now=ts(now), lists=lists)


def test_cutoff_is_last_settled_close():
    assert PI.settled_cutoff(ts("2027-01-05 16:59")) == ts("2027-01-04 16:00")
    assert PI.settled_cutoff(ts("2027-01-05 17:00")) == ts("2027-01-05 16:00")
    assert PI.settled_cutoff(ts("2027-01-10 12:00")) == ts("2027-01-08 16:00")          # Sunday
    assert PI.settled_cutoff(ts("2027-11-26 14:00")) == ts("2027-11-26 13:00")          # early close
    assert PI.settled_cutoff(ts("2027-11-26 13:59")) == ts("2027-11-24 16:00")


def test_unfinished_final_bar_is_not_saved_and_is_fetched_complete_later(box):
    """The original fault: a run at 16:05 receives the unfinished 15:30 bar."""
    early = Client(bars("2027-01-04", "2027-01-05", bump="2027-01-05 15:30"))           # 15:30 bar not yet final
    FP.fetch(early, ts("2027-01-05 16:05"))
    assert early.calls[0][2] == ts("2027-01-05 15:49")                                  # the request did reach inside it
    x = PI.load_saved("SPY")
    assert x.index.max() == ts("2027-01-04 15:30")                                      # nothing from the unsettled session
    final = bars("2027-01-04", "2027-01-05")
    FP.fetch(Client(final), ts("2027-01-05 17:00"))
    y = PI.load_saved("SPY")
    assert y.index.max() == ts("2027-01-05 15:30") and y.index.is_unique
    pd.testing.assert_frame_equal(y, final.loc[:ts("2027-01-05 15:30")], check_freq=False)


def test_a_late_final_bar_is_picked_up_by_the_next_fetch(box):
    full = bars("2027-01-04", "2027-01-05")
    FP.fetch(Client(full.drop(ts("2027-01-04 15:30")).loc[:ts("2027-01-04 19:30")]), ts("2027-01-04 17:00"))
    with pytest.raises(PI.IntegrityError):
        pre("2027-01-04", "2027-01-04 17:00")
    FP.fetch(Client(full), ts("2027-01-05 17:00"))
    assert ts("2027-01-04 15:30") in PI.load_saved("SPY").index


def test_fetch_never_overwrites_a_saved_file(box):
    c = Client(bars("2027-01-04", "2027-01-04"))
    FP.fetch(c, ts("2027-01-04 17:00"))
    before = {p.name: p.read_bytes() for p in (box / "cache").iterdir()}
    FP.fetch(c, ts("2027-01-04 18:00"))
    assert {p.name: p.read_bytes() for p in (box / "cache").iterdir()} == before


def test_requests_stay_inside_the_approved_permission(box):
    with pytest.raises(gate.Refused):
        FP.fetch(Client(bars("2027-01-04", "2027-01-04")), ts("2026-12-31 17:00"))


def test_preflight_passes_clean_bars_and_repeats(box):
    saved(box)
    assert pre() == [] and pre() == []
    d = pd.read_csv(box / "ev/bar_digests.csv")
    assert len(d) == 6 and PI.read_log() == []


def test_preflight_refuses_a_session_that_has_not_settled(box):
    saved(box)
    with pytest.raises(PI.IntegrityError, match="less than"):
        pre(now="2027-01-06 16:30")
    with pytest.raises(PI.IntegrityError, match="not a trading session"):
        pre("2027-01-09", "2027-01-11 17:00")


def test_missing_bar_refused_logged_once_and_only_the_owner_can_clear_it(box):
    saved(box, drop="2027-01-05 12:00")
    for _ in range(2):
        with pytest.raises(PI.IntegrityError, match="missing_bars"):
            pre()
    log = PI.read_log()
    assert len(log) == 2                                                                # one line per instrument, not per run
    rows = [{"id": r["id"], "decision": "exchange halt; keep", "date": "2027-01-07"} for r in log]
    (box / "ev/integrity_resolutions.json").write_text(json.dumps([{"id": r["id"]} for r in rows]))
    with pytest.raises(PI.IntegrityError):
        pre()                                                                           # an entry without a dated decision is ignored
    (box / "ev/integrity_resolutions.json").write_text(json.dumps(rows))
    assert pre() == []


def test_changed_saved_bar_is_refused_and_fingerprint_kept(box):
    saved(box)
    pre()
    before = (box / "ev/bar_digests.csv").read_bytes()
    saved(box, bump="2027-01-05 15:30")
    with pytest.raises(PI.IntegrityError, match="saved_bar_changed"):
        pre()
    assert (box / "ev/bar_digests.csv").read_bytes() == before
    assert {r["kind"] for r in PI.read_log()} == {"saved_bar_changed"}


def test_recheck_logs_a_revision_keeps_the_original_and_warns_until_resolved(box, monkeypatch):
    saved(box)
    before = {p.name: p.read_bytes() for p in (box / "cache").iterdir()}
    c = Client(bars("2027-01-04", "2027-01-07", bump="2027-01-05 15:30"))
    FP.recheck(c, ts("2027-01-06 17:00"))
    assert {p.name: p.read_bytes() for p in (box / "cache").iterdir()} == before
    assert min(x[1] for x in c.calls) == ts("2027-01-04 09:30")                          # never the warm-up
    log = PI.read_log()
    assert [(r["session"], r["bars_differing"]) for r in log] == [("2027-01-05", 1)] * 2
    assert abs(log[0]["largest_price_difference"] - .5) < 1e-9
    assert len(pre()) == 2                                                              # recording continues, with a warning
    (box / "ev/integrity_resolutions.json").write_text(json.dumps(
        [{"id": r["id"], "decision": "keep the first saved bars", "date": "2027-01-07"} for r in log]))
    assert pre() == []


def test_recheck_of_identical_bars_logs_nothing(box):
    saved(box)
    FP.recheck(Client(bars("2027-01-04", "2027-01-06")), ts("2027-01-06 17:00"))
    assert PI.read_log() == []


def test_altered_code_is_refused(box, tmp_path):
    saved(box)
    (tmp_path / "x.py").write_text("a")
    (tmp_path / "l.sha256").write_text("0" * 64 + "  x.py\n")
    with pytest.raises(PI.IntegrityError, match="differs"):
        pre(lists=(tmp_path / "l.sha256",))


def test_real_code_matches_its_recorded_checksums():
    PI.verify_files()


# ---------------------------------------------------------------- the whole daily command
def whole(box, monkeypatch):
    import paper_observe as PO
    import paper_observe_b as PB
    import paper_run as PR
    monkeypatch.setattr(PO, "DATA", box / "cache")
    monkeypatch.setattr(PO, "EV", box / "ev")
    monkeypatch.setattr(PB, "EV_B", box / "ev_b")
    monkeypatch.setattr(PI, "FREEZES", ())
    real = PI.preflight
    monkeypatch.setattr(PI, "preflight", lambda asof, cfg: real(asof, cfg, now=ts("2027-01-06 17:00")))
    return PR


def swings(first, last):
    """An invented rising market with regular corrections, so the frozen rules find trades."""
    df = bars(first, last)
    k = np.arange(len(df)) / 32.0                                                       # sessions elapsed
    mid = 100 + .35 * k + 5 * np.sin(2 * np.pi * k / 14) + .25 * np.sin(2 * np.pi * k * 3.3)
    o, c = mid, np.append(mid[1:], mid[-1])
    df["open"], df["close"] = o, c
    df["high"], df["low"] = np.maximum(o, c) + .05, np.minimum(o, c) - .05
    return df


def test_daily_command_end_to_end(box, monkeypatch):
    """Fetch, check and record on several dates. Both records grow from the same entries and never rewrite a closed trade."""
    PR = whole(box, monkeypatch)
    df = swings("2026-07-01", "2027-03-31")
    n, last_a = [], None
    for day in ("2027-01-29", "2027-02-26", "2027-03-31"):
        now = ts(f"{day} 17:00")
        monkeypatch.setattr(PI, "preflight", lambda asof, cfg, now=now: PRE(asof, cfg, now=now))
        FP.fetch(Client(df), now)
        PR.run(day)
        a, b = (pd.read_csv(box / f).sort_values(["sym", "trig_end"], ignore_index=True)
                for f in ("ev/observations.csv", "ev_b/observations_b.csv"))
        same = ["sym", "trig_end", "trigger_session", "entry_time", "fill", "stop0", "H", "T2", "risk"]
        pd.testing.assert_frame_equal(a[same], b[same])
        if last_a is not None:
            key = ["sym", "trig_end"]
            done = last_a[last_a["state"] == "closed"].set_index(key)
            pd.testing.assert_series_equal(done["R"], a.set_index(key).loc[done.index, "R"])
        last_a = a
        n.append(len(a))
    assert n[0] > 0 and n[-1] > n[0] and (last_a["state"] == "closed").any()
    assert pd.to_datetime(last_a["trigger_session"]).min() >= pd.Timestamp("2027-01-04")  # no warm-up trade recorded


def test_neither_record_is_written_when_a_check_fails(box, monkeypatch):
    PR = whole(box, monkeypatch)
    saved(box, first="2026-07-01", drop="2027-01-06 15:30")
    with pytest.raises(PI.IntegrityError):
        PR.run("2027-01-06")
    assert not (box / "ev/observations.csv").exists() and not (box / "ev_b").exists()
