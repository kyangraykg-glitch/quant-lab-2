"""Correction 1: an instrument with no qualifying correction must be recorded as such, and nothing else may change. Invented bars."""
import importlib.util
import json
import subprocess

import numpy as np
import pandas as pd
import pytest

import htc
import paper_observe as PO
import paper_observe_b as PB
from test_paper_integrity import bars, swings

ORIGINAL = "11e71b9:research/asps/htc/paper_observe.py"


def put(folder, sym, df):
    folder.mkdir(exist_ok=True)
    df.to_parquet(folder / f"{sym}_sip_raw_30m_test.parquet")


def record(mod, box, name, asof, monkeypatch):
    monkeypatch.setattr(mod, "DATA", box / "cache")
    monkeypatch.setattr(mod, "EV", box / name)
    mod.run(asof)
    return pd.read_csv(box / name / "observations.csv"), json.loads((box / name / "run_log.jsonl").read_text().splitlines()[-1])


@pytest.fixture
def original(tmp_path):
    """The script as approved, read from the repository's history."""
    r = subprocess.run(["git", "show", ORIGINAL], capture_output=True, text=True, cwd=PO.HERE)
    if r.returncode:
        pytest.skip("original version not available outside the repository")
    f = tmp_path / "paper_observe_original.py"
    f.write_text(r.stdout)
    spec = importlib.util.spec_from_file_location("paper_observe_original", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE, m.CFG = PO.HERE, PO.CFG
    return m


def test_the_original_script_had_the_defect(original, tmp_path, monkeypatch):
    for s in ("SPY", "QQQ"):
        put(tmp_path / "cache", s, bars("2026-07-01", "2027-01-29"))
    with pytest.raises(KeyError, match="status"):
        record(original, tmp_path, "old", "2027-01-29", monkeypatch)


def test_no_candidate_on_either_instrument_is_recorded(tmp_path, monkeypatch):
    for s in ("SPY", "QQQ"):
        put(tmp_path / "cache", s, bars("2026-07-01", "2027-01-29"))
    led, log = record(PO, tmp_path, "ev", "2027-01-29", monkeypatch)
    assert len(led) == 0 and list(led.columns) == PO.COLS
    assert log["observations"] == 0 and log["no_opportunity"] == ["SPY", "QQQ"]
    assert PB.run("2027-01-29", tmp_path / "ev", tmp_path / "evb")["pairs"] == 0


def test_one_empty_instrument_does_not_hide_the_other(tmp_path, monkeypatch):
    put(tmp_path / "cache", "SPY", bars("2026-07-01", "2027-02-26"))
    put(tmp_path / "cache", "QQQ", swings("2026-07-01", "2027-02-26"))
    led, log = record(PO, tmp_path, "ev", "2027-02-26", monkeypatch)
    assert set(led["sym"]) == {"QQQ"} and log["no_opportunity"] == ["SPY"]


def test_trades_can_follow_an_empty_start(tmp_path, monkeypatch):
    """Nothing recorded at first, then a trade: the empty ledger must not block the later one."""
    df = swings("2026-07-01", "2027-02-26")
    for s in ("SPY", "QQQ"):
        put(tmp_path / "cache", s, df)
    assert len(record(PO, tmp_path, "ev", "2027-01-04", monkeypatch)[0]) == 0
    assert len(record(PO, tmp_path, "ev", "2027-02-26", monkeypatch)[0]) > 0


@pytest.mark.parametrize("seed", range(12))
def test_decisions_are_identical_to_the_original(original, tmp_path, monkeypatch, seed):
    rng = np.random.default_rng(seed)
    for s in ("SPY", "QQQ"):
        df = swings("2026-07-01", "2027-04-30")
        w = np.cumsum(rng.normal(scale=.12, size=len(df)))
        df[["open", "high", "low", "close"]] = df[["open", "high", "low", "close"]].add(w - w.min(), axis=0)
        df["high"], df["low"] = df[["open", "high", "close"]].max(axis=1), df[["open", "low", "close"]].min(axis=1)
        put(tmp_path / "cache", s, df)
    a, la = record(original, tmp_path, "old", "2027-04-30", monkeypatch)
    b, lb = record(PO, tmp_path, "new", "2027-04-30", monkeypatch)
    assert (tmp_path / "old/observations.csv").read_bytes() == (tmp_path / "new/observations.csv").read_bytes()
    assert la["ledger_sha256"] == lb["ledger_sha256"]
    print("trades", len(a))
