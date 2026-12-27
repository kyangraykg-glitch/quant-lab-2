"""HTC-B comparison record tests. Every bar is invented; the real evidence folders are never touched."""
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

import htc
import paper_observe as PO
import paper_observe_b as PB
from test_htc import FLAT, inst, sig_at

UP = (103.0, 103.3, 102.8, 103.1)


def market(path="round_trip"):
    """Entry near 100, stop 98.5, prior high 103 and measured move 107.4. Price reaches the prior high, then falls or carries on."""
    after = (98.0, 98.2, 97.0, 97.5) if path == "round_trip" else (108.0, 108.2, 107.8, 108.0)
    blocks = {30: [FLAT] * 13, 31: UP, 32: UP}
    blocks.update({k: after for k in range(33, 60)})
    I = inst(blocks)
    return I, sig_at(I, 30, 1, H=103.0, stop=98.5, L=98.6, atr=2.0)


def a_row(I, sig):
    t = htc.simulate(I, sig)
    assert t["status"] == "trade"
    return {"sym": "SPY", "trig_end": int(t["trig_end"]), "trigger_session": str(I.sess.index[sig["s"]].date()),
            "entry_time": int(t["entry_time"]), "fill": t["fill"], "stop0": sig["stop"], "H": sig["H"], "T2": t["T2"],
            "risk": t["risk"], "state": "closed", "exit_time": t["exit_time"], "exit_reason": t["exit_reason"], "R": t["R"],
            "R_base": t["R_base"], "t1_hit": bool(t["t1_hit"]), "mfe_R": t["mfe_R"], "mae_R": t["mae_R"],
            "hold_sessions": t["hold_sessions"]}


@pytest.fixture
def world(tmp_path, monkeypatch):
    I, sig = market()
    monkeypatch.setattr(htc, "scan", lambda inst_, tf: pd.DataFrame([{**sig, "status": "signal"}]))
    ea, eb = tmp_path / "a", tmp_path / "b"
    ea.mkdir()
    pd.DataFrame([a_row(I, sig)], columns=PO.COLS).to_csv(ea / "observations.csv", index=False)
    stamp(ea, "2027-02-01")
    return I, sig, ea, eb


def stamp(ea, asof):
    h = hashlib.sha256((ea / "observations.csv").read_bytes()).hexdigest()
    (ea / "run_log.jsonl").write_text(json.dumps({"asof": asof, "ledger_sha256": h}) + "\n")


def test_records_the_frozen_htc_b_result_on_the_same_entry(world):
    I, sig, ea, eb = world
    before = {p.name: p.read_bytes() for p in ea.iterdir()}
    for _ in range(2):                                                                  # repeating a run changes nothing
        line = PB.run("2027-02-01", ea, eb, lambda *a: I)
    a, b = pd.read_csv(ea / "observations.csv"), pd.read_csv(eb / "observations_b.csv")
    want = htc.simulate_full(I, sig)
    assert line["pairs"] == line["closed_pairs"] == len(b) == 1
    assert abs(b["R"][0] - want["R"]) < 1e-9 and b["exit_reason"][0] == want["exit_reason"]
    assert (a[["entry_time", "fill", "stop0", "H", "T2"]].to_numpy() == b[["entry_time", "fill", "stop0", "H", "T2"]].to_numpy()).all()
    assert b["R"][0] < a["R"][0]                                                        # round trip: A banked half, B gave it back
    assert {p.name: p.read_bytes() for p in ea.iterdir()} == before                     # HTC-A's record is never written


def test_a_runner_pays_htc_b_more(monkeypatch):
    I, sig = market("runner")
    monkeypatch.setattr(htc, "scan", lambda inst_, tf: pd.DataFrame([{**sig, "status": "signal"}]))
    a = a_row(I, sig)
    assert PB.record(pd.DataFrame([a]), I)[0]["R"] > a["R"]


def test_entry_mismatch_stops_the_recording(world):
    I, sig, ea, eb = world
    a = pd.read_csv(ea / "observations.csv")
    with pytest.raises(RuntimeError, match="fill"):
        PB.record(a.assign(fill=a["fill"] + .01), I)
    with pytest.raises(RuntimeError, match="no matching"):
        PB.record(a.assign(trig_end=a["trig_end"] + 1), I)


def test_needs_an_intact_htc_a_run_for_the_same_session(world):
    I, _, ea, eb = world
    with pytest.raises(RuntimeError, match="another session"):
        PB.run("2027-02-02", ea, eb, lambda *a: I)
    (ea / "observations.csv").write_text((ea / "observations.csv").read_text() + " ")
    with pytest.raises(RuntimeError, match="does not match"):
        PB.run("2027-02-01", ea, eb, lambda *a: I)
    assert not eb.exists()


def test_no_htc_a_trades_means_no_htc_b_trades(world):
    I, _, ea, eb = world
    pd.DataFrame(columns=PO.COLS).to_csv(ea / "observations.csv", index=False)
    stamp(ea, "2027-02-01")
    assert PB.run("2027-02-01", ea, eb, lambda *a: I)["pairs"] == 0


def test_changed_permission_is_refused(monkeypatch, tmp_path):
    f = tmp_path / "m.json"
    f.write_text("{}")
    f.with_suffix(".sha256").write_text("0" * 64 + "  m.json\n")
    monkeypatch.setattr(PB, "AMENDMENT", f)
    with pytest.raises(RuntimeError, match="not approved"):
        PB.check_permission()


def ledgers(times, ra, rb, state_b="closed"):
    k = {"sym": "SPY", "trig_end": np.arange(len(times)), "entry_time": times, "state": "closed"}
    return pd.DataFrame({**k, "R": ra}), pd.DataFrame({**k, "R": rb, "state": state_b})


def test_pairs_are_counted_once_and_open_pairs_left_out():
    day = 86_400 * 10**9
    a, b = ledgers(np.arange(3) * 30 * day, [1., -1., 2.], [2., -1., 1.], ["closed", "closed", "open"])
    r = PB.pair_report(a, b)
    assert (r["pairs"], r["unpaired"], r["better"], r["same"], r["under_100"]) == (2, 1, 1, 1, True)
    assert abs(r["mean_difference_R"] - .5) < 1e-12 and "range_90" not in r


def test_clustered_pairs_give_a_wider_range():
    day = 86_400 * 10**9
    d = np.repeat(np.random.default_rng(1).normal(size=20), 3)                          # three trades a week with one shared result
    spread = [PB.pair_report(*ledgers(t, np.zeros(60), d))["range_90"]
              for t in (np.repeat(np.arange(20) * 30 * day, 3) + np.tile([0, day, 2 * day], 20), np.arange(60) * 30 * day)]
    assert spread[0][1] - spread[0][0] > 1.4 * (spread[1][1] - spread[1][0])


def test_clusters_span_both_instruments_and_seven_days():
    day = 86_400 * 10**9
    assert PB.entry_clusters(np.array([0, 3, 7, 8, 30]) * day, 7).tolist() == [0, 0, 0, 1, 2]
