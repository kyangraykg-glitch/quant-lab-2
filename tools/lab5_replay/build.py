"""Build tools/lab5_replay/dist/replay_practice.html: one self-contained file (no network, no
external library) with the engine, the UI and the PRACTICE episodes only. Refuses any episode that
is not a practice episode listed in the sealed manifest with a matching SHA-256, and refuses to
write a file that mentions an official or reserve episode id. Run: python tools/lab5_replay/build.py"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from lab5 import config as c5  # noqa: E402

OUT = HERE / "dist" / "replay_practice.html"


def practice_episodes(cfg) -> list[dict]:
    man = json.loads((ROOT / cfg["replay.manifest"]).read_text())
    allowed = {e["id"] for e in man["practice"]}
    eps = []
    for f in sorted((HERE / "episodes").glob("*.json")):
        text = f.read_text()
        ep = json.loads(text)
        if ep.get("kind") != "practice" or ep.get("id") not in allowed:
            raise SystemExit(f"{f.name} is not a practice episode; refused.")
        if hashlib.sha256(text.encode()).hexdigest() != man["files"][ep["id"]]["sha256"]:
            raise SystemExit(f"{f.name} does not match its manifest hash; refused.")
        eps.append(ep)
    if len(eps) != len(allowed):
        raise SystemExit("the practice episodes on disk do not match the manifest")
    return eps


def build() -> Path:
    c5.check_rules_hash()
    cfg = c5.load()
    eps = practice_episodes(cfg)
    man = json.loads((ROOT / cfg["replay.manifest"]).read_text())
    others = [e["id"] for e in man["official"] + man["reserve"]]
    src = HERE / "src"
    html = (src / "index.html").read_text()
    parts = {"/*__STYLE__*/": (src / "style.css").read_text(),
             "/*__TAGS__*/": json.dumps(cfg["replay.tags"], separators=(",", ":")),
             "/*__EPISODES__*/": json.dumps(eps, separators=(",", ":")),
             "/*__ENGINE__*/": (src / "engine.js").read_text(),
             "/*__UI__*/": (src / "ui.js").read_text()}
    for k, v in parts.items():
        assert html.count(k) == 1, k
        html = html.replace(k, v.replace("</script", "<\\/script"))
    if re.search(r"https?://", html):
        raise SystemExit("the build references a network URL; refused.")
    ids = set(re.findall(r'"id":"([A-Z]\d+)"', html))
    if ids & set(others):
        raise SystemExit("the build contains an official or reserve episode id; refused.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html)
    return OUT


if __name__ == "__main__":
    p = build()
    print(p.relative_to(ROOT), p.stat().st_size, "bytes", hashlib.sha256(p.read_bytes()).hexdigest())
