"""Run the replay tool's tests (Node engine tests, the Python replay tests including the iPad smoke
test) and write results/lab5_replay_test_results.json with counts, the build hash and the smoke
results."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "lab5_replay"


def main() -> int:
    node = shutil.which("node")
    out = {"node": None, "pytest": None}
    r = subprocess.run([node, "--test", str(TOOL / "test" / "engine.test.js")], capture_output=True, text=True)
    names = re.findall(r"^(ok|not ok) \d+ - (.*)$", r.stdout, re.M)
    out["node"] = {"passed": sum(1 for s, _ in names if s == "ok"), "failed": sum(1 for s, _ in names if s != "ok"),
                   "tests": [{"name": n, "ok": s == "ok"} for s, n in names], "node_version": subprocess.run(
                       [node, "--version"], capture_output=True, text=True).stdout.strip()}
    p = subprocess.run([sys.executable, "-m", "pytest", "tests/test_lab5_replay.py", "-q", "-rA"], cwd=ROOT,
                       capture_output=True, text=True)
    out["pytest"] = {"summary": p.stdout.strip().splitlines()[-1],
                     "tests": re.findall(r"^(PASSED|FAILED|SKIPPED) tests/test_lab5_replay.py::(\S+)", p.stdout, re.M)}
    smoke = ROOT / "docs" / "lab5_replay_screens" / "smoke_results.json"
    out["ipad_smoke"] = json.loads(smoke.read_text()) if smoke.exists() else None
    out["ipad_smoke_viewport"] = "1180 x 820 CSS px, touch, Chromium (Playwright); not Safari"
    dist = TOOL / "dist" / "replay_practice.html"
    out["build"] = {"path": str(dist.relative_to(ROOT)), "bytes": dist.stat().st_size,
                    "sha256": hashlib.sha256(dist.read_bytes()).hexdigest()}
    ok = out["node"]["failed"] == 0 and p.returncode == 0
    out["all_passed"] = ok
    (ROOT / "results" / "lab5_replay_test_results.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["node"]["passed"], "node tests;", out["pytest"]["summary"], "| all passed:", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
