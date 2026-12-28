"""Synthetic tests only: no market data, no data provider. The end-to-end test runs the whole evaluation on random-walk bars."""
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as V26  # noqa: E402
import importlib.util  # noqa: E402

_s = importlib.util.spec_from_file_location("v26_fetch", HERE / "fetch.py")
F = importlib.util.module_from_spec(_s)
_s.loader.exec_module(F)
TZ = "America/New_York"


def T(x):
    return pd.Timestamp(x, tz=TZ)


def test_gate():
    now = T("2026-12-28 12:00")
    for y in range(2016, 2027):
        F.check("SPY", *F.window(y), now)
    assert F.window(2016)[0] == T("2016-01-04") and F.window(2026)[1] == T("2026-12-18 23:59:59")
    for a in (("IWM", T("2020-01-02"), T("2020-02-01")), ("SPY", T("2026-12-01"), T("2026-12-21")), ("SPY", T("2015-12-31"), T("2016-02-01"))):
        with pytest.raises(F.Refused):
            F.check(*a, now)


def test_monthly_and_concurrency():
    n = lambda s: T(s).value  # noqa: E731
    t = pd.DataFrame({"instrument": ["SPY", "SPY", "QQQ"], "entry_ns": [n("2020-01-31 10:00"), n("2020-02-03 10:00"), n("2020-02-03 11:00")],
                      "exit_ns": [n("2020-02-03 12:00"), n("2020-02-04 10:00"), n("2020-02-05 10:00")], "stress_R": [1.0, 2.0, -1.0]})
    m = V26.monthly(t)
    assert len(m) == 96 and m[pd.Period("2020-02")] == 2.0 and m.sum() == 2.0
    assert V26.concurrency(t) == {"max_open_R": 3, "entries_making_over_3R": 0, "entries_doubling_instrument": 1}


def base():
    s = {"SPY": {"total": 5.0}, "QQQ": {"total": 5.0}}
    g = lambda **k: {"exp": .12, "n": 200, "pf": 1.25, "win": .55, "max_dd": 14.0, "excess": .12, "percentile": 99.0, "boot_q05": .01,  # noqa: E731
                     "per_month": 9.0, "splits": s, **k}
    return {"portfolio": {**{k: g() for k in ("D", "R", "C", "RC", "ALL")}, "years": {y: {"total": 1.0} for y in range(2019, 2027)}},
            "htc": {"monthly_corr": .1, "ratio_combined": .3, "ratio_htc": .25}}


def test_retention_each_mark():
    assert all(V26.retention(base()).values()) and len(V26.retention(base())) == 9
    for path, val, key in ((("portfolio", "C", "exp"), .099, "1"), (("portfolio", "C", "n"), 99, "1"), (("portfolio", "C", "pf"), 1.19, "2"),
                           (("portfolio", "D", "exp"), 0.0, "3"), (("portfolio", "RC", "boot_q05"), 0.0, "4"),
                           (("portfolio", "ALL", "max_dd"), 15.01, "6"), (("portfolio", "ALL", "win"), .4999, "7"),
                           (("portfolio", "ALL", "percentile"), 95.0, "8"), (("htc", "ratio_combined"), .25, "9"), (("htc", "monthly_corr"), .31, "9")):
        r = base()
        d = r
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = val
        assert [k[0] for k, v in V26.retention(r).items() if not v] == [key], path
    r = base()
    for y in (2019, 2020, 2021):
        r["portfolio"]["years"][y]["total"] = 0.0
    assert [k[0] for k, v in V26.retention(r).items() if not v] == ["5"]


def synth(seed, scale):
    from lab2.calendar import sessions
    ss = sessions("2016-01-04", "2026-12-18", "XNYS", TZ)
    idx = np.concatenate([np.arange(a.value, b.value, V26.MIN) for a, b in zip(pd.DatetimeIndex(ss.open).as_unit("ns"), pd.DatetimeIndex(ss.close).as_unit("ns"))])
    rng = np.random.default_rng(seed)
    r = rng.normal(1.5e-7, 5e-4, len(idx))
    c = scale * np.exp(np.cumsum(r - .5 * 5e-4 ** 2))
    o = np.r_[scale, c[:-1]]
    w = np.abs(rng.normal(0, 2e-4, (2, len(idx))))
    df = pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + w[0]), "low": np.minimum(o, c) * (1 - w[1]), "close": c, "volume": 1e5},
                      index=pd.DatetimeIndex(pd.to_datetime(idx, utc=True), name="start"))
    return df.round(6)


def test_end_to_end(tmp_path, monkeypatch):
    dev = tmp_path / "dev"
    dev.mkdir()
    shutil.copy(V26.PD.DEV / "replay_reserved_sessions_2016_2021.csv", dev)
    monkeypatch.setattr(F, "CACHE", dev / "data/cache")
    for s, sd, k in (("SPY", 1, 250.0), ("QQQ", 2, 150.0)):
        x = synth(sd, k)
        for y, g in x.groupby(x.index.year):
            F.save(g, F.path(s, y))
    monkeypatch.setattr(V26.PD, "DEV", dev)
    monkeypatch.setattr(V26.PD, "REF", dev / "data/cache/lab5_ref")
    monkeypatch.setattr(V26.PD, "RECENT", dev / "data/cache/recent")
    monkeypatch.setitem(V26.PR["matched"], "draws", 5)
    out = tmp_path / "out"
    res = V26.evaluate(out, gate=False)
    x = pd.read_csv(out / "trades_V2_6_corrected.csv.gz")
    assert len(x) > 300 and x.year.min() >= 2019 and x.entry_ns.max() < T("2026-12-19").value
    assert not x.duplicated(["period", "instrument", "opp"]).any()                                    # one entry per opportunity
    lat = x.entry_ns - x.t
    assert (lat == V26.MIN).all()                                                                     # one-minute latency everywhere
    e = x[x.exit_reason.isin(["early", "early_gap"])]
    assert len(e) and np.allclose(e.gross_R + e.fill_vs_plan_R, 1.0, atol=1e-9)                       # exit exactly at plan + 1R, gaps included
    assert (x.stress_R_gap_open >= x.stress_R - .02 / x.risk - 1e-9).all()
    p = x[x.in_portfolio]
    assert res["portfolio"]["ALL"]["n"] == len(p) and abs(res["portfolio"]["ALL"]["total"] - p.stress_R.sum()) < 1e-9
    assert not (x.in_combined & x.htc_same).any() and res["reserved_sessions"] == {"D": 0, "R": 125, "C": 5}
    s = res["portfolio"]["ALL"]["splits"]
    assert s["breakout"]["n"] + s["continuation"]["n"] == s["same_session"]["n"] + s["overnight"]["n"] == len(p)
    # a random walk must show no advantage over matched entries
    assert abs(res["setup"]["ALL"]["excess"]) < .15
