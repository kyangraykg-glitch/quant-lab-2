"""Verify an exported replay log (tool R1): schema, sequence and the SHA-256 hash chain, recomputed
from each record's canonical JSON exactly as tools/lab5_replay/src/engine.js writes it; then write
the records as CSV. Any edit, deletion or reorder breaks the chain. A truncated log verifies only
up to its own head, so the head is printed for comparison with the owner's copy.

  python scripts/lab5_replay_verify.py replay_P1_00042.json --csv out.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys

GENESIS = "0" * 64
RECORD_KEYS = {"seq", "clock", "clock_label", "wall", "action", "params", "snapshot", "prev", "hash"}
ACTIONS = {"start", "decide", "enter", "add", "exit", "modify", "advance", "reveal", "fill", "episode_end",
           "draw_create", "draw_edit", "draw_delete", "undo", "redo", "marker", "note",
           "cancel", "autoplay", "auto_checkpoint"}


def _num(x) -> str:
    """JavaScript's number-to-string for JSON (integers without '.0'; exponent without padding)."""
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        return str(x)
    if math.isnan(x) or math.isinf(x):
        return "null"
    if x == int(x) and abs(x) < 1e21:
        return str(int(x))
    r = repr(x)
    if "e" in r:
        m, e = r.split("e")
        e = int(e)
        r = f"{m}e{'+' if e > 0 else '-'}{abs(e)}"
    return r


def canon(x) -> str:
    if x is None:
        return "null"
    if isinstance(x, (bool, int, float)):
        return _num(x)
    if isinstance(x, str):
        return json.dumps(x, ensure_ascii=False)
    if isinstance(x, list):
        return "[" + ",".join(canon(v) for v in x) + "]"
    if isinstance(x, dict):
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canon(x[k]) for k in sorted(x)) + "}"
    raise TypeError(type(x))


def verify(log: dict) -> dict:
    if log.get("schema") != "lab5-replay-log-1":
        return {"ok": False, "at": None, "why": "schema"}
    prev = GENESIS
    for i, r in enumerate(log["records"]):
        if set(r) != RECORD_KEYS:
            return {"ok": False, "at": i, "why": f"record keys {sorted(set(r) ^ RECORD_KEYS)}"}
        if r["action"] not in ACTIONS:
            return {"ok": False, "at": i, "why": f"unknown action {r['action']}"}
        if r["seq"] != i:
            return {"ok": False, "at": i, "why": "sequence"}
        if r["prev"] != prev:
            return {"ok": False, "at": i, "why": "previous hash"}
        content = {k: v for k, v in r.items() if k not in ("prev", "hash")}
        if hashlib.sha256((prev + canon(content)).encode("utf-8")).hexdigest() != r["hash"]:
            return {"ok": False, "at": i, "why": "content hash"}
        prev = r["hash"]
    if log.get("head") != prev:
        return {"ok": False, "at": len(log["records"]), "why": "head does not match the last record"}
    return {"ok": True, "records": len(log["records"]), "head": prev}


def to_csv(log: dict, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["episode", "seq", "clock", "clock_label", "wall", "action", "params", "position", "queue", "hash"])
        for r in log["records"]:
            w.writerow([log["episode"], r["seq"], r["clock"], r["clock_label"], r["wall"], r["action"],
                        json.dumps(r["params"], sort_keys=True), json.dumps(r["snapshot"]["position"], sort_keys=True),
                        json.dumps(r["snapshot"]["queue"], sort_keys=True), r["hash"]])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--csv")
    a = ap.parse_args(argv)
    log = json.loads(open(a.log, encoding="utf-8").read())
    res = verify(log)
    print(json.dumps(res))
    if not res["ok"]:
        return 1
    if a.csv:
        to_csv(log, a.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
