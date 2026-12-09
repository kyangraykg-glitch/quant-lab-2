"""Lab 5, after the official replay, step 1 (Q81; docs/lab5_official_replay_instructions.md, "After
the replay"): a behavioural and outcome review of the FITTING half only.

  python scripts/lab5_replay_fit_review.py [--out results/lab5_replay_fit_review.json]

It refuses to run until the ledger's replay entry has `official_replay_completed` true. Logs are
selected by E id through the sealed official map; a log whose manifest id is in the held-out half
is never opened. No date, symbol or identity is read or printed: the episode files carry scaled
prices and neutral clocks only. Prices in the output are on the episode's scale (first price 100);
distances are in ATR15 at the decision, and results are in R (risk = |entry - stop|).
This review is descriptive. It fits no rule and changes no frozen setting."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lab5 import config as c5  # noqa: E402
from lab5 import replay_agreement as ra  # noqa: E402
from scripts.lab5_replay_agreement import LEDGER, Refused, gate  # noqa: E402
from scripts.lab5_replay_verify import verify  # noqa: E402

LOG_DIR = c5.ROOT / "data" / "replay" / "logs"


def fit_logs(cfg, split: dict, id_map: dict) -> dict[str, dict]:
    """Verified logs of the fitting half, keyed by E id. Held-out files are not opened."""
    fit_e = sorted(e for e, r in id_map.items() if split.get(r) == "fit")
    out = {}
    for e in fit_e:
        log = json.loads((LOG_DIR / f"{e}.json").read_text(encoding="utf-8"))
        v = verify(log)
        if not v["ok"] or log.get("kind") != "official" or log["episode"] != e:
            raise Refused(f"Refused: {e}.json fails verification ({v.get('why')}).")
        out[e] = log
    return out


def _m1(ep):
    b = ep["m1"]
    return [(ra.G(s, t), o, h, l, c) for s, t, o, h, l, c in zip(b["s"], b["t"], b["o"], b["h"], b["l"], b["c"])]


def _round(x, n=3):
    return None if x is None else round(float(x), n)


def trades(log: dict, ep: dict) -> list[dict]:
    """One row per entry order: the plan in ATR15, whether it filled, how it ended, the result in R,
    the best and worst excursion while open (MFE, MAE, in R, from 1m bars) and the holding time."""
    recs = log["records"]
    end = recs[-1]
    m1 = _m1(ep)
    draw = ra.drawings_at_end(log)
    lv = ra.level_prices(draw)
    out = []
    for r in recs:
        if r["action"] != "enter":
            continue
        p = r["params"]
        d, stop, target = p["dir"], p.get("stop"), p.get("target")
        entry = p.get("entry") or p.get("plannedEntry")      # a market order logs only its planned price
        a15 = ra.atr15_at(ep, r["clock"])
        fill = next((x for x in recs if x["action"] == "fill" and x["params"]["kind"] == "entry"
                     and x["params"].get("order_seq") == r["seq"]), None)
        row = {"decision_clock": r["clock_label"], "level": "checkpoint" if p.get("checkpoint") else "episode",
               "checkpoint": p.get("checkpoint"), "dir": "long" if d == 1 else "short", "order": p.get("order") or "market",
               "intent": p.get("intent"), "entry_type": p.get("entryType"), "context": p.get("context"),
               "reasons": p.get("reasons"), "confidence": p.get("confidence"), "text": (p.get("text") or "").strip(),
               "atr15": _round(a15, 4),
               "entry_vs_close_atr15": _round((entry - p["reference_close"]) * d / a15) if entry and p.get("reference_close") else None,
               "stop_atr15": _round(abs(entry - stop) / a15) if entry and stop else None,
               "target_atr15": _round(abs(target - entry) / a15) if entry and target else None,
               "planned_reward_risk": _round(abs(target - entry) / abs(entry - stop), 2) if entry and stop and target else None,
               "nearest_drawn_level_atr15": {k: _round(min(abs(x - v) for x in lv) / a15) if lv and v else None
                                             for k, v in (("entry", entry), ("stop", stop), ("target", target))},
               "filled": fill is not None}
        if fill is None:
            row["end"] = "entry order unfilled at episode end"
            out.append(row)
            continue
        fp, fc = fill["params"]["price"], fill["clock"]
        row["stop_or_target_on_wrong_side_of_fill"] = bool((stop and (fp - stop) * d <= 0) or (target and (target - fp) * d <= 0))
        risk = abs(fp - stop) if stop else None
        ex = next((x for x in recs if x["action"] == "fill" and x["params"]["kind"] != "entry" and x["seq"] > fill["seq"]), None)
        if ex is not None:
            xp, xc, how = ex["params"]["price"], ex["clock"], ex["params"]["kind"]
            row["ambiguous_bar"] = ex["params"].get("ambiguous_bar")
            row["gap"] = ex["params"].get("gap")
        else:
            xc = end["clock"]
            xp = [c for g, o, h, l, c in m1 if g + 1 <= xc][-1]
            how = "open at episode end, marked at the last close"
        held = [(h, l) for g, o, h, l, c in m1 if fc - 1 <= g < xc]
        if held and risk:
            mfe = max((h - fp) if d == 1 else (fp - l) for h, l in held) / risk
            mae = min((l - fp) if d == 1 else (fp - h) for h, l in held) / risk
        else:
            mfe = mae = None
        row.update({"fill_clock": fill["clock_label"], "fill_vs_planned_atr15": _round((fp - entry) * d / a15) if entry else None,
                    "end": how, "exit_clock": (ex or end)["clock_label"],
                    "result_r": _round((xp - fp) * d / risk, 2) if risk else None,
                    "mfe_r": _round(mfe, 2), "mae_r": _round(mae, 2),
                    "holding_minutes_elapsed": xc - fc,
                    "sessions_spanned": len({g // ra.DAY for g in (fc, xc)} | {g // ra.DAY for g, *_ in m1 if fc <= g < xc})})
        out.append(row)
    return out


def review(log: dict, ep: dict) -> dict:
    recs = log["records"]
    rows = ra.decisions(log)
    draw = ra.drawings_at_end(log)
    owner_cp = {r["checkpoint"] for r in rows if r["checkpoint"]}
    return {
        "records": len(recs),
        "end_status": recs[-1]["params"].get("status"),
        "decisions": [{"clock": next(x["clock_label"] for x in recs if x["clock"] == r["clock"]), "level": r["level"],
                       "checkpoint": r["checkpoint"], "label": r["label"]} for r in rows],
        "decision_texts": [(x["params"].get("text") or "").strip() for x in recs if x["action"] == "decide"],
        "checkpoints_answered_by_owner": len(owner_cp),
        "checkpoints_passed_by_play_to_end": len(ra.auto_passed(log)),
        "bars_stepped_before_first_order": sum(1 for x in recs if x["action"] == "advance"
                                               and x["seq"] < next((y["seq"] for y in recs if y["action"] == "enter"), len(recs))),
        "drawings": {"standing_at_end": len(draw),
                     "by_kind": dict(Counter(d["kind"] for d in draw)),
                     "by_timeframe": dict(Counter(x["params"]["tf"] for x in recs if x["action"] == "draw_create")),
                     "edits": sum(1 for x in recs if x["action"] == "draw_edit"),
                     "markers": dict(Counter(x["params"]["kind"] for x in recs if x["action"] == "marker"))},
        "trades": trades(log, ep),
    }


def summarise(per: dict) -> dict:
    tr = [t for v in per.values() for t in v["trades"]]
    filled = [t for t in tr if t["filled"]]
    rs = [t["result_r"] for t in filled if t["result_r"] is not None]

    def med(xs):
        xs = sorted(x for x in xs if x is not None)
        return None if not xs else (xs[len(xs) // 2] if len(xs) % 2 else round((xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2, 3))

    return {"episodes": len(per), "episodes_with_an_order": sum(1 for v in per.values() if v["trades"]),
            "orders": len(tr), "orders_filled": len(filled),
            "orders_by_type": dict(Counter(t["order"] for t in tr)),
            "orders_by_direction": dict(Counter(t["dir"] for t in tr)),
            "orders_by_level": dict(Counter(t["level"] for t in tr)),
            "orders_flagged_d4": sum(1 for t in filled if t.get("stop_or_target_on_wrong_side_of_fill")),
            "ends": dict(Counter(t["end"] for t in tr)),
            "result_r_each": rs, "result_r_sum": _round(sum(rs), 2) if rs else None,
            "median_stop_atr15": med(t["stop_atr15"] for t in tr), "median_target_atr15": med(t["target_atr15"] for t in tr),
            "median_planned_reward_risk": med(t["planned_reward_risk"] for t in tr),
            "median_mfe_r": med(t.get("mfe_r") for t in filled), "median_mae_r": med(t.get("mae_r") for t in filled),
            "checkpoints_answered_by_owner": sum(v["checkpoints_answered_by_owner"] for v in per.values()),
            "checkpoints_passed_by_play_to_end": sum(v["checkpoints_passed_by_play_to_end"] for v in per.values()),
            "note": "Ten episodes and a dozen orders: every figure here is anecdotal, with no inferential weight. An order whose stop or target was on the wrong side of its fill (defect D4) ends at once; it is flagged per trade."}


def main(argv=None) -> int:
    c5.check_rules_hash()
    cfg = c5.load()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(c5.ROOT / "results" / "lab5_replay_fit_review.json"))
    a = ap.parse_args(argv)
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    split = gate(cfg, ledger)                      # before anything else is read
    id_map = json.loads((c5.ROOT / cfg["replay.official_build.map"]).read_text(encoding="utf-8"))["map"]
    logs = fit_logs(cfg, split, id_map)
    ep_dir = c5.ROOT / cfg["replay.episode_dir"] / "official"
    per = {e: review(lg, json.loads((ep_dir / f"{id_map[e]}.json").read_text(encoding="utf-8"))) for e, lg in logs.items()}
    lab = ra.blind_labels(logs)                    # deviation PD1: no episode ids by group
    per = {lab[e]: per[e] for e in sorted(per, key=lab.get)}
    out = {"half": "fit", "n_episodes": len(per), "held_out_logs_opened": 0, "summary": summarise(per), "per_episode": per}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
