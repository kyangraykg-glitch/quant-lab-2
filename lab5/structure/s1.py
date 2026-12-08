"""S1: N-bar fractal at larger scales (default N = 5); identical to S0 except N (Q43)."""
from .fractal import pivots


def detect(cfg, bars, p):
    return {"major": pivots(bars, cfg["bars.major_tf"], p["n_bars"]),
            "internal": pivots(bars, cfg["bars.internal_tf"], p["n_bars"]),
            "context": pivots(bars, cfg["bars.context_tf"], p["n_bars"])}
