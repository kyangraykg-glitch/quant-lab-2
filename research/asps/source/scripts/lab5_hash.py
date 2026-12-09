"""Lab 5 rules hash: docs/rules_lab5.md, config/lab5.yaml (whole file) and results/lab5_plan.md.

  python scripts/lab5_hash.py            check; exits 1 and prints the mismatch if any file changed
  python scripts/lab5_hash.py --write    record new hashes (only at a recorded revision or approval;
                                         the commit says what changed and why)

Every Lab 5 script calls lab5.config.check_rules_hash() before it loads anything and refuses to run
on a mismatch, as in Lab 4."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402


def write() -> None:
    cfg = c5.load()
    lines = [f"{d}  {p}" for p, d in c5.current_hashes().items()]
    (c5.ROOT / cfg["lock.rules_hash"]).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def check() -> int:
    try:
        c5.check_rules_hash()
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 1
    print("Lab 5 rules, config and plan match results/rules_lab5.sha256.")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write()
    elif not sys.argv[1:]:
        sys.exit(check())
    else:
        sys.exit("usage: lab5_hash.py [--write]")
