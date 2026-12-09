"""Amendment A2 test allocation (docs/rules_lab5.md section 16). Every inferential test is listed.

A full base test has 6 inferential tests: pooled primary (family P), SPY and QQQ (family I), the
robust1 and robust2 definitions and the regime interaction (Tier 2, BY FDR). A context test has 3
(P, SPY, QQQ). A model-comparison test has 1 (P). Nothing here is filled because budget exists."""
from __future__ import annotations

FULL = (("P", "pooled"), ("I", "SPY"), ("I", "QQQ"), ("T2", "robust1"), ("T2", "robust2"), ("T2", "regime"))
CTX = (("P", "pooled"), ("I", "SPY"), ("I", "QQQ"))
ONE = (("P", "pooled"),)

BASE = {
    "A": [
        ("A01-LVL-SW-SUP", "H1 levels", "first touch of a swing-based support level or zone, 60 min", FULL),
        ("A02-LVL-SW-RES", "H1 levels", "first touch of a swing-based resistance level or zone, 60 min", FULL),
        ("A03-LVL-REF-SUP", "H1 levels", "first touch of PDL or PWL from above, 60 min", FULL),
        ("A04-LVL-REF-RES", "H1 levels", "first touch of PDH or PWH from below, 60 min", FULL),
        ("A05-STR-EXT", "H2 structure", "major (external) break vs matched internal break, direction-normalised (merges H1-UP/DN)", FULL),
        ("A06-STR-BOS", "H3 transitions", "1h BOS vs near-miss, direction-normalised (merges H4-BOSU/BOSD)", FULL),
        ("A07-STR-CHOCH", "H3 transitions", "1h CHoCH vs near-miss, direction-normalised (merges H4-CHU/CHD)", FULL),
        ("A08-CTX-TREND", "H2 context", "level-touch Delta, with-trend minus counter-trend (1h state)", CTX),
        ("A09-M1-M0", "H3 transitions", "walk-forward net per event, level + structural transition vs level only", ONE),
        ("A10-EMA-M2-M0", "EMA (Q9)", "walk-forward net per event, level + EMA context vs level only", ONE),
        ("A11-EMA-Q4", "EMA (Q4)", "15m EMA transition precedes a 1h swing confirmation, risk difference vs controls", ONE),
        ("A12-RESERVED", "replay", "reserved for one replay-derived hypothesis, unnamed", FULL),
    ],
    "B": [
        ("B01-LVL-SW-SUP", "H1 levels", "swing-based support: R at first passage, structural target vs invalidation, 5 sessions", FULL),
        ("B02-LVL-SW-RES", "H1 levels", "swing-based resistance, 5-session first passage", FULL),
        ("B03-LVL-REF-SUP", "H1 levels", "PDL/PWL support, 5-session first passage", FULL),
        ("B04-LVL-REF-RES", "H1 levels", "PDH/PWH resistance, 5-session first passage", FULL),
        ("B05-STR-EXT", "H2 structure", "major break continuation vs internal break, 5-session first passage", FULL),
        ("B06-STR-CHOCH", "H3 transitions", "1h CHoCH reversal vs near-miss, 5-session first passage", FULL),
        ("B07-CTX-TREND", "H2 context", "level R, with-trend minus counter-trend (4h state)", CTX),
        ("B08-M1-M0", "H3 transitions", "walk-forward R per event, level + transition vs level only, 5 sessions", ONE),
        ("B09-EMA-Q5", "EMA (Q5)", "walk-forward AUC change for reversal vs resumption, EMA + structure vs structure", ONE),
        ("B10-RESERVED", "replay", "reserved for one replay-derived hypothesis, unnamed", FULL),
    ],
}

RETIRED = {
    "H2": "merged into A01/A02 and B01/B02 (swing levels and zones)",
    "H3": "merged: protected levels are a subset of swing levels; 'protected' is a descriptive label",
    "H6": "deferred: break-and-retest is an entry style for the strategy prototype",
    "H8": "deferred: correction is a context label (H2 context), not a separate test",
    "H1": "merged into A05/B05 (direction-normalised)",
    "H4": "merged into A06, A07, B06 (direction-normalised)",
}


def tests() -> list[dict]:
    rows = []
    for led, bases in BASE.items():
        for bid, hyp, what, kinds in bases:
            for fam, var in kinds:
                rows.append({"test_id": f"{bid}:{var}", "ledger": led, "family": fam, "base": bid,
                             "hypothesis": hyp, "variant": var, "event": what})
    return rows


def counts() -> dict:
    t = tests()
    out = {"total": len(t), "base": {k: len(v) for k, v in BASE.items()}}
    for led in BASE:
        out[led] = {f: sum(1 for r in t if r["ledger"] == led and r["family"] == f) for f in ("P", "I", "T2")}
    out["ema_base_tests"] = sum(1 for v in BASE.values() for b in v if b[1].startswith("EMA"))
    return out
