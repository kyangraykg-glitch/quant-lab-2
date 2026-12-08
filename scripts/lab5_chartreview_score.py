"""Score the owner's completed chart-review form against the answer key (rules section 11, Q47,
Q61). Run ONCE, only after the owner returns the completed form. Refuses on a rules-hash mismatch,
on a changed answer key (its SHA-256 is in the selection log) and on a form that is still blank.

  python scripts/lab5_chartreview_score.py --form results/lab5_chartreview/form_completed.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import scoring  # noqa: E402

DIR = c5.ROOT / "results" / "lab5_chartreview"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--form", required=True)
    ap.add_argument("--key", default=str(DIR / "answer_key.json"))
    ap.add_argument("--log", default=str(DIR / "selection_log.json"))
    ap.add_argument("--out", default=str(DIR / "score.json"))
    a = ap.parse_args(argv)
    c5.check_rules_hash()
    cfg = c5.load()
    key_bytes = Path(a.key).read_bytes()
    want = json.loads(Path(a.log).read_text())["answer_key_sha256"]
    if hashlib.sha256(key_bytes).hexdigest() != want:
        raise SystemExit("answer key does not match the SHA-256 in the selection log: refused.")
    form = scoring.parse_form(Path(a.form).read_text(encoding="utf-8"))
    if not any(f["swings_1h"] or f["trend_1h"] for f in form.values()):
        raise SystemExit("the form has no answers yet: refused.")
    res = scoring.score(cfg, form, json.loads(key_bytes))
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    for sid, r in res["definitions"].items():
        print(sid, "pass" if r["clear"]["pass"] else "fail", {k: v for k, v in r["clear"]["checks"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
