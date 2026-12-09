"""Q81 steps 2-3: the one held-out agreement evaluation of the frozen candidate rules C1r and C2r.

  python scripts/lab5_candidate_rules_freeze.py   (done once; writes results/lab5_candidate_rules.sha256)
  python scripts/lab5_candidate_rules_heldout.py  (runs once; refuses if the freeze hash does not match
                                                   or the ledger shows a previous run)
Output: aggregate metrics only (no episode ids, no group membership: PD1)."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import replay_rules as rr  # noqa: E402
from scripts.lab5_replay_agreement import LEDGER, Refused, run  # noqa: E402
from scripts.lab5_replay_fit_review import LOG_DIR  # noqa: E402

FROZEN = ["config/lab5_candidate_rules.yaml", "lab5/replay_rules.py", "lab5/replay_agreement.py",
          "scripts/lab5_replay_agreement.py", "scripts/lab5_candidate_rules_heldout.py"]
HASH = c5.ROOT / "results" / "lab5_candidate_rules.sha256"
OUT = c5.ROOT / "results" / "lab5_candidate_rules_heldout.json"
RULES = ("C1r", "C2r")
CAVEATS = ["Owner was unblinded to group membership after the replay and before the rules were frozen (PD1).",
           "Sparse checkpoint participation: most decisions were one early order then Play to end.",
           "Trade-management evidence is incomplete (Play to end; auto checkpoints are not decisions).",
           "No EMA information was shown during the replay.",
           "Defect D4 orders are tool artefacts; unresolved positions were marked at the last close.",
           "Agreement is not evidence of profitability; poor agreement does not invalidate market-behaviour research."]


def digests() -> dict:
    return {f: hashlib.sha256((c5.ROOT / f).read_bytes()).hexdigest() for f in FROZEN}


def freeze() -> None:
    HASH.write_text("".join(f"{d}  {f}\n" for f, d in digests().items()), encoding="utf-8")
    led = json.loads(LEDGER.read_text(encoding="utf-8"))
    led["replay"]["candidate_rules_freeze"] = {
        "date": str(date.today()), "rules": list(RULES), "files": digests(),
        "metrics": "replay_agreement.evaluate: coarse agreement, balanced accuracy, episode-bootstrap 95% CI, "
                   "per-class precision/recall/balanced accuracy (enter, wait, skip), long and short accuracy, "
                   "fine-label agreement, baselines (majority class from the fitting half, always wait, always skip, "
                   "1h trend), levels and anchors recall/precision, entry/stop/target within tolerance",
        "tolerances": "config replay.agreement (level 0.25, entry 0.25, stop/target 0.50 ATR15; anchors 2 bars, 0.25 ATR15)",
        "held_out_read": False}
    LEDGER.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    if "--freeze" in (argv or sys.argv[1:]):
        freeze()
        print(HASH.read_text(encoding="utf-8"))
        return 0
    led = json.loads(LEDGER.read_text(encoding="utf-8"))
    fz = led["replay"].get("candidate_rules_freeze")
    if not fz or fz["files"] != digests():
        raise Refused("Refused: candidate rules are not frozen, or a frozen file changed since the freeze.")
    if fz["held_out_read"]:
        raise Refused("Refused: the held-out evaluation has already been run once (Q81 step 3).")
    fz["held_out_read"] = True                          # recorded before the logs are opened
    LEDGER.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")
    id_map = json.loads((c5.ROOT / cfg["replay.official_build.map"]).read_text(encoding="utf-8"))["map"]
    ep_dir = c5.ROOT / cfg["replay.episode_dir"] / "official"
    out = {"half": "held_out", "caveats": CAVEATS, "candidates": {}}
    for n in RULES:
        out["candidates"][n] = run(cfg, led, LOG_DIR, getattr(rr, n), ep_dir, id_map)
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    fz["result"] = str(OUT.relative_to(c5.ROOT))
    LEDGER.write_text(json.dumps(led, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
