"""Config loading and the one timestamp helper. Code has no fallback defaults."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "lab2.yaml"


class Config:
    """Nested dict with dotted access that fails loudly on a missing key."""

    def __init__(self, data: dict):
        self._d = data

    @classmethod
    def load(cls, path: str | Path = DEFAULT_CONFIG) -> "Config":
        with open(path, encoding="utf-8") as fh:
            return cls(yaml.safe_load(fh))

    def __getitem__(self, dotted: str) -> Any:
        node: Any = self._d
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                raise KeyError(f"config is missing '{dotted}'")
            node = node[part]
        return node


def ns(values) -> "pd.Index":
    """Integer nanoseconds (UTC) for any datetime-like array. pandas 3 may store microseconds,
    so every time comparison goes through here."""
    return pd.DatetimeIndex(values).as_unit("ns").asi8


def ns1(value) -> int:
    return int(pd.Timestamp(value).as_unit("ns").value)
