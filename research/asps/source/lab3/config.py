"""Lab 3 config: config/lab3.yaml under the key 'lab3', on top of its base (config/lab2.yaml)."""
from __future__ import annotations

import hashlib
import json

import yaml

from lab2.config import ROOT, Config

LAB3_CONFIG = ROOT / "config" / "lab3.yaml"


def load() -> Config:
    l3 = yaml.safe_load(LAB3_CONFIG.read_text(encoding="utf-8"))
    base = yaml.safe_load((ROOT / l3["base_config"]).read_text(encoding="utf-8"))
    base["lab3"] = l3
    return Config(base)


def check_rules_hash() -> None:
    """Refuse to run if docs/rules_lab3.md or the setups block differ from results/rules_lab3.sha256."""
    want = {l.split()[1]: l.split()[0] for l in (ROOT / "results" / "rules_lab3.sha256").read_text().splitlines()}
    got_r = hashlib.sha256((ROOT / "docs" / "rules_lab3.md").read_bytes()).hexdigest()
    setups = yaml.safe_load(LAB3_CONFIG.read_text())["setups"]
    got_s = hashlib.sha256(json.dumps(setups, sort_keys=True).encode()).hexdigest()
    if got_r != want["docs/rules_lab3.md"] or got_s != want["config/lab3.yaml:setups"]:
        raise SystemExit("Lab 3 rules hash mismatch: refused.")
