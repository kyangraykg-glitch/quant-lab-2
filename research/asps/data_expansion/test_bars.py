import numpy as np
import pandas as pd
import bars as B


def synth(sess, drop=()):
    rows = []
    for d, s in sess.iterrows():
        t = s["open"] - pd.Timedelta(hours=5)            # pre-market bars too
        while t < s["close"] + pd.Timedelta(hours=4):
            rows.append(t)
            t += B.STEP
    idx = pd.DatetimeIndex(rows)
    idx = idx[~idx.isin(pd.DatetimeIndex(list(drop)))]
    v = np.arange(len(idx), dtype=float) + 100
    return pd.DataFrame({"open": v, "high": v + 1, "low": v - 1, "close": v + 0.5, "volume": 1.0}, index=idx)


SESS = B.sessions("2019-11-26", "2019-12-02")   # includes 2019-11-29 early close (13:00)


def test_rth_and_early_close():
    r = B.rth30(synth(SESS), SESS)
    n = r.groupby("session").size()
    assert n[pd.Timestamp("2019-11-29")] == 7 and n[pd.Timestamp("2019-11-27")] == 13
    assert r["aligned"].all()
    assert (r["end"] <= r["session"].map(SESS["close"])).all()


def test_4h_1h_daily_anchoring():
    r = B.rth30(synth(SESS), SESS)
    h4 = B.aggregate(r, SESS, 240)
    d = h4[h4["session"] == pd.Timestamp("2019-11-27")]
    assert [t.strftime("%H:%M") for t in d.index] == ["09:30", "13:30"]
    assert [t.strftime("%H:%M") for t in d["end"]] == ["13:30", "16:00"]
    e = h4[h4["session"] == pd.Timestamp("2019-11-29")]
    assert len(e) == 1 and e["end"].iloc[0].strftime("%H:%M") == "13:00" and e["complete"].all()
    h1 = B.aggregate(r, SESS, 60)
    assert (h1.groupby("session").size() == pd.Series({pd.Timestamp("2019-11-26"): 7, pd.Timestamp("2019-11-27"): 7,
                                                        pd.Timestamp("2019-11-29"): 4, pd.Timestamp("2019-12-02"): 7})).all()
    dd = B.aggregate(r, SESS, None)
    s = r[r["session"] == pd.Timestamp("2019-11-27")]
    row = dd[dd["session"] == pd.Timestamp("2019-11-27")].iloc[0]
    assert row["open"] == s["open"].iloc[0] and row["close"] == s["close"].iloc[-1]
    assert row["high"] == s["high"].max() and row["low"] == s["low"].min()


def test_missing_bar_flags_incomplete():
    miss = SESS.loc[pd.Timestamp("2019-11-27"), "open"] + pd.Timedelta(hours=1)
    r = B.rth30(synth(SESS, drop=[miss]), SESS)
    h1 = B.aggregate(r, SESS, 60)
    bad = h1[~h1["complete"]]
    assert len(bad) == 1 and bad.index[0] == SESS.loc[pd.Timestamp("2019-11-27"), "open"] + pd.Timedelta(hours=1)


def test_causal_prefix():
    x = synth(SESS)
    full = B.aggregate(B.rth30(x, SESS), SESS, 240)
    for cut in pd.date_range("2019-11-26 10:00", "2019-12-02 16:00", freq="47min", tz=B.TZ):
        xt = x[x.index + B.STEP <= cut]
        a = B.closed(B.aggregate(B.rth30(xt, SESS), SESS, 240), cut)
        b = B.closed(full, cut)
        a, b = a[a["complete"]], b[b["complete"]]
        assert a[["open", "high", "low", "close"]].equals(b[["open", "high", "low", "close"]])
        assert (b["end"] <= cut).all()


def test_future_perturbation_does_not_change_closed_bars():
    x = synth(SESS)
    cut = pd.Timestamp("2019-11-27 13:30", tz=B.TZ)
    y = x.copy()
    y.loc[y.index >= cut, ["high"]] += 50
    a = B.closed(B.aggregate(B.rth30(x, SESS), SESS, 60), cut)
    b = B.closed(B.aggregate(B.rth30(y, SESS), SESS, 60), cut)
    assert a[["high"]].equals(b[["high"]])


def test_total_return():
    d = pd.DataFrame({"close": [100.0, 99.0, 101.0]}, index=pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]))
    divs = pd.DataFrame({"ex_date": pd.to_datetime(["2020-01-03"]), "rate": [1.0]})
    tr = B.total_return_daily(d, divs)
    assert abs(tr.iloc[1]) < 1e-12 and abs(tr.iloc[2] - (101 / 99 - 1)) < 1e-12
