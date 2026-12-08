"""Build the official replay (owner approved the interface 2026-12-08; Q75 to Q78).

  python tools/lab5_replay/build_official.py

Uses the sealed sampling already done (results/lab5_replay_manifest.json); nothing is re-drawn.
Each official episode file in data/replay/official/ must match its manifest SHA-256. The episodes
get neutral ids E01..E20 from a permutation on their own seed stream; the E-to-manifest map is
written once to the SEALED results/lab5_replay_official_map.json and must match on every rebuild.
The scale factor and price note are removed from the delivered episodes. The engine and UI code are
the approved code, byte for byte; the build only relabels official episodes in the episode menu and,
for the split build, wraps the UI in a start function called by src/split_loader.js.

Writes (gitignored, they hold official episode data):
  tools/lab5_replay/dist/replay_official.html            one self-contained file
  tools/lab5_replay/dist_split/episodes_official.json    the episodes for the split build
and (committed, code only):
  tools/lab5_replay/dist_split/replay.html               reads the episodes file by file picker
Refuses on any leak check: a manifest id, a stratum label, a symbol, a date, a scale factor or a
network URL in a delivered file."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from lab5 import config as c5  # noqa: E402
sys.path.insert(0, str(HERE))
import build as practice_build  # noqa: E402

LABEL_FROM = 'o.textContent = "Practice " + ep.id;'
LABEL_TO = 'o.textContent = (ep.kind === "practice" ? "Practice " : "Episode ") + ep.id;'
TITLE_FROM, TITLE_TO = "<title>Lab 5 replay (practice)</title>", "<title>Lab 5 replay (official)</title>"
SYMBOLS = ("SPY", "QQQ")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def compact(obj) -> str:
    return json.dumps(obj, separators=(",", ":"))


def official_episodes(cfg) -> tuple[list[dict], dict]:
    ob = "replay.official_build."
    man = json.loads((ROOT / cfg["replay.manifest"]).read_text())
    src = {}
    for e in man["official"]:
        f = ROOT / man["files"][e["id"]]["path"]
        text = f.read_text()
        if sha(text.encode()) != man["files"][e["id"]]["sha256"]:
            raise SystemExit(f"{f.name} does not match its manifest hash; refused.")
        ep = json.loads(text)
        if ep["kind"] != "official" or ep["id"] != e["id"]:
            raise SystemExit(f"{f.name} is not the official episode {e['id']}; refused.")
        src[e["id"]] = ep
    ids = [e["id"] for e in man["official"]]
    k = cfg[ob + "id_seed_stream"]
    rng = np.random.default_rng(np.random.SeedSequence(cfg["replay.seed"]).spawn(k + 1)[k])
    order = [ids[i] for i in rng.permutation(len(ids))]
    eid = {f"{cfg[ob + 'id_prefix']}{n + 1:02d}": rid for n, rid in enumerate(order)}
    strip = set(cfg[ob + "strip_fields"])
    delivered = []
    for e, rid in eid.items():
        ep = {k2: v for k2, v in src[rid].items() if k2 not in strip}
        ep["id"] = e
        delivered.append(ep)
    mp = {"SEALED": "Do not open before the official replay is complete: it links neutral episode ids to the manifest.",
          "map": eid, "seed": cfg["replay.seed"], "id_seed_stream": k,
          "source_sha256": {rid: man["files"][rid]["sha256"] for rid in ids},
          "delivered_sha256": {d["id"]: sha(compact(d).encode()) for d in delivered}}
    path = ROOT / cfg[ob + "map"]
    if path.exists():
        old = json.loads(path.read_text())
        if old != mp:
            raise SystemExit("the sealed official map on disk differs from this build; refused (nothing is re-drawn).")
    else:
        path.write_text(json.dumps(mp, indent=1) + "\n")
    return delivered, mp


def practice_delivered(cfg) -> list[dict]:
    strip = set(cfg["replay.official_build.strip_fields"])
    return [{k: v for k, v in ep.items() if k not in strip} for ep in practice_build.practice_episodes(cfg)]


def leak_check(text: str, man: dict, where: str) -> None:
    bad = []
    hidden_ids = {e["id"] for e in man["official"] + man["reserve"]}
    if set(re.findall(r'"id":"([A-Z]\d+)"', text)) & hidden_ids:
        bad.append("a manifest episode id")
    strata = set(man["candidate_counts"])
    if any(f'"{s}"' in text for s in strata) or '"stratum"' in text:
        bad.append("a stratum label")
    if any(re.search(rf"\b{s}\b", text) for s in SYMBOLS):
        bad.append("a symbol")
    if re.search(r"\b(19|20)\d\d-\d\d-\d\d\b", text):
        bad.append("a date")
    if '"scale"' in text or "price_note" in text:
        bad.append("a scale factor")
    if re.search(r"https?://", text):
        bad.append("a network URL")
    if bad:
        raise SystemExit(f"{where} contains {', '.join(bad)}; refused.")


def page(cfg, episodes_js: str, ui_js: str) -> str:
    src = HERE / "src"
    html = (src / "index.html").read_text()
    assert html.count(TITLE_FROM) == 1
    html = html.replace(TITLE_FROM, TITLE_TO)
    parts = {"/*__STYLE__*/": (src / "style.css").read_text(),
             "/*__TAGS__*/": json.dumps(cfg["replay.tags"], separators=(",", ":")),
             "/*__EPISODES__*/": episodes_js,
             "/*__ENGINE__*/": (src / "engine.js").read_text(),
             "/*__UI__*/": ui_js}
    for k, v in parts.items():
        assert html.count(k) == 1, k
        html = html.replace(k, v.replace("</script", "<\\/script"))
    return html


def build() -> dict:
    c5.check_rules_hash()
    cfg = c5.load()
    ob = "replay.official_build."
    man = json.loads((ROOT / cfg["replay.manifest"]).read_text())
    official, mp = official_episodes(cfg)
    eps = practice_delivered(cfg) + official
    ui = (HERE / "src" / "ui.js").read_text()
    assert ui.count(LABEL_FROM) == 1
    ui = ui.replace(LABEL_FROM, LABEL_TO)
    eps_json = compact(eps)
    leak_check(eps_json, man, "the episodes")

    single = page(cfg, "window.LAB5_EPISODES = " + eps_json + ";", ui)
    leak_check(single, man, "the single-file build")
    split_dir = ROOT / cfg[ob + "split_dir"]
    split_dir.mkdir(parents=True, exist_ok=True)
    ep_path = split_dir / cfg[ob + "split_episodes"]
    loader = (HERE / "src" / "split_loader.js").read_text()
    split_js = ("window.LAB5_EPISODES = null; window.LAB5_EPISODES_SHA256 = \"" + sha(eps_json.encode()) + "\"; "
                "window.LAB5_EPISODES_FILE = \"" + ep_path.name + "\";")
    split = page(cfg, split_js, "window.LAB5_START_UI = function () {\n" + ui + "\n};\n" + loader)
    leak_check(split, man, "the split code file")
    code_bytes = len(split.encode())
    if code_bytes > cfg[ob + "code_max_bytes"]:
        raise SystemExit(f"the split code file is {code_bytes} bytes, over the {cfg[ob + 'code_max_bytes']} target; refused.")

    out_single = ROOT / cfg[ob + "single"]
    out_single.parent.mkdir(parents=True, exist_ok=True)
    out_single.write_text(single)
    ep_path.write_text(eps_json)
    out_code = split_dir / cfg[ob + "split_code"]
    out_code.write_text(split)
    info = {}
    for name, p in (("single", out_single), ("split_code", out_code), ("split_episodes", ep_path)):
        b = p.read_bytes()
        info[name] = {"path": str(p.relative_to(ROOT)), "bytes": len(b), "sha256": sha(b)}
    info["single"]["publishable"] = info["single"]["bytes"] <= cfg[ob + "publish_max_bytes"]
    info["episodes"] = {"official": len(official), "practice": len(eps) - len(official)}
    info["map_sha256"] = sha((ROOT / cfg[ob + "map"]).read_bytes())
    return info


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
