"""Power calculator (rules section 9, Revision 3 decisions 5 and 7). Events needed per test:
N = DEFF x ((z(1 - a/2) + z(power)) x sigma / delta)^2 at a per-test level a = family alpha / m
(Bonferroni, the first and hardest Holm step). Uses planning or blind measured values only, never
an outcome. A test is powered on its own count: no family is stopped because another is not."""
from __future__ import annotations

import math
from statistics import NormalDist

Z = NormalDist().inv_cdf


def events_required(alpha_test: float, power: float, sigma: float, delta: float, deff: float) -> int:
    return math.ceil(deff * ((Z(1 - alpha_test / 2) + Z(power)) * sigma / delta) ** 2)


def ceiling_table(cfg, sigma=None, delta=None, deff=None) -> list[dict]:
    """Events per test for test ceilings 96 / 120 / 144 under each ledger's allocation, with all of a
    ceiling's tests placed in that ledger (the worst case for its per-test level)."""
    sigma = sigma or cfg["power.planning_sigma_atr"]
    delta = delta or cfg["power.planning_delta_atr"]
    deff = deff or cfg["power.planning_deff"]
    pw = cfg["power.target_power"]
    rows = []
    for m in cfg["ledgers.power_ceilings"]:
        for led in ("A", "B"):
            a = cfg[f"ledgers.{led}.fwer"]
            rows.append({"ceiling": m, "ledger": led, "ledger_alpha": a, "alpha_per_test": a / m,
                         "events_required": events_required(a / m, pw, sigma, delta, deff)})
    return rows


def powered(cfg, family_alpha: float, family_size: int, counts: dict[str, int], sigma=None, delta=None,
            deff=None) -> dict[str, bool]:
    """Per test: does its own event count reach the requirement at family_alpha / family_size."""
    need = events_required(family_alpha / family_size, cfg["power.target_power"],
                           sigma or cfg["power.planning_sigma_atr"], delta or cfg["power.planning_delta_atr"],
                           deff or cfg["power.planning_deff"])
    return {t: n >= need for t, n in counts.items()}
