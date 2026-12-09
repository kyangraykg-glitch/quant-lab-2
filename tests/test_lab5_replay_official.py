"""Approved-interface port (A1 replay, interface approved 2026-12-08) and the official replay build.
Reads ids, kinds, session numbers and hashes only: no official episode is analysed."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys

import pytest

from lab5 import config as c5

ROOT = c5.ROOT
CFG = c5.load()
TOOL = ROOT / "tools" / "lab5_replay"
sys.path.insert(0, str(TOOL))
import build as practice_build  # noqa: E402
import build_official  # noqa: E402

NODE = shutil.which("node")
PRACTICE = TOOL / "dist" / "replay_practice.html"
OB = "replay.official_build."
# The engine of the owner's approved page (R1 build 16d3f604...) was c43d0415... (block) / ee6c0d8e... (engine.js).
# Q82 (owner request 2026-12-09) changed it: at-price entries, cancel, play to end. Old logs still replay exactly.
ENGINE_BLOCK_SHA256_R1 = "c43d04159e377781335e597ae02f36ff807479db2f62d2b588c343ddee7b01a9"
ENGINE_JS_SHA256_R1 = "ee6c0d8e5c5c8e3164a38ca62bec56f00617b9c1e08842bcfcf3e6c0d2f16526"
ENGINE_BLOCK_SHA256 = "d9831e4b45e14f611756bbe466a909566e48073d416cf87f026413f072199586"
ENGINE_JS_SHA256 = "1f3b80a8fc53ff2459bccf134bf822ffd6b9f87eb807cb6d19e931ac6254781d"
# The exact port of the approved page, before the forced-export timing fix.
APPROVED_PORT_SHA256 = "ebc1c89b4e1521f28862a876aac3fd05c66cc468232efaa08fe35520510edd93"
FIX_NEW = "setTimeout(forceExport, 0); }  // after the decision dialog closes"
FIX_OLD = "forceExport(); }"
sha = lambda b: hashlib.sha256(b).hexdigest()


@pytest.fixture(scope="module")
def builds():
    practice_build.build()
    info = build_official.build()
    return {"practice": PRACTICE.read_text(), "single": (ROOT / info["single"]["path"]).read_text(),
            "split": (ROOT / info["split_code"]["path"]).read_text(),
            "episodes": (ROOT / info["split_episodes"]["path"]).read_text(), "info": info}


def engine_block(html: str) -> str:
    a = html.index("<script>/* Lab 5 replay engine")
    return html[a:html.index("</script>", a) + len("</script>")]


def test_engine_unchanged_in_every_build(builds):
    assert sha((TOOL / "src" / "engine.js").read_bytes()) == ENGINE_JS_SHA256
    for k in ("practice", "single", "split"):
        assert sha(engine_block(builds[k]).encode()) == ENGINE_BLOCK_SHA256, k


def test_practice_build_is_the_approved_port_plus_one_fix(builds):
    p = builds["practice"]
    for before, after in reversed(json.loads((TOOL / "test" / "q82_patch.json").read_text())["pairs"]):   # Q82
        assert p.count(after) == 1
        p = p.replace(after, before)
    assert sha(engine_block(p).encode()) == ENGINE_BLOCK_SHA256_R1
    assert p.count(FIX_NEW) == 1
    p = p.replace(FIX_NEW, FIX_OLD)
    for before, after in json.loads((TOOL / "test" / "d1_patch.json").read_text())["pairs"]:   # the D1 fix
        assert p.count(after) == 1
        p = p.replace(after, before)
    assert sha(p.encode()) == APPROVED_PORT_SHA256


def test_d1_fix_touches_only_ui_resume_code():
    ui = (TOOL / "src" / "ui.js").read_text()
    assert "officialResume" in ui and ui.count('id="a-new"') == 1                  # Start fresh only in the practice dialog
    assert 'if (saved && ep.kind !== "practice") { officialResume(ep, saved); return; }' in ui
    assert sha((TOOL / "src" / "engine.js").read_bytes()) == ENGINE_JS_SHA256


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_d1_in_browser(builds):
    if subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("playwright not available")
    r = subprocess.run([NODE, str(TOOL / "test" / "d1.playwright.js")], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and "d1 ok" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]


def test_no_confirm_or_download_anywhere(builds):
    for k in ("practice", "single", "split"):
        t = builds[k]
        assert "confirm(" not in t and "a.download" not in t and ".download =" not in t and "new Blob(" not in t, k


def test_approved_changes_present(builds):
    p = builds["practice"]
    assert re.search(r"</title>\n<meta name=\"claude:search\" content=\"[^\"]+\">", p)
    assert '<button id="btn-paste" class="ghost">Paste</button>' in p and 'id="file-import"' in p
    assert 'cup: "#ff7eb6", cdown: "#8a8f9c", up: "#26a69a", down: "#ef5350"' in p
    assert "up ? COL.cup : COL.cdown" in p and p.count("COL.cup") == 2
    assert 'stop: "#ef5350", target: "#26a69a"' in p
    assert "navigator.clipboard.writeText(text)" in p and "R.Engine.fromLog(withTags(ep), log)" in p


@pytest.mark.skipif(NODE is None, reason="node not installed")
@pytest.mark.parametrize("which", ["practice", "single"])
def test_dialogs_in_browser(builds, which):
    if subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("playwright not available")
    f = PRACTICE if which == "practice" else ROOT / builds["info"]["single"]["path"]
    r = subprocess.run([NODE, str(TOOL / "test" / "dialogs.playwright.js"), str(f)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and "dialogs ok" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]
    res = json.loads(r.stdout.split("dialogs ok ", 1)[1])
    assert res["export_equals_log"] and res["clipboard_equals_log"] and res["paste_head_identical"]
    assert res["forced_export_shown"] and res["forced_export_stays"] and res["native_dialogs"] == []


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_official_builds_in_browser(builds):
    if subprocess.run([NODE, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("playwright not available")
    r = subprocess.run([NODE, str(TOOL / "test" / "official.playwright.js")], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and "official ok" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]


def test_official_episodes_and_ids(builds):
    eps = json.loads(builds["episodes"])
    assert [e["id"] for e in eps] == ["P1", "P2"] + [f"E{i:02d}" for i in range(1, 21)]
    assert [e["kind"] for e in eps] == ["practice"] * 2 + ["official"] * 20
    for e in eps:
        n = [s["n"] for s in e["sessions"]]
        assert n == list(range(-CFG["replay.lookback_sessions"], 0)) + list(range(1, CFG["replay.episode_sessions"] + 1))
        assert max(max(b["s"]) for b in e["bars"].values()) <= CFG["replay.episode_sessions"]
        assert max(e["m1"]["s"]) <= CFG["replay.episode_sessions"] and min(e["m1"]["s"]) >= 1
        assert "scale" not in e and "price_note" not in e
    assert builds["info"]["episodes"] == {"official": 20, "practice": 2}


def test_official_map_is_a_permutation_and_stable(builds):
    man = json.loads((ROOT / CFG["replay.manifest"]).read_text())
    mp = json.loads((ROOT / CFG[OB + "map"]).read_text())
    assert mp["SEALED"] and sorted(mp["map"].values()) == sorted(e["id"] for e in man["official"])
    assert list(mp["map"].values()) != [e["id"] for e in man["official"]]          # the order is shuffled
    again = build_official.build()
    assert again == builds["info"]                                                   # deterministic, nothing re-drawn


def test_no_labels_dates_symbols_or_scale_in_delivered_files(builds):
    man = json.loads((ROOT / CFG["replay.manifest"]).read_text())
    for k in ("single", "split", "episodes"):
        build_official.leak_check(builds[k], man, k)                                  # raises on a leak
        assert not re.search(r'"id":"R\d+"', builds[k])
        for s in man["candidate_counts"]:
            assert f'"{s}"' not in builds[k]


def test_leak_check_refuses():
    man = json.loads((ROOT / CFG["replay.manifest"]).read_text())
    for bad in ('{"id":"R01"}', '{"stratum":"x"}', '"trending"', "SPY", "2019-03-04", '{"scale":0.2}', "https://x"):
        with pytest.raises(SystemExit):
            build_official.leak_check(bad, man, "probe")


def test_sizes_and_split_hash(builds):
    info = builds["info"]
    assert info["split_code"]["bytes"] <= CFG[OB + "code_max_bytes"]
    assert info["single"]["publishable"]
    assert f'window.LAB5_EPISODES_SHA256 = "{sha(builds["episodes"].encode())}"' in builds["split"]
    for k in ("single", "split"):
        assert "connect-src 'none'" in builds[k] and not re.search(r"https?://", builds[k])
    assert "<title>Lab 5 replay (official)</title>" in builds["single"]


def test_practice_build_still_refuses_official_ids():
    html = PRACTICE.read_text()
    man = json.loads((ROOT / CFG["replay.manifest"]).read_text())
    assert not set(re.findall(r'"id":"([A-Z]\d+)"', html)) & {e["id"] for e in man["official"] + man["reserve"]}
    assert '"id":"E01"' not in html
