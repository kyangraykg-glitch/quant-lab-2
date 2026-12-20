import numpy as np
import pandas as pd
import pytest

import htc

SESS = htc.B.sessions("2019-01-02", "2019-06-28")
NS = len(SESS)


def bars_from_blocks(blocks):
    """blocks: dict session_index -> list of 13 (o,h,l,c) tuples (or a single tuple repeated). Missing sessions flat."""
    rows = []
    for s in range(NS):
        o0 = SESS["open"].iloc[s]
        n = int(np.ceil((SESS["close"].iloc[s] - o0) / pd.Timedelta(minutes=30)))
        spec = blocks.get(s, (100.0, 100.2, 99.8, 100.0))
        spec = spec if isinstance(spec, list) else [spec] * n
        for k in range(n):
            o, h, l, c = spec[min(k, len(spec) - 1)]
            st = o0 + pd.Timedelta(minutes=30 * k)
            rows.append({"start": st, "end": min(st + pd.Timedelta(minutes=30), SESS["close"].iloc[s]),
                         "open": o, "high": h, "low": l, "close": c, "s": s})
    return pd.DataFrame(rows)


def inst(blocks, divs=None, disc=None, reserved=()):
    return htc.make_inst("TST", SESS, bars_from_blocks(blocks), reserved_dates=pd.DatetimeIndex(list(reserved)),
                         divs=divs or {}, disc=disc or [])


def sig_at(I, s, k, H, stop, L, atr=1.0):
    """A signal whose trigger bar ends at the end of 30m bar k of session s (entry = next 30m bar)."""
    b = I.b30
    row = b[(b["s"] == s)].iloc[k]
    return dict(sym="TST", trig_end=int(row["t1"]), H=H, stop=stop, L=L, atr=atr, s=s)


FLAT = (100.0, 100.2, 99.8, 100.0)
C = htc.P["cost_stress"]


def test_fractal_confirmation_lag():
    h = np.array([1, 2, 5, 3, 2, 1, 1.0])
    l = h - 0.5
    sh, _ = htc.fractals(h, l, 2)
    assert sh[2] and sh.sum() == 1
    sh2, _ = htc.fractals(h[:4], l[:4], 2)      # bar 2 not yet confirmed when only bar 3 has closed
    assert not sh2[2]


def test_entry_next_bar_open_and_stop():
    I = inst({30: [FLAT] * 3 + [(100, 100.1, 98.0, 98.5)] + [FLAT] * 9})
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["status"] == "trade" and abs(t["fill"] - 100.02) < 1e-9
    assert t["exit_reason"] == "stop"
    assert abs(t["R"] - ((98.5 - 0.02 - 100.02) - C) / (100.02 - 98.5)) < 1e-9


def test_gap_through_stop_fills_at_open():
    I = inst({30: [FLAT] * 13, 31: [(97.0, 97.2, 96.8, 97.0)] * 13})
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "stop_gap" and t["R"] < -1.9


def test_ambiguous_bar_stop_first():
    I = inst({30: [FLAT] * 3 + [(100, 103.5, 98.0, 101)] + [FLAT] * 9})
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "stop" and t["ambiguous_exit"]


def test_cancellations_and_recheck_at_fill():
    I = inst({30: [FLAT] * 2 + [(103.5, 104, 103, 103.5)] + [FLAT] * 10})
    assert htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))["status"] == "cancel_gap_above_H"
    I = inst({30: [FLAT] * 2 + [(98.0, 98.2, 97.9, 98)] + [FLAT] * 10})
    assert htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))["status"] == "cancel_gap_below_stop"
    # room at fill: (101.5 - 100.02)/(100.02 - 98.5) < 1 -> cancelled although the trigger close passed
    I = inst({})
    t = htc.simulate(I, sig_at(I, 30, 1, H=101.5, stop=98.5, L=98.6, atr=2.0))
    assert t["status"] == "cancel_recheck_at_fill" and t["room_fill"] < 1


