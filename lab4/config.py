"""Lab 4 config: config/lab4.yaml under 'lab4', with config/lab3b.yaml ('lab3b'), config/lab3.yaml
('lab3') and config/lab2.yaml (root). Symbols are the nine of rules_lab4 section 3.

Plan revision 2: Lab 4's periods, holdout lock and cache folder (block lab4, hashed) replace
config/lab2.yaml's. TRAIN 2016-01-04 to 2024-12-31; the holdout 2025-01-01 to 2026-12-04 is
refused by Lab 2's lock (lab2/safety.py check_period) unless the unlock flag is set AND Lab 4's own
frozen spec matches its hash AND the ledger has no run for it. load_regression() keeps Lab 2's
original window (2016-01-04 to 2020-12-04) for the old-four regression check.
All three rule hash files (Lab 3, Lab 3b, Lab 4) are checked before any run."""
from __future__ import annotations

import hashlib
import json

import yaml

from lab2.config import ROOT, Config
from lab3b import config as l3bconfig

LAB4_CONFIG = ROOT / "config" / "lab4.yaml"
HASHED = {"docs/rules_lab4.md": "file", "results/lab4_plan.md": "file"}


def _base() -> dict:
    l4 = yaml.safe_load(LAB4_CONFIG.read_text(encoding="utf-8"))
    l3b = yaml.safe_load((ROOT / l4["base_config_5m"]).read_text(encoding="utf-8"))
    l3 = yaml.safe_load((ROOT / l4["base_config_15m"]).read_text(encoding="utf-8"))
    base = yaml.safe_load((ROOT / l3["base_config"]).read_text(encoding="utf-8"))
    base["lab3"], base["lab3b"], base["lab4"] = l3, l3b, l4
    base["symbols"] = l4["lab4"]["symbols_new"] + l4["lab4"]["symbols_old"]
    return base


def load() -> Config:
    """Lab 4 window and lock."""
    base = _base()
    blk = base["lab4"]["lab4"]
    base["periods"] = dict(blk["periods"])
    base["test_lock"] = dict(blk["test_lock"])
    base["project"]["cache_dir"] = blk["cache_dir"]
    base["alpaca"]["request_start"] = blk["periods"]["train_start"]
    return Config(base)


def load_regression() -> Config:
    """Lab 2's original window, lock and cache, for the old-four regression check only."""
    base = _base()
    rw = base["lab4"]["lab4"]["regression_window"]
    if (base["periods"]["train_start"], base["periods"]["train_end"]) != (rw["train_start"], rw["train_end"]):
        raise SystemExit("config/lab2.yaml TRAIN window differs from the Lab 4 regression window: refused.")
    return Config(base)


def check_rules_hash() -> None:
    """Refuse to run unless rules v1.2, Lab 3b v1.1 and the Lab 4 rules, plan and config block match."""
    l3bconfig.check_rules_hash()                     # also checks Lab 3 (rules v1.2)
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_lab4.sha256").read_text().splitlines()}
    for path in HASHED:
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != want.get(path):
            raise SystemExit(f"Lab 4 hash mismatch on {path}: refused.")
    blk = yaml.safe_load(LAB4_CONFIG.read_text())["lab4"]
    if hashlib.sha256(json.dumps(blk, sort_keys=True).encode()).hexdigest() != want.get("config/lab4.yaml:lab4"):
        raise SystemExit("Lab 4 hash mismatch on config/lab4.yaml block lab4: refused.")
