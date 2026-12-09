"""Lab 5 cost formulas with explicit units (docs/rules_lab5.md section 6, Q24 and Q26).

Config values are dollars per real share per side. A cost in ATR15 units is a ratio of two prices
(round-trip dollars per real share over F x ATR15 in dollars), the same as cents over cents.
F is the split factor at the trade time (Lab 4 Q1). Pure functions: no data is loaded here."""
from __future__ import annotations

import numpy as np


def round_trip(cfg, case: str) -> float:
    """Round-trip cost in dollars per real share: sides x cost per side. case: 'base' or 'stress'."""
    return cfg["costs.etf.sides_per_round_trip"] * cfg[f"costs.etf.{case}_per_share_side"]


def cost_atr15(cfg, case: str, atr15, split_factor=1.0, multiple: float = 1.0):
    """One event's round-trip cost in ATR15 units: multiple x round trip / (F x ATR15(t))."""
    return multiple * round_trip(cfg, case) / (np.asarray(split_factor, float) * np.asarray(atr15, float))


def target_delta(cfg, atr15, split_factor=1.0) -> float:
    """Q24: delta = delta_cost_multiple x the mean stress round-trip cost in ATR15 over the events."""
    return cfg["power.delta_cost_multiple"] * float(np.mean(cost_atr15(cfg, "stress", atr15, split_factor)))


def economic_value(cfg, outcomes, atr15, split_factor=1.0) -> dict:
    """V at the base round trip, and the 2x check at gate_multiple_of_base x the base round trip.
    The gate needs the 2x value positive (and Delta > 0, checked elsewhere)."""
    o = np.asarray(outcomes, float)
    once = float(np.mean(o - cost_atr15(cfg, "base", atr15, split_factor)))
    twice = float(np.mean(o - cost_atr15(cfg, "base", atr15, split_factor,
                                        cfg["costs.etf.gate_multiple_of_base"])))
    return {"V": once, "V_2x": twice, "gate_2x_positive": twice > 0}
