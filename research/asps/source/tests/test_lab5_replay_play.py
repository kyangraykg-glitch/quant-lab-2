"""Q82 (owner request 2026-12-09): at-price entries, cancel and play to end in the replay tool.
Engine tests, the Python verifier on a log that uses them, and the browser flow on the practice page
and the official single page (practice episode only). No official outcome is read."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab5 import config as c5  # noqa: E402

TOOL = ROOT / "tools" / "lab5_replay"
NODE = shutil.which("node")
CFG = c5.load()
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def _playwright():
    if subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("playwright not available")


@needs_node
def test_at_price_engine_tests_pass():
    r = subprocess.run([NODE, "--test", str(TOOL / "test" / "at_price.test.js")], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and "# fail 0" in r.stdout, r.stdout[-3000:] + r.stderr[-2000:]


@needs_node
def test_python_verifies_a_play_to_end_log(tmp_path):
    from scripts import lab5_replay_verify as v
    p = tmp_path / "log.json"
    r = subprocess.run([NODE, str(TOOL / "test" / "make_play_log.js"), str(p), json.dumps(CFG["replay.tags"])], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    log = json.loads(p.read_text())
    assert v.verify(log)["ok"]
    acts = [x["action"] for x in log["records"]]
    assert {"cancel", "autoplay", "auto_checkpoint"} <= set(acts) and acts[-1] == "episode_end"
    log["records"][acts.index("autoplay")]["params"]["text"] = "edited"
    assert not v.verify(log)["ok"]


@needs_node
@pytest.mark.parametrize("page", ["dist/replay_practice.html", "dist/replay_official.html"])
def test_play_to_end_in_browser(page):
    _playwright()
    f = TOOL / page
    if not f.exists():
        pytest.skip("build first")
    r = subprocess.run([NODE, str(TOOL / "test" / "play.playwright.js"), str(f)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
