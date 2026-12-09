"""Rule-elicitation evaluation (A1 prompt Part 5; replay protocol section 8). Candidate rules are fitted
on the fitting half of the official episodes only and evaluated on the held-out half only (the split
is in the ledger, recorded before any rule was fitted). Reported, never as a single number:
- decision agreement against the majority-class baseline (from the fitting half), always-wait,
  always-skip and the 1h-trend direction baseline (Q74);
- long and short decision accuracy;
- enter, wait and skip one-vs-rest precision, recall and balanced accuracy;
- agreement on levels, trendline anchors, entry prices, stops and targets, with the tolerances fixed
  in config `replay.agreement` before any rule is fitted.
The owner's decisions are read from verified replay logs. No profit or loss is computed."""
from __future__ import annotations

from collections import Counter

import numpy as np

DAY, OFFSET = 1440, 64
CLASSES = ("enter", "wait", "skip")


def G(s, m):
    return (s + OFFSET) * DAY + m


# ------------------------------------------------------------------ reading logs
def blind_labels(logs: dict[str, dict], prefix: str = "ep") -> dict[str, str]:
    """Report labels that do not reveal episode identity or group membership (deviation PD1).

    Labels are ordered by the sha256 of each log's canonical JSON, not by episode id, so a label
    cannot be mapped back to an E-ID without the logs themselves."""
    import hashlib
    import json
    key = {e: hashlib.sha256(json.dumps(lg, sort_keys=True).encode()).hexdigest() for e, lg in logs.items()}
    order = sorted(logs, key=lambda e: key[e])
    return {e: f"{prefix}-{i + 1:02d}" for i, e in enumerate(order)}


def decisions(log: dict) -> list[dict]:
    """One row per decision the owner made: label enter_long / enter_short / wait / skip / hold / exit,
    with the stop, target and fill price of an entry. `level` is "checkpoint" for an answer at a
    checkpoint and "episode" for a decision logged with no checkpoint (made at the episode's start or
    between checkpoints; its `checkpoint` is None). `state` is what the owner had when deciding (flat,
    order_pending or in_position), read from the record's snapshot, which is taken before the action. Checkpoints passed by Play to end
    (`auto_checkpoint` records) are not owner decisions and give no row: see `auto_passed`."""
    rows, fills = [], {}
    for r in log["records"]:
        if r["action"] == "fill" and r["params"]["kind"] == "entry":
            fills[r["params"]["order_seq"]] = r["params"]["price"]
    for r in log["records"]:
        a, p = r["action"], r["params"]
        if a not in ("decide", "enter", "exit"):
            continue
        if a == "decide":
            label = p["kind"]
        elif a == "exit":
            label = "exit"
        else:
            label = "enter_long" if p["dir"] == 1 else "enter_short"
        cp = p.get("checkpoint") or None
        snap = r.get("snapshot") or {}
        state = "in_position" if snap.get("position") else ("order_pending" if snap.get("queue") else "flat")
        rows.append({"episode": log["episode"], "checkpoint": cp, "level": "checkpoint" if cp else "episode",
                     "state": state,
                     "clock": r["clock"], "label": label,
                     "stop": p.get("stop"), "target": p.get("target"), "entry": fills.get(r["seq"]),
                     "planned_entry": p.get("plannedEntry")})
    return rows


def auto_passed(log: dict) -> list[str]:
    """Checkpoints passed by Play to end, in log order. Counted, never scored as decisions."""
    return [r["params"]["checkpoint"] for r in log["records"] if r["action"] == "auto_checkpoint"]


def drawings_at_end(log: dict) -> list[dict]:
    """The drawings standing at the end of the log (create, edit, delete, undo and redo applied)."""
    d, undo, redo = {}, [], []
    for r in log["records"]:
        a, p = r["action"], r["params"]
        if a == "draw_create":
            d[p["id"]] = {"kind": p["kind"], "points": p["points"], "deleted": False}
            undo.append(("create", p["id"], None, None)); redo.clear()
        elif a == "draw_edit":
            d[p["id"]]["points"] = p["after"]; undo.append(("edit", p["id"], p["before"], p["after"])); redo.clear()
        elif a == "draw_delete":
            d[p["id"]]["deleted"] = True; undo.append(("delete", p["id"], None, None)); redo.clear()
        elif a == "undo" and undo:
            op = undo.pop(); redo.append(op); _revert(d, op)
        elif a == "redo" and redo:
            op = redo.pop(); undo.append(op); _apply(d, op)
    return [{"id": k, **v} for k, v in d.items() if not v["deleted"]]


def _revert(d, op):
    t, i, before, _ = op
    if t == "create": d[i]["deleted"] = True
    elif t == "edit": d[i]["points"] = before
    else: d[i]["deleted"] = False


def _apply(d, op):
    t, i, _, after = op
    if t == "create": d[i]["deleted"] = False
    elif t == "edit": d[i]["points"] = after
    else: d[i]["deleted"] = True


