"""Chart-review scoring (rules section 11, Q46, Q47, Q60, Q61). Compares the owner's completed form
with the answer key, per definition. Pass thresholds come from config and are applied to the clear
(bullish and bearish) charts only; the no-majority charts are reported separately (Q47).

This compares detector output with the owner's chart reading. It computes no forward return,
outcome or p-value."""
from __future__ import annotations

import re

import numpy as np

TREND = {"up": "bullish", "down": "bearish", "none": "neutral", "neutral": "neutral",
         "bullish": "bullish", "bearish": "bearish"}
SWING = re.compile(r"([HL])\s*(-?\d+)(?:\s*@\s*(-?\d+))?", re.I)


def _bar(x: str) -> int:
    return -abs(int(x))


def parse_line(line: str) -> dict | None:
    line = line.strip().strip("`").strip()
    m = re.match(r"(C\d\d)\b", line, re.I)
    if not m:
        return None
    out = {"chart_id": m.group(1).upper(), "trend_1h": None, "trend_15m": None, "swings_1h": [],
           "swings_15m": [], "protected": None, "protected_given": False, "break": None, "late": ""}
    for part in line.split("|")[1:]:
        if ":" not in part:
            continue
        k, v = (x.strip() for x in part.split(":", 1))
        k, vl = k.lower(), v.lower()
        if vl in ("?", ""):
            continue
        if k == "1h":
            out["trend_1h"] = TREND.get(vl)
        elif k == "15m":
            out["trend_15m"] = TREND.get(vl)
        elif k in ("1h swings", "15m swings"):
            key = "swings_1h" if k.startswith("1h") else "swings_15m"
            out[key] = [{"type": 1 if t.upper() == "H" else -1, "bar": _bar(b),
                         "rec": _bar(r) if r else None} for t, b, r in SWING.findall(v)]
        elif k == "protected":
            out["protected_given"] = True
            if vl != "none":
                panel = "15m" if "15m" in vl else "1h"
                s = SWING.search(v.replace("15m", "").replace("1h", ""))
                if s:
                    out["protected"] = {"panel": panel, "type": 1 if s.group(1).upper() == "H" else -1,
                                        "bar": _bar(s.group(2))}
        elif k == "break":
            if vl == "none":
                out["break"] = "none"
            else:
                bm = re.search(r"(bos|choch)\s*(up|down)\s*(1h|15m)?\s*(-?\d+)", vl)
                if bm:
                    out["break"] = {"kind": "BOS" if bm.group(1) == "bos" else "CHoCH",
                                    "dir": 1 if bm.group(2) == "up" else -1,
                                    "panel": bm.group(3) or "15m", "bar": _bar(bm.group(4))}
        elif k == "late":
            out["late"] = v
    return out


def parse_form(text: str) -> dict[str, dict]:
    rows = {}
    for line in text.splitlines():
        r = parse_line(line)
        if r and r["chart_id"] != "C00":
            rows[r["chart_id"]] = r
    return rows


def _panel(key: dict, panel: str) -> dict[int, dict]:
    return {r["bar"]: r for r in key["panels"][panel]}


def match(marks: list[dict], algo: list[dict], panel_bars: dict[int, dict], tol_bars: int, tol_price: float,
          algo_bar_field: str = "bar") -> list[tuple[int, int]]:
    """One-to-one matches (mark index, algo index): same type, extreme within tol_bars panel bars,
    price within tol_price of the marked bar's high (low); closest first (Q61)."""
    cand = []
    for i, m in enumerate(marks):
        pb = panel_bars.get(m["bar"])
        if pb is None:
            continue
        mp = pb["high"] if m["type"] == 1 else pb["low"]
        for j, a in enumerate(algo):
            ab = a.get(algo_bar_field)
            if a["type"] != m["type"] or ab is None:
                continue
            db, dp = abs(ab - m["bar"]), abs(a["price"] - mp)
            if db <= tol_bars and dp <= tol_price:
                cand.append((db, dp, i, j))
    used_i, used_j, out = set(), set(), []
    for db, dp, i, j in sorted(cand):
        if i not in used_i and j not in used_j:
            used_i.add(i)
            used_j.add(j)
            out.append((i, j))
    return out


def owner_lag(mark: dict, panel_bars: dict[int, dict]) -> float | None:
    if mark.get("rec") is None or mark["bar"] not in panel_bars or mark["rec"] not in panel_bars:
        return None
    pb = panel_bars[mark["bar"]]
    ext = pb["high_min"] if mark["type"] == 1 else pb["low_min"]
    return float(panel_bars[mark["rec"]]["close_min"] - ext)


