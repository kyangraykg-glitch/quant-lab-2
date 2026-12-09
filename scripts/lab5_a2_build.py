"""Amendment A2 event dataset (outcome-blind): level touches (real and placebo), structure events
and their controls, with context labels, for SPY and QQQ under the primary and robustness
definitions. Replay-reserved sessions (with their buffer) are removed. Writes the events to
data/cache/lab5/a2/ (not committed) and counts only to results/lab5_a2_counts.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import data  # noqa: E402
from lab5 import events as E  # noqa: E402
from lab5 import matching as mt  # noqa: E402
from lab5 import replay_exclusion as rx  # noqa: E402
from lab5 import structure as st  # noqa: E402

CACHE = c5.ROOT / "data" / "cache" / "lab5" / "a2"
OUT = c5.ROOT / "results" / "lab5_a2_counts.json"
KEYS = ["instrument", "tod_bucket", "year_band", "state_1h", "gap_state", "atr_bin"]


def structure_events(cfg, s1h: pd.DataFrame, sint: pd.DataFrame, bars: dict) -> pd.DataFrame:
    b = bars["15m"]
    rows = []
    for src, df in (("major", s1h), ("internal", sint)):
        for r in df.itertuples():
            rows.append({"j": r.j, "end": r.end, "kind": r.kind, "src": src, "d": r.dir, "level": r.level,
                         "atr15": b["atr"].iat[r.j], "close": b["close"].iat[r.j], "fam": "STR", "placebo": False,
                         "zone_size": 1, "kinds": r.kind, "tfs": "", "age_bars": 0, "gap_through": False})
    return pd.DataFrame(rows)


def build(cfg, sym: str, sid: str, bars: dict, sf: pd.DataFrame) -> pd.DataFrame:
    buf, near, rd = cfg["events.break_buffer_atr"], cfg["events.H4.near_miss_atr"], cfg["structure.trend_default"]
    raw = st.detect(cfg, bars, sid)
    tl1, s1 = E.structure_pass(raw["major"], bars["15m"], buf, near, rd)
    tl4, _ = E.structure_pass(raw["context"], bars["15m"], buf, near, rd)
    _, si = E.structure_pass(raw["internal"], bars["15m"], buf, near, rd)
    ltf = raw["internal"] if sid == cfg["a2.transition.ltf_definition"] else \
        st.detect(cfg, bars, cfg["a2.transition.ltf_definition"])["internal"]
    _, sltf = E.structure_pass(ltf, bars["15m"], buf, near, rd)
    lv = E.level_events(cfg, bars, raw, sf)
    se = structure_events(cfg, s1, si, bars)
    ev = pd.concat([lv, se[se["atr15"].notna()]], ignore_index=True)
    ev = E.annotate(cfg, ev, bars, tl1, tl4, s1, sltf, sf, raw, cfg["lock.tz"])
    ev["instrument"], ev["definition"] = sym, sid
    return ev


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    CACHE.mkdir(parents=True, exist_ok=True)
    sess = data.dev_sessions(cfg)
    manifest = json.loads((c5.ROOT / cfg["replay.manifest"]).read_text(encoding="utf-8"))   # sealed: script only
    buffer = cfg["replay_exclusion.buffer_sessions"]
    counts = {"replay_excluded_fraction": round(rx.excluded_fraction(manifest, sess.index, buffer), 4), "by": {}}
    defs = [cfg[f"a2.definitions.{k}"] for k in ("primary", "robust1", "robust2")]
    for sym in cfg["instruments.primary"]:
        bars = data.build_bars(cfg, data.load_minutes(cfg, sym), sess)
        sf = E.session_frame(cfg, bars)
        for sid in defs:
            ev = build(cfg, sym, sid, bars, sf)
            n0 = len(ev)
            ev = rx.exclude_events(ev, manifest, sess.index, buffer)
            ev.to_parquet(CACHE / f"events_{sym}_{sid}.parquet")
            g = ev[ev.fam != "STR"].groupby(["fam", "placebo", "d"]).size()
            counts["by"][f"{sym}:{sid}"] = {"rows": int(len(ev)), "removed_by_replay_exclusion": int(n0 - len(ev)),
                                             "levels": {f"{a}:{'placebo' if b else 'real'}:{c}": int(v) for (a, b, c), v in g.items()},
                                             "structure": {f"{a}:{b}": int(v) for (a, b), v in ev.loc[ev.fam == "STR"].groupby(["src", "kind"]).size().items()}}
    OUT.write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(counts)[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
