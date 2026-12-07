"""Lab 3b config: config/lab3b.yaml under 'lab3b', on top of config/lab3.yaml ('lab3') and
config/lab2.yaml (root). Both rule hashes are checked before any run."""
from __future__ import annotations

import hashlib
import json

import yaml

from lab2.config import ROOT, Config
from lab3 import config as l3config

LAB3B_CONFIG = ROOT / "config" / "lab3b.yaml"


def load() -> Config:
    l3b = yaml.safe_load(LAB3B_CONFIG.read_text(encoding="utf-8"))
    l3 = yaml.safe_load((ROOT / l3b["base_config"]).read_text(encoding="utf-8"))
    base = yaml.safe_load((ROOT / l3["base_config"]).read_text(encoding="utf-8"))
    base["lab3"] = l3
    base["lab3b"] = l3b
    return Config(base)


def check_rules_hash() -> None:
    """Refuse to run unless rules v1.2 (Lab 3) and the Lab 3b rules match their hash files."""
    l3config.check_rules_hash()
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_lab3b.sha256").read_text().splitlines()}
    got_r = hashlib.sha256((ROOT / "docs" / "rules_lab3b.md").read_bytes()).hexdigest()
    blk = yaml.safe_load(LAB3B_CONFIG.read_text())["trigger5m"]
    got_s = hashlib.sha256(json.dumps(blk, sort_keys=True).encode()).hexdigest()
    if got_r != want["docs/rules_lab3b.md"] or got_s != want["config/lab3b.yaml:trigger5m"]:
        raise SystemExit("Lab 3b rules hash mismatch: refused.")
