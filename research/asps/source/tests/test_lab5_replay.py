"""Replay tool R1 and the replay sample: the Node engine tests, the cross-language hash chain
(JavaScript writes, Python verifies), tamper detection, CSV export, the practice build (practice
episodes only, no official data, no network), disjoint practice and official sessions, and the
iPad-viewport smoke test when a headless browser is available."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lab5 import config as c5

ROOT = c5.ROOT
CFG = c5.load()
TOOL = ROOT / "tools" / "lab5_replay"
DIST = TOOL / "dist" / "replay_practice.html"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def _manifest():
    return json.loads((ROOT / CFG["replay.manifest"]).read_text())


@needs_node
def test_engine_tests_pass():
    r = subprocess.run([NODE, "--test", str(TOOL / "test" / "engine.test.js")], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert "# fail 0" in r.stdout


@pytest.fixture(scope="module")
def log(tmp_path_factory):
    if NODE is None:
        pytest.skip("node not installed")
    p = tmp_path_factory.mktemp("replay") / "log.json"
    r = subprocess.run([NODE, str(TOOL / "test" / "make_log.js"), str(p), json.dumps(CFG["replay.tags"])],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(p.read_text())


def test_python_verifies_the_javascript_chain(log, tmp_path):
    from scripts import lab5_replay_verify as v
    res = v.verify(log)
    assert res["ok"], res
    out = tmp_path / "log.csv"
    v.to_csv(log, str(out))
    assert len(out.read_text(encoding="utf-8").splitlines()) == len(log["records"]) + 1
    assert any(r["action"] == "fill" for r in log["records"])
    assert log["records"][-1]["action"] == "episode_end"


def test_tampering_is_detected(log):
    from scripts import lab5_replay_verify as v
    import copy
    a = copy.deepcopy(log); a["records"][5]["params"]["text"] = "edited"
    assert not v.verify(a)["ok"]
    b = copy.deepcopy(log); del b["records"][7]
    assert not v.verify(b)["ok"]
    c = copy.deepcopy(log); c["records"][3], c["records"][4] = c["records"][4], c["records"][3]
    assert not v.verify(c)["ok"]
    d = copy.deepcopy(log); d["records"] = d["records"][:-2]
    assert not v.verify(d)["ok"]                     # the head no longer matches
    e = copy.deepcopy(log)
    k = next(i for i, r in enumerate(e["records"]) if r["snapshot"]["position"])
    e["records"][k]["snapshot"]["position"]["avg"] += 0.01
    assert not v.verify(e)["ok"]


def test_build_holds_practice_episodes_only():
    html = DIST.read_text()
    m = re.search(r"window\.LAB5_EPISODES = (\[.*?\]);</script>", html, re.S)
    eps = json.loads(m.group(1))
    man = _manifest()
    assert sorted(e["id"] for e in eps) == sorted(e["id"] for e in man["practice"])
    assert all(e["kind"] == "practice" for e in eps)
    others = {e["id"] for e in man["official"] + man["reserve"]}
    assert not others & set(re.findall(r'"id":"([A-Z]\d+)"', html))
    # no official or reserve price series inside the build (where those gitignored files exist here)
    for g in ("official", "reserve"):
        for f in (ROOT / CFG["replay.episode_dir"] / g).glob("*.json"):
            ep = json.loads(f.read_text())
            probe = json.dumps(ep["m1"]["o"][:12], separators=(",", ":"))[1:-1]
            assert probe not in html, f.name


def test_build_is_self_contained_and_current():
    html = DIST.read_text()
    assert not re.search(r"https?://", html)
    assert "connect-src 'none'" in html
    assert "<script src" not in html and "<link" not in html
    for name in ("engine.js", "ui.js"):
        assert (TOOL / "src" / name).read_text().replace("</script", "<\\/script") in html, name
    assert re.fullmatch(r"[A-Za-z0-9._-]+", DIST.name)


def test_practice_and_official_sessions_disjoint_and_spaced():
    man = _manifest()
    import pandas as pd
    from lab5 import data as d5
    sess = pd.DatetimeIndex(d5.dev_sessions(CFG).index)
    pos = {s: i for i, s in enumerate(sess)}
    eps = [(g, pos[pd.Timestamp(e["first_session"])], pos[pd.Timestamp(e["last_session"])])
           for g in ("practice", "official", "reserve") for e in man[g]]
    eps.sort(key=lambda x: x[1])
    for (g1, a1, b1), (g2, a2, b2) in zip(eps, eps[1:]):
        assert a2 - b1 - 1 >= CFG["replay.min_gap_sessions"]
    assert len(man["official"]) == 20 and len(man["practice"]) == 2 and len(man["reserve"]) == 8
    counts = {}
    for e in man["official"]:
        counts[e["stratum"]] = counts.get(e["stratum"], 0) + 1
    assert set(counts.values()) == {CFG["replay.official_per_stratum"]}
    split = man["holdout_split"]
    assert sorted(split.values()).count("held_out") == 10


def test_replay_exclusion_fraction_recorded():
    led = json.loads((ROOT / "results" / "lab5_ledger.json").read_text())
    assert led["replay"]["excluded_fraction"] <= CFG["replay.exclusion_stop_fraction"]
    assert led["replay"]["official_replay_started"] is False
    assert led["replay"]["split_recorded_before_any_rule_fitted"] is True


@needs_node
def test_ipad_smoke():
    try:
        subprocess.run([NODE, "-e", "require('playwright')"], check=True, capture_output=True, timeout=60)
    except Exception:
        pytest.skip("no headless browser")
    r = subprocess.run([NODE, str(TOOL / "test" / "smoke.playwright.js")], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0 and "smoke ok" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]