def coarse(label: str) -> str:
    return "enter" if label.startswith("enter") else label


# ------------------------------------------------------------------ episode measures
def atr15_at(episode: dict, g: int, length: int = 14) -> float:
    b = episode["bars"]["15m"]
    ge = np.array([G(s, e) for s, e in zip(b["s"], b["e"])])
    n = int(np.searchsorted(ge, g, side="right"))
    h, l, c = (np.asarray(b[k][:n], float) for k in ("h", "l", "c"))
    if n < length:
        return float("nan")
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isnan(pc), h - l, np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))))
    a = tr[:length].mean()
    for x in tr[length:]:
        a = (a * (length - 1) + x) / length
    return float(a)


def trend_1h(episode: dict, g: int, lookback: int) -> int:
    """Q74 baseline: sign of the 1h close change over the last `lookback` completed 1h bars."""
    b = episode["bars"]["1h"]
    ge = np.array([G(s, e) for s, e in zip(b["s"], b["e"])])
    n = int(np.searchsorted(ge, g, side="right"))
    if n <= lookback:
        return 0
    d = b["c"][n - 1] - b["c"][n - 1 - lookback]
    return int(np.sign(d))


# ------------------------------------------------------------------ metrics
def one_vs_rest(y: list[str], p: list[str], cls: str) -> dict:
    tp = sum(1 for a, b in zip(y, p) if a == cls and b == cls)
    fp = sum(1 for a, b in zip(y, p) if a != cls and b == cls)
    fn = sum(1 for a, b in zip(y, p) if a == cls and b != cls)
    tn = len(y) - tp - fp - fn
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    spec = tn / (tn + fp) if tn + fp else None
    bal = (rec + spec) / 2 if rec is not None and spec is not None else None
    return {"n_true": tp + fn, "precision": prec, "recall": rec, "balanced_accuracy": bal}


def balanced_accuracy(y, p):
    """Mean recall over the classes present in y."""
    rec = [one_vs_rest(y, p, c)["recall"] for c in CLASSES if c in y]
    return sum(rec) / len(rec) if rec else None


def _episode_ci(y, p, grp, cfg) -> dict:
    """95% percentile intervals from resampling whole episodes (decisions inside one are dependent)."""
    reps, seed = cfg["replay.agreement_bootstrap.reps"], cfg["replay.agreement_bootstrap.seed"]
    eps = sorted(set(grp))
    if len(eps) < 2:
        return {"agreement": None, "balanced_accuracy": None}
    idx = {e: [i for i, g in enumerate(grp) if g == e] for e in eps}
    rng = np.random.default_rng(seed)
    ag, ba = [], []
    for _ in range(reps):
        ii = [i for e in rng.choice(eps, len(eps)) for i in idx[e]]
        yy, pp = [y[i] for i in ii], [p[i] for i in ii]
        ag.append(agreement(yy, pp)); b = balanced_accuracy(yy, pp)
        if b is not None:
            ba.append(b)
    q = lambda v: [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))] if v else None
    return {"agreement": q(ag), "balanced_accuracy": q(ba), "reps": reps, "unit": "episode"}


def agreement(y, p):
    return sum(1 for a, b in zip(y, p) if a == b) / len(y) if y else None


def match_levels(owner: list[float], rule: list[float], tol: float) -> dict:
    """One-to-one, closest first, within tol."""
    pairs = sorted((abs(a - b), i, j) for i, a in enumerate(owner) for j, b in enumerate(rule) if abs(a - b) <= tol)
    ui, uj, n = set(), set(), 0
    for _, i, j in pairs:
        if i not in ui and j not in uj:
            ui.add(i); uj.add(j); n += 1
    return {"owner": len(owner), "rule": len(rule), "matched": n,
            "recall": n / len(owner) if owner else None, "precision": n / len(rule) if rule else None}


def level_prices(drawings: list[dict]) -> list[float]:
    out = []
    for d in drawings:
        if d["kind"] in ("hline", "zone"):
            out.extend(p["p"] for p in d["points"])
    return out


def anchors(drawings: list[dict]) -> list[dict]:
    return [p for d in drawings if d["kind"] == "trend" for p in d["points"]]


def match_anchors(owner: list[dict], rule: list[dict], tol_price: float, tol_minutes: int) -> dict:
    pairs = sorted((abs(a["p"] - b["p"]), i, j) for i, a in enumerate(owner) for j, b in enumerate(rule)
                   if abs(a["p"] - b["p"]) <= tol_price and abs(a["g"] - b["g"]) <= tol_minutes)
    ui, uj, n = set(), set(), 0
    for _, i, j in pairs:
        if i not in ui and j not in uj:
            ui.add(i); uj.add(j); n += 1
    return {"owner": len(owner), "rule": len(rule), "matched": n,
            "recall": n / len(owner) if owner else None, "precision": n / len(rule) if rule else None}


