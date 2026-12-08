"""Lab 5 holdout lock. Data requests are limited to the development sample, 2016-01-04 to
2024-12-31 16:00 ET. A request ending later is refused unless ALL of these hold:
  1. the unlock flag is set;
  2. Lab 5's own frozen spec (lock.frozen_spec) and its hash file (lock.frozen_hash) exist, the
     hash matches, the spec says lab: "lab5" and names the current Lab 5 rules hash;
  3. neither the Lab 5 ledger nor the running ledger has a run for that spec.
Follows the pattern of lab2/safety.py (imported, never edited). Lab 2's and Lab 4's spec files
live at other paths and carry no Lab 5 tag, so they cannot unlock Lab 5."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import yaml

from lab2.safety import TestPeriodLocked, alpaca_keys  # noqa: F401  (keys: env only, never printed)

from . import config as c5

ROOT = c5.ROOT


class HoldoutLocked(TestPeriodLocked):
    pass


def _utc(ts) -> pd.Timestamp:
    ts = pd.Timestamp(ts)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def dev_end_close(cfg) -> pd.Timestamp:
    """2024-12-31 16:00 ET (the last development session's close), as UTC."""
    return pd.Timestamp(f"{cfg['periods.dev_end']} {cfg['periods.dev_end_close']}").tz_localize(
        cfg["lock.tz"]).tz_convert("UTC")


def dev_start_open(cfg) -> pd.Timestamp:
    """Midnight ET at the start of the first development session, as UTC."""
    return pd.Timestamp(cfg["periods.dev_start"]).tz_localize(cfg["lock.tz"]).tz_convert("UTC")


def _rules_digest(cfg) -> str:
    return hashlib.sha256((ROOT / cfg["lock.rules_hash"]).read_bytes()).hexdigest()


def _runs(path: Path) -> list:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("runs", [])


def check_period(cfg, end, unlock: bool = False) -> None:
    """Refuse any request ending after 2024-12-31 16:00 ET unless the lock conditions hold."""
    if _utc(end) <= dev_end_close(cfg):
        return
    if not unlock:
        raise HoldoutLocked(f"Request end {_utc(end)} is after the Lab 5 development sample; "
                            f"pass {cfg['lock.unlock_flag']} with a frozen Lab 5 spec.")
    spec, hpath = ROOT / cfg["lock.frozen_spec"], ROOT / cfg["lock.frozen_hash"]
    if not spec.exists() or not hpath.exists():
        raise HoldoutLocked("No frozen Lab 5 spec or hash on disk; the holdout stays locked.")
    digest = hashlib.sha256(spec.read_bytes()).hexdigest()
    text = hpath.read_text(encoding="utf-8").split()
    if not text or digest != text[0].strip():
        raise HoldoutLocked("Frozen Lab 5 spec hash does not match; the holdout stays locked.")
    body = yaml.safe_load(spec.read_text(encoding="utf-8"))
    if not isinstance(body, dict) or body.get("lab") != cfg["lock.spec_lab_tag"]:
        raise HoldoutLocked("The frozen spec is not a Lab 5 spec; the holdout stays locked.")
    rules_hash = ROOT / cfg["lock.rules_hash"]
    if not rules_hash.exists() or body.get("rules_sha256") != _rules_digest(cfg):
        raise HoldoutLocked("The frozen spec does not name the current Lab 5 rules hash; refused.")
    for ledger in (ROOT / cfg["lock.ledger"], ROOT / cfg["lock.running_ledger"]):
        if any(r.get("spec_sha256") == digest for r in _runs(ledger)):
            raise HoldoutLocked("This frozen spec already has a run in a ledger; refused.")


def check_request(cfg, symbol: str, start, end, unlock: bool = False) -> None:
    """Guard for every Lab 5 data request: allowed symbol, no start before the development
    sample, and the end-of-sample lock above."""
    if symbol not in cfg["lock.allowed_symbols"]:
        raise HoldoutLocked(f"{symbol} is not an approved Lab 5 instrument; refused.")
    if _utc(start) < dev_start_open(cfg):
        raise HoldoutLocked(f"Request start {_utc(start)} is before the development sample; refused.")
    if _utc(start) > _utc(end):
        raise HoldoutLocked("Request start is after its end; refused.")
    check_period(cfg, end, unlock)
