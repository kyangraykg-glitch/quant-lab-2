"""Lab 5 structure detectors S0 to S6 (docs/rules_lab5.md section 4), one module each, run at
their Stage 1A default parameters from config/lab5.yaml. Each module's detect() returns raw swings
for the roles 'major', 'internal' and 'context' (each row has a timeframe), confirmed only from
closed bars. swings_at() gives the alternated lists known at a decision time t (c <= t)."""
from __future__ import annotations

from importlib import import_module

import pandas as pd

from .common import inside_leg, known_at

IDS = ("S0", "S1", "S2", "S3", "S4", "S5", "S6")
ROLES = ("major", "internal", "context")


def module(sid: str):
    return import_module(f"{__name__}.{sid.lower()}")


def defaults(cfg, sid: str) -> dict:
    return dict(cfg["structure.definitions"][sid]["default"])


def detect(cfg, bars: dict, sid: str) -> dict[str, pd.DataFrame]:
    return module(sid).detect(cfg, bars, defaults(cfg, sid))


def detect_all(cfg, bars: dict) -> dict[str, dict[str, pd.DataFrame]]:
    return {sid: detect(cfg, bars, sid) for sid in IDS}


def swings_at(raw: dict[str, pd.DataFrame], t_ns: int) -> dict[str, pd.DataFrame]:
    """Alternated major, internal (all, and inside the current major leg) and context swings known
    at t. Nothing with c > t is used."""
    major = known_at(raw["major"], t_ns)
    internal = known_at(raw["internal"], t_ns)
    return {"major": major, "internal": internal, "internal_in_leg": inside_leg(internal, major),
            "context": known_at(raw["context"], t_ns)}
