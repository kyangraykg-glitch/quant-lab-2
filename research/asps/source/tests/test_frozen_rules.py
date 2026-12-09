"""Rules v1.2 are frozen at plan revision 4: fail if docs/rules.md or the detector config changes."""
import hashlib
import json

import yaml

from lab2.config import ROOT


def test_rules_v12_unchanged():
    lines = (ROOT / "results" / "rules_v1_2.sha256").read_text().splitlines()
    want = {l.split()[1]: l.split()[0] for l in lines}
    assert hashlib.sha256((ROOT / "docs" / "rules.md").read_bytes()).hexdigest() == want["docs/rules.md"]
    det = yaml.safe_load((ROOT / "config" / "lab2.yaml").read_text())["detector"]
    got = hashlib.sha256(json.dumps(det, sort_keys=True).encode()).hexdigest()
    assert got == want["config/lab2.yaml:detector"]
