"""Lab 5 Part 5: rule-elicitation evaluation on the held-out half of the official replay.

  python scripts/lab5_replay_agreement.py --logs DIR --rule package.module:OBJECT [--out results/...json]

Built and tested on synthetic logs only. It refuses to run until the ledger's replay entry has
`official_replay_completed` true (config `replay.agreement_completed_flag`). Every log must pass
the hash-chain check. The candidate rule is a pre-registered object with fit / decide / levels
(see lab5/replay_agreement.py). fit() sees the fitting half only; scores are on the held-out half
only. The output reports agreement beside four baselines, per-class precision, recall and balanced
accuracy, long and short accuracy, and level, anchor, entry, stop and target agreement. No single
number in it is a stopping criterion."""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import replay_agreement as ra  # noqa: E402
from scripts.lab5_replay_verify import verify  # noqa: E402

LEDGER = c5.ROOT / "results" / "lab5_ledger.json"


class Refused(SystemExit):
    pass


def gate(cfg, ledger: dict) -> dict:
    rep = ledger.get("replay", {})
    if rep.get(cfg["replay.agreement_completed_flag"]) is not True:
        raise Refused("Refused: the official replay is not complete (ledger replay."
                      + cfg["replay.agreement_completed_flag"] + " is not true). Part 5 runs only after it.")
    return rep["holdout_split_by_id"]


def load_logs(d: Path, split: dict) -> dict:
    logs = {}
    for p in sorted(d.glob("*.json")):
        log = json.loads(p.read_text(encoding="utf-8"))
        v = verify(log)
        if not v["ok"]:
            raise Refused(f"Refused: {p.name} fails the hash-chain check ({v['why']} at record {v['at']}).")
        if log["episode"] not in split:
            raise Refused(f"Refused: {p.name} is for {log['episode']}, not an official episode.")
        if log["episode"] in logs:
            raise Refused(f"Refused: two logs for {log['episode']}.")
        logs[log["episode"]] = log
    return logs


def run(cfg, ledger: dict, logs_dir: Path, rule, episode_dir: Path) -> dict:
    split = gate(cfg, ledger)
    logs = load_logs(logs_dir, split)
    episodes = {k: json.loads((episode_dir / f"{k}.json").read_text(encoding="utf-8")) for k in split}
    return ra.evaluate(cfg, logs, episodes, split, rule)


def main(argv=None) -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", required=True)
    ap.add_argument("--rule", required=True, help="package.module:OBJECT")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    gate(cfg, ledger)                       # before anything else is read
    mod, obj = a.rule.split(":")
    rule = getattr(importlib.import_module(mod), obj)
    out = run(cfg, ledger, Path(a.logs), rule, c5.ROOT / cfg["replay.episode_dir"])
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
