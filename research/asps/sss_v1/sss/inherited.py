"""Inherited perception settings, resolved from the pinned source rather than guessed (spec section 2, 8).

`resolve()` reads the inherited configuration files, records every value SSS reuses together with the
sha256 of the file it came from, and checks that the SSS configuration agrees. A value the spec
deliberately changes is listed under `deliberate_changes` with the spec clause that changes it.

Importing this module also puts the inherited packages on sys.path, so `from lab2 import bars` etc.
resolve to the frozen implementations (they are imported, never copied or edited)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
ASPS = PKG.parent
SOURCE = ASPS / "source"
for p in (SOURCE, ASPS / "execution_foundation", ASPS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

FILES = {
    "lab2": SOURCE / "config" / "lab2.yaml",
    "lab5": SOURCE / "config" / "lab5.yaml",
    "rules_v2": SOURCE / "strategy" / "rules_v2.yaml",
}
CODE = {
    "bars": SOURCE / "lab2" / "bars.py",
    "indicators": SOURCE / "lab2" / "indicators.py",
    "calendar": SOURCE / "lab2" / "calendar.py",
    "s2": SOURCE / "lab5" / "structure" / "s2.py",
    "common": SOURCE / "lab5" / "structure" / "common.py",
    "ema_core": SOURCE / "lab5" / "ema" / "core.py",
    "engine_v2": SOURCE / "strategy" / "engine_v2.py",
    "events": SOURCE / "lab5" / "events.py",
    "execution_model": ASPS / "execution_foundation" / "model.py",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_config() -> dict:
    return json.loads((PKG / "config" / "sss_v1.json").read_text())


def _y(name):
    return yaml.safe_load(FILES[name].read_text())


def resolve() -> dict:
    l2, l5, r2 = _y("lab2"), _y("lab5"), _y("rules_v2")
    ses = l2["session"]
    bars = l2["bars"]
    res = {
        "calendar": ses["calendar"],
        "timezone": ses["tz"],
        "min_coverage_flag": ses["min_coverage_flag"],
        "tf_minutes": {"15m": bars["tf_15m_min"], "1h": bars["tf_1h_min"], "4h": bars["tf_4h_min"]},
        "atr_length": l5["atr"]["length"],
        "atr_method": l5["atr"]["method"],
        "atr_threshold_tf_rule": l5["atr"]["threshold"]["tf_rule"],
        "atr_across_sessions": l5["atr"]["threshold"]["across_sessions"],
        "s2_k_atr_default": l5["structure"]["definitions"]["S2"]["default"]["k_atr"],
        "ema_periods": l5["a2"]["ema"]["periods"],
        "ema_warmup_bars": l5["a2"]["ema"]["warmup_bars"],
        "ema_invalid_bar_exclusion": l5["a2"]["ema"]["invalid_bar_exclusion"],
        "fractal_n_internal_15m": r2["internal"]["fractal_n"],
        "zones": r2["areas"],
        "decision_window": r2["session"]["decision_window"],
        "flat_minutes_before_close": r2["session"]["flat_minutes_before_close"],
        "swing_sessions": r2["session"]["swing_sessions"],
        "stop_buffer_atr": r2["risk"]["stop_buffer_atr"],
        "break_buffer_atr_inherited": r2["structure"]["break_buffer_atr"],
    }
    return res


def check(cfg: dict | None = None) -> dict:
    """Compare the SSS config with the resolved inherited values. Returns the manifest; raises on any
    disagreement that is not a listed deliberate change."""
    cfg = cfg or load_config()
    r = resolve()
    P, Z, T, X = cfg["perception"], cfg["zones"], cfg["trendline"], cfg["execution"]
    z = r["zones"]
    pairs = {
        "atr_length": (P["atr_length"], r["atr_length"]),
        "atr_method": (P["atr_method"], r["atr_method"]),
        "s2_k_atr": (P["s2_k_atr"], r["s2_k_atr_default"]),
        "fractal_n": (P["fractal_n"], r["fractal_n_internal_15m"]),
        "ema_periods": (P["ema_periods"], r["ema_periods"]),
        "swing_1h": (Z["sources"]["swing_1h"], z["sources"]["swing_1h"]),
        "swing_4h": (Z["sources"]["swing_4h"], z["sources"]["swing_4h"]),
        "PD_weight": (Z["sources"]["PD"]["weight"], z["sources"]["PDH_PDL"]["weight"]),
        "PW_weight": (Z["sources"]["PW"]["weight"], z["sources"]["PWH_PWL"]["weight"]),
        "merge_atr15": (Z["merge_atr15"], z["merge_atr"]),
        "display_per_side": (Z["display_per_side"], z["keep_per_side"]),
        "significant_strength": (Z["significant_strength"], z["significant_strength"]),
        "tl_spacing": (T["min_spacing_1h_bars"], z["trendline"]["min_spacing_1h_bars"]),
        "tl_projection": (T["max_projection_1h_bars"], z["trendline"]["max_projection_1h_bars"]),
        "tl_distance": (T["min_distance_atr15"], z["trendline"]["min_distance_from_swing_atr"]),
        "decision_window": (X["decision_window_et"], r["decision_window"]),
        "flat_minutes": (X["flat_minutes_before_close"], r["flat_minutes_before_close"]),
        "swing_sessions": (X["swing_sessions"], r["swing_sessions"]),
        "stop_buffer": (cfg["plan"]["stop_buffer_atr15"], r["stop_buffer_atr"]),
    }
    bad = {k: v for k, v in pairs.items() if v[0] != v[1]}
    if bad:
        raise ValueError(f"SSS config disagrees with inherited source: {bad}")
    return {
        "resolved": r,
        "agreement_checked": sorted(pairs),
        "deliberate_changes": {
            "break_buffer_atr": {"inherited": r["break_buffer_atr_inherited"], "sss": 0.0,
                                 "clause": "spec 3: compare exact tick-normalized prices; equality is not a strict break"},
            "ema_bear_alignment": {"inherited": "loose bear e20>e5 and e20>e9 (asymmetric)",
                                   "sss": "symmetric: fast ordering e5 vs e9; both fast vs e20; full ordering",
                                   "clause": "spec 2: symmetric strict ordering"},
            "reference_availability": {"inherited": "engine_v2 zones/trendlines use swings confirmed at the same close",
                                       "sss": "a reference confirmed at t cannot be the boundary broken at t",
                                       "clause": "spec 2: no new reference can be used as a boundary broken by its own confirming candle"},
            "fractal_n": {"inherited_lab5_S0_default": 3, "inherited_rules_v2_internal": 2, "sss": 2,
                          "clause": "spec 2: internal fractal n=2"},
        },
        "source_sha256": {k: sha(p) for k, p in {**FILES, **CODE}.items()},
    }
