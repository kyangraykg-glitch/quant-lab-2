"""Pre-lock check: size of the week-block studentized bootstrap at the confirmatory per-test level
(family alpha / 3, the Bonferroni bound of Holm over each ledger's 3 confirmatory tests) and Holm's
family-wise error over 3 dependent null tests. Synthetic data only. Writes results/lab5_a2_null_alpha.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import analysis_a2 as an  # noqa: E402
from lab5 import config as c5  # noqa: E402
from lab5 import stats_a2 as sa  # noqa: E402
from scripts.lab5_a2_null_check import sample  # noqa: E402

OUT = c5.ROOT / "results" / "lab5_a2_null_alpha.json"


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    fam = cfg["ledgers.A.holm_split.P"]
    a = fam / 3
    sims, reps = 2000, 1999
    rng = np.random.default_rng(cfg["a2.null_check.seed"] + 1)
    out = {"per_test_alpha": a, "family_alpha": fam, "sims": sims, "reps": reps, "results": {}}
    for sc in ("iid", "clustered"):
        rej = fw = 0
        for s in range(sims):
            ps = {}
            x0, wk, date = sample(rng, sc)
            for k in range(3):                           # three tests sharing the clustered component
                x = x0 * 0.6 + rng.normal(0, 0.8, len(x0))
                ps[k] = sa.block_bootstrap_t(x, wk, reps, int(rng.integers(1 << 30)))["p"]
            rej += ps[0] < a
            fw += any(v < fam for v in an.holm_adjusted(ps).values())
        se = np.sqrt(a * (1 - a) / sims)
        out["results"][sc] = {"rejection_at_per_test_alpha": rej / sims, "expected": a, "pass": bool(abs(rej / sims - a) <= 2 * se + 1 / sims),
                              "holm_family_error": fw / sims, "family_pass": bool(fw / sims <= fam + 2 * np.sqrt(fam * (1 - fam) / sims))}
    out["all_pass"] = bool(all(v["pass"] and v["family_pass"] for v in out["results"].values()))
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
