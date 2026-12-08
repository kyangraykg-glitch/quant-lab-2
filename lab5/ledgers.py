"""Lab 5 statistics engine, Revision 3 decision 7: configurable confirmatory ledgers, each with its
own family-wise budget and Holm families, and a separate exploratory false-discovery control.

The allocations come from config `ledgers` and are PROPOSED (4% intraday Ledger A, split 2.8% pooled
and 1.2% single-instrument; 1% multi-session Ledger B; 10% Benjamini-Yekutieli exploratory). Nothing
here finalizes them. The engine only adjusts numbers it is given; it reads no price."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Family:
    name: str
    alpha: float
    tests: list[str] = field(default_factory=list)


@dataclass
class Ledger:
    name: str
    alpha: float
    families: dict[str, Family]

    def check(self) -> None:
        total = sum(f.alpha for f in self.families.values())
        if total > self.alpha + 1e-12:
            raise ValueError(f"ledger {self.name}: family budgets {total} exceed the ledger's {self.alpha}")


def from_config(cfg, families: dict[str, dict[str, list[str]]] | None = None) -> dict[str, Ledger]:
    """Ledger A (families P and I by default) and Ledger B (one family) from config, with optional
    test lists. Budgets above the combined family-wise error are refused."""
    a, b = cfg["ledgers.A.fwer"], cfg["ledgers.B.fwer"]
    if a + b > cfg["ledgers.fwer_combined"] + 1e-12:
        raise ValueError("ledger budgets exceed the combined family-wise error")
    fam = families or {}
    split = cfg["ledgers.A.holm_split"]
    out = {"A": Ledger(cfg["ledgers.A.name"], a, {k: Family(k, float(v), list(fam.get("A", {}).get(k, [])))
                                                  for k, v in split.items()}),
           "B": Ledger(cfg["ledgers.B.name"], b, {"B": Family("B", b, list(fam.get("B", {}).get("B", [])))})}
    for led in out.values():
        led.check()
    return out


def scale_split(split: dict[str, float], new_total: float) -> dict[str, float]:
    """Keep the proportions of a split while changing its total (e.g. 0.035/0.015 -> 0.028/0.012)."""
    tot = sum(split.values())
    return {k: v * new_total / tot for k, v in split.items()}


def holm(p: np.ndarray, alpha: float) -> np.ndarray:
    """Holm step-down rejections at family-wise level alpha."""
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p, kind="mergesort")
    rej = np.zeros(m, bool)
    for k, i in enumerate(order):
        if p[i] <= alpha / (m - k):
            rej[i] = True
        else:
            break
    return rej


def benjamini_yekutieli(p: np.ndarray, q: float) -> np.ndarray:
    """BY step-up rejections at false-discovery rate q (valid under any dependence)."""
    p = np.asarray(p, float)
    m = len(p)
    if m == 0:
        return np.zeros(0, bool)
    c = np.sum(1.0 / np.arange(1, m + 1))
    order = np.argsort(p, kind="mergesort")
    ok = p[order] <= q * np.arange(1, m + 1) / (m * c)
    rej = np.zeros(m, bool)
    if ok.any():
        k = np.flatnonzero(ok).max()
        rej[order[:k + 1]] = True
    return rej


def evaluate(ledgers: dict[str, Ledger], p_by_test: dict[str, float]) -> dict[str, dict[str, bool]]:
    """Holm within each family of each ledger. A family is evaluated on its own tests only, so a
    powered family is never held back by another family's tests (Revision 3 decision 7)."""
    out = {}
    for lk, led in ledgers.items():
        for fk, fam in led.families.items():
            tests = [t for t in fam.tests if t in p_by_test]
            rej = holm(np.array([p_by_test[t] for t in tests]), fam.alpha) if tests else []
            out[f"{lk}.{fk}"] = dict(zip(tests, map(bool, rej)))
    return out