def evaluate(cfg, logs: dict[str, dict], episodes: dict[str, dict], split: dict[str, str], rule) -> dict:
    """`rule` has fit(fit_rows, fit_logs, episodes) -> model, decide(model, row, episode) -> dict with
    label and optional stop / target / entry, and levels(model, episode) -> {"levels": [...],
    "anchors": [...]}. fit() sees the fitting half only."""
    tol = cfg["replay.agreement"]
    fit_ids = sorted(k for k, v in split.items() if v == "fit")
    test_ids = sorted(k for k, v in split.items() if v == "held_out")
    if set(fit_ids) & set(test_ids):
        raise ValueError("an episode is in both halves")
    fit_rows = [r for k in fit_ids if k in logs for r in decisions(logs[k])]
    model = rule.fit(fit_rows, {k: logs[k] for k in fit_ids if k in logs}, {k: episodes[k] for k in fit_ids})
    majority = Counter(coarse(r["label"]) for r in fit_rows).most_common(1)[0][0] if fit_rows else "wait"
    y, p, base = [], [], {"majority_class": [], "always_wait": [], "always_skip": [], "trend_1h_direction": []}
    yf, pf, dir_rows, price_rows = [], [], [], []
    lvl, anc, grp = [], [], []
    for k in test_ids:
        if k not in logs:
            continue
        ep = episodes[k]
        rows = decisions(logs[k])
        for r in rows:
            d = rule.decide(model, r, ep)
            y.append(coarse(r["label"])); p.append(coarse(d["label"])); grp.append(k)
            yf.append(r["label"]); pf.append(d["label"])
            base["majority_class"].append(majority)
            base["always_wait"].append("wait")
            base["always_skip"].append("skip")
            tr = trend_1h(ep, r["clock"], cfg["replay.agreement_baseline.trend_1h_lookback_bars"])
            base["trend_1h_direction"].append("enter" if tr != 0 else "wait")
            a15 = atr15_at(ep, r["clock"])
            if r["label"].startswith("enter"):
                dir_rows.append((r["label"], d["label"]))
                if d["label"] == r["label"]:
                    price_rows.append((r, d, a15))
        owner_draw = drawings_at_end(logs[k])
        rl = rule.levels(model, ep)
        a_end = atr15_at(ep, logs[k]["records"][-1]["clock"])
        lvl.append(match_levels(level_prices(owner_draw), rl.get("levels", []), tol["level_atr15"] * a_end))
        anc.append(match_anchors(anchors(owner_draw), rl.get("anchors", []), tol["anchor_atr15"] * a_end,
                                 tol["anchor_bars"] * 60))
    held = [k for k in test_ids if k in logs]
    levels = Counter(r["level"] for k in held for r in decisions(logs[k]))
    out = {"n_fit_episodes": len(fit_ids), "n_held_out_episodes": len(held), "n_decisions": len(y),
           "n_decisions_by_level": {"checkpoint": levels["checkpoint"], "episode": levels["episode"]},
           "n_checkpoints_skipped_over_by_play_to_end": sum(len(auto_passed(logs[k])) for k in held),
           "agreement": agreement(y, p),
           "balanced_accuracy": balanced_accuracy(y, p),
           "ci95_episode_bootstrap": _episode_ci(y, p, grp, cfg),
           "baselines": {k: agreement(y, v) for k, v in base.items()},
           "agreement_fine_labels": agreement(yf, pf),
           "per_class": {c: one_vs_rest(y, p, c) for c in CLASSES},
           "long_accuracy": _dir_acc(dir_rows, "enter_long"), "short_accuracy": _dir_acc(dir_rows, "enter_short"),
           "levels": _pool(lvl), "trendline_anchors": _pool(anc),
           "prices": _prices(price_rows, tol),
           "note": "No single number here is a stopping criterion (owner decision 7). Components that are "
                   "independently supported proceed through their own pre-registered gates."}
    out["trend_1h_direction_baseline_note"] = "Q74: enters in the 1h direction whenever the 1h change is non-zero"
    return out


def _dir_acc(rows, lab):
    sel = [d for o, d in rows if o == lab]
    return {"n": len(sel), "accuracy": (sum(1 for d in sel if d == lab) / len(sel)) if sel else None}


def _pool(items):
    o = sum(x["owner"] for x in items); r = sum(x["rule"] for x in items); m = sum(x["matched"] for x in items)
    return {"owner": o, "rule": r, "matched": m, "recall": m / o if o else None, "precision": m / r if r else None}


def _prices(rows, tol):
    out = {}
    for field, t in (("entry", tol["entry_atr15"]), ("stop", tol["stop_target_atr15"]), ("target", tol["stop_target_atr15"])):
        pairs = [(r[field], d.get(field), a) for r, d, a in rows if r.get(field) is not None and d.get(field) is not None]
        out[field] = {"n": len(pairs), "within_tolerance": (sum(1 for a, b, z in pairs if abs(a - b) <= t * z) / len(pairs))
                      if pairs else None, "tolerance_atr15": t}
    return out