def test_t1_then_runner_keeps_structural_stop_without_confirmed_higher_low():
    blocks = {30: [FLAT] * 3 + [(100, 103.2, 99.9, 103)] + [(103, 103.1, 102.9, 103)] * 9,
              31: [(103, 103.1, 98.0, 98.2)] + [FLAT] * 12}
    I = inst(blocks)
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    risk = 100.02 - 98.5
    assert t["t1_hit"] and t["exit_reason"] == "runner_stop"
    exp = (0.5 * (103.0 - 100.02) + 0.5 * (98.5 - 0.02 - 100.02) - C) / risk
    assert abs(t["R"] - exp) < 1e-9 and t["R"] > 0            # realized T1 profit protected by room >= 1R


def test_structural_protection_after_confirmed_higher_low():
    # sessions: 30 entry & T1; 31 4h low formed (101.0) ; 32-33 higher; 33 pm close above prior high -> confirm; 35 drop
    up = (103, 104, 102.9, 103.8)
    blocks = {30: [FLAT] * 3 + [(100, 104.2, 99.9, 104)] + [up] * 9,
              31: [(103.5, 103.6, 99.5, 101.5)] * 8 + [(101.5, 102, 101.4, 101.9)] * 5,
              32: [(102, 103, 101.8, 102.8)] * 8 + [(102.8, 103.5, 102.5, 103.4)] * 5,
              33: [(103.4, 103.9, 103.2, 103.8)] * 8 + [(103.8, 104.9, 103.7, 104.8)] * 5,
              34: [(104.8, 105, 104.6, 104.9)] * 13,
              35: [(104.9, 104.9, 99.0, 99.1)] + [FLAT] * 12}
    I = inst(blocks)
    t = htc.simulate(I, sig_at(I, 30, 1, H=104.0, stop=98.5, L=98.6, atr=2.0))
    lvl = 99.5 - 0.10 * 2.0
    assert t["t1_hit"] and t["exit_reason"] == "runner_stop"
    assert any(abs(v - lvl) < 1e-9 for _, v in t["stops_hist"])
    runner_px = [p for f, p, r in t["legs"] if r == "runner_stop"][0]
    assert abs(runner_px - (lvl - 0.02)) < 1e-9


def test_ordinary_correction_before_confirmation_does_not_move_stop():
    # after T1 the price pulls back without a confirmed higher low: stop stays at the structural level
    blocks = {30: [FLAT] * 3 + [(100, 104.2, 99.9, 104)] + [(104, 104.1, 103.9, 104)] * 9,
              31: [(104, 104, 101.0, 101.2)] * 13, 32: [(101.2, 101.5, 100.5, 101)] * 13}
    I = inst(blocks)
    t = htc.simulate(I, sig_at(I, 30, 1, H=104.0, stop=98.5, L=98.6, atr=2.0))
    assert t["t1_hit"] and all(v == 98.5 for _, v in t["stops_hist"])


def test_time_stop_before_t1():
    I = inst({})
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "time_t1" and t["exit_s"] == 30 + 15


def test_t2_and_runner_time_stop():
    blocks = {30: [FLAT] * 3 + [(100, 103.2, 99.9, 103)] + [(103, 103.1, 102.9, 103)] * 9}
    for s in range(31, 70):
        blocks[s] = (103, 103.1, 102.9, 103)
    I = inst(blocks)
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "time_runner" and t["exit_s"] == 60
    blocks[40] = (103, 108.0, 102.9, 107)
    I = inst(blocks)
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "t2" and abs([p for f, p, r in t["legs"] if r == "t2"][0] - 107.4) < 1e-9


