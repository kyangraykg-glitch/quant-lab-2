"""Official log receipt (Q80): freeze check, integrity by exact re-run, completeness, practice
exclusion, and append-only receipt. Uses practice episode P1 and a relabelled copy of it only;
no official episode bars are read or played."""
from __future__ import annotations

import copy
import json
import shutil
import subprocess

import pytest

from lab5 import config as c5
from scripts import lab5_replay_check_logs as chk

ROOT = c5.ROOT
CFG = c5.load()
NODE = shutil.which("node")
TOOL = ROOT / "tools" / "lab5_replay"
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")

PLAY = r"""
const fs = require("node:fs"); const A = process.argv.slice(1); const R = require(A[0]);
const ep = { ...JSON.parse(fs.readFileSync(A[1], "utf8")), tags: JSON.parse(A[2]) };
const steps = Number(A[4]), word = A[5];
let n = 0; const e = new R.Engine(ep, { wall: () => "2026-12-09T10:00:" + String(n++ % 60).padStart(2, "0") + "Z" });
for (let k = 0; k < steps && !e.ended; k++) {
  if (e.pendingCheckpoint()) e.decide({ kind: e.position ? "hold" : "wait", text: word + " " + k });
  else e.advance("1h");
  if (k === 3) e.drawCreate("hline", [{ g: e.clock - 1, p: 100 }], "1h");
}
fs.writeFileSync(A[3], JSON.stringify(e.exportLog()));
"""


def play(tmp, ep: dict, steps: int, word="wait", name="log.json"):
    ef = tmp / f"ep_{ep['id']}.json"
    ef.write_text(json.dumps(ep))
    out = tmp / name
    subprocess.run([NODE, "-e", PLAY, str(TOOL / "src" / "engine.js"), str(ef), json.dumps(CFG["replay.tags"]),
                    str(out), str(steps), word], check=True, timeout=300)
    return out


@pytest.fixture()
def env(tmp_path, monkeypatch):
    ledger = json.loads(chk.LEDGER.read_text())
    p1 = json.loads((TOOL / "episodes" / "P1.json").read_text())
    fake = {**copy.deepcopy(p1), "id": "E99", "kind": "official"}
    eps = tmp_path / "eps.json"
    eps.write_text(json.dumps([p1, fake]))
    led = tmp_path / "ledger.json"
    led.write_text(json.dumps(ledger))
    monkeypatch.setattr(chk, "episodes_path", lambda _l: eps)
    monkeypatch.setattr(chk, "store_dir", lambda _c: tmp_path / "store")
    monkeypatch.setattr(chk, "LEDGER", led)
    return {"tmp": tmp_path, "p1": p1, "fake": fake, "ledger": ledger}


def test_freeze_check_passes_and_refuses_a_changed_split():
    ledger = json.loads(chk.LEDGER.read_text())
    assert all(chk.freeze_check(CFG, ledger).values())
    bad = copy.deepcopy(ledger)
    k = next(iter(bad["replay"]["holdout_split_by_id"]))
    bad["replay"]["holdout_split_by_id"][k] = "fit" if bad["replay"]["holdout_split_by_id"][k] == "held_out" else "held_out"
    with pytest.raises(SystemExit, match="holdout_split"):
        chk.freeze_check(CFG, bad)


@needs_node
def test_complete_practice_log_passes_and_is_not_stored(env):
    f = play(env["tmp"], env["p1"], 600)
    res = chk.check(CFG, env["ledger"], f)
    assert res["ok"] and res["complete"] and res["kind"] == "practice"
    assert res["checkpoints_answered"] == res["checkpoints_total"] > 0
    assert "not stored" in chk.accept(CFG, env["ledger"], f, res)
    assert not (env["tmp"] / "store").exists()
    assert not {"fill", "price", "pnl", "profit"} & set(res)            # integrity only


@needs_node
def test_tampered_log_refused(env):
    f = play(env["tmp"], env["p1"], 20)
    log = json.loads(f.read_text())
    log["records"][3]["params"]["text"] = "changed"
    f.write_text(json.dumps(log))
    res = chk.check(CFG, env["ledger"], f)
    assert not res["ok"] and "hash chain" in res["why"]


@needs_node
def test_valid_chain_that_engine_cannot_reproduce_is_refused(env):
    from scripts.lab5_replay_verify import GENESIS, canon
    import hashlib
    f = play(env["tmp"], env["p1"], 10)
    log = json.loads(f.read_text())
    log["records"][2]["params"]["text"] = ""                             # re-chain it so only a re-run can tell
    prev = log["records"][1]["hash"]
    for r in log["records"][2:]:
        r["prev"] = prev
        c = {k: v for k, v in r.items() if k not in ("prev", "hash")}
        r["hash"] = prev = hashlib.sha256((prev + canon(c)).encode()).hexdigest()
    log["head"] = prev
    f.write_text(json.dumps(log))
    res = chk.check(CFG, env["ledger"], f)
    assert not res["ok"]


@needs_node
def test_resumed_log_appends_and_a_rewrite_is_refused(env):
    t = env["tmp"]
    part = play(t, env["fake"], 12, name="part.json")
    res = chk.check(CFG, env["ledger"], part)
    assert res["ok"] and not res["complete"]
    assert chk.accept(CFG, env["ledger"], part, res).startswith("stored (incomplete")
    full = play(t, env["fake"], 600, name="full.json")
    res2 = chk.check(CFG, env["ledger"], full)
    assert res2["complete"] and chk.accept(CFG, json.loads(chk.LEDGER.read_text()), full, res2) == "stored"
    other = play(t, env["fake"], 600, word="different", name="other.json")
    res3 = chk.check(CFG, env["ledger"], other)
    assert res3["ok"]
    assert chk.accept(CFG, json.loads(chk.LEDGER.read_text()), other, res3).startswith("REFUSED")
    stored = json.loads((t / "store" / "E99.json").read_text())
    assert stored == json.loads(full.read_text())
    hist = json.loads(chk.LEDGER.read_text())["replay"]["official_logs"]["E99"]
    assert [h["complete"] for h in hist] == [False, True]
