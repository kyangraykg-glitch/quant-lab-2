"""Events required per test for the 96 / 120 / 144 test ceilings under the proposed Ledger A (4%)
and Ledger B (1%) allocations, at the planning sigma, delta and DEFF (no outcome, no event count).
Writes results/lab5_power_ceilings.json. Refuses on a rules-hash mismatch."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import power  # noqa: E402


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    rows = power.ceiling_table(cfg)
    out = {"basis": "planning values (sigma 1.5 ATR15, delta 0.15 ATR15, DEFF 1.3, power 0.80); "
                    "all of a ceiling's tests placed in one ledger (worst case)",
           "status": cfg["ledgers.status"], "rows": rows}
    (c5.ROOT / "results" / "lab5_power_ceilings.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in rows:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
