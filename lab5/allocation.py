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
        ("A01-LVL-SW", "H1 levels", "first touch of a swing-based level or zone, support and resistance direction-normalised, 60 min", FULL),
        ("A02-LVL-REF", "H1 levels", "first touch of PDH/PDL/PWH/PWL, direction-normalised, 60 min", FULL),
        ("A03-STR-EXT", "H2 structure", "major (external) break vs matched internal break, direction-normalised (merges H1-UP/DN)", FULL),
        ("A04-STR-BOS", "H3 transitions", "1h BOS vs near-miss, direction-normalised (merges H4-BOSU/BOSD)", FULL),
        ("A05-STR-CHOCH", "H3 transitions", "1h CHoCH vs near-miss, direction-normalised (merges H4-CHU/CHD)", FULL),
        ("A06-CTX-TREND", "H2 context", "level-touch Delta, with-trend minus counter-trend (1h state)", CTX),
        ("A07-M1-M0", "H3 transitions", "walk-forward net per event, level + structural transition vs level only", ONE),
        ("A08-EMA-M2-M0", "EMA (Q9)", "walk-forward net per event, level + EMA context vs level only", ONE),
        ("A09-EMA-Q4", "EMA (Q4)", "15m EMA transition precedes a 1h swing confirmation, risk difference vs controls", ONE),
        ("A10-RESERVED", "replay", "reserved for one replay-derived hypothesis, unnamed", FULL),
    ],
    "B": [
        ("B01-LVL-SW", "H1 levels", "swing-based levels, direction-normalised: R at first passage, structural target vs invalidation, 5 sessions", FULL),
        ("B02-LVL-REF", "H1 levels", "PDH/PDL/PWH/PWL, direction-normalised, 5-session first passage", FULL),
        ("B03-STR-EXT", "H2 structure", "major break continuation vs internal break, 5-session first passage", FULL),
        ("B04-STR-CHOCH", "H3 transitions", "1h CHoCH reversal vs near-miss, 5-session first passage", FULL),
        ("B05-CTX-TREND", "H2 context", "level R, with-trend minus counter-trend (4h state)", CTX),
        ("B06-M1-M0", "H3 transitions", "walk-forward R per event, level + transition vs level only, 5 sessions", ONE),
        ("B07-EMA-Q5", "EMA (Q5)", "walk-forward AUC change for target vs invalidation, EMA + structure vs structure", ONE),
        ("B08-RESERVED", "replay", "reserved for one replay-derived hypothesis, unnamed", FULL),
    ],
}

# Support versus resistance (and bullish versus bearish) is reported for every level test as
# descriptive estimates with intervals; pooling doubles the events per test (power gate, 2026-12-09).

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
