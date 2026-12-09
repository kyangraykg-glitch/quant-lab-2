"""Write results/rules_lab4.sha256 (rules, config block lab4, plan). Run only at a recorded revision
or approval; the commit says what changed."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
h = lambda b: hashlib.sha256(b).hexdigest()
blk = yaml.safe_load((ROOT / "config" / "lab4.yaml").read_text())["lab4"]
lines = [f"{h((ROOT / 'docs/rules_lab4.md').read_bytes())}  docs/rules_lab4.md",
         f"{h(json.dumps(blk, sort_keys=True).encode())}  config/lab4.yaml:lab4 (json, sorted keys)",
         f"{h((ROOT / 'results/lab4_plan.md').read_bytes())}  results/lab4_plan.md"]
(ROOT / "results" / "rules_lab4.sha256").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
