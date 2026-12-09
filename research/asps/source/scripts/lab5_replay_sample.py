"""Draw the replay episodes once (docs/lab5_replay_protocol.md). Refuses on a rules-hash or protocol
hash mismatch, and if the sealed manifest already exists. Prints only candidate counts per stratum
and the excluded fraction, never a date or a symbol per episode. Practice episodes go to
tools/lab5_replay/episodes/ (built into the practice tool); official and reserve episode files go
to the gitignored data/replay/ and stay out of the tool until the owner approves the interface."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import data as d5  # noqa: E402
from lab5 import replay_sampler as rs  # noqa: E402

PRACTICE_DIR = c5.ROOT / "tools" / "lab5_replay" / "episodes"


def main() -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    proto = rs.check_protocol(cfg)
    man_path = c5.ROOT / cfg["replay.manifest"]
    if man_path.exists():
        raise SystemExit("The sealed replay manifest already exists; episodes are drawn once. Refused.")
    sess_df = d5.dev_sessions(cfg)
    sessions = pd_index(sess_df)
    bars, tables = {}, {}
    for sym in cfg["replay.symbols"]:
        b = d5.build_bars(cfg, d5.load_minutes(cfg, sym), sess_df)
        bars[sym] = b
        tables[sym] = rs.strata_table(cfg, rs.daily(b["1m"]))
    cands = rs.candidates(cfg, sessions, tables)
    counts = {s: int((cands["stratum"] == s).sum()) for s in cfg["replay.strata.order"]}
    by_sym = {sym: {s: int(((cands["symbol"] == sym) & (cands["stratum"] == s)).sum())
                    for s in cfg["replay.strata.order"]} for sym in cfg["replay.symbols"]}
    print("candidate starts per stratum (pooled):", counts)
    print("per symbol:", by_sym)
    low = [s for s, n in counts.items() if n < cfg["replay.min_candidates_per_stratum"]]
    if low:
        raise SystemExit(f"STOP: strata with fewer than {cfg['replay.min_candidates_per_stratum']} candidates: {low}")
    drawn = rs.draw(cfg, cands)
    k = cfg["replay.episode_sessions"]
    for g in ("official", "reserve", "practice"):
        drawn[g] = [rs.with_sessions(e, sessions, k) for e in drawn[g]]
    fr = rs.fractions(cfg, drawn, sessions)
    print("excluded fraction of 2016-2024 sessions:", round(fr["excluded_fraction"], 4),
          "| if the history sessions were reserved too:", round(fr["excluded_fraction_if_history_reserved"], 4))
    if fr["excluded_fraction"] > cfg["replay.exclusion_stop_fraction"]:
        raise SystemExit("STOP: the excluded fraction exceeds the protocol limit; owner decision needed.")
    out_dir = c5.ROOT / cfg["replay.episode_dir"]
    files = {}
    for g in ("practice", "official", "reserve"):
        for e in drawn[g]:
            ep = rs.episode_file(cfg, e, bars[e["symbol"]], sessions, g)
            dest = (PRACTICE_DIR if g == "practice" else out_dir / g) / f"{e['id']}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = json.dumps(ep, separators=(",", ":"))
            dest.write_text(text)
            files[e["id"]] = {"path": str(dest.relative_to(c5.ROOT)), "sha256": rs.hashlib.sha256(text.encode()).hexdigest()}
    manifest = {"SEALED": "Do not open. Episode dates and symbols; owner must not see them before the replay.",
                "protocol_sha256": proto, "seed": cfg["replay.seed"], "seed_streams": cfg["replay.seed_streams"],
                "candidate_counts": counts, "candidate_counts_by_symbol": by_sym,
                "practice": drawn["practice"], "official": drawn["official"], "reserve": drawn["reserve"],
                "holdout_split": drawn["split"], "files": files, "draw_log": drawn["log"], **fr}
    man_path.write_text(json.dumps(manifest, indent=1) + "\n")
    led_path = c5.ROOT / cfg["lock.ledger"]
    led = json.loads(led_path.read_text())
    led["replay"] = {"protocol_sha256": proto, "manifest_sha256": rs.hashlib.sha256(man_path.read_bytes()).hexdigest(),
                     "candidate_counts": counts, "episodes": {g: len(drawn[g]) for g in ("official", "reserve", "practice")},
                     "holdout_split_by_id": drawn["split"], "split_recorded_before_any_rule_fitted": True, **fr,
                     "official_replay_started": False}
    led_path.write_text(json.dumps(led, indent=1) + "\n")
    print("episodes:", {g: len(drawn[g]) for g in ("official", "reserve", "practice")},
          "| fallbacks:", sum(x["symbol_fallback"] for x in drawn["log"]))
    return 0


def pd_index(sess_df):
    import pandas as pd
    return pd.DatetimeIndex(sess_df.index)


if __name__ == "__main__":
    sys.exit(main())
