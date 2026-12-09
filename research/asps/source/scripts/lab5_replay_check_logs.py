"""Lab 5 official replay: freeze check, log integrity and completeness, and safe receipt of logs.

  python scripts/lab5_replay_check_logs.py --freeze               check the frozen sample only
  python scripts/lab5_replay_check_logs.py LOG.json [...]          check logs (nothing is stored)
  python scripts/lab5_replay_check_logs.py --accept LOG.json [...] check, then store each log in
                                                                   data/replay/logs/ and its hash in
                                                                   the ledger

Freeze: the protocol, the sealed manifest, the sealed official map, the held-out split, and the
delivered episodes file must match the hashes in the ledger, or nothing else runs.

A log passes when its hash chain verifies (Python) and the approved engine re-runs every record
and reproduces the same head hash (Node, Engine.fromLog). Completeness is reported as: the episode
ended, and every checkpoint was answered. A log for an episode already stored must contain every
earlier stored record unchanged, in order (a resumed log only appends); anything else is refused,
unless the owner has approved replacing that episode's stored log: then --supersede EPISODE --reason
TEXT moves the stored log to data/replay/logs/superseded/ (kept, never deleted), records the
replacement and its reason in the ledger, and stores the new log.
Practice logs (P1, P2) are reported as practice and never stored (Q78).

The output reports integrity and completeness only: no fills, prices, outcomes or totals."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from scripts.lab5_replay_verify import verify  # noqa: E402

ROOT = c5.ROOT
LEDGER = ROOT / "results" / "lab5_ledger.json"
TOOL = ROOT / "tools" / "lab5_replay"
sha = lambda b: hashlib.sha256(b).hexdigest()


def split_sha(split: dict) -> str:
    return sha(json.dumps(split, sort_keys=True, separators=(",", ":")).encode())


def freeze_check(cfg, ledger: dict) -> dict:
    rep = ledger["replay"]
    ob = rep["official_build"]
    checks = {
        "protocol": (ROOT / cfg["replay.protocol"], rep["protocol_sha256"]),
        "manifest": (ROOT / cfg["replay.manifest"], rep["manifest_sha256"]),
        "official_map": (ROOT / cfg["replay.official_build.map"], ob["official_map_sha256"]),
        "delivered_episodes": (ROOT / ob["split_episodes"]["path"], ob["split_episodes"]["sha256"]),
        "delivered_single_page": (ROOT / ob["single"]["path"], ob["single"]["sha256"]),
    }
    out = {}
    for k, (p, want) in checks.items():
        out[k] = p.exists() and sha(p.read_bytes()) == want
    out["holdout_split"] = split_sha(rep["holdout_split_by_id"]) == rep["holdout_split_sha256"]
    man = json.loads((ROOT / cfg["replay.manifest"]).read_text())
    out["split_matches_manifest"] = rep["holdout_split_by_id"] == man["holdout_split"]
    bad = [k for k, v in out.items() if not v]
    if bad:
        raise SystemExit("Refused: the frozen replay sample changed: " + ", ".join(bad))
    return out


def episodes_path(ledger: dict) -> Path:
    return ROOT / ledger["replay"]["official_build"]["split_episodes"]["path"]


def store_dir(cfg) -> Path:
    return ROOT / cfg["replay.episode_dir"] / "logs"


def node_check(cfg, ledger: dict, log_path: Path) -> dict:
    node = shutil.which("node")
    if node is None:
        raise SystemExit("node is needed to re-run logs through the engine")
    with tempfile.TemporaryDirectory() as td:
        tags = Path(td) / "tags.json"
        tags.write_text(json.dumps(cfg["replay.tags"]))
        eps = episodes_path(ledger)
        r = subprocess.run([node, str(TOOL / "test" / "check_log.js"), str(eps), str(tags), str(log_path)],
                           capture_output=True, text=True, timeout=300)
    return json.loads(r.stdout.strip().splitlines()[-1])


def check(cfg, ledger: dict, p: Path) -> dict:
    text = p.read_text(encoding="utf-8")
    log = json.loads(text)
    v = verify(log)
    if not v["ok"]:
        return {"file": p.name, "ok": False, "why": f"hash chain: {v['why']} at record {v['at']}"}
    res = {"file": p.name, **node_check(cfg, ledger, p)}
    if not res["ok"]:
        return res
    res["complete"] = res["ended"] and res["checkpoints_answered"] == res["checkpoints_total"]
    res["sha256"] = sha(text.encode())
    return res


def accept(cfg, ledger: dict, p: Path, res: dict, supersede: str | None = None,
           reason: str | None = None) -> str:
    if res["kind"] == "practice":
        return "practice log: not stored, excluded from the official analysis"
    store = store_dir(cfg)
    store.mkdir(parents=True, exist_ok=True)
    dest = store / f"{res['episode']}.json"
    new = json.loads(p.read_text(encoding="utf-8"))
    if dest.exists():
        old = json.loads(dest.read_text(encoding="utf-8"))
        if new["records"][:len(old["records"])] != old["records"]:
            if supersede != res["episode"]:
                return "REFUSED: this log does not contain the stored log's records unchanged (nothing stored)"
            old_text = dest.read_bytes()
            old_sha = sha(old_text)
            kept = store / "superseded" / f"{res['episode']}_{old_sha[:12]}.json"
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(old_text)
            ledger["replay"].setdefault("superseded_logs", []).append(
                {"episode": res["episode"], "old_sha256": old_sha, "old_records": len(old["records"]),
                 "kept_at": str(kept.relative_to(ROOT)), "new_sha256": res["sha256"], "reason": reason})
            ledger["replay"]["official_logs"][res["episode"]][-1]["superseded"] = True
        if len(new["records"]) == len(old["records"]):
            return "already stored (identical)"
    shutil.copyfile(p, dest)
    logs = ledger["replay"].setdefault("official_logs", {})
    logs.setdefault(res["episode"], []).append({"sha256": res["sha256"], "records": res["records"],
                                                 "complete": res["complete"], "head": res["head"]})
    LEDGER.write_text(json.dumps(ledger, indent=1) + "\n", encoding="utf-8")
    return "stored" + ("" if res["complete"] else " (incomplete: send the finished log later)")


def status(ledger: dict) -> dict:
    logs = ledger["replay"].get("official_logs", {})
    done = sorted(k for k, v in logs.items() if v[-1]["complete"])
    ids = [f"{c5.load()['replay.official_build.id_prefix']}{i:02d}" for i in range(1, 21)]
    return {"complete": len(done), "of": len(ids), "in_progress": sorted(set(logs) - set(done)),
            "not_started": [i for i in ids if i not in logs]}


def main(argv=None) -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--accept", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--supersede", metavar="EPISODE", help="owner-approved replacement of this episode's stored log")
    ap.add_argument("--reason", help="required with --supersede: the owner's approval, recorded in the ledger")
    a = ap.parse_args(argv)
    if a.supersede and not (a.accept and a.reason):
        raise SystemExit("--supersede needs --accept and --reason")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    print(json.dumps({"freeze": freeze_check(cfg, ledger)}))
    for f in a.logs:
        res = check(cfg, ledger, Path(f))
        if a.accept and res.get("ok"):
            res["receipt"] = accept(cfg, ledger, Path(f), res, a.supersede, a.reason)
            ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
        print(json.dumps({k: v for k, v in res.items() if k != "head"}))
    if a.accept or a.logs:
        print(json.dumps({"progress": status(ledger)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
