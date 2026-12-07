import hashlib

import pandas as pd
import pytest

from lab2 import safety
from lab2.config import Config


def test_train_allowed_test_refused(tmp_path, monkeypatch):
    cfg = Config.load()
    safety.check_period(cfg, safety.train_end_close(cfg))
    with pytest.raises(safety.TestPeriodLocked):
        safety.check_period(cfg, pd.Timestamp("2020-12-07 15:00", tz="UTC"))
    with pytest.raises(safety.TestPeriodLocked):
        safety.check_period(cfg, pd.Timestamp("2020-12-07 15:00", tz="UTC"), unlock_test=True)


def test_hash_must_match(tmp_path, monkeypatch):
    monkeypatch.setattr(safety, "ROOT", tmp_path)
    cfg = Config.load()
    (tmp_path / "results").mkdir()
    spec = tmp_path / cfg["test_lock.frozen_spec"]
    spec.write_text("variant: E4\n")
    (tmp_path / cfg["test_lock.frozen_hash"]).write_text("deadbeef\n")
    with pytest.raises(safety.TestPeriodLocked):
        safety.check_period(cfg, pd.Timestamp("2021-01-05", tz="UTC"), unlock_test=True)
    (tmp_path / cfg["test_lock.frozen_hash"]).write_text(hashlib.sha256(spec.read_bytes()).hexdigest())
    safety.check_period(cfg, pd.Timestamp("2021-01-05", tz="UTC"), unlock_test=True)


def test_loader_never_requests_test(monkeypatch):
    from lab2 import data
    cfg = Config.load()
    seen = []
    monkeypatch.setattr(data, "_download", lambda c, s, a, b: seen.append(b) or (_ for _ in ()).throw(RuntimeError("stop")))
    monkeypatch.setattr(data, "cache_path", lambda c, s, y: __import__("pathlib").Path("/nonexistent") / f"{y}.parquet")
    with pytest.raises(RuntimeError):
        data.load_minutes(cfg, "SPY")
    assert all(b <= safety.train_end_close(cfg) for b in seen)
