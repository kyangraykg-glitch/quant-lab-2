"""Secret handling and the TEST-period lock. No trading client exists in this lab."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from .config import ROOT, Config


class TestPeriodLocked(RuntimeError):
    pass


def alpaca_keys() -> tuple[str, str]:
    """Read paper keys from the environment. Never print them."""
    key = os.environ.get("ALPACA_API_KEY", "")
    secret = os.environ.get("ALPACA_API_SECRET", "")
    if not key or not secret:
        raise RuntimeError("ALPACA_API_KEY and ALPACA_API_SECRET must be set in the environment.")
    return key, secret


def train_end_close(cfg: Config) -> pd.Timestamp:
    """16:00 ET on the last TRAIN session, as UTC."""
    d = pd.Timestamp(cfg["periods.train_end"])
    return (d + pd.Timedelta(hours=16)).tz_localize(cfg["session.tz"]).tz_convert("UTC")


def check_period(cfg: Config, end: pd.Timestamp, unlock_test: bool = False) -> None:
    """Refuse any request reaching past TRAIN unless the flag is set AND the frozen spec hash matches."""
    end = pd.Timestamp(end)
    end = end.tz_localize("UTC") if end.tzinfo is None else end.tz_convert("UTC")
    if end <= train_end_close(cfg):
        return
    if not unlock_test:
        raise TestPeriodLocked(
            f"Request end {end} is inside the locked TEST period. Pass --unlock-test with a frozen spec."
        )
    spec = ROOT / cfg["test_lock.frozen_spec"]
    hpath = ROOT / cfg["test_lock.frozen_hash"]
    if not spec.exists() or not hpath.exists():
        raise TestPeriodLocked("No frozen spec or hash on disk; TEST stays locked.")
    digest = hashlib.sha256(spec.read_bytes()).hexdigest()
    if digest != hpath.read_text().split()[0].strip():
        raise TestPeriodLocked("Frozen spec hash does not match; TEST stays locked.")
    ledger = ROOT / cfg["test_lock.ledger"]
    if ledger.exists():
        runs = json.loads(ledger.read_text()).get("runs", [])
        if any(r.get("spec_sha256") == digest for r in runs):
            raise TestPeriodLocked("This frozen spec already has a TEST run in the ledger; refused.")
