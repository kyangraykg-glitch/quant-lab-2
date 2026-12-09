"""A2 16.10: freeze the eligible experiment list and analysis configuration (pre-outcome). Writes
results/lab5_stage2_spec.json and its hash. This is NOT the outcome-guard file (config
lock.frozen_spec): the guard stays closed until the owner approves the pre-outcome gate."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import allocation as al  # noqa: E402
from lab5 import config as c5  # noqa: E402

OUT = c5.ROOT / "results" / "lab5_stage2_spec.json"
HASH = c5.ROOT / "results" / "lab5_stage2_spec.sha256"
CODE = ["lab5/allocation.py", "lab5/events.py", "lab5/matching.py", "lab5/stats_a2.py", "lab5/ema/core.py",
        "lab5/ema/spec.py", "lab5/costs.py", "lab5/outcomes.py", "lab5/ledgers.py", "lab5/power.py",
        "scripts/lab5_a2_build.py", "scripts/lab5_a2_power.py", "scripts/lab5_ema_census.py",
        "lab5/analysis_a2.py", "scripts/lab5_a2_run.py", "results/lab5_a2_power.json",
        "config/lab5.yaml", "docs/rules_lab5.md", "results/lab5_plan.md"]


def main() -> int:
    c5.check_rules_hash()
    pw = json.loads((c5.ROOT / "results" / "lab5_a2_power.json").read_text(encoding="utf-8"))
    nc = json.loads((c5.ROOT / "results" / "lab5_a2_null_check.json").read_text(encoding="utf-8"))
    na = json.loads((c5.ROOT / "results" / "lab5_a2_null_alpha.json").read_text(encoding="utf-8"))
    nc["all_pass"] = nc["all_pass"] and na["all_pass"]
    gate = {r["test"]: r for r in pw["tests"]}
    tests = []
    for t in al.tests():
        g = gate.get(t["test_id"])
        if "RESERVED" in t["base"]:
            status = "reserved_unnamed"
        elif t["family"] == "T2":
            pooled = gate.get(f"{t['base']}:pooled")
            status = "tier2_exploratory_fdr" if pooled and pooled["powered"] else "estimation_only"
        else:
            status = "confirmatory" if g and g["powered"] else "failed_gate_estimation_only"
        tests.append({**t, "status": status, "n": g["n"] if g else None, "required": g["required"] if g else None})
    conf = [t for t in tests if t["status"] == "confirmatory"]
    if not nc["all_pass"]:
        raise SystemExit("Refused: a null-data check failed.")
    spec = {"frozen": str(date.today()), "outcomes_seen": False, "null_check_all_pass": nc["all_pass"],
            "definitions": c5.load()["a2.definitions"], "ledgers": {k: c5.load()[f"ledgers.{k}.holm_split"] for k in ("A", "B")},
            "confirmatory": len(conf), "by_status": {s: sum(t["status"] == s for t in tests) for s in sorted({t["status"] for t in tests})},
            "tests": tests,
            "files": {f: hashlib.sha256((c5.ROOT / f).read_bytes()).hexdigest() for f in CODE}}
    OUT.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
    HASH.write_text(f"{hashlib.sha256(OUT.read_bytes()).hexdigest()}  results/lab5_stage2_spec.json\n", encoding="utf-8")
    led_p = c5.ROOT / "results" / "lab5_ledger.json"
    led = json.loads(led_p.read_text(encoding="utf-8"))
    led["amendment_a2"]["allocation"] = al.counts()
    led["amendment_a2"]["stage2_spec"] = {"file": "results/lab5_stage2_spec.json", "sha256": HASH.read_text().split()[0],
                                          "confirmatory": len(conf), "by_status": spec["by_status"],
                                          "guard_open": False}
    led_p.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: spec[k] for k in ("confirmatory", "by_status", "null_check_all_pass")}))
    for t in conf:
        print(" ", t["test_id"], t["n"], t["required"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