def test_dividend_credit_when_held_over_ex_date():
    I0 = inst({})
    I1 = inst({}, divs={33: 0.5})
    a = htc.simulate(I0, sig_at(I0, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    b = htc.simulate(I1, sig_at(I1, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert abs((b["R"] - a["R"]) * a["risk"] - 0.5) < 1e-9


def test_discontinuity_forces_exit_before():
    I = inst({}, disc=[35])
    t = htc.simulate(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "discontinuity_exit" and t["exit_s"] == 34


def _tr(sym, e, x, t1=None, fill=100, risk=1, stops=None):
    return dict(sym=sym, entry_time=e, exit_time=x, trig_end=e - 1, t1_time=t1, fill=fill, risk=risk,
                stops_hist=stops or [(e, fill - risk)])


def test_portfolio_caps_priority_and_one_per_instrument():
    T = pd.DataFrame([_tr("XLF", 10, 100), _tr("XLV", 10, 100), _tr("SPY", 10, 100), _tr("QQQ", 10, 100),
                      _tr("SPY", 20, 50), _tr("XLI", 101, 200)])
    p = htc.portfolio(T)
    assert list(p["sym"]) == ["SPY", "QQQ", "XLF", "XLI"]     # cap 3R at t=10; SPY at 20 blocked; XLI after exits
    # runner after T1 with stop at breakeven frees risk
    T = pd.DataFrame([_tr("SPY", 10, 100, t1=15, stops=[(10, 99), (15, 100)]), _tr("XLF", 20, 90),
                      _tr("XLV", 20, 90), _tr("XLI", 20, 90)])
    assert len(htc.portfolio(T)) == 4


def test_clusters_non_chaining():
    lab = htc.clusters(np.array([0, 3, 5, 6, 9, 12, 30]))
    assert list(lab) == [0, 0, 0, 1, 1, 2, 3]


# ------------------------------------------------------------------ recognition oracle (synthetic)
def day(level_h, level_l):
    mid = (level_h + level_l) / 2
    return [(mid, level_h, mid - 0.01, mid)] + [(mid, mid + 0.01, level_l, mid)] + [(mid, mid + 0.01, mid - 0.01, mid)] * 11


def build_trend():
    """Daily swings: SH_prev 105 (s=20) -> PL0 100 (s=24), SH 108 (s=28) -> PL 102 (s=32) -> H 112 (s=40) -> pullback."""
    hl = {}
    base = [(103, 101)] * 16 + [(104, 102), (104.5, 102.5), (104.8, 102.8), (104.9, 103), (105, 103.2),
                                (104, 102), (103, 101), (102, 100.5), (101, 100), (102, 100.8), (104, 101.5),
                                (106, 103), (108, 105), (107, 104.5), (106, 103.5), (105, 103), (104, 102),
                                (105, 102.8), (106, 104), (107, 105), (108.5, 106), (109.5, 107), (110.5, 108),
                                (111.5, 109), (112, 110), (111, 109.2), (110.4, 108.5)]
    for s, (h, l) in enumerate(base):
        hl[s] = day(h, l)
    return hl


def test_recognition_oracle():
    hl = build_trend()
    s = 43            # correction continues: lower low; 1h lower high then breakout on session 44
    hl[s] = day(110.0, 108.4)
    # session 44: morning dip to 108.3 (L), 1h lower high formed at 109.5 earlier (session 43 bar 0 high 110.0 / 42)
    mid = [(108.6, 108.7, 108.3, 108.5), (108.5, 108.6, 108.35, 108.5)] + [(108.5, 108.6, 108.4, 108.55)] * 4
    brk = [(108.6, 110.3, 108.6, 110.25)]
    hl[44] = mid + brk + [(110.25, 110.3, 110.2, 110.25)] * 6
    I = htc.make_inst("TST", SESS, bars_from_blocks(hl), reserved_dates=pd.DatetimeIndex([]), divs={}, disc=[])
    sig = htc.scan(I, "1h")
    assert len(sig) >= 1
    r = sig.iloc[0]
    assert r["H"] == 112 and r["H_session"] == 40 and r["PL"] == 102
    assert r["s"] == 44 and r["L"] == 108.3 and r["K"] < 112
    assert abs(r["stop"] - (108.3 - 0.1 * r["atr"])) < 1e-9
    # causality: scanning a prefix that ends before the trigger yields no such signal; future changes do not alter it
    cut = pd.Timestamp(r["trig_end"], tz="UTC")
    pre = htc.scan(I, "1h", cut=cut - pd.Timedelta(minutes=1))
    assert not ((pre["s"] == 44).any() if len(pre) else False)
    hl2 = dict(hl)
    hl2[45] = day(130, 90)
    I2 = htc.make_inst("TST", SESS, bars_from_blocks(hl2), reserved_dates=pd.DatetimeIndex([]), divs={}, disc=[])
    assert htc.scan(I2, "1h").iloc[0].drop(["trig_end"]).equals(r.drop(["trig_end"]))


def test_reserved_session_consumes_correction():
    hl = build_trend()
    hl[43] = day(110.0, 108.4)
    hl[44] = [(108.6, 108.7, 108.3, 108.5)] * 6 + [(108.6, 110.3, 108.6, 110.25)] + [(110.25, 110.3, 110.2, 110.25)] * 6
    I = htc.make_inst("TST", SESS, bars_from_blocks(hl), reserved_dates=pd.DatetimeIndex([SESS.index[44]]), divs={}, disc=[])
    sig = htc.scan(I, "1h")
    assert (sig["status"] == "reserved_session").any() and not (sig["status"] == "signal").any()


# ------------------------------------------------------------------ management B (full-position continuation)
def test_B_entry_identical_to_A():
    for blocks, H in [({}, 103.0), ({30: [FLAT] * 2 + [(103.5, 104, 103, 103.5)] + [FLAT] * 10}, 103.0), ({}, 101.5)]:
        I = inst(blocks)
        a = htc.simulate(I, sig_at(I, 30, 1, H=H, stop=98.5, L=98.6, atr=2.0))
        b = htc.simulate_full(I, sig_at(I, 30, 1, H=H, stop=98.5, L=98.6, atr=2.0))
        assert a["status"] == b["status"] and a.get("fill") == b.get("fill")


def test_B_no_partial_holds_through_H_to_T2():
    blocks = {30: [FLAT] * 3 + [(100, 103.2, 99.9, 103)] + [(103, 103.1, 102.9, 103)] * 9}
    for s in range(31, 40):
        blocks[s] = (103, 103.1, 102.9, 103)
    blocks[40] = (103, 108.0, 102.9, 107)
    I = inst(blocks)
    t = htc.simulate_full(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "t2" and t["legs"] == [(1.0, 107.4, "t2")]
    assert abs(t["R"] - ((107.4 - 100.02) - C) / (100.02 - 98.5)) < 1e-9


def test_B_structural_stop_moves_only_on_confirmed_higher_low_from_entry():
    up = (103, 104, 102.9, 103.8)
    blocks = {30: [FLAT] * 3 + [(100, 104.2, 99.9, 104)] + [up] * 9,
              31: [(103.5, 103.6, 99.5, 101.5)] * 8 + [(101.5, 102, 101.4, 101.9)] * 5,
              32: [(102, 103, 101.8, 102.8)] * 8 + [(102.8, 103.5, 102.5, 103.4)] * 5,
              33: [(103.4, 103.9, 103.2, 103.8)] * 8 + [(103.8, 104.9, 103.7, 104.8)] * 5,
              34: [(104.8, 105, 104.6, 104.9)] * 13,
              35: [(104.9, 104.9, 99.0, 99.1)] + [FLAT] * 12}
    I = inst(blocks)
    t = htc.simulate_full(I, sig_at(I, 30, 1, H=104.0, stop=98.5, L=98.6, atr=2.0))
    lvl = 99.5 - 0.2
    assert t["exit_reason"] == "structural_stop" and abs(t["legs"][0][1] - (lvl - 0.02)) < 1e-9


def test_B_time_exits():
    I = inst({})
    t = htc.simulate_full(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "time_no_progress" and t["exit_s"] == 45
    blocks = {30: [FLAT] * 3 + [(100, 103.2, 99.9, 103)] + [(103, 103.1, 102.9, 103)] * 9}
    for s in range(31, 70):
        blocks[s] = (103, 103.1, 102.9, 103)
    I = inst(blocks)
    t = htc.simulate_full(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "time_max" and t["exit_s"] == 60


def test_B_ambiguous_stop_first_and_gap():
    I = inst({30: [FLAT] * 3 + [(100, 108, 98.0, 101)] + [FLAT] * 9})
    t = htc.simulate_full(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))
    assert t["exit_reason"] == "stop" and t["ambiguous_exit"]
    I = inst({30: [FLAT] * 13, 31: [(97.0, 97.2, 96.8, 97.0)] * 13})
    assert htc.simulate_full(I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0))["exit_reason"] == "stop_gap"