def score(cfg, form: dict[str, dict], key: list[dict]) -> dict:
    tb, tp = cfg["chart_review.match_bars"], cfg["chart_review.match_atr"]
    th = cfg["chart_review.thresholds"]
    default = cfg["structure.trend_default"]
    groups = {"clear": [k for k in key if k["stratum"] in ("bullish", "bearish")],
              "no_majority": [k for k in key if k["stratum"] == "no_majority"]}
    result = {"charts_in_form": sorted(form), "charts_missing": sorted({k["chart_id"] for k in key} - set(form)),
              "definitions": {}}
    sids = list(key[0]["definitions"]) if key else []
    for sid in sids:
        res = {}
        for gname, charts in groups.items():
            acc = {"maj_marks": 0, "maj_algo": 0, "maj_hit": 0, "int_marks": 0, "int_algo": 0, "int_hit": 0,
                   "trend_n": 0, "trend_ok": 0, "trend_other": {}, "trend15_n": 0, "trend15_ok": 0,
                   "prot_n": 0, "prot_ok": 0, "break_n": 0, "break_ok": 0,
                   "algo_lags": [], "owner_lags": []}
            for k in charts:
                f = form.get(k["chart_id"])
                if f is None:
                    continue
                d = k["definitions"][sid]
                tol_price = tp * k["atr15_t"]
                p1, p15 = _panel(k, "1h"), _panel(k, "15m")
                mm = match(f["swings_1h"], d["major"], p1, tb, tol_price)
                acc["maj_marks"] += len(f["swings_1h"])
                acc["maj_algo"] += len(d["major"])
                acc["maj_hit"] += len(mm)
                for i, j in mm:
                    ol = owner_lag(f["swings_1h"][i], p1)
                    if ol is not None:
                        acc["owner_lags"].append(ol)
                        acc["algo_lags"].append(float(d["major"][j]["c_min"] - d["major"][j]["e_min"]))
                im = match(f["swings_15m"], d["internal"], p15, tb, tol_price)
                acc["int_marks"] += len(f["swings_15m"])
                acc["int_algo"] += len(d["internal"])
                acc["int_hit"] += len(im)
                if f["trend_1h"] is not None:
                    acc["trend_n"] += 1
                    acc["trend_ok"] += f["trend_1h"] == d["trend_major"][default]
                    for r, v in d["trend_major"].items():
                        acc["trend_other"][r] = acc["trend_other"].get(r, 0) + (f["trend_1h"] == v)
                if f["trend_15m"] is not None:
                    acc["trend15_n"] += 1
                    acc["trend15_ok"] += f["trend_15m"] == d["trend_internal"][default]
                if f["protected_given"]:
                    acc["prot_n"] += 1
                    op, ap = f["protected"], d["protected"]
                    if op is None or ap is None:
                        acc["prot_ok"] += op is None and ap is None
                    else:
                        field = "bar_15m" if op["panel"] == "15m" else "bar_1h"
                        panel = p15 if op["panel"] == "15m" else p1
                        acc["prot_ok"] += bool(match([op], [{"type": ap["type"], "price": ap["price"],
                                                             "bar": ap[field]}], panel, tb, tol_price))
                if f["break"] is not None:
                    acc["break_n"] += 1
                    if f["break"] == "none":
                        acc["break_ok"] += len(d["breaks"]) == 0
                    elif f["break"]["panel"] == "15m":
                        acc["break_ok"] += any(b["kind"] == f["break"]["kind"] and b["dir"] == f["break"]["dir"]
                                               and abs(b["bar_15m"] - f["break"]["bar"]) <= tb for b in d["breaks"])
            rate = lambda a, b: (a / b) if b else None
            r = {"major_recall": rate(acc["maj_hit"], acc["maj_marks"]),
                 "major_precision": rate(acc["maj_hit"], acc["maj_algo"]),
                 "internal_recall": rate(acc["int_hit"], acc["int_marks"]),
                 "internal_precision": rate(acc["int_hit"], acc["int_algo"]),
                 "trend_state_agreement": rate(acc["trend_ok"], acc["trend_n"]),
                 "trend_state_agreement_by_reading": {k2: rate(v, acc["trend_n"]) for k2, v in acc["trend_other"].items()},
                 "trend_15m_agreement": rate(acc["trend15_ok"], acc["trend15_n"]),
                 "protected_level_agreement": rate(acc["prot_ok"], acc["prot_n"]),
                 "break_agreement": rate(acc["break_ok"], acc["break_n"]),
                 "counts": {k2: v for k2, v in acc.items() if not isinstance(v, (list, dict))},
                 "median_algo_lag_min": float(np.median(acc["algo_lags"])) if acc["algo_lags"] else None,
                 "median_owner_lag_min": float(np.median(acc["owner_lags"])) if acc["owner_lags"] else None}
            r["late"] = (None if r["median_algo_lag_min"] is None or not r["median_owner_lag_min"]
                         else r["median_algo_lag_min"] > th["late_lag_multiple"] * r["median_owner_lag_min"])
            if gname == "clear":
                checks = {"major_recall": th["major_recall"], "major_precision": th["major_precision"],
                          "trend_state_agreement": th["trend_state_agreement"],
                          "protected_level_agreement": th["protected_level_agreement"]}
                r["checks"] = {m: (None if r[m] is None else r[m] >= v) for m, v in checks.items()}
                r["pass"] = all(v is True for v in r["checks"].values())
            res[gname] = r
        result["definitions"][sid] = res
    return result
