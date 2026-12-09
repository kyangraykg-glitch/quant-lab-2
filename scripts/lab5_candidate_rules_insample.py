"""Lab 5 Q81 step 2: in-sample description of the draft candidate rules on the FITTING half only.

  python scripts/lab5_candidate_rules_insample.py [--out results/lab5_candidate_rules_insample.json]

The same measures as the held-out evaluation, computed on the 10 fitting episodes the rules were
written from. In-sample agreement is optimistic by construction and is not evidence for either rule.
Held-out logs are never opened (scripts/lab5_replay_fit_review.fit_logs)."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import replay_agreement as ra  # noqa: E402
from lab5 import replay_rules as rr  # noqa: E402
from scripts.lab5_replay_agreement import LEDGER, gate  # noqa: E402
from scripts.lab5_replay_fit_review import fit_logs  # noqa: E402


def main(argv=None) -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(c5.ROOT / "results" / "lab5_candidate_rules_insample.json"))
    a = ap.parse_args(argv)
    split = gate(cfg, json.loads(LEDGER.read_text(encoding="utf-8")))
    id_map = json.loads((c5.ROOT / cfg["replay.official_build.map"]).read_text(encoding="utf-8"))["map"]
    logs = fit_logs(cfg, split, id_map)
    ep_dir = c5.ROOT / cfg["replay.episode_dir"] / "official"
    eps = {e: json.loads((ep_dir / f"{id_map[e]}.json").read_text(encoding="utf-8")) for e in logs}
    scored = {e: "held_out" for e in logs}          # scored in sample: the rules estimate nothing in fit()
    rows = [r for e in logs for r in ra.decisions(logs[e])]
    lab = ra.blind_labels(logs)                    # deviation PD1: no episode ids by group
    majority = Counter(ra.coarse(r["label"]) for r in rows).most_common(1)[0][0]
    out = {"half": "fit (in sample)", "warning": "In-sample agreement on the episodes the rules were written from. "
           "Optimistic by construction; not evidence for either rule.", "candidates": {}}
    for name, rule in (("C1", rr.C1), ("C2", rr.C2), ("C1r", rr.C1r), ("C2r", rr.C2r)):
        res = ra.evaluate(cfg, logs, eps, scored, rule)
        y = [ra.coarse(r["label"]) for r in rows]
        res["baselines"]["majority_class"] = ra.agreement(y, [majority] * len(y))
        res["majority_class_in_sample"] = majority
        res["per_decision"] = [{"episode": lab[r["episode"]], "clock": r["clock"], "state": r["state"], "owner": r["label"],
                                "rule": rule.decide(None, r, eps[r["episode"]])["label"]} for r in rows]
        out["candidates"][name] = res
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for n, r in out["candidates"].items():
        print(n, json.dumps({k: r[k] for k in ("n_decisions", "agreement", "baselines", "long_accuracy", "short_accuracy",
                                                 "levels", "prices")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
